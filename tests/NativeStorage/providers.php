<?php
declare(strict_types=1);
$loader=require $argv[1];$loader->addPsr4('App\\',dirname(__DIR__,2).'/backend/src/',true);
class MemorySftp extends phpseclib3\Net\SFTP {
 public array $reads=[]; public int $available=80000;
 public function __construct(){parent::__construct("fixture.invalid");} public function __destruct(){}
 public function realpath($path){return '/fixture/song.mp3';}
 public function filesize($path,$recursive=false){return 80000;} public function stat($path){return ['mode'=>0100644,'type'=>1,'size'=>80000,'mtime'=>1];}
 public function get($path,$local=false,$offset=0,$length=-1,$progressCallback=null){$this->reads[]=['offset'=>$offset,'length'=>$length];if($length<0){throw new RuntimeException('Unbounded provider read');}return substr(str_repeat('x',$this->available),$offset,$length);}
}
$connection=new MemorySftp();$provider=new class($connection) implements League\Flysystem\PhpseclibV3\ConnectionProvider {public function __construct(private phpseclib3\Net\SFTP $connection){}public function provideConnection():phpseclib3\Net\SFTP{return $this->connection;}};
$adapter=new App\Flysystem\Adapter\SftpAdapter($provider,'relative-root');$stream=$adapter->readStream('song.mp3');if($connection->reads!==[]){throw new RuntimeException('SFTP eagerly spooled the file');}
$bytes=0;while(!feof($stream)){$part=fread($stream,65536);if($part===false){if(feof($stream)){break;}throw new RuntimeException("Provider read failed");}$bytes+=strlen($part);}fclose($stream);
if($bytes!==80000||max(array_column($connection->reads,'length'))>65536){throw new RuntimeException('SFTP chunk bound failed');}
echo 'PASS SFTP resource opens without eager spool and reads bounded ranges (connection double, not server qualification)'.PHP_EOL;
file_put_contents($argv[2],json_encode(['bytes'=>$bytes,'reads'=>$connection->reads,'scope'=>'actual phpseclib stream wrapper with in-memory connection double; no external SFTP server accessed'],JSON_PRETTY_PRINT));



$location=new App\Entity\StorageLocation(App\Entity\Enums\StorageLocationTypes::StationMedia,App\Entity\Enums\StorageLocationAdapters::Dropbox);
$oauth=new App\Service\Dropbox\OAuthAdapter(new Symfony\Component\Cache\Adapter\ArrayAdapter());
$adapter=(new App\Entity\StorageLocationAdapter\DropboxStorageLocationAdapter($oauth))->withStorageLocation($location);
$method=new ReflectionMethod($adapter,'getClient');$client=$method->invoke($adapter);
$property=new ReflectionProperty($client,'client');$http=$property->getValue($client);
if($http->getConfig('stream')!==true||$http->getConfig('timeout')!==20){throw new RuntimeException('Dropbox bounded stream configuration absent');}
echo 'PASS actual Dropbox client retains SDK handler and bounded streaming configuration (no external service accessed)'.PHP_EOL;

$fs=new App\Flysystem\RemoteFilesystem(new App\Flysystem\Adapter\SftpAdapter($provider,'relative-root'),dirname($argv[2]).'/provider-staging');
$local=$fs->getLocalPath('song.mp3');if(filesize($local)!==80000){throw new RuntimeException('SFTP staged size incorrect');}unlink($local);
echo 'PASS actual bounded SFTP stream stages a complete file and accepts only complete EOF'.PHP_EOL;

$connection->available=40000;$denied=false;try{$fs->getLocalPath('song.mp3');}catch(RuntimeException){$denied=true;}
if(!$denied){throw new RuntimeException('Truncated SFTP source accepted');}
echo 'PASS truncated SFTP stream cannot publish complete media'.PHP_EOL;
