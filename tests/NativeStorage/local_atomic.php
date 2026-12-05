<?php
declare(strict_types=1);
namespace App\Flysystem\Adapter {
 function copy(string $from,string $to):bool {if($GLOBALS['interrupt_upload']??false){file_put_contents($to,'partial');return false;}return \copy($from,$to);}
}
namespace App\Flysystem {
 function fwrite($stream,string $bytes):int|false {return ($GLOBALS['interrupt_upload']??false)?0:\fwrite($stream,$bytes);}
}
namespace {
$loader=require $argv[1];$loader->addPsr4('App\\',dirname(__DIR__,2).'/backend/src/',true);$base=$argv[2];mkdir($base,0700,true);mkdir($base.'/source');mkdir($base.'/destination');file_put_contents($base.'/source/file.mp3','complete-source');file_put_contents($base.'/destination/file.mp3','original-destination');
$adapter=new App\Flysystem\Adapter\LocalFilesystemAdapter($base.'/destination');$GLOBALS['interrupt_upload']=true;$failed=false;
try{$adapter->upload($base.'/source/file.mp3','file.mp3');}catch(Throwable){$failed=true;}$GLOBALS['interrupt_upload']=false;
$preserved=$failed&&file_get_contents($base.'/destination/file.mp3')==='original-destination';echo ($preserved?'PASS ':'FAIL ').'interrupted local upload preserves original complete destination'.PHP_EOL;
if(!$preserved){exit(1);}$adapter->upload($base.'/source/file.mp3','file.mp3');if(file_get_contents($base.'/destination/file.mp3')!=='complete-source'){throw new RuntimeException('Completed local upload failed');}echo 'PASS complete local upload is atomically published'.PHP_EOL;
file_put_contents($base.'/source/empty.txt','');$adapter->upload($base.'/source/empty.txt','empty.txt');if(!is_file($base.'/destination/empty.txt')||filesize($base.'/destination/empty.txt')!==0){throw new RuntimeException('Valid empty generic upload rejected');}echo 'PASS empty generic local uploads remain valid'.PHP_EOL;

$remote=new App\Flysystem\RemoteFilesystem(new class($base.'/source') extends League\Flysystem\Local\LocalFilesystemAdapter implements App\Flysystem\Adapter\ExtendedAdapterInterface {public function getMetadata(string $path):League\Flysystem\StorageAttributes{return new App\Flysystem\Attributes\FileAttributes($path,0,lastModified:1);}},$base.'/remote-temp');$remote->download('empty.txt',$base.'/destination/remote-empty.txt');if(filesize($base.'/destination/remote-empty.txt')!==0){throw new RuntimeException('Empty generic download rejected');}$denied=false;try{$remote->getLocalPath('empty.txt');}catch(RuntimeException){$denied=true;}if(!$denied){throw new RuntimeException('Empty media preparation accepted');}echo 'PASS empty generic remote download is allowed while empty playback media is denied'.PHP_EOL;

}
