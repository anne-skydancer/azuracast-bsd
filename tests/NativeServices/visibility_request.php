<?php
declare(strict_types=1);
$loader=require $argv[1];$loader->addPsr4('App\\',dirname(__DIR__,2).'/backend/src/',true);$manager=new App\Service\Native\ProcessManager($argv[2],$argv[3],$argv[4]);
if($argv[6]==='start'){$value=$manager->start($argv[5],['/bin/sleep','60'],dirname(__DIR__,2),cycle:true,restarts:2,delay:1);}else{$value=$manager->stop($argv[5],.2);}echo json_encode($value).PHP_EOL;
