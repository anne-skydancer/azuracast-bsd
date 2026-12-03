<?php

declare(strict_types=1);

// Real application container, entity mappings/repositories, tasks and MariaDB.
// A private Unix socket, schema and filesystem tree are supplied by the runner.
$loader = require $argv[1];
if ($comparison = getenv('STORAGE_BASELINE_SOURCE')) {
    foreach (['App\\Sync\\Task\\CheckMediaTask', 'App\\Sync\\Task\\CheckFolderPlaylistsTask',
              'App\\Flysystem\\Adapter\\LocalFilesystemAdapter'] as $class) {
        $loader->addClassMap([$class => $comparison . '/backend/src/' . str_replace('\\', '/', substr($class, 4)) . '.php']);
    }
}
$socket = $argv[2];
$run = $argv[3];
if (realpath(dirname($socket)) !== realpath($run) || filetype($socket) !== 'socket') {
    throw new RuntimeException('Expected private database socket');
}
if (!function_exists('__')) {
    Gettext\TranslatorFunctions::register(new Gettext\Translator());
}
mkdir($run . '/temp', 0700);
$environment = App\AppFactory::buildEnvironment([
    App\Environment::APP_ENV => 'testing',
    App\Environment::TEMP_DIR => $run . '/temp',
    App\Environment::ENABLE_REDIS => false,
    App\Environment::LANG => 'en_US.UTF-8',
]);
$builder = App\AppFactory::createContainerBuilder($environment);
$connection = Doctrine\DBAL\DriverManager::getConnection([
    'driver' => 'pdo_mysql', 'unix_socket' => $socket, 'user' => 'root', 'password' => '',
    'dbname' => 'storage_qualification', 'charset' => 'utf8mb4',
]);
$handler = new Monolog\Handler\TestHandler();
$logger = new Monolog\Logger('storage-integration', [$handler]);
$builder->addDefinitions([
    Doctrine\DBAL\Connection::class => $connection,
    Monolog\Logger::class => $logger,
]);
$di = App\AppFactory::buildContainer($builder);
$app = App\AppFactory::buildAppFromContainer($di);
$em = $di->get(App\Doctrine\ReloadableEntityManagerInterface::class);
$metadata = $em->getMetadataFactory()->getAllMetadata();
(new Doctrine\ORM\Tools\SchemaTool($em))->createSchema($metadata);
echo 'PASS complete application container and schema: ' . count($metadata) . " entity mappings\n";
echo 'MariaDB: ' . $connection->fetchOne('SELECT VERSION()') . "\n";


function verify(string $name, callable $test): void
{
    $test();
    echo "PASS {$name}\n";
}
function expect(bool $condition, string $message): void
{
    if (!$condition) {
        throw new RuntimeException($message);
    }
}
function snapshot(Doctrine\DBAL\Connection $connection): array
{
    $result = [];
    foreach (['station_media', 'station_playlist_folders', 'station_playlist_media'] as $table) {
        $result[$table] = $connection->fetchAllAssociative('SELECT * FROM ' . $table . ' ORDER BY id');
    }
    return $result;
}

verify('default station base path resolves inside the jail station tree', static function () use ($environment): void {
    $station = new App\Entity\Station();
    $station->name = 'Default path qualification';
    $station->radio_base_dir = '';
    expect($station->radio_base_dir === $environment->getStationDirectory() . '/' . $station->short_name,
        'Automatic station base path does not match the application station tree');
});
$configuration = $di->get(App\Radio\Configuration::class);
$stations = [];
foreach (['independent_a', 'independent_b', 'shared_a'] as $name) {
    $station = new App\Entity\Station();
    $station->name = $name;
    $station->radio_base_dir = $run . '/stations/' . $name;
    $station->backend_type = App\Radio\Enums\BackendAdapters::None;
    $station->frontend_type = App\Radio\Enums\FrontendAdapters::Remote;
    if ($name === 'shared_a') {
        $station->media_storage_location = $stations['independent_a']->media_storage_location;
    }
    $configuration->initializeConfiguration($station);
    $stations[$name] = $station;
}
$first = $stations['independent_a']->media_storage_location;
$second = $stations['independent_b']->media_storage_location;
$firstId = $first->id;
$secondId = $second->id;
$firstRoot = $first->path;
$secondRoot = $second->path;
verify('automatic independent local locations and explicit shared assignment', static function () use ($stations, $first, $second, $run): void {
    expect($first->id !== $second->id, 'Independent stations share a media location');
    expect($stations['shared_a']->media_storage_location->id === $first->id, 'Explicit sharing lost its ID');
    foreach ($stations as $station) {
        foreach ($station->getAllStorageLocations() as $location) {
            expect($location->adapter === App\Entity\Enums\StorageLocationAdapters::Local, 'Default adapter is remote');
            expect(str_starts_with($location->path, $run . '/stations/'), 'Default state escaped the local fixture tree');
            expect(is_dir($location->path) && is_writable($location->path), 'Default storage directory missing or inaccessible');
        }
        expect(is_dir($station->getRadioTempDir()), 'Station temporary directory missing');
    }
});

// Same relative filename in independent locations must retain independent identities.
$media = [];
foreach ([$first, $second] as $location) {
    mkdir($location->path . '/music');
    file_put_contents($location->path . '/music/track.mp3', 'fixture-audio');
    $row = new App\Entity\StationMedia($location, 'music/track.mp3');
    $row->title = 'Storage qualification';
    $row->artist = 'Native fixture';
    $row->updateMetaFields();
    $row->mtime = time() + 3600;
    $em->persist($row);
    $media[$location->id] = $row;
}
foreach ($stations as $station) {
    $playlist = new App\Entity\StationPlaylist($station);
    $playlist->name = 'linked fixture';
    $folder = new App\Entity\StationPlaylistFolder($station, $playlist, 'music');
    $link = new App\Entity\StationPlaylistMedia($playlist, $media[$station->media_storage_location->id], $folder);
    foreach ([$playlist, $folder, $link] as $record) {
        $em->persist($record);
    }
}
$em->flush();
$stationIds = array_map(static fn($station) => $station->id, $stations);
$before = snapshot($connection);
verify('real database contains two independent media records and three station playlist relationships', static function () use ($before): void {
    expect(count($before['station_media']) === 2, 'Expected exactly two scoped media identities');
    expect(count($before['station_playlist_folders']) === 3, 'Expected three folder links');
    expect(count($before['station_playlist_media']) === 3, 'Expected three media/playlist relationships');
});
$em->clear();
$mediaTask = $di->get(App\Sync\Task\CheckMediaTask::class);
$folderTask = $di->get(App\Sync\Task\CheckFolderPlaylistsTask::class);
$sync = static function () use ($mediaTask, $folderTask, $em): void {
    $em->clear();
    $mediaTask->run(true);
    $folderTask->run(true);
    $em->clear();
};
verify('healthy media and folder sync preserves persisted IDs and relationships', static function () use ($sync, $connection, $before, $handler): void {
    $handler->clear();
    $sync();
    $inventories = array_filter($handler->getRecords(), static fn($record) => str_starts_with($record->message, 'Processing media for storage location'));
    expect(count($inventories) === 2, 'Shared library was inventoried more than once');
    expect(snapshot($connection) === $before, 'Healthy synchronization changed catalog relationships');
});

verify('unavailable mount exposing an empty directory preserves shared and independent catalogs', static function () use ($firstRoot, $sync, $connection, $before, $firstId, $secondId, $handler): void {
    rename($firstRoot, $firstRoot . '-detached');
    mkdir($firstRoot);
    $connection->executeStatement('UPDATE storage_location SET storage_used = 777 WHERE id IN (?, ?)', [$firstId, $secondId]);
    try {
        $sync();
        $after = snapshot($connection);
        echo 'Mount-loss catalog counts before/after: ' . json_encode([
            array_map('count', $before), array_map('count', $after),
        ], JSON_THROW_ON_ERROR) . "\n";
        expect($after === $before, 'Mount loss removed real catalog or playlist relationships');
        expect((int)$connection->fetchOne('SELECT storage_used FROM storage_location WHERE id = ?', [$firstId]) === 777, 'Unavailable location accounting changed');
        expect((int)$connection->fetchOne('SELECT storage_used FROM storage_location WHERE id = ?', [$secondId]) === strlen('fixture-audio'), 'Unrelated station did not synchronize');
        expect($handler->hasWarningRecords(), 'Unexpected empty library was not reported');
    } finally {
        rmdir($firstRoot);
        rename($firstRoot . '-detached', $firstRoot);
    }
});
verify('recovery after mount loss retains original persisted relationships', static function () use ($sync, $connection, $before): void {
    $sync();
    expect(snapshot($connection) === $before, 'Recovery changed persisted catalog relationships');
});

verify('intentionally empty directory remains protected without override', static function () use ($firstRoot, $sync, $connection, $before): void {
    rename($firstRoot . '/music', $firstRoot . '/music-hidden');
    // Move outside the root; simply renaming inside it would still be enumerated.
    rename($firstRoot . '/music-hidden', dirname($firstRoot) . '/saved-music');
    try {
        $sync();
        expect(snapshot($connection) === $before, 'Empty directory caused catalog cleanup without acceptance');
    } finally {
        rename(dirname($firstRoot) . '/saved-music', $firstRoot . '/music');
    }
});

foreach (['root', 'file', 'subtree'] as $fault) {
    verify('real permission failure and recovery: ' . $fault, static function () use ($fault, $firstRoot, $sync, $connection, $before, $handler): void {
        $path = match ($fault) {
            'root' => $firstRoot,
            'file' => $firstRoot . '/music/track.mp3',
            'subtree' => $firstRoot . '/music',
        };
        $mode = fileperms($path) & 0777;
        // A visible second file makes silent partial enumeration unsafe.
        file_put_contents($firstRoot . '/other.txt', 'visible');
        chmod($path, 0000);
        $handler->clear();
        try {
            $sync();
            expect(snapshot($connection) === $before, 'Permission failure removed actual persisted relationships');
            expect($handler->hasErrorRecords(), 'Permission failure was not reported');
        } finally {
            chmod($path, $mode);
            unlink($firstRoot . '/other.txt');
        }
        $sync();
        expect(snapshot($connection) === $before, 'Permission recovery changed catalog identities');
    });
}

verify('explicit CLI acceptance removes shared-library records only', static function () use ($firstRoot, $stationIds, $di, $connection, $before, $sync): void {
    rename($firstRoot . '/music', dirname($firstRoot) . '/accepted-empty-media');
    $command = $di->get(App\Console\Application::class)->find('azuracast:media:sync');
    $tester = new Symfony\Component\Console\Tester\CommandTester($command);
    $exit = $tester->execute(['station' => (string)$stationIds['independent_a']]);
    expect($exit === 1, 'Default CLI invocation did not report protected empty library');
    expect(snapshot($connection) === $before, 'CLI default bypassed the safety guard');
    $exit = $tester->execute(['station' => (string)$stationIds['independent_a'], '--allow-empty-storage' => true]);
    expect($exit === 0, 'Explicit CLI acceptance failed: ' . $tester->getDisplay());
    expect(str_contains($tester->getDisplay(), 'every station'), 'Shared-library effect was not reported');
    $after = snapshot($connection);
    expect(count($after['station_media']) === 1, 'Intentional cleanup affected the wrong media count');
    expect(count($after['station_playlist_media']) === 1, 'Real cleanup did not remove both shared playlist references');
    expect($after['station_media'][0] === $before['station_media'][1], 'Independent media identity changed');
    $sync();
    expect(count(snapshot($connection)['station_media']) === 1, 'Unrelated library stopped after explicit cleanup');
});
echo "Integration qualification complete: real application/Doctrine/MariaDB; no broadcast qualification\n";
