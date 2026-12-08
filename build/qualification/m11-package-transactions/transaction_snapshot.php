<?php
declare(strict_types=1);
// Fixed read-only application snapshot. Runtime counters are observations, not settings.
if (gethostname() !== 'azuracast-test.skydancerfamily.net' || (int)trim(shell_exec('/usr/bin/id -u')) !== 1002) {
    throw new RuntimeException('Fixed qualification application identity only');
}
require __DIR__ . '/snapshot_failure.php';
$stage = 'protected-files';
try {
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
$stage = 'application-bootstrap';
require '/usr/local/share/azuracast/vendor/autoload.php';
require __DIR__ . '/storage_configuration.php';
Gettext\TranslatorFunctions::register(new Gettext\Translator());
$di = App\AppFactory::createApp()->getContainer();
$em = $di->get(App\Doctrine\ReloadableEntityManagerInterface::class);
$stage = 'migration-configuration';
$configuration = $di->get(Doctrine\Migrations\Configuration\Migration\ConfigurationLoader::class)->getConfiguration();
$metadata = $configuration->getMetadataStorageConfiguration();
if (!$metadata instanceof Doctrine\Migrations\Metadata\Storage\TableMetadataStorageConfiguration) {
    throw new RuntimeException('Application migration table configuration is unavailable');
}
require __DIR__ . '/snapshot_reader.php';
$expected = json_decode(file_get_contents(__DIR__ . '/expected-storage.json'), true, flags: JSON_THROW_ON_ERROR);
$stage = 'snapshot-query';
$value = TransactionSnapshotReader::read($em->getConnection(), $metadata, $protected, $expected,
    ['host' => '127.0.0.1', 'port' => 5432, 'user' => 'azuracast', 'dbname' => 'azuracast']);
echo json_encode($value, JSON_PRETTY_PRINT | JSON_THROW_ON_ERROR) . PHP_EOL;
} catch (Throwable $error) {
    echo json_encode(SnapshotFailure::capsule($error, $stage), JSON_THROW_ON_ERROR) . PHP_EOL;
    exit(1);
}
