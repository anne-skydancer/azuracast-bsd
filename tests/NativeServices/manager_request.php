<?php
declare(strict_types=1);
$loader=require $argv[1];$loader->addPsr4('App\\',dirname(__DIR__,2).'/backend/src/',true);putenv('COMPOSER_VENDOR_DIR='.dirname($argv[1]));$m=new App\Service\Native\ProcessManager($argv[2],$argv[3],$argv[4]);
if(($argv[5]??'start')==='stop'){$value=$m->stop('twins',1);}elseif(($argv[5]??'start')==='status'){$value=$m->status('twins');}else{$value=$m->start('twins',['/bin/sleep','60'],dirname(__DIR__,2),restarts:0);}
echo json_encode($value,JSON_THROW_ON_ERROR).PHP_EOL;
