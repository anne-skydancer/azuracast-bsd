<?php
declare(strict_types=1);
require dirname(__DIR__).'/ApplicationLifecycle/setup.php';
$station=$em->find(App\Entity\Station::class,$manifest['a']['station_id']);
$station->enable_public_api=false;$station->enable_streamers=true;
$manifest['security']=[];
foreach (['profile'=>[App\Enums\StationPermissions::View,App\Enums\StationPermissions::Profile], 'mount'=>[App\Enums\StationPermissions::View,App\Enums\StationPermissions::MountPoints], 'podcast'=>[App\Enums\StationPermissions::View,App\Enums\StationPermissions::Podcasts], 'media'=>[App\Enums\StationPermissions::View,App\Enums\StationPermissions::Media], 'streamer'=>[App\Enums\StationPermissions::View,App\Enums\StationPermissions::Streamers], 'view'=>[App\Enums\StationPermissions::View]] as $name=>$permissions) {
 $user=new App\Entity\User();$user->email=$name.'@security.invalid';$user->auth_password=bin2hex(random_bytes(24));$role=new App\Entity\Role();$role->name='Security '.$name;$em->persist($role);$user->roles->add($role);$em->persist($user);
 foreach($permissions as $permission)$em->persist(new App\Entity\RolePermission($role,$station,$permission));
 $token=App\Security\SplitToken::generate();$em->persist(new App\Entity\ApiKey($user,$token,'private security qualification'));$manifest['security'][$name]=(string)$token;
}
$shared=$em->find(App\Entity\Station::class,$manifest['c']['station_id']);$shared->podcasts_storage_location=$station->podcasts_storage_location;$em->persist($shared);
$em->persist($station);$em->flush();$manifest['security']['mount_id']=$station->mounts->first()->id;
file_put_contents($run.'/fixture-private.json',json_encode($manifest,JSON_PRETTY_PRINT|JSON_UNESCAPED_SLASHES));
require __DIR__.'/probes.php';

require __DIR__.'/more_probes.php';

require __DIR__.'/recovery_probes.php';

require __DIR__.'/cover_probes.php';
