"""Private Valkey + production Messenger transport; no live Redis/DB/service access."""
import json
import os
from pathlib import Path
import socket
import subprocess
import tempfile
import time

B=Path('/home/anne/.cache/azuracast-qualification/application')
W=Path(tempfile.mkdtemp(prefix='worker-stream-reset.',dir=B/'milestone11'))
with socket.socket() as s:s.bind(('127.0.0.1',0));port=s.getsockname()[1]
vendor=B/'milestone11/stereo-package-upgrade-20261208/qualified-app-stage/stage/usr/local/share/azuracast/vendor/autoload.php'
php=r'''<?php
require $argv[1];
use Symfony\Component\Messenger\Bridge\Redis\Transport\Connection;
$port=(int)$argv[2];
function connection(string $stream,string $consumer):Connection {
 global $port;
 $redis=new Redis();$redis->connect('127.0.0.1',$port);
 return new Connection(['stream'=>$stream,'group'=>'symfony','consumer'=>$consumer,'delete_after_ack'=>true,'redeliver_timeout'=>43200,'claim_interval'=>86400],$redis);
}
$producer=connection('messages:media','producer');$worker=connection('messages:media','worker');
$id=$producer->add('in-flight-fixture',[]);$received=$worker->get();
if(($received[0]['id']??null)!==$id)throw new RuntimeException('Fixture did not receive the original message');
// EXACT current QueueManager::clearQueue sequence invoked by five-minute CheckMediaTask.
$producer->cleanup();$producer->setup();
$failure=null;
try{$worker->reject($id);}catch(Throwable $error){$failure=['class'=>get_class($error),'message'=>$error->getMessage()];}
if($failure===null || !str_contains($failure['message'],'Could not delete message'))throw new RuntimeException('Did not reproduce actual failure');
$producer2=connection('fixture:preserved-media','producer');$worker2=connection('fixture:preserved-media','worker');
$rounds=[];
for($round=0;$round<6;$round++){
 $id=$producer2->add('in-flight-'.$round,[]);$received=$worker2->get();
 if(($received[0]['id']??null)!==$id)throw new RuntimeException('Preserved fixture delivery differs');
 // A periodic inventory may add work while this ID remains in flight. It must not unlink the stream.
 $next=$producer2->add('newly-discovered-'.$round,[]);
 $worker2->reject($id);
 $received=$worker2->get();
 if(($received[0]['id']??null)!==$next)throw new RuntimeException('New inventory message was lost');
 $worker2->ack($next);
 $rounds[]=['inflight_rejection_succeeded'=>true,'new_inventory_work_delivered_and_acked'=>true];
}
echo json_encode(['actual_delete_failure_reproduced'=>$failure,'preserved_queue_rounds'=>$rounds,
 'pending_or_new_work_lost'=>false,'production_redis_used'=>false,'live_services_changed'=>false],JSON_PRETTY_PRINT|JSON_THROW_ON_ERROR).PHP_EOL;
'''
(W/'fixture.php').write_text(php)
env=dict(os.environ,LD_LIBRARY_PATH=str(B/'runtime/usr/local/lib')+':'+str(B/'runtime/usr/local/lib/compat'))
server=subprocess.Popen([str(B/'runtime/usr/local/bin/valkey-server'),'--bind','127.0.0.1','--port',str(port),
 '--save','','--appendonly','no','--dir',str(W),'--logfile',str(W/'valkey.log')],env=env,
 stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
try:
 for _ in range(50):
  if server.poll() is not None:raise RuntimeError('Private fixture Valkey exited')
  try:
   with socket.create_connection(('127.0.0.1',port),timeout=.1):break
  except OSError:time.sleep(.05)
 result=subprocess.run([str(B/'bin/php'),str(W/'fixture.php'),str(vendor),str(port)],capture_output=True,text=True,timeout=20)
 (W/'stdout.json').write_text(result.stdout);(W/'stderr.log').write_text(result.stderr)
 if result.returncode:raise RuntimeError('Private fixture failed: '+str(W))
 report=json.loads(result.stdout);report['work']=str(W)
 (W/'result.json').write_text(json.dumps(report,indent=2)+'\n')
 Path('/home/anne/worker-stream-reset-proof.json').write_text(json.dumps(report,indent=2)+'\n')
 print(json.dumps(report,indent=2))
finally:
 server.terminate()
 server.wait(timeout=5)
