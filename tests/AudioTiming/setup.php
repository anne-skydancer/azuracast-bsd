<?php
declare(strict_types=1);
$fixtureRun=getenv('SLICE_RUN_DIR');
foreach([330=>[48000,1,17],440=>[32000,2,1031],550=>[44100,1,1],660=>[96000,2,337]] as $hz=>[$rate,$channels,$partial]) {
 $frames=(int)($rate*(getenv('M7_VARIANT')==='short'?.75:4.25))+$partial;$data='';for($i=0;$i<$frames;$i++){$sample=(int)(10000*sin(2*M_PI*$hz*$i/$rate));$data.=str_repeat(pack('v',$sample&65535),$channels);}
 $header='RIFF'.pack('V',36+strlen($data)).'WAVEfmt '.pack('VvvVVvv',16,1,$channels,$rate,$rate*$channels*2,$channels*2,16).'data'.pack('V',strlen($data));file_put_contents($fixtureRun.'/media/Native - Tone '.$hz.'.wav',$header.$data);
}
require dirname(__DIR__).'/ApplicationLifecycle/setup.php';
if($di->get(App\Environment::class)->getUploadsDirectory()!==$run.'/uploads')throw new RuntimeException('Configured private uploads directory was not honored.');
echo 'PASS configured uploads override without repository fallback'.PHP_EOL;
$variant=getenv('M7_VARIANT')?:'ordinary';
$station=$em->find(App\Entity\Station::class,$manifest['a']['station_id']);
if($variant==='repeat') {
 foreach($manifest['a']['media'] as $entry){$m=$em->find(App\Entity\StationMedia::class,$entry['media_id']);$m->title='Identical display title';$m->artist='Native';$em->persist($m);}$em->flush();
}
if($variant==='cue') {foreach($manifest['a']['media'] as $entry){$m=$em->find(App\Entity\StationMedia::class,$entry['media_id']);$m->extra_metadata=['cue_in'=>.25,'cue_out'=>3.75,'cross_start_next'=>2.75,'fade_in'=>.5,'fade_out'=>.5];$em->persist($m);}$em->flush();}
if(in_array($variant,['repeat','cue'],true)){$di->get(App\Entity\Repository\StationQueueRepository::class)->clearUpcomingQueue($station);$di->get(App\Sync\NowPlaying\Task\BuildQueueTask::class)->run($station);}
$station=$em->find(App\Entity\Station::class,$manifest['a']['station_id']);$station->backend_config=['crossfade_type'=>getenv('M7_MODE')?:'none','crossfade'=>(float)(getenv('M7_FADE')?:'0')];$em->flush();$engine=$di->get(App\Radio\Backend\StreamEngine::class);$engine->write($station);$path=$engine->getConfigurationPath($station);$text=file_get_contents($path);$text=str_replace('[paths]',"[paths]\npipeline_output_path = ".json_encode($run.'/pipeline.f32',JSON_UNESCAPED_SLASHES),$text);file_put_contents($path,$text);
$manifest['m7']=['variant'=>$variant,'mode'=>getenv('M7_MODE')?:'none','fade'=>(float)(getenv('M7_FADE')?:'0')];file_put_contents($run.'/fixture-private.json',json_encode($manifest,JSON_PRETTY_PRINT|JSON_UNESCAPED_SLASHES));
