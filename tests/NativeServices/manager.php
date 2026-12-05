<?php
declare(strict_types=1);
$loader=require $argv[1];$loader->addPsr4('App\\',dirname(__DIR__,2).'/backend/src/',true);putenv('COMPOSER_VENDOR_DIR='.dirname($argv[1]));
$manager=new App\Service\Native\ProcessManager($argv[2],$argv[3],$argv[4]);$report=[];$ids=['first','independent','crash','cycle'];
function check(string $name,bool $ok,mixed $detail=null):void {global $report;$report[$name]=['passed'=>$ok,'detail'=>$detail];echo ($ok?'PASS ':'FAIL ').$name.PHP_EOL;if(!$ok){throw new RuntimeException($name);}}
function waitFor(callable $fn,float $seconds=8):bool{$end=microtime(true)+$seconds;do{try{if($fn()){return true;}}catch(RuntimeException){}usleep(100000);}while(microtime(true)<$end);return false;}
try {
 $one=$manager->start('first',['/bin/sleep','60'],dirname(__DIR__,2),restarts:0);check('first_native_start_has_owner',($one['owner_pid']??null)>1,$one);
 check('registered_child_launches_without_optional_php_extensions',waitFor(fn()=>($manager->status('first')['attempts']??0)===1));$one=$manager->status('first');
 $again=$manager->start('first',['/bin/sleep','60'],dirname(__DIR__,2),restarts:0);check('repeated_start_does_not_duplicate_owner',$again['owner_pid']===$one['owner_pid']);
 $two=$manager->start('independent',['/bin/sleep','60'],dirname(__DIR__,2),restarts:0);check('independent_service_has_distinct_owner',$two['owner_pid']!==$one['owner_pid']);
 $stopped=$manager->stop('first',2);check('intentional_stop_cleans_owned_processes',$stopped['phase']==='stopped'&&$stopped['processes']===[],$stopped);usleep(300000);
 check('intentional_stop_does_not_resurrect_and_other_service_survives',$manager->status('first')['phase']==='stopped'&&$manager->status('independent')['child_pid']>1);
 $bad=false;try{$manager->start('../foreign',['/bin/sleep','1'],dirname(__DIR__,2));}catch(RuntimeException){$bad=true;}check('traversal_service_identifier_denied',$bad);
 $crash=$manager->start('crash',['/usr/bin/false'],dirname(__DIR__,2),restarts:2,delay:1);check('native_crash_budget_exhausts',waitFor(fn()=>$manager->status('crash')['phase']==='restart_limit_reached',12),$manager->status('crash'));
} finally {foreach($ids as$id){try{$manager->stop($id,.5);}catch(Throwable){}}}
file_put_contents($argv[2].'/results.json',json_encode($report,JSON_PRETTY_PRINT).PHP_EOL);
