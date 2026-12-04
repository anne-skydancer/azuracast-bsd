<?php
declare(strict_types=1);
// This file is included after real media import and initial scheduler queue creation.
$results=[];
function outcome(string $name,mixed $actual,mixed $expected): void {global $results;$results[]=['name'=>$name,'actual'=>$actual,'expected'=>$expected,'passed'=>$actual===$expected];}
$scheduler=$di->get(App\Radio\AutoDJ\Scheduler::class);
$probe=$em->find(App\Entity\Station::class,$manifest['probe']['station_id']);
$foreign=$em->find(App\Entity\Station::class,$manifest['foreign']['station_id']);
$shared=$em->find(App\Entity\Station::class,$manifest['shared']['station_id']);
foreach ([$probe,$foreign,$shared] as $station) {$station->enable_requests=true;$station->request_delay=0;$station->request_threshold=0;$em->persist($station);}
// Dedicated non-broadcast identities have real playlists/media, but no injected queues.
foreach (['rules','manual'] as $name) {
 $station=new App\Entity\Station();$station->name='M5C '.$name;$station->radio_base_dir=$run.'/stations/'.$name;
 $station->backend_type=App\Radio\Enums\BackendAdapters::None;$station->frontend_type=App\Radio\Enums\FrontendAdapters::Remote;
 $config->initializeConfiguration($station);$station->backend_type=App\Radio\Enums\BackendAdapters::StreamEngine;
 $station->media_storage_location=$probe->media_storage_location;$station->enable_requests=true;$station->request_delay=$name==='manual'?5:0;$station->request_threshold=0;
 $station->backend_config=['autodj_queue_length'=>2,'crossfade_type'=>'none','crossfade'=>0,'duplicate_prevention_time_range'=>0,'use_manual_autodj'=>$name==='manual'];
 $em->persist($station);$em->flush();$em->refresh($station);$pl=$station->playlists->first();$pl->order=App\Entity\Enums\PlaylistOrders::Sequential;$em->persist($pl);
 foreach (array_slice($manifest['probe']['media'],0,3) as $i=>$entry) {$m=$em->find(App\Entity\StationMedia::class,$entry['media_id']);$di->get(App\Entity\Repository\StationPlaylistMediaRepository::class)->addMediaToPlaylist($m,$pl,$i+1);}
 $em->flush();$manifest[$name]=['station_id'=>$station->id,'playlist_id'=>$pl->id,'key'=>$station->adapter_api_key,'media'=>array_slice($manifest['probe']['media'],0,3)];
}
$rules=$em->find(App\Entity\Station::class,$manifest['rules']['station_id']);
$future=new App\Entity\StationPlaylist($rules);$future->name='Future-only requests';$future->type=App\Entity\Enums\PlaylistTypes::Advanced;$em->persist($future);$em->flush();
$futureMedia=$em->find(App\Entity\StationMedia::class,$manifest['probe']['media'][5]['media_id']);$di->get(App\Entity\Repository\StationPlaylistMediaRepository::class)->addMediaToPlaylist($futureMedia,$future);
$futureSchedule=new App\Entity\StationSchedule($future);$futureSchedule->start_time=0;$futureSchedule->end_time=2359;$futureSchedule->start_date='2100-01-01';$futureSchedule->end_date='2100-01-01';$em->persist($futureSchedule);$em->flush();
$manifest['future']=['media'=>$manifest['probe']['media'][5],'schedule_id'=>$futureSchedule->id];
$clock=new App\Entity\StationPlaylist($rules);$clock->name='Clock qualification';$clock->type=App\Entity\Enums\PlaylistTypes::Advanced;$em->persist($clock);$em->flush();
function slot(string $name,int $start,int $end,array $days=[],?string $from=null,?string $to=null): App\Entity\StationSchedule {
 global $clock,$em;
 $schedule=new App\Entity\StationSchedule($clock);$schedule->start_time=$start;$schedule->end_time=$end;$schedule->days=$days;$schedule->start_date=$from;$schedule->end_date=$to;
 $em->persist($schedule);$em->flush();$em->refresh($schedule);return $schedule;
}
$tz=new DateTimeZone('UTC');$day=slot('daily',900,1000);
foreach ([['2026-12-07T08:59:59Z',false],['2026-12-07T09:00:00Z',true],['2026-12-07T09:59:59Z',true],['2026-12-07T10:00:00Z',true],['2026-12-07T10:00:01Z',false]] as [$time,$expected]) outcome('daily '.$time,$scheduler->shouldSchedulePlayNow($day,$tz,new DateTimeImmutable($time)), $expected);
$night=slot('overnight',2300,100,[1],'2026-12-07','2026-12-07');
foreach ([['2026-12-07T22:59:59Z',false],['2026-12-07T23:00:00Z',true],['2026-12-08T00:30:00Z',true],['2026-12-08T01:00:01Z',false],['2026-12-08T23:30:00Z',false]] as [$time,$expected]) outcome('overnight '.$time,$scheduler->shouldSchedulePlayNow($night,$tz,new DateTimeImmutable($time)),$expected);
$dublin=new DateTimeZone('Europe/Dublin');$dst=slot('DST spanning window',30,230);
foreach ([['2026-03-29T00:29:59Z',false],['2026-03-29T00:30:00Z',true],['2026-03-29T01:00:00Z',true],['2026-03-29T01:30:00Z',true],['2026-03-29T01:30:01Z',false],['2026-10-24T23:29:59Z',false],['2026-10-24T23:30:00Z',true],['2026-10-25T00:15:00Z',true],['2026-10-25T01:15:00Z',true],['2026-10-25T02:30:01Z',false]] as [$time,$expected]) outcome('Dublin DST '.$time,$scheduler->shouldSchedulePlayNow($dst,$dublin,new DateTimeImmutable($time)),$expected);
$windowDurations=[];
foreach (['2026-03-29','2026-10-25'] as $date) {$now=new DateTimeImmutable($date.'T12:00:00Z');$windowDurations[$date]=App\Entity\StationSchedule::getDateTime(230,$dublin,$now)->getTimestamp()-App\Entity\StationSchedule::getDateTime(30,$dublin,$now)->getTimestamp();}
outcome('DST elapsed durations',$windowDurations,['2026-03-29'=>3600,'2026-10-25'=>10800]);
// Rotation rules run against the actual station timezone, including half-hour offsets.
$rotation=new App\Entity\StationPlaylist($rules);$rotation->name='Rotation rules';$rotation->type=App\Entity\Enums\PlaylistTypes::OncePerHour;$rotation->play_per_hour_minute=15;
$rules->timezone='Asia/Kolkata';outcome('once-per-hour station local minute',$scheduler->shouldPlaylistPlayNow($rotation,new DateTimeImmutable('2026-12-04T00:45:00Z')),true);
$rules->timezone='UTC';$rotation->type=App\Entity\Enums\PlaylistTypes::OncePerXMinutes;$rotation->play_per_minutes=10;$rotation->played_at=new DateTimeImmutable('2026-12-04T10:00:00Z');
outcome('minute cooldown inside',$scheduler->shouldPlaylistPlayNow($rotation,new DateTimeImmutable('2026-12-04T10:09:59Z')),false);
outcome('minute cooldown outside',$scheduler->shouldPlaylistPlayNow($rotation,new DateTimeImmutable('2026-12-04T10:10:01Z')),true);
$rotation->type=App\Entity\Enums\PlaylistTypes::Advanced;outcome('advanced not scheduled',$scheduler->shouldPlaylistPlayNow($rotation,new DateTimeImmutable('2026-12-04T10:15:00Z')),false);
$rotation->is_enabled=false;outcome('disabled ineligible',$rotation->isPlayable(),false);$rotation->is_enabled=true;outcome('empty ineligible',$rotation->isPlayable(),false);
// Additional rotation edges and persisted loop/single-track semantics.
$rotation->is_enabled=true;$rotation->type=App\Entity\Enums\PlaylistTypes::OncePerHour;$rotation->played_at=null;
foreach ([['2026-12-04T10:14:59Z',false],['2026-12-04T10:15:00Z',true],['2026-12-04T10:30:00Z',true],['2026-12-04T10:31:00Z',false]] as [$time,$expected]) outcome('hour edge '.$time,$scheduler->shouldPlaylistPlayNow($rotation,new DateTimeImmutable($time)),$expected);
$rotation->played_at=new DateTimeImmutable('2026-12-04T10:00:01Z');outcome('hour repeated cooldown',$scheduler->shouldPlaylistPlayNow($rotation,new DateTimeImmutable('2026-12-04T10:30:00Z')),false);
$rotation->type=App\Entity\Enums\PlaylistTypes::OncePerXSongs;$rotation->play_per_songs=2;$em->persist($rotation);$em->flush();
outcome('song rotation absent',$scheduler->shouldPlaylistPlayNow($rotation),true);
// Reuse application-built probe queue entries; no fixture queue insertions.
$probePlaylist=$em->find(App\Entity\StationPlaylist::class,$manifest['probe']['playlist_id']);$probePlaylist->type=App\Entity\Enums\PlaylistTypes::OncePerXSongs;$probePlaylist->play_per_songs=2;
outcome('song rotation recent application queue',$scheduler->shouldPlaylistPlayNow($probePlaylist),false);$probePlaylist->type=App\Entity\Enums\PlaylistTypes::Standard;
$clock->backend_options=[App\Entity\StationPlaylist::OPTION_PLAY_SINGLE_TRACK];$clock->played_at=new DateTimeImmutable('2026-12-07T09:30:00Z');
outcome('single track already selected',$scheduler->shouldSchedulePlayNow($day,$tz,new DateTimeImmutable('2026-12-07T09:45:00Z')),false);
outcome('single track queued validity excludes special',$scheduler->shouldSchedulePlayNow($day,$tz,new DateTimeImmutable('2026-12-07T09:45:00Z'),true),true);
$clock->backend_options=[];$clock->played_at=null;$em->persist($clock);$em->flush();
$pmLoop=$di->get(App\Entity\Repository\StationPlaylistMediaRepository::class);$loopMedia=$em->find(App\Entity\StationMedia::class,$manifest['probe']['media'][0]['media_id']);$pmLoop->addMediaToPlaylist($loopMedia,$clock);$em->flush();$day->loop_once=true;$em->persist($day);$em->flush();
$pmLoop->resetQueue($clock,Carbon\CarbonImmutable::parse('2026-12-07T08:59:59Z'));
outcome('loop once first traversal',$scheduler->shouldSchedulePlayNow($day,$tz,new DateTimeImmutable('2026-12-07T09:45:00Z')),true);
$clock=$em->refetch($clock);$clock->played_at=new DateTimeImmutable('2026-12-07T09:15:00Z');$em->persist($clock);$em->flush();$pmLoop->resetQueue($clock,Carbon\CarbonImmutable::parse('2026-12-07T09:30:00Z'));
outcome('loop once second traversal blocked',$scheduler->shouldSchedulePlayNow($day,$tz,new DateTimeImmutable('2026-12-07T09:45:00Z')),false);
// Repository order modes: membership/permutation, not a claim of statistical uniformity.
$p=$em->find(App\Entity\StationPlaylist::class,$manifest['probe']['playlist_id']);$pm=$di->get(App\Entity\Repository\StationPlaylistMediaRepository::class);$orders=[];
foreach (App\Entity\Enums\PlaylistOrders::cases() as $mode) {
 $p->order=$mode;$em->persist($p);$em->flush();$pm->resetQueue($p);$samples=[];
 for($i=0;$i<6;$i++) {$q=$pm->getQueue($p);$ids=array_map(static fn($v)=>$v->media_id,$q);$samples[]=$ids;$sorted=$ids;sort($sorted);$expected=array_column($manifest['probe']['media'],'media_id');sort($expected);outcome('membership '.$mode->value.' '.$i,$sorted,$expected);if($mode===App\Entity\Enums\PlaylistOrders::Shuffle)$pm->resetQueue($p);}
 $orders[$mode->value]=$samples;
}
$p->order=App\Entity\Enums\PlaylistOrders::Sequential;$pm->resetQueue($p);$em->persist($p);
// A rejected same-song playlist selection must not persist a ghost queue entry.
$only=new App\Entity\StationPlaylist($rules);$only->name='Rejected selection probe';$only->order=App\Entity\Enums\PlaylistOrders::Sequential;$em->persist($only);$em->flush();$pm->addMediaToPlaylist($loopMedia,$only);$em->flush();$em->refresh($only);
$base=$em->find(App\Entity\StationPlaylist::class,$manifest['rules']['playlist_id']);$base->is_enabled=false;$em->persist($base);$em->flush();$em->refresh($rules);
$before=(int)$db->fetchOne('SELECT COUNT(*) FROM station_queue WHERE station_id=?',[$rules->id]);$now=App\Utilities\Time::nowUtc();$event=new App\Event\Radio\BuildQueue($rules,$now,$now,$loopMedia->song_id);$di->get(App\Radio\AutoDJ\QueueBuilder::class)->calculateNextSong($event);$em->flush();
outcome('rejected playlist selection queue delta',(int)$db->fetchOne('SELECT COUNT(*) FROM station_queue WHERE station_id=?',[$rules->id])-$before,0);
outcome('rejected playlist selection played_at',$only->played_at,null);
$only->is_enabled=false;$base->is_enabled=true;$em->persist($only);$em->persist($base);$em->flush();$em->refresh($rules);
// Actual middleware identities: global administrator and a station-1-only operator.
foreach (['admin','operator'] as $kind) {
 $account=new App\Entity\User();$account->email=$kind.'@qualification.invalid';$account->auth_password=bin2hex(random_bytes(24));$role=new App\Entity\Role();$role->name='M5C '.$kind;
 $em->persist($role);$account->roles->add($role);$em->persist($account);
 $scope=$kind==='admin'?null:$em->find(App\Entity\Station::class,$manifest['slice']['station_id']);
 $perm=new App\Entity\RolePermission($role,$scope,$kind==='admin'?App\Enums\GlobalPermissions::All:App\Enums\StationPermissions::All);$em->persist($perm);
 $token=App\Security\SplitToken::generate();$api=new App\Entity\ApiKey($account,$token,'private workflow qualification');$em->persist($api);$manifest['api'][$kind]=(string)$token;
}
$main=$em->find(App\Entity\Station::class,$manifest['slice']['station_id']);$main->enable_streamers=true;$em->persist($main);
$password=bin2hex(random_bytes(20));$manifest['dj_password']=$password;
foreach (['allowed','blocked','inactive','foreign'] as $kind) {
 $owner=$kind==='foreign'?$foreign:$main;$dj=new App\Entity\StationStreamer($owner);$dj->streamer_username=$kind;$dj->streamer_password=$password;$dj->is_active=$kind!=='inactive';$dj->enforce_schedule=true;$em->persist($dj);
 $sc=new App\Entity\StationSchedule($dj);$sc->start_time=0;$sc->end_time=2359;$sc->start_date=$kind==='blocked'?'2100-01-01':'2000-01-01';$sc->end_date='2100-01-01';$em->persist($sc);
}
$em->flush();
$manifest['matrix_results']=$results;
file_put_contents($run.'/matrix-results.json',json_encode(['checks'=>$results,'order_samples'=>$orders],JSON_PRETTY_PRINT));
file_put_contents($run.'/fixture-private.json',json_encode($manifest,JSON_PRETTY_PRINT|JSON_UNESCAPED_SLASHES));
echo 'MATRIX '.count($results).' checks, '.count(array_filter($results,fn($r)=>!$r['passed'])).' mismatches'.PHP_EOL;
