<?php
declare(strict_types=1);
// One-time operation under the existing application identity; no provisioning.
if (gethostname()!=='radio.skydancerfamily.net' || (int)trim(shell_exec('/usr/bin/id -u'))===0) {
    throw new RuntimeException('Existing unprivileged radio application only');
}
require '/usr/local/share/azuracast/vendor/autoload.php';
$env=App\AppFactory::buildEnvironment();
$env->assertEnvironmentFileReady();
$dbIdentity=$env->getDatabaseSettings();
if (($dbIdentity['host']??null)!=='127.0.0.1' || (int)($dbIdentity['port']??0)!==5432
    || ($dbIdentity['user']??null)!=='azuracast' || ($dbIdentity['dbname']??null)!=='azuracast') {
    throw new RuntimeException('Existing dedicated local application database required');
}
$di=App\AppFactory::createApp()->getContainer();
$em=$di->get(App\Doctrine\ReloadableEntityManagerInterface::class);
$repo=$di->get(App\Entity\Repository\SettingsRepository::class);
$settings=$repo->readSettings();
$station=$em->find(App\Entity\Station::class,1);
$mount=$em->find(App\Entity\StationMount::class,1);
if (!$station || $station->short_name!=='radio_skydancer' || !$mount || $mount->station->id!==$station->id || $mount->name!=='/radio.mp3') {
    throw new RuntimeException('Expected existing station and mount differ');
}
$values=App\Utilities\EnvironmentFile::read($env->getEnvironmentFilePath());
$before=['base_url'=>$settings->base_url,'prefer_browser_url'=>$settings->prefer_browser_url,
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
        $settings->base_url=$restore['base_url'];$settings->prefer_browser_url=$restore['prefer_browser_url'];
        $mount->custom_listen_url=$restore['mount_custom_listen_url'];
        if ($restore['trusted_proxy_ips_present']) $values['TRUSTED_PROXY_IPS']=$restore['trusted_proxy_ips'];
        else unset($values['TRUSTED_PROXY_IPS']);
    } else {
        $ips=array_values(array_filter(array_map('trim',explode(',',(string)($values['TRUSTED_PROXY_IPS']??'')))));
        $ips[]='172.31.253.10';$values['TRUSTED_PROXY_IPS']=implode(',',array_unique($ips));
        $settings->base_url='https://radioskydancer.skydancerfamily.net';$settings->prefer_browser_url=false;
        $mount->custom_listen_url='https://radio.skydancerfamily.net/radio.mp3';
    }
    $repo->writeSettings($settings);$em->persist($mount);$em->flush();
    App\Utilities\EnvironmentFile::write($env->getEnvironmentFilePath(),$values);$written=true;$db->commit();
} catch (Throwable $error) {
    if ($db->isTransactionActive())$db->rollBack();
    if ($written)App\Utilities\EnvironmentFile::write($env->getEnvironmentFilePath(),$oldValues);
    throw $error;
}
$after=['base_url'=>$settings->base_url,'prefer_browser_url'=>$settings->prefer_browser_url,
    'mount_custom_listen_url'=>$mount->custom_listen_url,
    'trusted_proxy_ips_present'=>array_key_exists('TRUSTED_PROXY_IPS',$values),
    'trusted_proxy_ips'=>$values['TRUSTED_PROXY_IPS']??null,
    'environment_sha256'=>hash_file('sha256',$env->getEnvironmentFilePath())];
echo json_encode(['status'=>'passed','state'=>$after,'station_id'=>1,'mount_id'=>1,
    'engine_or_icecast_restarted'=>false],JSON_THROW_ON_ERROR).PHP_EOL;
