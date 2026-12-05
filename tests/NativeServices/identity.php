<?php
declare(strict_types=1);
$loader=require $argv[1];$loader->addPsr4('App\\',dirname(__DIR__,2).'/backend/src/',true);
$identity=new App\Service\Native\ProcessIdentity();$launch=bin2hex(random_bytes(16));$other=bin2hex(random_bytes(16));
$a=new Symfony\Component\Process\Process(['/bin/sleep','60'],env:['AZURACAST_LAUNCH_ID'=>$launch]);$b=new Symfony\Component\Process\Process(['/bin/sleep','60'],env:['AZURACAST_LAUNCH_ID'=>$other]);$a->start();$b->start();$report=[];
try {
 $owned=null;$until=microtime(true)+2;do{try{$owned=$identity->owned($a->getPid(),$launch);}catch(RuntimeException){}if($owned!==null){break;}usleep(20000);}while(microtime(true)<$until); if($owned===null||$owned['uid']!==$identity->getUid()){throw new RuntimeException('Owned native child not recognized');}$report['owned_child_verified']=true;
 $denied=false;try{$identity->signalOwned($b->getPid(),$launch,'TERM');}catch(RuntimeException){$denied=true;}if(!$denied||!$b->isRunning()){throw new RuntimeException('Foreign launch was signalled');}$report['foreign_launch_denied_without_mutation']=true;
 $denied=false;try{$identity->signalOwned($a->getPid(),$launch,'STOP');}catch(RuntimeException){$denied=true;}if(!$denied||!$a->isRunning()){throw new RuntimeException('Arbitrary signal accepted');}$report['unsupported_signal_denied']=true;
 if($identity->snapshot(99999)!==null){throw new RuntimeException('Absent PID is alive');}$report['absent_pid_is_not_identity']=true;
 $denied=false;try{$identity->snapshot(2147483647);}catch(RuntimeException){$denied=true;}if(!$denied){throw new RuntimeException('Invalid native PID was not rejected');}$report['invalid_pid_fails_closed']=true;
 $identity->signalOwned($a->getPid(),$launch,'TERM');try{$a->wait();}catch(Symfony\Component\Process\Exception\ProcessSignaledException){if($a->getTermSignal()!==15){throw new RuntimeException('Unexpected termination signal');}}if(!$b->isRunning()){throw new RuntimeException('Independent child interrupted');}$report['only_verified_child_terminated']=true;
}finally{if($a->isRunning()){$a->stop(.1);}if($b->isRunning()){$b->stop(.1);}}
file_put_contents($argv[2],json_encode($report,JSON_PRETTY_PRINT).PHP_EOL);foreach($report as $name=>$ok){echo 'PASS '.$name.PHP_EOL;}
