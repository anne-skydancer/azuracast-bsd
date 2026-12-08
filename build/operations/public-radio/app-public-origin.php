<?php
declare(strict_types=1);
// One-time operation under the existing application identity; no provisioning.
$failureStage='application-context';
try {
if (gethostname()!=='radio.skydancerfamily.net') {
    throw new RuntimeException('Existing unprivileged radio application only');
}
require '/usr/local/share/azuracast/vendor/autoload.php';
$serviceUid=(new App\Service\Native\ProcessIdentity())->getUid();
$env=App\AppFactory::buildEnvironment();
$env->assertEnvironmentFileReady();
$dbIdentity=$env->getDatabaseSettings();
if (($dbIdentity['host']??null)!=='127.0.0.1' || (int)($dbIdentity['port']??0)!==5432
    || ($dbIdentity['user']??null)!=='azuracast' || ($dbIdentity['dbname']??null)!=='azuracast') {
    throw new RuntimeException('Existing dedicated local application database required');
}
if (($argv[1]??'')==='invalidate-routes') {
    $failureStage='derived-route-cache';$path=$env->getTempDirectory().'/app_routes.cache.php';
    if(!str_starts_with($path,$env->getParentDirectory().'/') || is_link(dirname($path)) || is_link($path))throw new RuntimeException('Unsafe derived route-cache path');
    if(file_exists($path)) {
        if(!is_file($path)||fileowner($path)!==$serviceUid||(fileperms($path)&0022)!==0)throw new RuntimeException('Unsafe derived route-cache ownership');
        if(!unlink($path))throw new RuntimeException('Cannot invalidate derived route cache');
    }
    echo json_encode(['status'=>'passed','derived_route_cache_invalidated'=>true],JSON_THROW_ON_ERROR).PHP_EOL;exit;
}
$di=App\AppFactory::createApp()->getContainer();
$em=$di->get(App\Doctrine\ReloadableEntityManagerInterface::class);
$repo=$di->get(App\Entity\Repository\SettingsRepository::class);
$settings=$em->getRepository(App\Entity\Settings::class)->findOneBy([]);
if(!$settings instanceof App\Entity\Settings)throw new RuntimeException('Existing initialized application settings are required');
$station=$em->find(App\Entity\Station::class,1);
$mount=$em->find(App\Entity\StationMount::class,1);
if (!$station || $station->short_name!=='radio_skydancer' || !$mount || $mount->station->id!==$station->id || $mount->name!=='/radio.mp3') {
    throw new RuntimeException('Expected existing station and mount differ');
}
$values=App\Utilities\EnvironmentFile::read($env->getEnvironmentFilePath());
if (($argv[1]??'')==='catalog') {
    $failureStage='catalog-snapshot';$db=$em->getConnection();$db->beginTransaction();
    try {
        $db->executeStatement('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY');
        $tables=[];$mediaIds=[];$mediaTable=null;
        foreach ([App\Entity\Station::class,App\Entity\User::class,App\Entity\StationMedia::class,App\Entity\StationPlaylist::class,App\Entity\StationPlaylistMedia::class] as $class) {
            $meta=$em->getClassMetadata($class);$table=$db->quoteIdentifier($meta->getTableName());
            $columns=$class===App\Entity\StationPlaylistMedia::class ? ['id','playlist_id','media_id','folder_id','weight'] : ['id'];
            $sql='SELECT '.implode(',',array_map($db->quoteIdentifier(...),$columns)).' FROM '.$table.' ORDER BY '.$db->quoteIdentifier('id');
            $rows=$db->fetchAllAssociative($sql);
            if($class===App\Entity\StationMedia::class) {
                $rows=array_map(static fn(array $row):array=>['id'=>(int)$row['id']],$rows);
                $mediaIds=array_column($rows,'id');$mediaTable=$meta->getTableName();
            }
            $tables[$meta->getTableName()]=['count'=>count($rows),'sha256'=>hash('sha256',json_encode($rows,JSON_THROW_ON_ERROR))];
        }
        $db->rollBack();
    } catch (Throwable $e) {if($db->isTransactionActive())$db->rollBack();throw $e;}
    $files=[];
    foreach ([...App\Service\Acme::getCertificatePaths(),...array_map(fn($n)=>'/var/db/azuracast/storage/sftpgo/'.$n,['id_rsa','id_ecdsa','id_ed25519'])] as $file) {
        if(!is_file($file)||!is_readable($file))throw new RuntimeException('Required installed identity material is missing');
        $files[$file]=['sha256'=>hash_file('sha256',$file),'uid'=>fileowner($file),'gid'=>filegroup($file),'mode'=>fileperms($file)&0777];
    }
    unset($values['TRUSTED_PROXY_IPS']);ksort($values);
    $tls=[];foreach(App\Service\Acme::getCertificatePaths()as$file){$tls[$file]=$files[$file];unset($files[$file]);}
    echo json_encode(['catalog'=>$tables,'media_table'=>$mediaTable,'media_ids'=>$mediaIds,'tls_identity_files'=>$tls,'identity_files'=>$files,'other_environment_sha256'=>hash('sha256',json_encode($values,JSON_THROW_ON_ERROR))],JSON_THROW_ON_ERROR).PHP_EOL;exit;
}
$before=['base_url'=>$settings->base_url,'prefer_browser_url'=>$settings->prefer_browser_url,'use_radio_proxy'=>$settings->use_radio_proxy,
    'mount_custom_listen_url'=>$mount->custom_listen_url,
    'trusted_proxy_ips_present'=>array_key_exists('TRUSTED_PROXY_IPS',$values),
    'trusted_proxy_ips'=>$values['TRUSTED_PROXY_IPS']??null,
    'environment_sha256'=>hash_file('sha256',$env->getEnvironmentFilePath())];
$mode=$argv[1]??'';
if ($mode==='capture') { echo json_encode($before,JSON_THROW_ON_ERROR).PHP_EOL;exit; }
$input=json_decode(stream_get_contents(STDIN,16385),true,flags:JSON_THROW_ON_ERROR);
$expected=$mode==='restore' ? ($input['expected']??null) : $input;
$restore=$mode==='restore' ? ($input['restore']??null) : null;
if (!is_array($expected) || array_keys($expected)!==array_keys($before) || $before!==$expected) {
    throw new RuntimeException('Public-origin settings changed after capture');
}
if (!in_array($mode,['apply','restore'],true) || ($mode==='restore' && (!is_array($restore) || array_keys($restore)!==array_keys($before)))) {throw new RuntimeException('Unsupported operation');}
$db=$em->getConnection();$db->beginTransaction();$oldValues=$values;$written=false;
try {
    if ($mode==='restore') {
        $settings->base_url=$restore['base_url'];$settings->prefer_browser_url=$restore['prefer_browser_url'];$settings->use_radio_proxy=$restore['use_radio_proxy'];
        $mount->custom_listen_url=$restore['mount_custom_listen_url'];
        if ($restore['trusted_proxy_ips_present']) $values['TRUSTED_PROXY_IPS']=$restore['trusted_proxy_ips'];
        else unset($values['TRUSTED_PROXY_IPS']);
    } else {
        $ips=array_values(array_filter(array_map('trim',explode(',',(string)($values['TRUSTED_PROXY_IPS']??'')))));
        $ips[]='172.31.253.10';$values['TRUSTED_PROXY_IPS']=implode(',',array_unique($ips));
        $settings->base_url='https://radioskydancer.skydancerfamily.net';$settings->prefer_browser_url=false;$settings->use_radio_proxy=true;
        $mount->custom_listen_url='https://radio.skydancerfamily.net/radio.mp3';
    }
    $repo->writeSettings($settings);$em->persist($mount);$em->flush();
    App\Utilities\EnvironmentFile::write($env->getEnvironmentFilePath(),$values);$written=true;$db->commit();
} catch (Throwable $error) {
    if ($db->isTransactionActive())$db->rollBack();
    if ($written)App\Utilities\EnvironmentFile::write($env->getEnvironmentFilePath(),$oldValues);
    throw $error;
}
$after=['base_url'=>$settings->base_url,'prefer_browser_url'=>$settings->prefer_browser_url,'use_radio_proxy'=>$settings->use_radio_proxy,
    'mount_custom_listen_url'=>$mount->custom_listen_url,
    'trusted_proxy_ips_present'=>array_key_exists('TRUSTED_PROXY_IPS',$values),
    'trusted_proxy_ips'=>$values['TRUSTED_PROXY_IPS']??null,
    'environment_sha256'=>hash_file('sha256',$env->getEnvironmentFilePath())];
echo json_encode(['status'=>'passed','state'=>$after,'station_id'=>1,'mount_id'=>1,
    'engine_or_icecast_restarted'=>false],JSON_THROW_ON_ERROR).PHP_EOL;

} catch (Throwable $e) {
    $capsule=['status'=>'failed','stage'=>$failureStage,'error_class'=>get_class($e)];
    if(method_exists($e,'getSQLState')) {$sqlState=$e->getSQLState();if(is_string($sqlState)&&preg_match('/^[A-Z0-9]{5}$/D',$sqlState))$capsule['sqlstate']=$sqlState;}
    echo json_encode($capsule,JSON_THROW_ON_ERROR).PHP_EOL;exit(1);
}
