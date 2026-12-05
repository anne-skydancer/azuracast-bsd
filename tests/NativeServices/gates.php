<?php
declare(strict_types=1);
$loader=require $argv[1];$loader->addPsr4('App\\',dirname(__DIR__,2).'/backend/src/',true);putenv('COMPOSER_VENDOR_DIR='.dirname($argv[1]));$m=new App\Service\Native\ProcessManager($argv[2],$argv[3],$argv[4]);$results=[];
function gate(string $name,bool $ok,mixed $detail=null):void{global $results;$results[$name]=['passed'=>$ok,'detail'=>$detail];echo($ok?'PASS ':'FAIL ').$name.PHP_EOL;if(!$ok)throw new RuntimeException($name);}
try{
 $first=$m->start('station_a',['/bin/sleep','60'],dirname(__DIR__,2));$m->start('station_b',['/bin/sleep','60'],dirname(__DIR__,2));usleep(150000);$m->setAdmission(false);$denied=false;try{$m->start('blocked',['/bin/sleep','60'],dirname(__DIR__,2));}catch(RuntimeException){$denied=true;}gate('shutdown_admission_fence_prevents_new_owner',$denied&&$m->status('blocked')['phase']==='unregistered');
 $suspended=$m->stop('station_a',2,true);$intentional=$m->stop('station_b',2);gate('application_shutdown_retains_resume_intent',$suspended['phase']==='stopped'&&$suspended['resume']);gate('intentional_stop_clears_resume_intent',$intentional['phase']==='stopped'&&!$intentional['resume']);
 $m->setAdmission(true);$second=$m->start('station_a',['/bin/sleep','60'],dirname(__DIR__,2));usleep(150000);$denied=false;try{$m->stop('station_a',.2,expectedGeneration:$first['generation']);}catch(RuntimeException){$denied=true;}gate('stale_startup_rollback_cannot_stop_new_generation',$denied&&$m->status('station_a')['generation']===$second['generation']&&$m->status('station_a')['desired']==='running');gate('unrequested_station_remains_stopped',$m->status('station_b')['phase']==='stopped');
}finally{$m->setAdmission(false);foreach($m->registered()as$id){$m->stop($id,.2);}}
file_put_contents($argv[2].'/gate-results.json',json_encode($results,JSON_PRETTY_PRINT).PHP_EOL);
