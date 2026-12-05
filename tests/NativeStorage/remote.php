<?php
declare(strict_types=1);
$loader=require $argv[1];$root=dirname(__DIR__,2);$loader->addPsr4('App\\',$root.'/backend/src/',true);
$base=$argv[2];mkdir($base,0700,true);foreach(['a','b','temp'] as $name)mkdir($base.'/'.$name,0700);
file_put_contents($base.'/a/song.mp3','AAAA');file_put_contents($base.'/b/song.mp3','BBBBBBBB');
$a=new App\Flysystem\RemoteFilesystem(new App\Flysystem\Adapter\LocalFilesystemAdapter($base.'/a'),$base.'/temp');
$b=new App\Flysystem\RemoteFilesystem(new App\Flysystem\Adapter\LocalFilesystemAdapter($base.'/b'),$base.'/temp');
$one=$a->getLocalPath('song.mp3');$two=$b->getLocalPath('song.mp3');
$results=['same_path_distinct_leases'=>$one!==$two,'correct_library_bytes'=>file_get_contents($one)==='AAAA'&&file_get_contents($two)==='BBBBBBBB'];
foreach($results as $name=>$ok)echo ($ok?'PASS ':'FAIL ').$name.PHP_EOL;
file_put_contents($base.'/results.json',json_encode($results,JSON_PRETTY_PRINT));
exit(in_array(false,$results,true)?1:0);
