<?php
declare(strict_types=1);
$loader = require $argv[1];
$baseline = getenv('ACCEPTED_BASELINE');
$map = [];
$files = new RecursiveIteratorIterator(new RecursiveDirectoryIterator($baseline . '/backend/src'));
foreach ($files as $file) {
    if ($file->isFile() && $file->getExtension() === 'php') {
        $text = file_get_contents($file->getPathname());
        if (preg_match('/^namespace ([^;]+);/m', $text, $ns) && preg_match('/^(?:(?:final|abstract|readonly)\s+)*(?:class|interface|enum|trait)\s+(\w+)/m', $text, $class)) {
            $map[$ns[1] . '\\' . $class[1]] = $file->getPathname();
        }
    }
}
$loader->addClassMap($map);
Gettext\TranslatorFunctions::register(new Gettext\Translator());
$socket = $argv[2]; $run = $argv[3];
mkdir($run . '/temp', 0700);
$environment = App\AppFactory::buildEnvironment([
    App\Environment::APP_ENV => 'testing', App\Environment::TEMP_DIR => $run . '/temp',
    App\Environment::ENABLE_REDIS => false,
]);
$builder = App\AppFactory::createContainerBuilder($environment);
$connection = Doctrine\DBAL\DriverManager::getConnection(['driver'=>'pdo_mysql','unix_socket'=>$socket,'user'=>'root','password'=>'','dbname'=>'storage_qualification','charset'=>'utf8mb4']);
$builder->addDefinitions([Doctrine\DBAL\Connection::class=>$connection, Monolog\Logger::class=>new Monolog\Logger('concerns',[new Monolog\Handler\TestHandler()])]);
$di=App\AppFactory::buildContainer($builder);App\AppFactory::buildAppFromContainer($di);
$em=$di->get(App\Doctrine\ReloadableEntityManagerInterface::class);
(new Doctrine\ORM\Tools\SchemaTool($em))->createSchema($em->getMetadataFactory()->getAllMetadata());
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
echo json_encode(['concern'=>'feedback_retry','first'=>$first,'repeat'=>$repeat,'history_count'=>(int)$connection->fetchOne('SELECT COUNT(*) FROM song_history'),'limit'=>'Actual command/repositories on unchanged accepted source; HTTP event-id handling remains a source observation']) . PHP_EOL;
$cross=null;
try {$cross=$feedback->run($stations['a'],true,['media_id'=>(string)$media['b']->id,'sq_id'=>(string)$queues['b']->id]);}catch(Throwable $e){$cross=$e->getMessage();}
echo json_encode(['concern'=>'foreign_feedback_identifiers','result'=>$cross,'station_a_current_history_station'=>$stations['a']->current_song?->station->id,'station_a_id'=>$stations['a']->id,'station_b_id'=>$stations['b']->id,'limit'=>'Authenticated command boundary; not an HTTP exploit demonstration']) . PHP_EOL;

echo json_encode(['concern'=>'persisted_cross_station_link','row'=>$connection->fetchAssociative('SELECT s.id, s.current_song_id, sh.station_id AS history_station_id FROM station s JOIN song_history sh ON sh.id = s.current_song_id WHERE s.id = ?', [$stations['a']->id])]) . PHP_EOL;
