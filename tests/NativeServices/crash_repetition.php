<?php
declare(strict_types=1);
$loader=require $argv[1];$loader->addPsr4('App\\',dirname(__DIR__,2).'/backend/src/',true);putenv('COMPOSER_VENDOR_DIR='.dirname($argv[1]));$m=new App\Service\Native\ProcessManager($argv[2],$argv[3],$argv[4]);$results=[];
for($i=0;$i<8;$i++){
 $id='crash_'.$i;try{$m->start($id,['/usr/bin/false'],dirname(__DIR__,2),restarts:2,delay:1);$end=microtime(true)+8;do{try{$s=$m->status($id);if($s['owner_pid']===null&&$s['attempts']>0){break;}}catch(RuntimeException){}usleep(50000);}while(microtime(true)<$end);$results[$id]=$s;echo ($s['phase']==='restart_limit_reached'?'PASS ':'FAIL ').$id.' '.$s['phase'].' attempts='.$s['attempts'].PHP_EOL;}finally{$m->stop($id,.5);}
}
file_put_contents($argv[2].'/results.json',json_encode($results,JSON_PRETTY_PRINT));
