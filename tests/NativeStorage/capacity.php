<?php
declare(strict_types=1);
$loader=require $argv[1];$loader->addPsr4('App\\',dirname(__DIR__,2).'/backend/src/',true);
$capacity=realpath($argv[2]);$total=disk_total_space($capacity);
if($capacity===false||stat($capacity)['dev']===stat(dirname($capacity))['dev']||$total>20*1024*1024||!is_writable($capacity)){throw new RuntimeException('Refuse capacity test without a separate writable <=20MiB disposable filesystem');}
$token='capacity-'.bin2hex(random_bytes(6));$work=$capacity.'/'.$token;mkdir($work,0700);$source=dirname($argv[3]).'/'.$token;mkdir($source,0700);file_put_contents($source.'/song.mp3',str_repeat('x',8*1024*1024));file_put_contents($work.'/destination.mp3','existing-complete');
$errors=[];set_error_handler(static function(int $code,string $message)use(&$errors):bool{$errors[]=$message;return true;});
class CapacityAdapter extends League\Flysystem\Local\LocalFilesystemAdapter implements App\Flysystem\Adapter\ExtendedAdapterInterface {
 public bool $fill=true; public string $capacity=''; public int $filled=0;
 public function getMetadata(string $path):League\Flysystem\StorageAttributes{$s=$this->fileSize($path);return new App\Flysystem\Attributes\FileAttributes($path,$s->fileSize(),lastModified:$this->lastModified($path)->lastModified());}
 public function readStream(string $path){$stream=parent::readStream($path);if($this->fill){$file=fopen($this->capacity.'/fill','x+b');try{for($i=0;$i<512;$i++){$n=fwrite($file,str_repeat('q',65536));if($n===false||$n===0){break;}$this->filled+=$n;}fflush($file);fsync($file);}finally{fclose($file);}if($this->filled>=32*1024*1024){throw new RuntimeException('Bounded capacity probe did not exhaust fixture');}}return $stream;}
}
$adapter=new CapacityAdapter($source);$adapter->capacity=$work;$fs=new App\Flysystem\RemoteFilesystem($adapter,$work);$failure=null;$result=[];
try {
 try{$fs->download('song.mp3',$work.'/destination.mp3');}catch(Throwable $e){$failure=$e->getMessage();}
 $actual=array_values(array_filter($errors,static fn($e)=>str_contains(strtolower($e),'space')||str_contains(strtolower($e),'quota')));
 if($failure===null||$actual===[]||file_get_contents($work.'/destination.mp3')!=='existing-complete'||glob($work.'/.media-staging/*.part')!==[]||glob($work.'/.media-staging/*.ready*')!==[]){throw new RuntimeException('Real exhausted-filesystem staging did not preserve original destination and remove partials: '.json_encode([$failure,$errors]));}
 echo 'PASS actual quota exhaustion rejects partial staging and preserves original destination'.PHP_EOL;
 $result=['filesystem_total_bytes'=>$total,'filesystem_device'=>stat($capacity)['dev'],'filled_bytes'=>$adapter->filled,'native_errors'=>$actual,'staging_error'=>$failure,'original_preserved'=>true,'partials_removed'=>true];
 file_put_contents($argv[3],json_encode($result,JSON_PRETTY_PRINT).PHP_EOL);
 unlink($work.'/fill');$at=microtime(true);do{clearstatcache();if(disk_free_space($capacity)>9*1024*1024){break;}usleep(250000);}while(microtime(true)-$at<20);$result['capacity_reclamation_seconds']=microtime(true)-$at;$adapter->fill=false;$fs->download('song.mp3',$work.'/destination.mp3');
 if(filesize($work.'/destination.mp3')!==8*1024*1024){throw new RuntimeException('Capacity recovery failed');}
 echo 'PASS releasing fixture capacity restores complete atomic transfer'.PHP_EOL;$result['recovered']=true;
} finally {
 restore_error_handler();
 foreach(['fill','destination.mp3','.media-staging/.admission']as$name){if(is_file($work.'/'.$name)){unlink($work.'/'.$name);}}
 if(is_dir($work.'/.media-staging')){rmdir($work.'/.media-staging');}rmdir($work);unlink($source.'/song.mp3');rmdir($source);
}
file_put_contents($argv[3],json_encode($result,JSON_PRETTY_PRINT).PHP_EOL);
