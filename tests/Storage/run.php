<?php

declare(strict_types=1);

// Usage: php tests/Storage/run.php /external/cache/autoload.json [source-tree]
// Exit nonzero on any failure. No application services, database or production paths.
$source = $argv[2] ?? dirname(__DIR__, 2);
$autoload = json_decode(file_get_contents($argv[1]), true, flags: JSON_THROW_ON_ERROR);
$autoload['App\\'] = $source . '/backend/src/';
require __DIR__ . '/fixtures.php';
spl_autoload_register(static function (string $class) use ($autoload): void {
    // Longest prefix wins (Flysystem Local has a separate package).
    uksort($autoload, fn($a, $b) => strlen($b) <=> strlen($a));
    foreach ($autoload as $prefix => $directory) {
        if (str_starts_with($class, $prefix)) {
            $path = $directory . str_replace('\\', '/', substr($class, strlen($prefix))) . '.php';
            if (is_file($path)) { require $path; return; }
        }
    }
});

use App\Flysystem\AbstractFilesystem;
use App\Flysystem\Attributes\FileAttributes;
use League\Flysystem\DirectoryListing;
use League\Flysystem\UnableToListContents;
use League\Flysystem\UnableToRetrieveMetadata;
use StorageTest\Fixture;

final class FaultFilesystem extends AbstractFilesystem
{
    public string $fault = 'midstream';
    public function isLocal(): bool { return true; }
    public function getLocalPath(string $path): string { return $path; }
    public function withLocalFile(string $path, callable $function): mixed { return $function($path); }
    public function upload(string $localPath, string $to): void { throw new LogicException('Not used'); }
    public function download(string $from, string $localPath): void { throw new LogicException('Not used'); }
    public function directoryExists(string $path): bool { return false; }
    public function listContents(string $location, bool $deep = false): DirectoryListing {
        if ($this->fault === 'covers' && $location !== '.covers') { return parent::listContents($location, $deep); }
        return new DirectoryListing((function () {
            if ($this->fault === 'metadata') {
                yield new FileAttributes('music/a.mp3', fn() => throw UnableToRetrieveMetadata::fileSize('music/a.mp3'));
                yield new FileAttributes('music/b.mp3', 4, lastModified: 1);
                return;
            }
            yield new FileAttributes('music/b.mp3', 4, lastModified: 1);
            throw UnableToListContents::atLocation('/', true, new RuntimeException('simulated lazy enumeration failure'));
        })());
    }
}

function check(bool $condition, string $message): void {
    if (!$condition) { throw new RuntimeException($message); }
}
function directory(string $suffix): string {
    $path = sys_get_temp_dir() . '/azuracast-storage-' . bin2hex(random_bytes(6)) . '-' . $suffix;
    mkdir($path, 0700, true);
    register_shutdown_function(static function () use ($path): void {
        // Only this test-created path is touched; restore permission fixtures first.
        $remove = function (string $target) use (&$remove): void {
            chmod($target, 0700);
            if (is_dir($target)) {
                foreach (scandir($target) as $entry) { if ($entry !== '.' && $entry !== '..') { $remove($target . '/' . $entry); } }
                rmdir($target);
            } else { unlink($target); }
        };
        if (is_dir($path)) { $remove($path); }
    });
    return $path;
}
function populated(Fixture $f, string $root): array {
    $location = $f->location(1, $root);
    $media = $f->catalog->seed($location, 'music/a.mp3');
    $f->catalog->links = [['station' => 1, 'media' => $media->id], ['station' => 2, 'media' => $media->id]];
    return [$location, $media];
}
function preserved(Fixture $f, object $location): void {
    check(count($f->catalog->media) === 1, 'Catalog record was removed');
    check(count($f->catalog->links) === 2, 'Shared playlist links were removed');
    check((string)$location->storageUsed === '777', 'Quota accounting changed during unsafe scan');
    check($f->catalog->writes === 0, 'Unsafe scan persisted changes');
}

$tests = [];
$tests['empty populated library requires explicit acceptance'] = static function (): void {
    $f = new Fixture(); [$location] = populated($f, directory('empty'));
    check($f->mediaTask->importMusic($location) === null, 'Expected skipped sync');
    preserved($f, $location);
    check($f->mediaTask->logger->has('warning'), 'Missing empty-library warning');
};
$tests['forced scheduled sync retains unexpectedly empty library'] = static function (): void {
    $f = new Fixture(); [$location] = populated($f, directory('forced-schedule'));
    $f->mediaTask->run(true);
    preserved($f, $location);
};
$tests['missing root preserves catalog'] = static function (): void {
    $root = directory('missing'); $f = new Fixture(); [$location] = populated($f, $root . '/absent');
    $f->mediaTask->importMusic($location); preserved($f, $location);
};
$tests['permission-denied root preserves catalog'] = static function (): void {
    $root = directory('denied'); $f = new Fixture(); [$location] = populated($f, $root);
    chmod($root, 0000);
    try { $f->mediaTask->importMusic($location); preserved($f, $location); }
    finally { chmod($root, 0700); }
};
$tests['unreadable file among readable files does not imply deletion'] = static function (): void {
    $root = directory('partial'); mkdir($root . '/music');
    file_put_contents($root . '/music/a.mp3', 'aaaa'); file_put_contents($root . '/music/b.mp3', 'bbbb');
    $f = new Fixture(); [$location] = populated($f, $root); chmod($root . '/music/a.mp3', 0000);
    try { $f->mediaTask->importMusic($location); preserved($f, $location); }
    finally { chmod($root . '/music/a.mp3', 0600); }
};
$tests['unreadable subtree aborts whole scan'] = static function (): void {
    $root = directory('subtree'); mkdir($root . '/music'); mkdir($root . '/other');
    file_put_contents($root . '/music/a.mp3', 'aaaa'); file_put_contents($root . '/other/b.mp3', 'bbbb');
    $f = new Fixture(); [$location] = populated($f, $root); chmod($root . '/music', 0000);
    try { $f->mediaTask->importMusic($location); preserved($f, $location); }
    finally { chmod($root . '/music', 0700); }
};
foreach (['midstream', 'metadata', 'covers'] as $fault) {
    $tests[$fault . ' enumeration failure retains catalog and is reported'] = static function () use ($fault): void {
        $root = directory($fault); mkdir($root . '/music'); file_put_contents($root . '/music/a.mp3', 'aaaa');
        $f = new Fixture(); [$location] = populated($f, $root);
        $fs = new FaultFilesystem(new App\Flysystem\Adapter\LocalFilesystemAdapter($root)); $fs->fault = $fault;
        $f->repository->filesystems[1] = $fs;
        $f->mediaTask->importMusic($location);
        preserved($f, $location);
        check($f->mediaTask->logger->has('error'), 'Filesystem error was not reported');
    };
}
$tests['explicit acceptance permits empty catalog cleanup'] = static function (): void {
    $f = new Fixture(); [$location] = populated($f, directory('accept'));
    $stats = $f->mediaTask->importMusic($location, true);
    check($stats['deleted'] === 1, 'Explicit acceptance did not delete media');
    check($f->catalog->media === [] && $f->catalog->links === [], 'Cleanup did not update shared relationships');
    check($f->mediaTask->logger->has('notice'), 'Explicit cleanup was not reported');
};
$tests['explicit acceptance never overrides enumeration failure'] = static function (): void {
    $root = directory('force-failure'); $f = new Fixture(); [$location] = populated($f, $root);
    $f->repository->filesystems[1] = new FaultFilesystem(new App\Flysystem\Adapter\LocalFilesystemAdapter($root));
    $f->mediaTask->importMusic($location, true); preserved($f, $location);
};
$tests['new empty library is allowed'] = static function (): void {
    $f = new Fixture(); $location = $f->location(1, directory('new'));
    $stats = $f->mediaTask->importMusic($location);
    check(is_array($stats) && $stats['deleted'] === 0, 'Empty new library was not synchronized');
};
$tests['independent libraries and shared assignments survive outage and recovery'] = static function (): void {
    $a = directory('independent-a'); $b = directory('independent-b');
    mkdir($a . '/music'); mkdir($b . '/music');
    file_put_contents($a . '/music/a.mp3', 'aaaa'); file_put_contents($b . '/music/b.mp3', 'bbbb');
    $f = new Fixture(); [$first, $media] = populated($f, $a); $second = $f->location(2, $b);
    $f->catalog->seed($second, 'music/b.mp3');
    $f->station('independent-a', $first); $f->station('independent-b', $second); $f->station('shared-a', $first);
    rename($a . '/music', $a . '/offline'); mkdir($a . '/music');
    // A vanished mount presents an empty underlying directory, rather than a thrown error.
    rename($a . '/offline', $a . '-detached');
    $detached = $a . '-detached';
    try {
        $f->mediaTask->run(); $f->folderTask->run();
        check(count($f->catalog->media) === 2 && count($f->catalog->links) === 2, 'Outage lost relationships');
        check((string)$second->storageUsed === '4', 'Unrelated library did not continue');
        check($f->catalog->removed === [], 'Playlist folder removed during outage');
    } finally { rmdir($a . '/music'); rename($detached, $a . '/music'); }
    $f->mediaTask->run(); $f->folderTask->run();
    check(count($f->catalog->media) === 2 && count($f->catalog->links) === 2, 'Recovery lost relationships');
    check((string)$first->storageUsed === '4', 'Recovered library did not synchronize');
};
$tests['adapter failure does not stop unrelated locations or stations'] = static function (): void {
    $f = new Fixture(); $first = $f->location(1, directory('bad-adapter')); $second = $f->location(2, directory('good-adapter'));
    $f->repository->filesystems[1] = UnableToListContents::atLocation('/', true, new RuntimeException('adapter unavailable'));
    $f->station('bad', $first); $f->station('good', $second);
    $f->mediaTask->run(); $f->folderTask->run();
    check((string)$second->storageUsed === '0', 'Healthy location not processed');
    check($f->folderTask->logger->has('error'), 'Station error not reported');
    check(count(array_filter(
        $f->folderTask->logger->records,
        fn($record) => ($record[2]['station'] ?? '') === 'good'
    )) > 0, 'Unrelated station folder sync did not run');
};
$tests['folder links retained when media remains in catalog'] = static function (): void {
    $f = new Fixture(); [$location, $media] = populated($f, directory('folder-db'));
    [$station, $folder] = $f->station('shared', $location); $folder->media_items[] = (object)['media_id' => $media->id];
    $f->folderTask->syncPlaylistFolders($station);
    check($f->catalog->removed === [], 'Folder or playlist relationship removed with catalog media still present');
};
$tests['empty root retains folder links even with no catalog rows'] = static function (): void {
    $f = new Fixture(); $location = $f->location(1, directory('folder-empty'));
    [$station] = $f->station('empty', $location); $f->folderTask->syncPlaylistFolders($station);
    check($f->catalog->removed === [], 'Empty root removed folder association');
};
$tests['folder root lazy failure retains links and reports condition'] = static function (): void {
    $root = directory('folder-lazy'); $f = new Fixture(); $location = $f->location(1, $root);
    $f->repository->filesystems[1] = new FaultFilesystem(new App\Flysystem\Adapter\LocalFilesystemAdapter($root));
    [$station] = $f->station('lazy', $location); $f->folderTask->syncPlaylistFolders($station);
    check($f->catalog->removed === [], 'Partial root enumeration removed folder association');
    check($f->folderTask->logger->has('warning'), 'Folder listing failure not reported');
};
$tests['confirmed deleted folder in visible library can be removed'] = static function (): void {
    $root = directory('folder-real-delete'); file_put_contents($root . '/other.mp3', 'bbbb');
    $f = new Fixture(); $location = $f->location(1, $root); [$station, $folder] = $f->station('delete', $location);
    $f->folderTask->syncPlaylistFolders($station);
    check(in_array($folder, $f->catalog->removed, true), 'Confirmed deletion no longer works');
};
$tests['normal deletion in nonempty library still works'] = static function (): void {
    $root = directory('real-delete'); file_put_contents($root . '/b.mp3', 'bbbb');
    $f = new Fixture(); [$location] = populated($f, $root); $stats = $f->mediaTask->importMusic($location);
    check($stats['deleted'] === 1, 'Normal nonempty-library cleanup no longer works');
};

$failed = 0;
foreach ($tests as $name => $test) {
    try { $test(); echo "PASS $name\n"; }
    catch (Throwable $e) { $failed++; echo "FAIL $name: " . $e::class . ': ' . $e->getMessage() . "\n"; }
}
echo count($tests) . ' tests; ' . $failed . " failures\n";
exit($failed === 0 ? 0 : 1);
