<?php
declare(strict_types=1);
require $argv[1];
Gettext\TranslatorFunctions::register(new Gettext\Translator());
$run = $argv[2];
$environment = App\AppFactory::buildEnvironment([
    App\Environment::APP_ENV => 'development',
    App\Environment::TEMP_DIR => $run . '/temp',
    App\Environment::UPLOADS_DIR => $run . '/uploads',
    App\Environment::ENABLE_REDIS => false,
]);
$builder = App\AppFactory::createContainerBuilder($environment);
$di = App\AppFactory::buildContainer($builder);
$app = App\AppFactory::buildAppFromContainer($di);
$em = $di->get(App\Doctrine\ReloadableEntityManagerInterface::class);
$metadata = $em->getMetadataFactory()->getAllMetadata();
$schema = new Doctrine\ORM\Tools\SchemaTool($em);
echo 'PLATFORM ' . $em->getConnection()->getDatabasePlatform()::class . PHP_EOL;
echo 'MAPPINGS ' . count($metadata) . PHP_EOL;
$sql = $schema->getCreateSchemaSql($metadata);
file_put_contents($run . '/baseline-schema.json', json_encode($sql, JSON_PRETTY_PRINT|JSON_UNESCAPED_SLASHES) . PHP_EOL);

$console = $di->get(App\Console\Application::class);
function check(bool $ok, string $label): void { if (!$ok) throw new RuntimeException($label); echo 'PASS ' . $label . PHP_EOL; }
check((new App\Environment(['POSTGRES_PASSWORD'=>' 0 ']))->getDatabaseSettings()['password']===' 0 ', 'database password preserves whitespace');
$originalPassword=getenv('POSTGRES_PASSWORD');
putenv('POSTGRES_PASSWORD=0');
check(App\AppFactory::buildEnvironment([App\Environment::APP_ENV=>'development',App\Environment::TEMP_DIR=>$run.'/temp'])->getDatabaseSettings()['password']==='0', 'database password zero survives environment loading');
putenv('POSTGRES_PASSWORD='.$originalPassword);
$connection = $em->getConnection();
$connection->executeStatement('CREATE TABLE preexisting_qualification (id integer)');
$baseline = new App\Entity\PostgresMigration\Version20261204000100($connection, new Psr\Log\NullLogger());
$rejected = false;
try { $baseline->up(new Doctrine\DBAL\Schema\Schema()); } catch (Doctrine\Migrations\Exception\AbortMigration) { $rejected = true; }
check($rejected, 'baseline refuses an existing database');
$connection->executeStatement('DROP TABLE preexisting_qualification');
try {
    (new App\Environment(['MYSQL_HOST'=>'forbidden.invalid']))->getDatabaseSettings();
    throw new RuntimeException('Legacy database configuration was accepted');
} catch (RuntimeException $error) {
    check(str_contains($error->getMessage(), 'unsupported'), 'legacy database configuration rejected');
}
foreach (['first', 'repeat'] as $attempt) {
    [$code, $out] = $console->runCommandWithArgs('azuracast:setup:migrate');
    echo $out . PHP_EOL;
    check($code === 0, 'application migration ' . $attempt);
}
check((new Doctrine\ORM\Tools\SchemaValidator($em))->validateMapping() === [], 'mapping validation');
$diff = array_values(array_filter($schema->getUpdateSchemaSql($metadata), static fn($sql) => $sql !== 'DROP TABLE app_migrations'));
file_put_contents($run.'/schema-diff.json', json_encode($diff, JSON_PRETTY_PRINT));
check($diff === [], 'frozen baseline matches current mappings');
$connection = $em->getConnection();
check($connection->fetchOne('SELECT current_user') === 'app_qualification', 'non-superuser application connection');
$user = new App\Entity\User();
$user->email = 'qualification@example.invalid'; $user->auth_password = 'temporary-test-password';
$em->persist($user); $em->flush();
check($user->id > 0, 'user persisted');
$backup = $di->get(App\Console\Command\Backup\BackupCommand::class);
$out = new Symfony\Component\Console\Output\BufferedOutput();
(new ReflectionMethod($backup, 'dumpDatabase'))->invoke($backup, $out, $run.'/database.sql');
$connection->executeStatement('DELETE FROM users WHERE id = ?', [$user->id]);
$io = new Symfony\Component\Console\Style\SymfonyStyle(new Symfony\Component\Console\Input\ArrayInput([]), $out);
(new ReflectionMethod($backup, 'restoreDatabaseDump'))->invoke($backup, $io, $run.'/database.sql');
check((int)$connection->fetchOne('SELECT COUNT(*) FROM users') === 1, 'application pg_dump/psql restore');
file_put_contents($run.'/invalid-restore.sql', 'DELETE FROM users; SELECT * FROM definitely_absent_qualification_table;');
$rejected=false;
try { (new ReflectionMethod($backup, 'restoreDatabaseDump'))->invoke($backup, $io, $run.'/invalid-restore.sql'); }
catch (Symfony\Component\Process\Exception\ProcessFailedException) { $rejected=true; }
check($rejected && (int)$connection->fetchOne('SELECT COUNT(*) FROM users')===1, 'failed restore rolls back atomically');

$connection->executeStatement('CREATE TEMP TABLE ingest_qualification (id integer PRIMARY KEY, label text, enabled boolean, payload jsonb, moment timestamp(6), optional integer)');
$row=['id'=>1,'label'=>"quoted ' slash \\ and Unicode \u{03bb}",'enabled'=>false,'payload'=>json_encode(['media'=>['a',2]]),'moment'=>'2026-12-04 01:02:03.123456','optional'=>null];
App\Doctrine\PostgresIngest::insert($connection, 'ingest_qualification', $row);
App\Doctrine\PostgresIngest::insert($connection, 'ingest_qualification', $row, true);
$record=$connection->fetchAssociative('SELECT * FROM ingest_qualification');
check($record['label']===$row['label'] && $record['moment']===$row['moment'] && $record['optional']===null && !$record['enabled'], 'bound ingestion boolean/null/Unicode/microseconds');
check((int)$connection->fetchOne('SELECT COUNT(*) FROM ingest_qualification')===1, 'ingestion conflict handling');
$configuration=$di->get(App\Radio\Configuration::class);$stations=[];$media=[];$queues=[];
foreach (['a','b'] as $name) {
    $s=new App\Entity\Station();$s->name='Concern '.$name;$s->radio_base_dir=$run.'/stations/'.$name;
    $s->backend_type=App\Radio\Enums\BackendAdapters::None;$s->frontend_type=App\Radio\Enums\FrontendAdapters::Remote;
    $configuration->initializeConfiguration($s);
    $s->backend_type=App\Radio\Enums\BackendAdapters::StreamEngine;
    $m=new App\Entity\StationMedia($s->media_storage_location,'track.wav');$m->title='Concern track '.$name;$m->artist='Fixture';$m->mtime=time();$m->length=8;$m->updateMetaFields();$em->persist($m);$em->flush();
    $q=App\Entity\StationQueue::fromMedia($s,$m);$em->persist($q);$em->flush();
    $stations[$name]=$s;$media[$name]=$m;$queues[$name]=$q;
}
$repo=$di->get(App\Entity\Repository\StationQueueRepository::class);
$one=$repo->getNextToSendToAutoDj($stations['a']);
$two=$repo->getNextToSendToAutoDj($stations['a']);
echo json_encode(['concern'=>'queue_claim_window','first'=>$one?->id,'second'=>$two?->id,'same_unclaimed_row'=>$one?->id===$two?->id,'limit'=>'Two real repository reads before postAnnotation; demonstrates claim window, not a simultaneous HTTP race']) . PHP_EOL;
$feedback=$di->get(App\Radio\Backend\Command\FeedbackCommand::class);
$payload=['media_id'=>(string)$media['a']->id,'sq_id'=>(string)$queues['a']->id];
$first=$feedback->run($stations['a'],true,$payload);
$repeat=null;
try {$repeat=$feedback->run($stations['a'],true,$payload);} catch(Throwable $e) {$repeat=$e->getMessage();}
echo json_encode(['concern'=>'feedback_retry','first'=>$first,'repeat'=>$repeat,'history_count'=>(int)$connection->fetchOne('SELECT COUNT(*) FROM song_history'),'limit'=>'Actual command/repositories on PostgreSQL; HTTP event-id handling remains a source observation']) . PHP_EOL;
$cross=null;
try {$cross=$feedback->run($stations['a'],true,['media_id'=>(string)$media['b']->id,'sq_id'=>(string)$queues['b']->id]);}catch(Throwable $e){$cross=$e->getMessage();}
echo json_encode(['concern'=>'foreign_feedback_identifiers','result'=>$cross,'station_a_current_history_station'=>$stations['a']->current_song?->station->id,'station_a_id'=>$stations['a']->id,'station_b_id'=>$stations['b']->id,'limit'=>'Authenticated command boundary; not an HTTP exploit demonstration']) . PHP_EOL;

echo json_encode(['concern'=>'persisted_cross_station_link','row'=>$connection->fetchAssociative('SELECT s.id, s.current_song_id, sh.station_id AS history_station_id FROM station s JOIN song_history sh ON sh.id = s.current_song_id WHERE s.id = ?', [$stations['a']->id])]) . PHP_EOL;

file_put_contents($run.'/web-fixture.json', json_encode(['station_id'=>$stations['a']->id,'key'=>$stations['a']->adapter_api_key]));

require __DIR__.'/repository_checks.php';
