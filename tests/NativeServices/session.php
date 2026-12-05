<?php
declare(strict_types=1);
$loader=require $argv[1];$loader->addPsr4('App\\',dirname(__DIR__,2).'/backend/src/',true);putenv('COMPOSER_VENDOR_DIR='.dirname($argv[1]));$m=new App\Service\Native\ProcessManager($argv[2],$argv[3],$argv[4]);$identity=new App\Service\Native\ProcessIdentity();$report=[];$foreign=null;
function sessionCheck(string $name,bool $ok,mixed $detail=null):void{global $report;$report[$name]=['passed'=>$ok,'detail'=>$detail];echo($ok?'PASS ':'FAIL ').$name.PHP_EOL;if(!$ok)throw new RuntimeException($name);}
try{
 $m->start('cleared',['/usr/bin/env','-i','/bin/sleep','60'],dirname(__DIR__,2),restarts:0);$until=hrtime(true)+3000000000;do{$s=$m->status('cleared');if($s['attempts']===1&&$s['child_pid']!==null)break;usleep(20000);}while(hrtime(true)<$until);usleep(100000);$s=$m->status('cleared');$state=json_decode(file_get_contents($argv[2].'/cleared/state.json'),true);$child=$s['child_pid'];
 $tagged=false;try{$tagged=$identity->owned($child,$state['launch'])!==null;}catch(RuntimeException){}
 sessionCheck('untagged_child_anchored_to_verified_native_session',$s['phase']==='alive'&&$child>1&&!$tagged,$s);
 $foreign=new Symfony\Component\Process\Process(['/usr/bin/env','-i','/bin/sleep','60']);$foreign->start();sessionCheck('unrelated_same_uid_process_excluded',!in_array($foreign->getPid(),array_column($s['processes'],'pid'),true));
 file_put_contents($argv[2].'/cleared/child.pid',(string)$foreign->getPid());$denied=false;try{$m->signal('cleared','HUP');}catch(RuntimeException){$denied=true;}sessionCheck('foreign_child_pid_cannot_redirect_reload',$denied&&$foreign->isRunning());file_put_contents($argv[2].'/cleared/child.pid',(string)$child);
 (new Symfony\Component\Process\Process(['/bin/kill','-KILL',(string)$s['owner_pid']]))->mustRun();usleep(100000);$stop=$m->stop('cleared',1);sessionCheck('recorded_root_supports_orphan_shutdown_without_environment',$stop['phase']==='stopped'&&$foreign->isRunning(),$stop);
}finally{try{$m->stop('cleared',.2);}catch(Throwable){}if($foreign?->isRunning())$foreign->stop(.1);}
file_put_contents($argv[2].'/session-results.json',json_encode($report,JSON_PRETTY_PRINT).PHP_EOL);
