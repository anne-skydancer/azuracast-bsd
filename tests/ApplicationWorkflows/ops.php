<?php
declare(strict_types=1);
require __DIR__.'/common.php';
$f=json_decode(file_get_contents($run.'/fixture-private.json'),true);$action=$argv[3];$out=[];
if ($action==='build') {
 $station=$em->find(App\Entity\Station::class,(int)$argv[4]);$di->get(App\Sync\NowPlaying\Task\BuildQueueTask::class)->run($station);
 $out=['queues'=>$db->fetchAllAssociative('SELECT id,station_id,media_id,request_id FROM station_queue WHERE station_id=? ORDER BY id',[$station->id])];
} elseif ($action==='request-policy') {
 $station=$em->find(App\Entity\Station::class,$f['manual']['station_id']);$playlist=$em->find(App\Entity\StationPlaylist::class,$f['manual']['playlist_id']);
 $repo=$di->get(App\Entity\Repository\StationRequestRepository::class);$builder=$di->get(App\Radio\AutoDJ\QueueBuilder::class);
 $all=$db->fetchAllAssociative('SELECT id,track_id,skip_delay FROM station_requests WHERE station_id=? ORDER BY id',[$station->id]);
 $normal=$em->find(App\Entity\StationRequest::class,$all[0]['id']);$urgent=$repo->getNextPlayableRequest($station);$out['priority_selected']=$urgent?->id;$out['normal_id']=$normal->id;$out['urgent_id']=$all[1]['id'];
 $out['delay_lower']=$normal->shouldPlayNow(Carbon\CarbonImmutable::instance($normal->timestamp)->addSeconds(299));$out['delay_upper']=$normal->shouldPlayNow(Carbon\CarbonImmutable::instance($normal->timestamp)->addSeconds(601));
 $playlist->backend_options=[App\Entity\StationPlaylist::OPTION_PRIORITIZE_OVER_REQUESTS];$em->persist($playlist);$em->flush();$em->refresh($station);
 $now=App\Utilities\Time::nowUtc();$event=new App\Event\Radio\BuildQueue($station,$now,$now,null);$builder->getNextSongFromRequests($event);
 $out['playlist_suppresses_request']=count($event->getNextSongs())===0;$playlist->backend_options=[];$em->persist($playlist);$em->flush();
 $before=(int)$db->fetchOne('SELECT COUNT(*) FROM station_queue WHERE station_id=?',[$station->id]);
 $event=new App\Event\Radio\BuildQueue($station,$now,$now,$urgent->track->song_id);$builder->getNextSongFromRequests($event);$em->flush();
 $out['rejected_event_selected']=count($event->getNextSongs());$out['rejected_event_queue_delta']=(int)$db->fetchOne('SELECT COUNT(*) FROM station_queue WHERE station_id=?',[$station->id])-$before;
 $out['rejected_event_marked_queued']=$db->fetchOne('SELECT played_at FROM station_requests WHERE id=?',[$urgent->id])!==null;
 try {$pending=$repo->getPendingRequest($normal->id,$station);$out['pending_lookup']=$pending?->id;}catch(Throwable $error){$out['pending_lookup_error']=$error->getMessage();}
} elseif ($action==='accept-request') {
 $station=$em->find(App\Entity\Station::class,$f['manual']['station_id']);$now=App\Utilities\Time::nowUtc();
 $event=new App\Event\Radio\BuildQueue($station,$now,$now,null);$di->get(App\Radio\AutoDJ\QueueBuilder::class)->getNextSongFromRequests($event);$em->flush();
 $q=$event->getNextSongs()[0];$out=['media_id'=>(string)$q->media_id,'sq_id'=>(string)$q->id,'request_id'=>(string)$q->request_id];
} elseif ($action==='future-active' || $action==='future-inactive') {
 $schedule=$em->find(App\Entity\StationSchedule::class,$f['future']['schedule_id']);$schedule->start_date=$action==='future-active'?'2000-01-01':'2100-01-01';$schedule->end_date='2100-01-01';$em->persist($schedule);$em->flush();$out=['changed'=>true];
} elseif ($action==='sharing') {
 $station=$em->find(App\Entity\Station::class,$f['shared']['station_id']);$playlist=$station->playlists->first();
 $media=$em->find(App\Entity\StationMedia::class,$f['foreign']['media'][2]['media_id']);$di->get(App\Entity\Repository\StationPlaylistMediaRepository::class)->addMediaToPlaylist($media,$playlist);$em->flush();$out=['shared_media'=>$media->unique_id];
} elseif ($action==='paths') {
 foreach (['slice','probe','foreign','shared'] as $name) {$station=$em->find(App\Entity\Station::class,$f[$name]['station_id']);$fs=$di->get(App\Flysystem\StationFilesystems::class)->getMediaFilesystem($station);$out[$name]=['storage_id'=>$station->media_storage_location->id,'local'=>$fs->isLocal(),'path'=>$fs->getLocalPath('Native - Tone 440.wav')];}
 $out['adapter_catalog']=[];foreach(App\Entity\Enums\StorageLocationAdapters::cases() as $adapter)$out['adapter_catalog'][]=['name'=>$adapter->value,'class'=>$adapter->getAdapterClass(),'available'=>class_exists($adapter->getAdapterClass())];
} elseif ($action==='recent') {
 $station=$em->find(App\Entity\Station::class,$f['probe']['station_id']);$station->request_threshold=15;$em->persist($station);$em->flush();
 $m=$em->find(App\Entity\StationMedia::class,$f['probe']['media'][0]['media_id']);$out=['recent'=>$di->get(App\Entity\Repository\StationRequestRepository::class)->hasPlayedRecently($m,$station)];
} elseif ($action==='prepare') {
 $station=$em->find(App\Entity\Station::class,$f['slice']['station_id']);$station->enable_streamers=false;$em->persist($station);$em->flush();$out=['prepared'=>true];
}
echo json_encode($out,JSON_THROW_ON_ERROR);
