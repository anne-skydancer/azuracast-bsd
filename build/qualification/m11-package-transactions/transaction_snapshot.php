<?php
declare(strict_types=1);
// Fixed read-only application snapshot. Runtime counters are observations, not settings.
if (gethostname() !== 'azuracast-test.skydancerfamily.net' || (int)trim(shell_exec('/usr/bin/id -u')) !== 1002) {
    throw new RuntimeException('Fixed qualification application identity only');
}
require __DIR__ . '/protected_files.php';
$accepted = json_decode(file_get_contents(__DIR__ . '/accepted-protected-state.json'), true, flags: JSON_THROW_ON_ERROR);
$required = $accepted['configuration']['files'];
if (count($required) !== 10) { throw new RuntimeException('Accepted required file set differs'); }
foreach ($required as $path => $hash) {
    if (!str_starts_with($path, '/var/db/azuracast/') || !preg_match('/^[a-f0-9]{64}$/D', $hash)) { throw new RuntimeException('Invalid accepted file contract'); }
}
$protected = protectedFileSnapshot($required, 1002);
if ($protected['errors']) {
    echo json_encode(['configuration' => ['files' => $protected['files'], 'rows' => []],
        'required_file_errors' => $protected['errors'], 'schema_sha256' => null, 'database_size_bytes' => 0,
        'storage_configuration_contract' => ['matches_fixture_configuration' => false]], JSON_PRETTY_PRINT | JSON_THROW_ON_ERROR) . PHP_EOL;
    exit(0);
}
require '/usr/local/share/azuracast/vendor/autoload.php';
require __DIR__ . '/storage_configuration.php';
Gettext\TranslatorFunctions::register(new Gettext\Translator());
$di = App\AppFactory::createApp()->getContainer();
$em = $di->get(App\Doctrine\ReloadableEntityManagerInterface::class);
$environment = $di->get(App\Environment::class);
$connection = $em->getConnection();
$connection->beginTransaction();
$connection->executeStatement('SET TRANSACTION READ ONLY');
$params = $connection->getParams();
if ($connection->getDatabase() !== 'azuracast' || ($params['host'] ?? '') !== '127.0.0.1'
    || (int)($params['port'] ?? 5432) !== 5432 || ($params['user'] ?? '') !== 'azuracast') {
    throw new RuntimeException('Unexpected local qualification database identity');
}
try {
    $hashes = $protected['files'];
    $expected = json_decode(file_get_contents(__DIR__ . '/expected-storage.json'), true, flags: JSON_THROW_ON_ERROR);
    $rows = []; $legacy = []; $usage = []; $proof = null;
    foreach (['users', 'sftp_user', 'storage_location', 'station_media', 'station_playlists', 'station_playlist_media'] as $table) {
        $values = $connection->fetchAllAssociative('SELECT * FROM ' . $table . ' ORDER BY id');
        foreach ($values as &$value) {
            if ($table === 'station_playlists') { unset($value['played_at'], $value['queue_reset_at']); }
            if ($table === 'station_playlist_media') { unset($value['last_played'], $value['is_queued']); }
        }
        unset($value);
        $legacy[$table] = hash('sha256', json_encode($values, JSON_THROW_ON_ERROR));
        if ($table === 'storage_location') {
            foreach ($values as $row) { $usage[] = ['id' => $row['id'], 'storage_used' => $row['storage_used']]; }
            $proof = StorageConfigurationContract::compare($values, $expected);
            $values = StorageConfigurationContract::configuration($values);
        }
        $rows[$table] = hash('sha256', json_encode($values, JSON_THROW_ON_ERROR));
    }
    $schema = [
        $connection->fetchAllAssociative("SELECT table_name,column_name,ordinal_position,data_type,is_nullable,column_default FROM information_schema.columns WHERE table_schema='public' ORDER BY table_name,ordinal_position"),
        $connection->fetchAllAssociative("SELECT c.relname,k.conname,pg_get_constraintdef(k.oid) AS definition FROM pg_constraint k JOIN pg_class c ON c.oid=k.conrelid JOIN pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname='public' ORDER BY c.relname,k.conname"),
        $connection->fetchAllAssociative("SELECT tablename,indexname,indexdef FROM pg_indexes WHERE schemaname='public' ORDER BY tablename,indexname"),
        $connection->fetchAllAssociative('SELECT * FROM doctrine_migration_versions ORDER BY version'),
    ];
    $connection->rollBack();
    echo json_encode(['configuration' => ['files' => $hashes, 'rows' => $rows], 'required_file_errors' => $protected['errors'],
        'legacy' => ['files' => $hashes, 'rows' => $legacy], 'storage_usage_observations' => $usage,
        'storage_configuration_contract' => $proof, 'schema_sha256' => hash('sha256', json_encode($schema, JSON_THROW_ON_ERROR)), 'database_size_bytes' => (int)$connection->fetchOne('SELECT pg_database_size(current_database())')], JSON_PRETTY_PRINT | JSON_THROW_ON_ERROR) . PHP_EOL;
} catch (Throwable $error) {
    if ($connection->isTransactionActive()) { $connection->rollBack(); }
    throw $error;
}
