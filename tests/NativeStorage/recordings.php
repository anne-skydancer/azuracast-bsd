<?php
declare(strict_types=1);
require dirname(__DIR__).'/ApplicationLifecycle/common.php';
$f=json_decode(file_get_contents($run.'/fixture-private.json'),true);
require getenv('HOME').'/.cache/azuracast-qualification/application/milestone9/baseline/MoveBroadcastsTask.php';
foreach(['a'=>App\Sync\Task\AcceptedMoveBroadcastsTask::class,'b'=>App\Sync\Task\MoveBroadcastsTask::class] as $name=>$class){
 $station=$em->find(App\Entity\Station::class,$f[$name]['station_id']);$location=$station->recordings_storage_location;$location->storageQuota='12 B';$em->persist($location);
 $dj=new App\Entity\StationStreamer($station);$dj->streamer_username='storage_probe';$dj->streamer_password=bin2hex(random_bytes(16));$dj->is_active=true;$em->persist($dj);$em->flush();
 $dir=$station->getRadioTempDir().'/storage_probe';mkdir($dir,0700,true);$prefix=App\Entity\StationStreamerBroadcast::PATH_PREFIX.'_';
 $old=$dir.'/'.$prefix.gmdate('Ymd-His',time()-3600).'.mp3';$new=$dir.'/'.$prefix.gmdate('Ymd-His').'.mp3';file_put_contents($old,str_repeat('x',20));usleep(1100000);file_put_contents($new,'12345678');file_put_contents($new.'.tmp','still-incomplete');
 $task=new $class($di->get(App\Entity\Repository\StationStreamerBroadcastRepository::class),$di->get(App\Entity\Repository\StorageLocationRepository::class));$task->setLogger($di->get(Monolog\Logger::class));$task->setEntityManager($em);
 (new ReflectionMethod($class,'processForStorageLocation'))->invoke($task,$location);
 $preserved=is_file($old);if(($name==='a'&&$preserved)||($name==='b'&&!$preserved)){throw new RuntimeException('Unexpected recording-capacity disposition for '.$class);}
 if(!is_file($new.'.tmp')){throw new RuntimeException('Incomplete recording was consumed');}
 file_put_contents($new,'DIFFERENT');
 (new ReflectionMethod($class,'processForStorageLocation'))->invoke($task,$location);
 $stored=$location->path.'/storage_probe/'.basename($new);
 if($name==='b'&&(!is_file($new)||file_get_contents($stored)!=='12345678')){throw new RuntimeException('Recording collision overwrote stored evidence');}
 if($name==='a'&&file_get_contents($stored)!=='DIFFERENT'){throw new RuntimeException('Accepted collision defect was not reproduced');}
 echo $name==='a'?'REPRODUCED accepted recording mover overwrites colliding stored path':'PASS recording collision retains source and original stored evidence';echo PHP_EOL;
 echo $name==='a'?'REPRODUCED accepted recording mover deletes older file at capacity':'PASS recording mover retains complete source at capacity and ignores incomplete .tmp';echo PHP_EOL;
}
