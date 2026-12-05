<?php
declare(strict_types=1);
require dirname(__DIR__).'/ApplicationLifecycle/common.php';
$station=$em->find(App\Entity\Station::class,(int)$argv[3]);$action=$argv[4];$result=[];
if($action==='has-started'){$result=['has_started'=>$station->has_started];}
elseif($action==='disable-backend-role'){
 file_put_contents($run.'/valid-backend-role.txt',$station->backend_type->value);$station->backend_type=App\Radio\Enums\BackendAdapters::None;$em->persist($station);$em->flush();
}elseif($action==='restore-backend-role'){
 $station->backend_type=App\Radio\Enums\BackendAdapters::from(file_get_contents($run.'/valid-backend-role.txt'));$em->persist($station);$em->flush();
}elseif($action==='sync-last'){
 $result=['sync_last_run'=>$di->get(App\Entity\Repository\SettingsRepository::class)->readSettings()->sync_last_run];
}elseif($action==='np-query'){
 $worker=$di->get(App\Console\Command\Sync\NowPlayingCommand::class);$result=(new ReflectionMethod($worker,'getStationsToRun'))->invoke($worker,time()+60);
}elseif($action==='invalid-frontend'){
 file_put_contents($run.'/valid-frontend.json',json_encode($station->frontend_config->toArray()));
 $value=$station->frontend_config->toArray();$value['port']=-1;$station->frontend_config=$value;$em->persist($station);$em->flush();
}elseif($action==='restore-frontend'){
 $station->frontend_config=json_decode(file_get_contents($run.'/valid-frontend.json'),true);$em->persist($station);$em->flush();
}elseif($action==='invalid-backend'){
 file_put_contents($run.'/valid-backend.json',json_encode($station->backend_config->toArray()));$value=$station->backend_config->toArray();$value['telnet_port']=-1;$station->backend_config=$value;$em->persist($station);$em->flush();
}elseif($action==='restore-backend'){
 $station->backend_config=json_decode(file_get_contents($run.'/valid-backend.json'),true);$em->persist($station);$em->flush();
}
echo json_encode($result,JSON_THROW_ON_ERROR).PHP_EOL;
