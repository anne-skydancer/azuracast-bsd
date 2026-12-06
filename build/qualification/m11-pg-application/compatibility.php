<?php
declare(strict_types=1);
// Test fixture only. Never invoke as root or against deployment configuration.
if (trim((string)shell_exec('/usr/bin/id -u')) === '0'
    || trim((string)shell_exec('/bin/hostname')) !== 'azuracast-test.skydancerfamily.net') {
    throw new RuntimeException('Use the dedicated unprivileged qualification account inside azuracast-test.');
}
[$script, $source, $run, $mode] = $argv;
if (!in_array($mode, ['fresh', 'upgrade'], true) || !is_dir($run)
    || !str_starts_with((string)getenv('POSTGRES_HOST'), $run.'/')) {
    throw new RuntimeException('Private qualification paths are required.');
}
foreach (['LD_PRELOAD','LD_LIBRARY_PATH','ICU_DATA','AZURACAST_TEST_ICU_DATA','AZURACAST_ENV_FILE'] as $name) {
    if (getenv($name) !== false) { throw new RuntimeException('Unexpected runtime relocation/deployment setting.'); }
}
$loader = require $source.'/vendor/autoload.php';
$loader->addPsr4('App\\', $source.'/backend/src/', true);
Gettext\TranslatorFunctions::register(new Gettext\Translator());
$environment = App\AppFactory::buildEnvironment([
    App\Environment::APP_ENV=>'development', App\Environment::ENABLE_REDIS=>false,
    App\Environment::TEMP_DIR=>$run.'/'.$mode.'/temp', App\Environment::UPLOADS_DIR=>$run.'/'.$mode.'/uploads',
]);
$builder = App\AppFactory::createContainerBuilder($environment);
$di = App\AppFactory::buildContainer($builder);
$app = App\AppFactory::buildAppFromContainer($di);
$em = $di->get(App\Doctrine\ReloadableEntityManagerInterface::class);
$db = $em->getConnection();
$console = $di->get(App\Console\Application::class);
$checks=[];
function check(string $label, bool $result): void {
    global $checks, $run, $mode;
    $checks[$label]=$result;
    file_put_contents($run.'/'.$mode.'/checks.json', json_encode($checks,JSON_PRETTY_PRINT|JSON_THROW_ON_ERROR));
    echo ($result?'PASS ':'FAIL ').$label.PHP_EOL;
    if (!$result) { throw new RuntimeException($label); }
}
function command(string $name,array $args=[]): void {
    global $console;
    [$code,$output]=$console->runCommandWithArgs($name,$args);
    echo $output.PHP_EOL;
    check('command '.$name.' '.json_encode($args),$code===0);
}
check('real PostgreSQL DBAL platform',$db->getDatabasePlatform() instanceof Doctrine\DBAL\Platforms\PostgreSQLPlatform);
check('application role is non-superuser',$db->fetchOne('SELECT current_user')==='app_qualification'
    && $db->fetchOne("SELECT rolsuper FROM pg_roles WHERE rolname=current_user")===false);
check('installed server has no JIT',$db->fetchOne('SELECT pg_jit_available()')===false);
check('database initially empty',$db->createSchemaManager()->listTableNames()===[]);
file_put_contents($run.'/'.$mode.'/server.json',json_encode($db->fetchAssociative(
    "SELECT version() AS version,current_user,current_database(),current_setting('port') AS port,inet_server_addr() AS tcp_address"
),JSON_PRETTY_PRINT|JSON_THROW_ON_ERROR));
// The baseline must refuse unknown data rather than interpret it as a new installation.
$db->executeStatement('CREATE TABLE preexisting_qualification (id integer)');
$baseline=new App\Entity\PostgresMigration\Version20261204000100($db,new Psr\Log\NullLogger());
$denied=false;
try {$baseline->up(new Doctrine\DBAL\Schema\Schema());}
catch (Doctrine\Migrations\Exception\AbortMigration) {$denied=true;}
check('baseline refuses existing schema',$denied);
$db->executeStatement('DROP TABLE preexisting_qualification');
if ($mode==='upgrade') {
    command('migrations:sync-metadata-storage');
    command('migrations:migrate',['version'=>App\Entity\PostgresMigration\Version20261204000100::class]);
} else {
    command('azuracast:setup',['--bootstrap'=>true]);
}
$user=new App\Entity\User();$user->email=$mode.'-qualification@example.invalid';
$user->auth_password='disposable-synthetic-fixture';$em->persist($user);$em->flush();$id=$user->id;
check('ORM user persisted',$id>0);
if ($mode==='upgrade') {command('azuracast:setup:migrate');}
command('azuracast:setup:migrate');
$metadata=$em->getMetadataFactory()->getAllMetadata();
$tool=new Doctrine\ORM\Tools\SchemaTool($em);
check('ORM mappings valid',(new Doctrine\ORM\Tools\SchemaValidator($em))->validateMapping()===[]);
$diff=array_values(array_filter($tool->getUpdateSchemaSql($metadata),static fn($sql)=>$sql!=='DROP TABLE app_migrations'));
file_put_contents($run.'/'.$mode.'/schema-diff.json',json_encode($diff,JSON_PRETTY_PRINT|JSON_THROW_ON_ERROR));
check('current schema matches all ORM mappings',$diff===[] && count($metadata)>=36);
check('upgrade and repeated migration retain user',(int)$db->fetchOne('SELECT COUNT(*) FROM users WHERE id=? AND email=?',[$id,$user->email])===1);
$db->executeStatement('CREATE TEMP TABLE m11_types (id integer PRIMARY KEY, label text, enabled boolean, payload jsonb, moment timestamp(6), optional integer)');
$row=['id'=>1,'label'=>"Unicode λ, ' and \\",'enabled'=>false,'payload'=>json_encode(['media'=>[1,'x']]),'moment'=>'2026-12-06 01:02:03.123456','optional'=>null];
App\Doctrine\PostgresIngest::insert($db,'m11_types',$row);
App\Doctrine\PostgresIngest::insert($db,'m11_types',$row,true);
$actual=$db->fetchAssociative('SELECT * FROM m11_types');
check('bound scalar and JSON ingestion',$actual['label']===$row['label'] && $actual['enabled']===false
    && $actual['optional']===null && $actual['moment']===$row['moment']
    && json_decode($actual['payload'],true)===['media'=>[1,'x']]);
check('conflict-ignore is idempotent',(int)$db->fetchOne('SELECT COUNT(*) FROM m11_types')===1);
$db->beginTransaction();$duplicate=false;
try {$db->executeStatement('UPDATE users SET email=? WHERE id=?',['rollback@example.invalid',$id]);
    $db->executeStatement('INSERT INTO m11_types (id) VALUES (1)');}
catch (Doctrine\DBAL\Exception\UniqueConstraintViolationException) {$duplicate=true;}
finally {$db->rollBack();}
check('constraint failure rolls back preceding application mutation',$duplicate
    && $db->fetchOne('SELECT email FROM users WHERE id=?',[$id])===$user->email);
check('connection works after rollback',(int)$db->fetchOne('SELECT 1')===1);
$settingsRepo=$di->get(App\Entity\Repository\SettingsRepository::class);
$settings=$settingsRepo->readSettings();$settings->setup_complete_time=1765065723;$settingsRepo->writeSettings($settings);
command('azuracast:setup',['--bootstrap'=>true]);
check('repeated application setup retains user',(int)$db->fetchOne('SELECT COUNT(*) FROM users WHERE id=?',[$id])===1);
check('repeated application setup retains onboarding',$settingsRepo->readSettings()->setup_complete_time===1765065723);
$storageBefore=$db->fetchAllAssociative('SELECT id,type,adapter,path FROM storage_location ORDER BY id');
command('azuracast:setup',['--bootstrap'=>true]);
check('default storage setup is repeatable',$storageBefore===$db->fetchAllAssociative('SELECT id,type,adapter,path FROM storage_location ORDER BY id'));
// Application backup primitives use installed pg_dump/psql and transactional restore.
$backup=$di->get(App\Console\Command\Backup\BackupCommand::class);$out=new Symfony\Component\Console\Output\BufferedOutput();
(new ReflectionMethod($backup,'dumpDatabase'))->invoke($backup,$out,$run.'/'.$mode.'/database.sql');
$db->executeStatement('DELETE FROM users WHERE id=?',[$id]);
$io=new Symfony\Component\Console\Style\SymfonyStyle(new Symfony\Component\Console\Input\ArrayInput([]),$out);
(new ReflectionMethod($backup,'restoreDatabaseDump'))->invoke($backup,$io,$run.'/'.$mode.'/database.sql');
check('application dump and restore retain sentinel user',(int)$db->fetchOne('SELECT COUNT(*) FROM users WHERE id=?',[$id])===1);
file_put_contents($run.'/'.$mode.'/invalid-restore.sql','DELETE FROM users; SELECT * FROM m11_deliberately_absent;');
$denied=false;
try {(new ReflectionMethod($backup,'restoreDatabaseDump'))->invoke($backup,$io,$run.'/'.$mode.'/invalid-restore.sql');}
catch (Symfony\Component\Process\Exception\ProcessFailedException) {$denied=true;}
check('invalid restore is atomic',$denied && (int)$db->fetchOne('SELECT COUNT(*) FROM users WHERE id=?',[$id])===1);
$catalog=[
 'mappings'=>count($metadata),'migrations'=>$db->fetchAllAssociative('SELECT * FROM app_migrations ORDER BY version'),
 'tables'=>$db->fetchFirstColumn("SELECT tablename FROM pg_tables WHERE schemaname='public' ORDER BY tablename"),
 'constraints'=>$db->fetchAllAssociative("SELECT c.relname AS relation,con.conname,pg_get_constraintdef(con.oid) AS definition FROM pg_constraint con JOIN pg_class c ON c.oid=con.conrelid JOIN pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname='public' ORDER BY c.relname,con.conname"),
 'indexes'=>$db->fetchAllAssociative("SELECT tablename,indexname,indexdef FROM pg_indexes WHERE schemaname='public' ORDER BY tablename,indexname"),
 'extensions'=>$db->fetchAllAssociative('SELECT extname,extversion FROM pg_extension ORDER BY extname'),
];
file_put_contents($run.'/'.$mode.'/catalog.json',json_encode($catalog,JSON_PRETTY_PRINT|JSON_THROW_ON_ERROR));
echo 'COMPLETE installed schema/ORM/application-setup phase; concurrent queue, feedback/reconciliation and complete native bootstrap remain separate.'.PHP_EOL;
