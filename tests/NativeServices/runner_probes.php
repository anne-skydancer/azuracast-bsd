<?php
declare(strict_types=1);
$loader=require $argv[1];$loader->addPsr4('App\\',dirname(__DIR__,2).'/backend/src/',true);
$logger=new Monolog\Logger('runner-probe');$factory=new App\Lock\LockFactory(new Symfony\Component\Lock\Store\FlockStore($argv[2]),$logger);
$runner=new class($factory)extends App\Console\Command\Sync\AbstractSyncRunnerCommand{
 public function fixture(Symfony\Component\Process\Process $process,Symfony\Component\Lock\Lock $lock):void{$this->processes=['fixture'=>['process'=>$process,'lock'=>$lock]];}
 public function tick():void{$this->checkRunningProcesses();}
};$runner->setLogger($logger);$p=new Symfony\Component\Process\Process(['/bin/sleep','3']);$p->setTimeout(.1);$lock=$factory->createLock('deadline');$lock->acquire();$p->start();$runner->fixture($p,$lock);usleep(250000);$error=null;
try{$runner->tick();}catch(Throwable $e){$error=get_class($e);}
$result=['expired_task_still_running'=>$p->isRunning(),'deadline_exception'=>$error];$p->stop(.1);$lock->release();
$sync=(new ReflectionClass(App\Console\Command\Sync\RunnerCommand::class))->newInstanceWithoutConstructor();$sync->setLogger($logger);$p=new Symfony\Component\Process\Process(['/bin/sleep','.35']);$lock=$factory->createLock('polling');$lock->acquire();$p->start();(new ReflectionProperty(App\Console\Command\Sync\AbstractSyncRunnerCommand::class,'processes'))->setValue($sync,['fixture'=>['process'=>$p,'lock'=>$lock]]);$before=getrusage();$at=hrtime(true);(new ReflectionMethod($sync,'manageStartedEvents'))->invoke($sync);$seconds=(hrtime(true)-$at)/1e9;$after=getrusage();$cpu=($after['ru_utime.tv_sec']-$before['ru_utime.tv_sec'])+($after['ru_utime.tv_usec']-$before['ru_utime.tv_usec'])/1e6+($after['ru_stime.tv_sec']-$before['ru_stime.tv_sec'])+($after['ru_stime.tv_usec']-$before['ru_stime.tv_usec'])/1e6;$result['poll_wall_seconds']=$seconds;$result['poll_cpu_seconds']=$cpu;$result['poll_cpu_ratio']=$cpu/$seconds;
file_put_contents($argv[2].'/runner-probes.json',json_encode($result,JSON_PRETTY_PRINT).PHP_EOL);echo json_encode($result,JSON_PRETTY_PRINT).PHP_EOL;

if(($argv[3]??'')==='fixed' && ($result['expired_task_still_running'] || $result['poll_cpu_ratio']>.25)){throw new RuntimeException('Native task timeout or bounded polling regression');}
