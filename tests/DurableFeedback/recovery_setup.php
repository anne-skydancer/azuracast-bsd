<?php
declare(strict_types=1);
require dirname(__DIR__).'/ApplicationLifecycle/setup.php';
$a=$em->find(App\Entity\Station::class,$manifest['a']['station_id']);
$values=$a->backend_config->toArray();$values['crossfade_type']='normal';$values['crossfade']=2.5;$values['dj_port']=(int)getenv('M8_DJ_PORT');$values['dj_mount_point']='/live';
$a->backend_config=$values;$em->persist($a);$em->flush();$di->get(App\Radio\Backend\StreamEngine::class)->write($a);

$a->enable_streamers=true;$dj=new App\Entity\StationStreamer($a);$dj->streamer_username='m8dj';$djPassword=bin2hex(random_bytes(16));$dj->streamer_password=$djPassword;$dj->is_active=true;$dj->enforce_schedule=false;$em->persist($dj);$em->persist($a);$em->flush();$di->get(App\Radio\Backend\StreamEngine::class)->write($a);
$manifest['m8_live']=['port'=>(int)getenv('M8_DJ_PORT'),'username'=>'m8dj','password'=>$djPassword];
file_put_contents($run.'/fixture-private.json',json_encode($manifest,JSON_PRETTY_PRINT));
