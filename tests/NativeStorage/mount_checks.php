<?php
declare(strict_types=1);
$loader=require $argv[1];$loader->addPsr4('App\\',dirname(__DIR__,2).'/backend/src/',true);$base=$argv[2];$results=[];
foreach(['rw','ro','catalog/nested'] as $name){$status=(new App\Flysystem\LocalStorageGuard($base.'/'.$name,'.'))->status();$ok=$status['available']&&($status['read_only']===($name==='ro'));$results[$name]=['passed'=>$ok,'status'=>$status];echo ($ok?'PASS ':'FAIL ').'actual nullfs boundary '.$name.PHP_EOL;}
file_put_contents($argv[3],json_encode($results,JSON_PRETTY_PRINT));exit(count(array_filter($results,fn($r)=>!$r['passed']))?1:0);
