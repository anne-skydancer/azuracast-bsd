<?php
declare(strict_types=1);
if (gethostname() !== 'bsdbuild.skydancerfamily.net' || (int)trim(shell_exec('/usr/bin/id -u')) !== 1001) { throw new RuntimeException('Private ordinary build fixture only'); }
$repo = dirname(__DIR__, 3);
$loader = require $argv[1];
$loader->addPsr4('App\\', $repo . '/backend/src/', true);
Gettext\TranslatorFunctions::register(new Gettext\Translator());
$run = $argv[2];
$settings = ['APPLICATION_ENV'=>'testing','ENABLE_REDIS'=>false,'AZURACAST_DATA_DIR'=>$run,
    'AZURACAST_ENV_FILE'=>$run.'/application.env','TEMP_DIR'=>$run.'/temp'];
$environment = new App\Environment($settings);
$di = App\AppFactory::createContainerBuilder($environment)->build();
$em = $di->get(App\Doctrine\ReloadableEntityManagerInterface::class);
$db = $em->getConnection();
$console = $di->get(App\Console\Application::class);
foreach (['migrations:sync-metadata-storage','migrations:migrate'] as $command) {
    [$code,$output] = $console->runCommandWithArgs($command);
    file_put_contents($run.'/'.str_replace(':','-',$command).'.log', $output);
    if ($code !== 0) { throw new RuntimeException('Actual application migration command failed: '.$command); }
}
$metadata = $di->get(Doctrine\Migrations\Configuration\Migration\ConfigurationLoader::class)->getConfiguration()->getMetadataStorageConfiguration();
if ($metadata->getTableName() !== 'app_migrations') { throw new RuntimeException('Application metadata table differs'); }
require $repo.'/build/qualification/m11-installed/diagnostics/storage_configuration.php';
require __DIR__.'/snapshot_reader.php';
require __DIR__.'/snapshot_failure.php';
$expected = json_decode(file_get_contents($repo.'/build/qualification/m11-installed/diagnostics/expected-storage.json'), true, flags: JSON_THROW_ON_ERROR);
foreach ($expected as $wanted) {
    $entity = new App\Entity\StorageLocation(App\Entity\Enums\StorageLocationTypes::from($wanted['type']), App\Entity\Enums\StorageLocationAdapters::Local);
    $entity->path = $wanted['path']; $em->persist($entity);
}
$user = new App\Entity\User(); $user->email='snapshot@example.invalid'; $user->auth_password='synthetic-not-an-installed-credential';
$em->persist($user); $em->flush();
$identity = array_intersect_key($environment->getDatabaseSettings(), array_flip(['host','port','user','dbname']));
$identity['port'] = (int)$identity['port'];
$protected = ['files'=>['synthetic-file'=>hash('sha256','fixture')], 'errors'=>[]];
$checks=[];
try { $db->fetchAllAssociative('SELECT * FROM doctrine_migration_versions ORDER BY version'); throw new RuntimeException('Old hardcoded query unexpectedly succeeded'); }
catch (Doctrine\DBAL\Exception\TableNotFoundException) { $checks['old_query_reproduces_missing_table']=true; }
$a=TransactionSnapshotReader::read($db,$metadata,$protected,$expected,$identity);
$b=TransactionSnapshotReader::read($db,$metadata,$protected,$expected,$identity);
if ($a['configuration'] !== $b['configuration'] || $a['schema_sha256'] !== $b['schema_sha256'] || !$a['storage_configuration_contract']['matches_fixture_configuration'] || $db->isTransactionActive()) { throw new RuntimeException('Stable snapshot contract failed'); }
foreach (['configuration','required_file_errors','legacy','storage_usage_observations','storage_configuration_contract','schema_sha256','database_size_bytes','migration_storage'] as $key) { if (!array_key_exists($key,$a)) { throw new RuntimeException('Missing output key'); } }
if ($a['database_size_bytes'] <= 0 || count($a['configuration']['rows']) !== 6) { throw new RuntimeException('Unexpected result shape'); }
$checks['real_migrations_all_six_queries_schema_and_result_shape']=true;
$checks['stable_repeat_and_success_transaction_closed']=true;
$db->executeStatement('UPDATE storage_location SET storage_used = 1234 WHERE id = 1');
$c=TransactionSnapshotReader::read($db,$metadata,$protected,$expected,$identity);
if ($a['configuration'] !== $c['configuration'] || $a['storage_usage_observations'] === $c['storage_usage_observations'] || $a['legacy'] === $c['legacy']) { throw new RuntimeException('Usage observation/config distinction failed'); }
$checks['usage_changes_observed_without_configuration_drift']=true;
$db->executeStatement("UPDATE storage_location SET path = '/synthetic-changed' WHERE id = 1");
$d=TransactionSnapshotReader::read($db,$metadata,$protected,$expected,$identity);
if ($d['storage_configuration_contract']['matches_fixture_configuration'] || $d['configuration'] === $c['configuration']) { throw new RuntimeException('Configuration mutation accepted'); }
$checks['configuration_mutation_detected']=true;
$db->executeStatement('UPDATE storage_location SET path = ? WHERE id = 1',[$expected[0]['path']]);
$wrong=clone $metadata; $wrong->setTableName('missing_snapshot_metadata');
try { TransactionSnapshotReader::read($db,$wrong,$protected,$expected,$identity); throw new RuntimeException('Missing metadata accepted'); }
catch (Doctrine\DBAL\Exception\TableNotFoundException) { if ($db->isTransactionActive() || (int)$db->fetchOne('SELECT COUNT(*) FROM users') !== 1) { throw new RuntimeException('Failed query did not rollback cleanly'); } }
$checks['query_failure_rolls_back_and_connection_recovers']=true;
$sensitive = 'PRIVATE_MARKER_sql_dsn_password';
$wrong->setTableName($sensitive);
try { TransactionSnapshotReader::read($db,$wrong,$protected,$expected,$identity); throw new LogicException('Missing metadata accepted'); }
catch (Doctrine\DBAL\Exception\TableNotFoundException $error) {
    $capsule=SnapshotFailure::capsule($error,'snapshot-query');
    $wire=json_encode($capsule,JSON_THROW_ON_ERROR);
    if (str_contains($wire,$sensitive) || $capsule['sqlstate'] !== '42P01' || $db->isTransactionActive()) { throw new RuntimeException('Unsafe failure capsule or unfinished transaction'); }
    file_put_contents($run.'/safe-failure-capsule.json',$wire.PHP_EOL);
}
$checks['sql_failure_capsule_redacts_private_marker_and_preserves_rollback']=true;
$db->beginTransaction(); $db->executeStatement('SET TRANSACTION READ ONLY');
try { $db->executeStatement("UPDATE users SET email='forbidden@example.invalid'"); throw new RuntimeException('Read-only mutation accepted'); }
catch (Doctrine\DBAL\Exception $error) { if ($error->getSQLState() !== '25006') { throw $error; } }
finally { $db->rollBack(); }
if ($db->fetchOne('SELECT email FROM users') !== 'snapshot@example.invalid') { throw new RuntimeException('Unauthorized mutation occurred'); }
$checks['postgres_read_only_rejects_mutation_and_preserves_rows']=true;
$db->beginTransaction();
try { TransactionSnapshotReader::read($db,$metadata,$protected,$expected,$identity); throw new LogicException('Nested transaction accepted'); }
catch (RuntimeException $error) { if ($error->getMessage() !== 'Snapshot requires an independent read-only transaction' || !$db->isTransactionActive()) { throw $error; } }
finally { $db->rollBack(); }
$checks['caller_transaction_not_adopted_or_rolled_back']=true;
$bad=$identity; $bad['dbname']='not_this_database';
try { TransactionSnapshotReader::read($db,$metadata,$protected,$expected,$bad); throw new LogicException('Foreign identity accepted'); }
catch (RuntimeException $error) { if ($error->getMessage() !== 'Unexpected local qualification database identity') { throw $error; } }
$checks['foreign_identity_denied_before_transaction']=true;
file_put_contents($run.'/snapshot.json',json_encode($a,JSON_PRETTY_PRINT|JSON_THROW_ON_ERROR).PHP_EOL);
echo json_encode(['status'=>'passed','checks'=>$checks,'migration_storage'=>$a['migration_storage'],
    'fixture_rows'=>['users'=>1,'storage_location'=>count($expected)],
    'limits'=>'Synthetic isolated schema/data; no installed guards bypassed, live database, service operation, audio or installed-runtime acceptance'],JSON_PRETTY_PRINT|JSON_THROW_ON_ERROR).PHP_EOL;
