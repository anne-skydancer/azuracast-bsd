<?php
declare(strict_types=1);
require __DIR__.'/common.php';
$id=(int)$argv[3];$action=$argv[4];$station=$em->find(App\Entity\Station::class,$id);$out=[];
if($action==='sync') {$di->get(App\Sync\NowPlaying\Task\BuildQueueTask::class)->run($station);$di->get(App\Sync\NowPlaying\Task\NowPlayingTask::class)->run($station);}
elseif($action==='inspect') {foreach(['backend'=>$di->get(App\Radio\Backend\StreamEngine::class),'frontend'=>$di->get(App\Radio\Frontend\Icecast::class)] as $name=>$adapter){try{$out[$name]=$adapter->resolveSupervisor($station)->getProcess($adapter->getSupervisorFullName($station))->getPayload();}catch(Throwable $e){$out[$name]=['error'=>$e->getMessage()];}}}
elseif($action==='invalid') {$out=['old'=>$station->backend_config->toArray()];file_put_contents($run.'/valid-'.$id.'.json',json_encode($out['old']));$values=$out['old'];$values['telnet_port']=-1;$station->backend_config=$values;$em->persist($station);$em->flush();}
elseif($action==='restore-config') {$station->backend_config=json_decode(file_get_contents($run.'/valid-'.$id.'.json'),true);$em->persist($station);$em->flush();}
elseif($action==='storage-sync') {$out=['stats'=>$di->get(App\Sync\Task\CheckMediaTask::class)->importMusic($station->media_storage_location),'catalog'=>$db->fetchAllAssociative('SELECT id,path FROM station_media WHERE storage_location_id=? ORDER BY id',[$station->media_storage_location->id]),'memberships'=>$db->fetchAllAssociative('SELECT spm.id,spm.playlist_id,spm.media_id FROM station_playlist_media spm JOIN station_playlists sp ON sp.id=spm.playlist_id WHERE sp.station_id=? ORDER BY spm.id',[$id])];}
elseif($action==='clear') {$di->get(App\Entity\Repository\StationQueueRepository::class)->clearUpcomingQueue($station);$em->flush();}
elseif($action==='cleanup') {$di->get(App\Sync\Task\CleanupHistoryTask::class)->run();}
elseif($action==='advance-cutoff') {$station->engine_feedback_cutoff_ms=App\Radio\EngineProtocol::nowMs($db)+60000;$em->persist($station);$em->flush();$out=['cutoff'=>$station->engine_feedback_cutoff_ms];}
elseif($action==='build') {$di->get(App\Sync\NowPlaying\Task\BuildQueueTask::class)->run($station);}
if(in_array($action,['sync','build'],true))$out=['queue'=>$db->fetchAllAssociative('SELECT id,station_id,media_id,playlist_id,request_id,sent_to_autodj,is_played,timestamp_cued,timestamp_played FROM station_queue WHERE station_id=? ORDER BY id DESC LIMIT 32',[$id]),'history'=>$db->fetchAllAssociative('SELECT id,station_id,media_id,playlist_id,request_id,timestamp_start,timestamp_end FROM song_history WHERE station_id=? ORDER BY id DESC LIMIT 32',[$id])];
echo json_encode($out,JSON_THROW_ON_ERROR);
