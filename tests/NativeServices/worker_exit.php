<?php
declare(strict_types=1);
$loader=require $argv[1];$loader->addPsr4('App\\',dirname(__DIR__,2).'/backend/src/',true);
// Isolate command exit classification; actual Symfony worker, failure listener,
// handler failures and transport are used. No station/broadcast queues are injected.
class ProbeDispatcher extends Symfony\Component\EventDispatcher\EventDispatcher implements App\CallableEventDispatcherInterface{
 public function addServiceSubscriber(array|string $className):void{}
 public function removeServiceSubscriber(array|string $className):void{}
 public function addCallableListener(string $eventName,string $className,?string $method='__invoke',int $priority=0):void{}
 public function removeCallableListener(string $eventName,string $className,?string $method='__invoke'):void{}
}
class ProbeQueue implements App\MessageQueue\QueueManagerInterface{
 public function __construct(public Symfony\Component\Messenger\Transport\TransportInterface $transport){}
 public function setWorkerName(string $workerName):void{}
 public function clearAllQueues():void{throw new LogicException('not used');}
 public function clearQueue(App\MessageQueue\QueueNames $queue):void{throw new LogicException('not used');}
 public function getTransport(App\MessageQueue\QueueNames $queue):Symfony\Component\Messenger\Transport\TransportInterface{return $this->transport;}
 public function getTransports():array{return ['probe'=>$this->transport];}
 public function getQueueCount(App\MessageQueue\QueueNames $queue):int{return 0;}
 public function getSenders(Symfony\Component\Messenger\Envelope $envelope):iterable{yield $this->transport;}
}
$result=[];
foreach(['normal'=>0,'failure_limit'=>5]as$name=>$messages){
 $transport=new Symfony\Component\Messenger\Transport\InMemory\InMemoryTransport();for($i=0;$i<$messages;$i++)$transport->send(new Symfony\Component\Messenger\Envelope(new stdClass()));
 $bus=new Symfony\Component\Messenger\MessageBus([new Symfony\Component\Messenger\Middleware\HandleMessageMiddleware(new Symfony\Component\Messenger\Handler\HandlersLocator([stdClass::class=>[static function(stdClass $message):void{throw new RuntimeException('Deliberate disposable message-handler failure');}]]))]);
 $command=new App\Console\Command\MessageQueue\ProcessCommand($bus,new ProbeDispatcher(),new ProbeQueue($transport));$command->setEnvironment(new App\Environment(['APPLICATION_ENV'=>'development','TEMP_DIR'=>$argv[2]]));$command->setLogger(new Monolog\Logger('worker-exit-probe'));$result[$name]=['exit'=>$command->run(new Symfony\Component\Console\Input\ArrayInput(['runtime'=>1]),new Symfony\Component\Console\Output\NullOutput()),'rejected'=>count($transport->getRejected())];
}
file_put_contents($argv[2].'/worker-exit-results.json',json_encode($result,JSON_PRETTY_PRINT).PHP_EOL);echo json_encode($result).PHP_EOL;
if(($argv[3]??'')==='fixed'&&($result['normal']['exit']!==0||$result['failure_limit']['exit']!==1||$result['failure_limit']['rejected']!==5))throw new RuntimeException('Worker exit classification regression');
