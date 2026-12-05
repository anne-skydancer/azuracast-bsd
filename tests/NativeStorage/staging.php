<?php
declare(strict_types=1);
namespace App\Flysystem {
    function fwrite($stream,string $bytes): int|false {return ($GLOBALS['stage_write_fail']??false)?0:\fwrite($stream,$bytes);}
    function disk_free_space(string $path):float|false{return array_key_exists('stage_free_space',$GLOBALS)?$GLOBALS['stage_free_space']:\disk_free_space($path);}
    function hrtime(bool $asNumber=false): array|int|float {
        if($GLOBALS['stage_clock_fail']??false){$GLOBALS['stage_clock']=($GLOBALS['stage_clock']??0)+21_000_000_000;return $GLOBALS['stage_clock'];}
        return \hrtime($asNumber);
    }
}
namespace {
$loader=require $argv[1];$root=dirname(__DIR__,2);$loader->addPsr4('App\\',$root.'/backend/src/',true);
$base=$argv[2];mkdir($base,0700,true);mkdir($base.'/source');mkdir($base.'/temp');file_put_contents($base.'/source/song.mp3','12345678');
class ProbeAdapter extends League\Flysystem\Local\LocalFilesystemAdapter implements App\Flysystem\Adapter\ExtendedAdapterInterface {
 public string $mode='normal';
 public function getMetadata(string $path): League\Flysystem\StorageAttributes {return new App\Flysystem\Attributes\FileAttributes($path,8,lastModified:1);}
 public function readStream(string $path) {
  if($this->mode==='fail'){throw League\Flysystem\UnableToReadFile::fromLocation($path);}
  if($this->mode==='short'||$this->mode==='grow'){$s=fopen('php://temp','w+b');fwrite($s,$this->mode==='short'?'1234':'123456789');rewind($s);return $s;}
  return parent::readStream($path);
 }
}
$adapter=new ProbeAdapter($base.'/source');$fs=new App\Flysystem\RemoteFilesystem($adapter,$base.'/temp');$results=[];
function test(string $name,callable $fn): void {global $results;try{$fn();$results[$name]=true;echo 'PASS '.$name.PHP_EOL;}catch(Throwable $e){$results[$name]=false;echo 'FAIL '.$name.': '.$e->getMessage().PHP_EOL;}}
function expect(bool $ok,string $why): void {if(!$ok){throw new RuntimeException($why);}}
function rejected(callable $fn): void {try{$fn();}catch(RuntimeException|League\Flysystem\FilesystemException){return;}throw new RuntimeException('Unexpected transfer success');}
foreach(['short','grow','fail'] as $mode){test($mode.' transfer never publishes partial media',function()use($mode,$adapter,$fs,$base){$adapter->mode=$mode;rejected(fn()=>$fs->getLocalPath('song.mp3'));expect(count(glob($base.'/temp/.media-staging/*.part'))===0,'Partial file survived failure');expect(count(glob($base.'/temp/.media-staging/*.ready*'))===0,'Invalid completed file published');});}
$adapter->mode='normal';
test('native temporary write failure cleans partial file',function()use($fs,$base){$GLOBALS['stage_write_fail']=true;try{rejected(fn()=>$fs->getLocalPath('song.mp3'));}finally{$GLOBALS['stage_write_fail']=false;}expect(count(glob($base.'/temp/.media-staging/*.part'))===0,'Write failure left partial data');});
test('logical transfer deadline preserves the production twenty-second bound',function()use($fs){$GLOBALS['stage_clock_fail']=true;try{rejected(fn()=>$fs->getLocalPath('song.mp3'));}finally{$GLOBALS['stage_clock_fail']=false;}});
test('per-file capacity prevents transfer admission',function()use($fs){putenv('AZURACAST_STAGING_FILE_BYTES=4');try{rejected(fn()=>$fs->getLocalPath('song.mp3'));}finally{putenv('AZURACAST_STAGING_FILE_BYTES');}});
test('station capacity rejects safely then recovers after release',function()use($fs){putenv('AZURACAST_STAGING_FILES=1');$one=$fs->getLocalPath('song.mp3');try{rejected(fn()=>$fs->getLocalPath('song.mp3'));expect(file_get_contents($one)==='12345678','Capacity changed completed data');unlink($one);$two=$fs->getLocalPath('song.mp3');unlink($two);}finally{putenv('AZURACAST_STAGING_FILES');if(is_file($one)){unlink($one);}}});
test('completed leases have unique paths and immutable source bytes',function()use($fs,$base){$one=$fs->getLocalPath('song.mp3');file_put_contents($base.'/source/song.mp3','ABCDEFGH');$two=$fs->getLocalPath('song.mp3');expect($one!==$two&&file_get_contents($one)==='12345678'&&file_get_contents($two)==='ABCDEFGH','Concurrent source replacement changed leased bytes');unlink($one);unlink($two);});
test('active locked orphan survives cleanup; released orphan is reclaimed',function()use($base){$stage=new App\Flysystem\StagingFiles($base.'/temp');$path=$base.'/temp/.media-staging/'.str_repeat('a',32).'.part';$lock=fopen($path,'x+b');flock($lock,LOCK_EX);touch($path,time()-301);$stage->cleanOrphans();expect(is_file($path),'Active lease deleted');fclose($lock);$stage->cleanOrphans();expect(!is_file($path),'Orphan not reclaimed');});
test('failed download preserves existing destination',function()use($base,$fs,$adapter){$target=$base.'/temp/preserved.mp3';file_put_contents($target,'original');$adapter->mode='short';try{rejected(fn()=>$fs->download('song.mp3',$target));expect(file_get_contents($target)==='original','Existing destination truncated');}finally{$adapter->mode='normal';}});
test('ordinary directories cannot impersonate declared mounts',function()use($base){$guard=new App\Flysystem\LocalStorageGuard($base.'/source','.');expect($guard->status()['available']===false,'Ordinary directory accepted as mount');$local=new App\Flysystem\LocalFilesystem(new App\Flysystem\Adapter\LocalFilesystemAdapter($base.'/source',requiredMounts:'.'));rejected(fn()=>$local->write('wrong-underlay.mp3','bad'));expect(!file_exists($base.'/source/wrong-underlay.mp3'),'Missing-mount write mutated underlay');});
test('zero free filesystem capacity prevents admission and is reported as zero',function()use($fs,$base){$GLOBALS['stage_free_space']=0;try{rejected(fn()=>$fs->getLocalPath('song.mp3'));expect((new App\Flysystem\LocalStorageGuard($base.'/source'))->status()['free_bytes']===0,'Full filesystem reported as unknown');}finally{unset($GLOBALS['stage_free_space']);}});
test('production staging defaults remain explicit',function()use($base){$stats=(new App\Flysystem\StagingFiles($base.'/temp'))->inspect();expect($stats['file_limit']===536870912&&$stats['total_limit']===2147483648&&$stats['count_limit']===16,'Production default bounds changed');});
file_put_contents($base.'/results.json',json_encode($results,JSON_PRETTY_PRINT));exit(in_array(false,$results,true)?1:0);
}
