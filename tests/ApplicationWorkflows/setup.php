<?php
declare(strict_types=1);
require __DIR__.'/common.php';
$console=$di->get(App\Console\Application::class);
// Exercise the accepted baseline first, with real pre-upgrade application data.
foreach ([['migrations:sync-metadata-storage',[]],['migrations:migrate',['version'=>App\Entity\PostgresMigration\Version20261204000100::class]]] as [$command,$arguments]) {
 [$code,$output]=$console->runCommandWithArgs($command,$arguments);echo $output.PHP_EOL;
 if ($code!==0) throw new RuntimeException('Baseline setup failed');
}
$user=new App\Entity\User();$user->email='slice-qualification@example.invalid';$user->auth_password='private-disposable-qualification';$em->persist($user);$em->flush();
[$code,$output]=$console->runCommandWithArgs('migrations:migrate');echo $output.PHP_EOL;
if ($code!==0 || (int)$db->fetchOne('SELECT COUNT(*) FROM users')!==1) throw new RuntimeException('Additive migration lost application data');
echo 'PASS upgrade from accepted 5A schema preserves existing user'.PHP_EOL;
[$code,$output]=$console->runCommandWithArgs('azuracast:setup:migrate');echo $output.PHP_EOL;
if ($code!==0) throw new RuntimeException('Migration failed');
$tool=new Doctrine\ORM\Tools\SchemaTool($em);
$metadata=$em->getMetadataFactory()->getAllMetadata();
$ddl=array_values(array_filter($tool->getCreateSchemaSql($metadata),static fn($sql)=>str_contains($sql,'engine_feedback_receipt')));
file_put_contents($run.'/receipt-ddl.json',json_encode($ddl,JSON_PRETTY_PRINT));
$diff=array_values(array_filter($tool->getUpdateSchemaSql($metadata),static fn($sql)=>$sql!=='DROP TABLE app_migrations'));
file_put_contents($run.'/schema-diff.json',json_encode($diff,JSON_PRETTY_PRINT));
if ((new Doctrine\ORM\Tools\SchemaValidator($em))->validateMapping()!==[]) throw new RuntimeException('Invalid mappings');
if ($diff!==[]) throw new RuntimeException('Schema drift: '.json_encode($diff));
$config=$di->get(App\Radio\Configuration::class);
$manifest=[];
foreach (['slice','probe','foreign'] as $name) {
 $s=new App\Entity\Station();$s->name='M5B '.$name;$s->short_name=$name;
 $s->radio_base_dir=$run.'/stations/'.$name;
 $s->backend_type=App\Radio\Enums\BackendAdapters::None;
 $s->frontend_type=App\Radio\Enums\FrontendAdapters::Remote;
 $s->backend_config=['autodj_queue_length'=>6,'crossfade_type'=>'none','crossfade'=>0,'duplicate_prevention_time_range'=>0,'telnet_port'=>(int)getenv('SLICE_CONTROL_PORT')];
 $config->initializeConfiguration($s);
 $s->backend_type=App\Radio\Enums\BackendAdapters::StreamEngine;
 $em->persist($s);$em->flush();$em->refresh($s);
 $playlist=$s->playlists->first();$playlist->order=App\Entity\Enums\PlaylistOrders::from($name==='slice' ? getenv('WORKFLOW_ORDER') : 'sequential');
 $playlist->name='Sequential native tones';$em->persist($playlist);
 $scheduledPlaylist=null;
 $requestPlaylist=null;
 if ($name==='slice') {
  $s->enable_requests=true;$s->request_delay=0;$s->request_threshold=0;$em->persist($s);
  $requestPlaylist=new App\Entity\StationPlaylist($s);$requestPlaylist->name='Request-only tone';$requestPlaylist->type=App\Entity\Enums\PlaylistTypes::Advanced;$em->persist($requestPlaylist);$em->flush();
  $scheduledPlaylist=new App\Entity\StationPlaylist($s);$scheduledPlaylist->name='Live minute-boundary tone';$scheduledPlaylist->include_in_requests=false;
  $scheduledPlaylist->backend_options=[App\Entity\StationPlaylist::OPTION_PLAY_SINGLE_TRACK,App\Entity\StationPlaylist::OPTION_PRIORITIZE_OVER_REQUESTS];$em->persist($scheduledPlaylist);$em->flush();
  $boundary=App\Utilities\Time::nowUtc()->addMinute()->startOfMinute();$end=$boundary->addMinute();
  $sc=new App\Entity\StationSchedule($scheduledPlaylist);$sc->start_time=(int)$boundary->format('Hi');$sc->end_time=(int)$end->format('Hi');$em->persist($sc);$em->flush();

 }
 $media=[];
 foreach ([330,440,550,660,770,880,990] as $i=>$frequency) {
  $filename='Native - Tone '.$frequency.'.wav';
  $path=$s->media_storage_location->path.'/'.$filename;
  copy($run.'/media/'.$filename,$path);
  $m=new App\Entity\StationMedia($s->media_storage_location,$filename);
  $di->get(App\Entity\Repository\StationMediaRepository::class)->loadFromFile($m,$path);
  $m->mtime=filemtime($path);$em->persist($m);$em->flush();
  $di->get(App\Entity\Repository\StationPlaylistMediaRepository::class)->addMediaToPlaylist($m,($name==='slice' && $frequency===990) ? $scheduledPlaylist : (($name==='slice' && $frequency===880) ? $requestPlaylist : $playlist),$i+1);
  $em->flush();$media[]=['unique_id'=>$m->unique_id,'media_id'=>$m->id,'song_id'=>$m->song_id,'frequency'=>$frequency,'duration'=>$m->length,'sha256'=>hash_file('sha256',$path),'path'=>$path];
 }
 $id=$s->id;$pid=$playlist->id;$em->clear();$s=$em->find(App\Entity\Station::class,$id);$playlist=$em->find(App\Entity\StationPlaylist::class,$pid);
 $selectedStart=microtime(true);
 $di->get(App\Sync\NowPlaying\Task\BuildQueueTask::class)->run($s);
 file_put_contents($run.'/selection-events.jsonl',json_encode(['station_id'=>$s->id,'start'=>$selectedStart,'end'=>microtime(true)]).PHP_EOL,FILE_APPEND);
 if ($name==='slice') {$manifest['live_schedule']=['playlist_id'=>$scheduledPlaylist->id,'start'=>$boundary->format(DATE_ATOM),'end'=>$end->format(DATE_ATOM)];}
 $manifest[$name]=['station_id'=>$s->id,'playlist_id'=>$playlist->id,'key'=>$s->adapter_api_key,'media'=>$media];
 if ($name==='slice') {
  $s->frontend_type=App\Radio\Enums\FrontendAdapters::Icecast;
  $s->frontend_config=['host'=>'127.0.0.1','port'=>(int)getenv('SLICE_ICECAST_PORT'),'source_pw'=>getenv('SLICE_SOURCE_PASSWORD'),'admin_pw'=>getenv('SLICE_SOURCE_PASSWORD')];
  $mount=new App\Entity\StationMount($s);$mount->name='/slice.mp3';$mount->is_default=true;$mount->enable_autodj=true;$mount->autodj_bitrate=128;
  $em->persist($mount);$em->persist($s);$em->flush();$em->refresh($s);
  $engine=$di->get(App\Radio\Backend\StreamEngine::class);
  $toml=$engine->getCurrentConfiguration($s);$engine->verifyConfig($toml);
  file_put_contents($engine->getConfigurationPath($s),$toml);
  // Use the application's generated engine command/group. Disable autostart only
  // in this private test config so HTTP/security probes finish before broadcasting.
  $supervisor=(new ReflectionMethod($config,'buildAdapterSupervisorConfig'))->invoke($config,$s,$engine);
  file_put_contents($run.'/engine-supervisor.conf',str_replace('autostart=true','autostart=false',$supervisor));
 }
}
$shared=new App\Entity\Station();$shared->name='M5B shared ownership probe';$shared->radio_base_dir=$run.'/stations/shared';
$shared->backend_type=App\Radio\Enums\BackendAdapters::None;$shared->frontend_type=App\Radio\Enums\FrontendAdapters::Remote;
$config->initializeConfiguration($shared);$shared->backend_type=App\Radio\Enums\BackendAdapters::StreamEngine;
$shared->media_storage_location=$s->media_storage_location;$em->persist($shared);$em->flush();
$manifest['shared']=['station_id'=>$shared->id,'key'=>$shared->adapter_api_key];
file_put_contents($run.'/fixture-private.json',json_encode($manifest,JSON_PRETTY_PRINT|JSON_UNESCAPED_SLASHES));
file_put_contents($run.'/queue-selected.json',json_encode($db->fetchAllAssociative('SELECT id,station_id,media_id,playlist_id,sent_to_autodj,is_played,timestamp_cued,timestamp_played FROM station_queue ORDER BY id'),JSON_PRETTY_PRINT));
echo 'SCHEDULER QUEUE '.$db->fetchOne('SELECT COUNT(*) FROM station_queue').PHP_EOL;

require __DIR__.'/matrix.php';
