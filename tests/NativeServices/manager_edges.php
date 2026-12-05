<?php
declare(strict_types=1);
$loader=require $argv[1];$loader->addPsr4('App\\',dirname(__DIR__,2).'/backend/src/',true);putenv('COMPOSER_VENDOR_DIR='.dirname($argv[1]));
$m=new App\Service\Native\ProcessManager($argv[2],$argv[3],$argv[4]);$ids=['cycle','paused','orphan','poison'];$report=[];$victim=null;
function edge(string $name,bool $ok,mixed $detail=null):void{global $report;$report[$name]=['passed'=>$ok,'detail'=>$detail];echo($ok?'PASS ':'FAIL ').$name.PHP_EOL;if(!$ok){throw new RuntimeException($name);}}
function awaitEdge(callable $fn,float $seconds=8):bool{$end=hrtime(true)+(int)($seconds*1e9);do{try{if($fn()){return true;}}catch(RuntimeException){}usleep(100000);}while(hrtime(true)<$end);return false;}
function signalTest(int $pid,string $signal):void{$p=new Symfony\Component\Process\Process(['/bin/kill','-'.$signal,(string)$pid]);$p->mustRun();}
try {
 $first=$m->start('cycle',['/bin/sleep','.05'],dirname(__DIR__,2),cycle:true,restarts:2,delay:1);
 edge('successful_worker_rotation_does_not_consume_crash_budget',awaitEdge(fn()=>$m->status('cycle')['normal_cycles']>=4),$m->status('cycle'));
 $current=$m->status('cycle');edge('normal_worker_owner_remains_single_generation',$current['owner_pid']===$first['owner_pid']&&$current['attempts']===1);$m->stop('cycle',2);
 $m->start('paused',['/bin/sleep','60'],dirname(__DIR__,2),restarts:0);edge('paused_fixture_admitted',awaitEdge(fn()=>$m->status('paused')['attempts']===1));$pid=$m->status('paused')['child_pid'];signalTest($pid,'STOP');$at=hrtime(true);$stop=$m->stop('paused',.2);
 edge('bounded_escalation_cleans_unresponsive_owned_child',$stop['phase']==='stopped'&&$stop['processes']===[],['seconds'=>(hrtime(true)-$at)/1e9,'scope'=>'SIGSTOP userspace fixture, not stalled kernel/NFS I/O']);
 $m->start('orphan',['/bin/sleep','60'],dirname(__DIR__,2),restarts:0);edge('orphan_fixture_admitted',awaitEdge(fn()=>$m->status('orphan')['attempts']===1));$before=$m->status('orphan');signalTest($before['owner_pid'],'KILL');
 edge('lost_owner_does_not_hide_surviving_child',awaitEdge(fn()=>$m->status('orphan')['phase']==='orphaned'));
 $refused=$m->start('orphan',['/bin/sleep','60'],dirname(__DIR__,2),restarts:0);edge('orphan_fences_overlapping_replacement',$refused['phase']==='orphaned'&&$refused['child_pid']===$before['child_pid']);$m->stop('orphan',.2);
 $m->start('poison',['/bin/sleep','60'],dirname(__DIR__,2),restarts:0);edge('pid_reuse_fixture_admitted',awaitEdge(fn()=>$m->status('poison')['attempts']===1));
 $victim=new Symfony\Component\Process\Process(['/bin/sleep','60']);$victim->start();file_put_contents($argv[2].'/poison/owner.pid',(string)$victim->getPid());
 $status=$m->status('poison');edge('foreign_pid_is_not_treated_as_service_owner',$status['phase']==='ownership_unknown');$m->stop('poison',.2);
 edge('foreign_pid_is_never_signalled',$victim->isRunning());
 $outside=$argv[2].'-outside';mkdir($outside,0700);file_put_contents($outside.'/sentinel','untouched');symlink($outside,$argv[2].'/linked');$denied=false;
 try{$m->start('linked',['/bin/sleep','1'],dirname(__DIR__,2));}catch(RuntimeException){$denied=true;}edge('symlinked_runtime_cannot_redirect_lifecycle_mutations',$denied&&file_get_contents($outside.'/sentinel')==='untouched');
}finally{foreach($ids as$id){try{$m->stop($id,.2);}catch(Throwable){}}if($victim?->isRunning()){$victim->stop(.1);}}
file_put_contents($argv[2].'/edge-results.json',json_encode($report,JSON_PRETTY_PRINT).PHP_EOL);
