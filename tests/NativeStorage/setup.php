<?php
declare(strict_types=1);
if(getenv('M9_S3_PORT')) {
 $source=file_get_contents(dirname(__DIR__).'/ApplicationLifecycle/setup.php');
 $source=str_replace("require __DIR__.'/common.php';","require dirname(__DIR__).'/ApplicationLifecycle/common.php';",$source);
 $injection=<<<'PHP'
$config->initializeConfiguration($station);
if($name==='a') {
 $remote=new App\Entity\StorageLocation(App\Entity\Enums\StorageLocationTypes::StationMedia,App\Entity\Enums\StorageLocationAdapters::S3);
 $remote->path=$station->media_storage_location->path;$remote->s3Bucket='fixture';$remote->s3Region='us-east-1';$remote->s3Endpoint='http://127.0.0.1:'.getenv('M9_S3_PORT');$remote->s3UsePathStyle=true;$remote->s3CredentialKey='qualification';$remote->s3CredentialSecret='qualification';$em->persist($remote);$station->media_storage_location=$remote;
}
$station->backend_type
PHP;
 $source=str_replace('$config->initializeConfiguration($station);$station->backend_type',$injection,$source);
 eval(substr($source,5));
} else {require dirname(__DIR__).'/ApplicationLifecycle/setup.php';}

if(in_array(getenv('M9_STORAGE_CASE'),['mounts','mount_recovery'],true)) {
 $base=getenv('HOME').'/.cache/azuracast-qualification/application/milestone9/mount-fixtures';
 $a=$em->find(App\Entity\Station::class,$manifest['a']['station_id']);$location=$a->media_storage_location;
 foreach($manifest['a']['media'] as $index=>$info){$media=$em->find(App\Entity\StationMedia::class,$info['media_id']);$name=$media->path;
  $relative=$index===0?$name:'nested/'.$name;$destination=$index===0?$base.'/catalog/'.$name:$base.'/source/'.$name;
  copy($location->path.'/'.$name,$destination);$media->path=$relative;$em->persist($media);
 }
 $location->path=$base.'/catalog';$location->requiredMounts='nested';$em->persist($location);$em->flush();
 $manifest['a']['media_dir']=$location->path;$manifest['m9_mount_base']=$base;
 file_put_contents($run.'/fixture-private.json',json_encode($manifest,JSON_PRETTY_PRINT));
}
