<?php

declare(strict_types=1);

// Usage: php tests/Storage/run.php /external/cache/autoload.json [source-tree]
// Exit nonzero on any failure. No application services, database or production paths.
$source = $argv[2] ?? dirname(__DIR__, 2);
$autoload = json_decode(file_get_contents($argv[1]), true, flags: JSON_THROW_ON_ERROR);
$autoload['App\\'] = $source . '/backend/src/';
require dirname(__DIR__).'/Storage/fixtures.php';
spl_autoload_register(static function (string $class) use ($autoload): void {
    // Longest prefix wins (Flysystem Local has a separate package).
    uksort($autoload, fn($a, $b) => strlen($b) <=> strlen($a));
    foreach ($autoload as $prefix => $directory) {
        if (str_starts_with($class, $prefix)) {
            $path = $directory . str_replace('\\', '/', substr($class, strlen($prefix))) . '.php';
            if (is_file($path)) { require $path; return; }
        }
    }
});

use App\Flysystem\AbstractFilesystem;
use App\Flysystem\Attributes\FileAttributes;
use League\Flysystem\DirectoryListing;
use League\Flysystem\UnableToListContents;
use League\Flysystem\UnableToRetrieveMetadata;
use StorageTest\Fixture;

final class FaultFilesystem extends AbstractFilesystem
{
    public string $fault = 'midstream';
    public function isLocal(): bool { return true; }
    public function getLocalPath(string $path): string { return $path; }
    public function withLocalFile(string $path, callable $function): mixed { return $function($path); }
    public function upload(string $localPath, string $to): void { throw new LogicException('Not used'); }
    public function download(string $from, string $localPath): void { throw new LogicException('Not used'); }
    public function directoryExists(string $path): bool { return false; }
    public function listContents(string $location, bool $deep = false): DirectoryListing {
        if ($this->fault === 'covers' && $location !== '.covers') { return parent::listContents($location, $deep); }
        return new DirectoryListing((function () {
            if ($this->fault === 'metadata') {
                yield new FileAttributes('music/a.mp3', fn() => throw UnableToRetrieveMetadata::fileSize('music/a.mp3'));
                yield new FileAttributes('music/b.mp3', 4, lastModified: 1);
                return;
            }
            yield new FileAttributes('music/b.mp3', 4, lastModified: 1);
            throw UnableToListContents::atLocation('/', true, new RuntimeException('simulated lazy enumeration failure'));
        })());
    }
}

function check(bool $condition, string $message): void {
    if (!$condition) { throw new RuntimeException($message); }
}
function directory(string $suffix): string {
    $path = sys_get_temp_dir() . '/azuracast-storage-' . bin2hex(random_bytes(6)) . '-' . $suffix;
    mkdir($path, 0700, true);
    register_shutdown_function(static function () use ($path): void {
        // Only this test-created path is touched; restore permission fixtures first.
        $remove = function (string $target) use (&$remove): void {
            chmod($target, 0700);
            if (is_dir($target)) {
                foreach (scandir($target) as $entry) { if ($entry !== '.' && $entry !== '..') { $remove($target . '/' . $entry); } }
                rmdir($target);
            } else { unlink($target); }
        };
        if (is_dir($path)) { $remove($path); }
    });
    return $path;
}
function populated(Fixture $f, string $root): array {
    $location = $f->location(1, $root);
    $media = $f->catalog->seed($location, 'music/a.mp3');
    $f->catalog->links = [['station' => 1, 'media' => $media->id], ['station' => 2, 'media' => $media->id]];
    return [$location, $media];
}
function preserved(Fixture $f, object $location): void {
    check(count($f->catalog->media) === 1, 'Catalog record was removed');
    check(count($f->catalog->links) === 2, 'Shared playlist links were removed');
    check((string)$location->storageUsed === '777', 'Quota accounting changed during unsafe scan');
    check($f->catalog->writes === 0, 'Unsafe scan persisted changes');
}


$root=directory('nested-underlay');mkdir($root.'/music');mkdir($root.'/other');file_put_contents($root.'/other/b.mp3','bbbb');
$f=new Fixture();[$location]=populated($f,$root);
$f->mediaTask->importMusic($location);preserved($f,$location);
echo "PASS unavailable nested directory with other visible music preserves catalogue\n";

// Deterministic file replacement after enumeration, using actual local stat/read calls.
require getenv('HOME').'/.cache/azuracast-qualification/application/milestone9/baseline/CheckMediaTask.php';
class ChangingFilesystem extends App\Flysystem\AbstractFilesystem {
 public function __construct(private string $root){parent::__construct(new App\Flysystem\Adapter\LocalFilesystemAdapter($root));}
 public function isLocal():bool{return true;}
 public function getLocalPath(string $path):string{return $this->root.'/'.ltrim($path,'/');}
 public function withLocalFile(string $path,callable $fn):mixed{return $fn($this->getLocalPath($path));}
 public function upload(string $from,string $to):void{throw new LogicException('not used');}
 public function download(string $from,string $to):void{throw new LogicException('not used');}
 public function listContents(string $path,bool $deep=false):League\Flysystem\DirectoryListing {
  return new League\Flysystem\DirectoryListing((function()use($path,$deep){yield from parent::listContents($path,$deep);if(trim($path,'/')===''&&$deep){file_put_contents($this->root.'/music/a.mp3','concurrent-change');clearstatcache();}})());
 }
}
foreach(['baseline','current','current-allow-empty'] as $mode){
 $root=directory('race-'.$mode);mkdir($root.'/music');file_put_contents($root.'/music/a.mp3','aaaa');$f=new Fixture();[$location]=populated($f,$root);$f->repository->filesystems[1]=new ChangingFilesystem($root);
 $task=$f->mediaTask;
 if($mode==='baseline'){$task=new App\Sync\Task\AcceptedCheckMediaTask(new App\Entity\Repository\StationMediaRepository($f->catalog),new App\Entity\Repository\UnprocessableMediaRepository(),$f->repository,new Symfony\Component\Messenger\MessageBus(),new StorageTest\Queue());$task->em=$f->catalog;$task->logger=new StorageTest\Logger();}
 $stats=$task->importMusic($location,$mode==='current-allow-empty');
 if($mode==='baseline'){check(is_array($stats),'Baseline changed-observation defect not reproduced');echo "REPRODUCED accepted scan reports complete after concurrent file replacement\n";}
 else{check($stats===null,'Changed scan was accepted');preserved($f,$location);echo "PASS changed media observations retain catalogue, memberships and quota counters\n";}
}

class InsertDuringCoverListing extends App\Flysystem\AbstractFilesystem {
 public function __construct(private string $root,private StorageTest\Catalog $catalog,private App\Entity\StorageLocation $location){parent::__construct(new App\Flysystem\Adapter\LocalFilesystemAdapter($root));}
 public function isLocal():bool{return true;}
 public function getLocalPath(string $path):string{return $this->root.'/'.ltrim($path,'/');}
 public function withLocalFile(string $path,callable $fn):mixed{return $fn($this->getLocalPath($path));}
 public function upload(string $from,string $to):void{throw new LogicException('not used');}
 public function download(string $from,string $to):void{throw new LogicException('not used');}
 public function listContents(string $path,bool $deep=false):League\Flysystem\DirectoryListing {
  if($path==='.covers'&&count($this->catalog->media)===1){file_put_contents($this->root.'/music/new.mp3','new!');$row=$this->catalog->seed($this->location,'music/new.mp3');$this->catalog->links[]=['station'=>1,'media'=>$row->id];$this->catalog->links[]=['station'=>2,'media'=>$row->id];}
  return parent::listContents($path,$deep);
 }
}
$root=directory('late-catalogue-insert');mkdir($root.'/music');file_put_contents($root.'/music/a.mp3','aaaa');$f=new Fixture();[$location]=populated($f,$root);$f->repository->filesystems[1]=new InsertDuringCoverListing($root,$f->catalog,$location);
$stats=$f->mediaTask->importMusic($location);check($stats===null&&count($f->catalog->media)===2&&count($f->catalog->links)===4,'A concurrent new catalogue row was deleted behind the inventory snapshot');echo "PASS concurrent catalogue insert is retained with shared memberships and incomplete status\n";
