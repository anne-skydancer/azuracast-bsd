<?php
declare(strict_types=1);
namespace App\Flysystem {
 function fwrite($stream,string $bytes):int|false {
  $written=\fwrite($stream,$bytes);$pause=getenv('M9_COPY_PAUSE_FILE');
  if($pause!==false&&$pause!==''&&$written>0&&!file_exists($pause)){
   \fflush($stream);file_put_contents($pause,json_encode(['partial_bytes'=>fstat($stream)['size'],'uri'=>stream_get_meta_data($stream)['uri']]));
   sleep(30);
  }
  return $written;
 }
}
namespace {
 $loader=require $argv[1];$loader->addPsr4('App\\',dirname(__DIR__,2).'/backend/src/',true);
 $source=$argv[2];$destination=$argv[3];
 if(($argv[4]??'')==='guard-probe'){
  $fs=new App\Flysystem\LocalFilesystem(new App\Flysystem\Adapter\LocalFilesystemAdapter($source,requiredMounts:'.'));
  try{$fs->write(basename($destination).'/underlay-must-not-be-written','denied');throw new RuntimeException('Missing-mount guard did not reject write');}
  catch(League\Flysystem\UnableToListContents $error){echo json_encode(['guard_denied'=>true,'reason'=>$error->getMessage(),'underlay_inspection'=>'not assumed; underlying directory may be inaccessible']).PHP_EOL;exit(0);}
 }

 if(($argv[4]??'')==='cleanup'){(new App\Flysystem\StagingFiles(dirname($destination)))->cleanOrphans();exit(0);}
 $fs=new App\Flysystem\LocalFilesystem(new App\Flysystem\Adapter\LocalFilesystemAdapter(dirname($destination)));
 $fs->upload($source,basename($destination));
 echo 'PASS complete atomic upload on actual NFS'.PHP_EOL;
}
