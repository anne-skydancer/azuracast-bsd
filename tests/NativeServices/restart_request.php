<?php
declare(strict_types=1);
$loader=require $argv[1];$loader->addPsr4('App\\',dirname(__DIR__,2).'/backend/src/',true);putenv('COMPOSER_VENDOR_DIR='.dirname($argv[1]));$m=new App\Service\Native\ProcessManager($argv[2],$argv[3],$argv[4]);
if($argv[5]==='initialize-slow'){$result=$m->start('atomic',['/usr/local/bin/python3.12',__DIR__.'/fixtures/term.py',$argv[2].'/slow','.3'],dirname(__DIR__,2));}
elseif($argv[5]==='restart'){$result=$m->restart('atomic',['/usr/local/bin/python3.12',__DIR__.'/fixtures/term.py',$argv[2].'/slow','.3'],dirname(__DIR__,2));}
elseif($argv[5]==='invalid-restart'){try{$m->restart('atomic',['/nonexistent/native-fixture'],dirname(__DIR__,2));}catch(RuntimeException){}$result=$m->status('atomic');}
elseif($argv[5]==='initialize'){$result=$m->start('atomic',['/bin/sleep','60'],dirname(__DIR__,2));}
elseif($argv[5]==='old-restart'){$m->stop('atomic',1);file_put_contents($argv[2].'/between','stopped');$until=hrtime(true)+3000000000;while(!is_file($argv[2].'/continue')&&hrtime(true)<$until)usleep(10000);$result=$m->start('atomic',['/bin/sleep','60'],dirname(__DIR__,2));}
elseif($argv[5]==='stop'){$result=$m->stop('atomic',1);}
else{$result=$m->status('atomic');}echo json_encode($result).PHP_EOL;
