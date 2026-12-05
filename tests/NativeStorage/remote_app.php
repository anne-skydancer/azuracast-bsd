<?php
declare(strict_types=1);
require dirname(__DIR__).'/ApplicationLifecycle/common.php';
$f=json_decode(file_get_contents($run.'/fixture-private.json'),true);$station=$em->find(App\Entity\Station::class,$f['a']['station_id']);
$remote=new App\Entity\StorageLocation(App\Entity\Enums\StorageLocationTypes::StationMedia,App\Entity\Enums\StorageLocationAdapters::S3);
$remote->path='input';$remote->s3Bucket='fixture';$remote->s3Region='us-east-1';$remote->s3Endpoint=getenv('M9_S3_ENDPOINT');$remote->s3UsePathStyle=true;$remote->s3CredentialKey='qualification';$remote->s3CredentialSecret='qualification';
$adapter=$di->get(App\Entity\Repository\StorageLocationRepository::class)->getAdapter($remote);$adapter->validate();echo 'PASS actual SDK validation of loopback S3 fixture'.PHP_EOL;
// Transient test assignment only; no persisted station configuration or queue injection.
$station->media_storage_location=$remote;
$copy=$di->get(App\Radio\Backend\Command\CopyCommand::class);$complete=$copy->run($station,true,['uri'=>'remote.wav']);
if(!$complete['isTemp']||!is_file($complete['uri'])){throw new RuntimeException('Completed copy callback did not supply a staged file');}
echo 'PASS real copy handler stages complete S3 protocol bytes'.PHP_EOL;
file_put_contents($run.'/s3-fault-mode.txt','short');$failed=false;
try{$copy->run($station,true,['uri'=>'remote.wav']);}catch(Throwable){$failed=true;}
if(!$failed||glob($station->getRadioTempDir().'/.media-staging/*.part')!==[]){throw new RuntimeException('Truncated S3 response was published or left partial bytes');}
echo 'PASS truncated S3 response rejected and partial staging cleaned'.PHP_EOL;
file_put_contents($run.'/s3-fault-mode.txt','normal');$recovered=$copy->run($station,true,['uri'=>'remote.wav']);
if($complete['uri']===$recovered['uri']||hash_file('sha256',$complete['uri'])!==hash_file('sha256',$recovered['uri'])){throw new RuntimeException('Recovery mutated a previous lease');}
echo 'PASS restored S3 copy has independent immutable lease'.PHP_EOL;
file_put_contents($run.'/remote-copy.json',json_encode(['complete'=>$complete,'recovered'=>$recovered,'scope'=>'actual S3 SDK + copy command against controlled loopback HTTP; middleware authorization qualified separately'],JSON_PRETTY_PRINT));
