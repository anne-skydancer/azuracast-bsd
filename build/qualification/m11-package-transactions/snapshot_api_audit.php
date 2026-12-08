<?php
declare(strict_types=1);
if (gethostname() !== 'bsdbuild.skydancerfamily.net' || (int)trim(shell_exec('/usr/bin/id -u')) === 0) { throw new RuntimeException('Ordinary build account only'); }
$loader = require $argv[1];
$repo = dirname(__DIR__, 3); $loader->addPsr4('App\\', $repo . '/backend/src/', true);
$root = $argv[2];
if (!str_starts_with($root, '/home/anne/.cache/azuracast-qualification/application/milestone11/snapshot-api.') || file_exists($root)) { throw new RuntimeException('New private API fixture only'); }
mkdir($root, 0700, true); mkdir($root . '/temp', 0700);
file_put_contents($root . '/application.env', "APPLICATION_ENV=testing\nENABLE_REDIS=false\nPOSTGRES_HOST=127.0.0.1\nPOSTGRES_PORT=1\nPOSTGRES_DB=never_connect\nPOSTGRES_USER=never_connect\nPOSTGRES_PASSWORD=nonsecret-fixture\n");
$environment = new App\Environment(['APPLICATION_ENV' => 'testing', 'ENABLE_REDIS' => false,
    'AZURACAST_DATA_DIR' => $root, 'AZURACAST_ENV_FILE' => $root . '/application.env', 'TEMP_DIR' => $root . '/temp']);
$container = App\AppFactory::createContainerBuilder($environment)->build();
$configuration = $container->get(Doctrine\Migrations\Configuration\Migration\ConfigurationLoader::class)->getConfiguration();
$metadata = $configuration->getMetadataStorageConfiguration();
if (!$metadata instanceof Doctrine\Migrations\Metadata\Storage\TableMetadataStorageConfiguration || $metadata->getTableName() !== 'app_migrations') {
    throw new RuntimeException('Actual application configuration not resolved');
}
$methods = ['getParams','getDatabase','beginTransaction','executeStatement','fetchAllAssociative','rollBack','isTransactionActive','fetchOne','quoteIdentifier'];
foreach ($methods as $method) {
    $ref = new ReflectionMethod(Doctrine\DBAL\Connection::class, $method);
    if (!$ref->isPublic()) { throw new RuntimeException('Nonpublic snapshot API: ' . $method); }
}
echo json_encode(['status' => 'passed', 'actual_configuration_loader' => get_class($metadata),
    'actual_migration_table' => $metadata->getTableName(), 'actual_version_column' => $metadata->getVersionColumnName(),
    'pinned_dbal_public_methods' => $methods, 'database_connection_or_service_started' => false,
    'scope' => 'Real DI/config/vendor API proof; SQL execution not claimed'], JSON_PRETTY_PRINT | JSON_THROW_ON_ERROR) . PHP_EOL;
