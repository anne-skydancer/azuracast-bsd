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

if(getenv('M9_STORAGE_CASE')==='nfs') {
 $network=getenv('HOME').'/.cache/azuracast-qualification/application/milestone9/mount-fixtures/network';
 clearstatcache();$resume=getenv('M9_NFS_RESUME_FIXTURE');$previous=null;
 if($resume){$previous=json_decode(file_get_contents($resume),true);if(dirname($previous['m9_network_work'])!==$network||!str_starts_with(basename($previous['m9_network_work']),'nfs-lifecycle-')){throw new RuntimeException('Invalid prior disposable NFS fixture');}$prefix=basename($previous['m9_network_work']);}
 else{if(stat($network)['dev']===stat(dirname($network))['dev']){throw new RuntimeException('Dedicated NFS boundary is absent; refuse underlay writes');}$prefix='nfs-'.basename($run);mkdir($network.'/'.$prefix,0700);mkdir($network.'/'.$prefix.'/media',0700);}
 $a=$em->find(App\Entity\Station::class,$manifest['a']['station_id']);$location=$a->media_storage_location;
 foreach($manifest['a']['media'] as $index=>$info){$media=$em->find(App\Entity\StationMedia::class,$info['media_id']);$original=$location->path.'/'.$media->path;
  if($index===0){$manifest['m9_network_copy_source']=$original;}
  $relative=$prefix.'/media/'.$media->path;
  if($previous){if($info['frequency']!==$previous['a']['media'][$index]['frequency']||$info['sha256']!==$previous['a']['media'][$index]['sha256']){throw new RuntimeException('Resumed fixture source identity differs');}}
  elseif(!copy($original,$network.'/'.$relative)){throw new RuntimeException('NFS fixture copy failed');}
  $media->path=$relative;$em->persist($media);
  $manifest['a']['media'][$index]['network_path']=$network.'/'.$relative;
 }
 $location->path=$network;$location->requiredMounts='.';$em->persist($location);$em->flush();
 if($previous){$manifest['m9_nfs_resume_fixture']=$resume;}
 $manifest['a']['media_dir']=$network;$manifest['m9_network_path']=$network;$manifest['m9_network_work']=$network.'/'.$prefix;
 file_put_contents($run.'/fixture-private.json',json_encode($manifest,JSON_PRETTY_PRINT));
}
