<?php
declare(strict_types=1);
$loader=require $argv[1];$loader->addPsr4('App\\',dirname(__DIR__,2).'/backend/src/',true);$report=[];
foreach(['http://127.0.0.1/','http://[::1]/','http://[::ffff:127.0.0.1]/','http://2130706433/','http://0177.0.0.1/','http://localhost/','http://10.1.2.3/','http://169.254.169.254/','file:///etc/passwd','http://user:pass@8.8.8.8/','http://192.0.2.1/'] as $i=>$url){$blocked=false;try{App\Service\ExternalHttp::validate($url);}catch(Throwable){$blocked=true;}$report['blocked_destination_'.$i]=['passed'=>$blocked];}
// Unit transport records request options; it does not represent an actual remote response.
$client=App\Service\ExternalHttp::client(new GuzzleHttp\Client(['timeout'=>10]));$seen=[];$stack=$client->getConfig('handler');$stack->setHandler(static function($request,$options)use(&$seen){$seen[]=['url'=>(string)$request->getUri(),'options'=>$options];return GuzzleHttp\Promise\Create::promiseFor(new GuzzleHttp\Psr7\Response(302,['Location'=>'http://127.0.0.1/private']));});$response=$client->get('https://8.8.8.8/', ['allow_redirects'=>true,'proxy'=>'http://127.0.0.1:9']);$options=$seen[0]['options'];$report['redirect_not_followed']=['passed'=>$response->getStatusCode()===302&&count($seen)===1];$report['dns_pinned_and_proxy_disabled']=['passed'=>$options['curl'][CURLOPT_RESOLVE]===['8.8.8.8:443:8.8.8.8']&&$options['proxy']===''&&$options['curl'][CURLOPT_FOLLOWLOCATION]===false];
// Actual cURL transport against an official, public, read-only source.
$client=App\Service\ExternalHttp::client(new GuzzleHttp\Client(['timeout'=>15,'verify'=>Composer\CaBundle\CaBundle::getSystemCaRootBundlePath()]));$response=$client->get('https://raw.githubusercontent.com/meta/zstd/v1.6.0/lib/zstd.h');$report['actual_public_https_allowed']=['passed'=>$response->getStatusCode()===200&&str_contains((string)$response->getBody(),'ZSTD_VERSION_MAJOR')];
if (isset($argv[3])) {
    $blocked = false;
    try { $client->get($argv[3] . '/denied'); } catch (RuntimeException) { $blocked = true; }
    $report['actual_local_default_denied'] = ['passed' => $blocked];
    $internal = App\Service\ExternalHttp::client(new GuzzleHttp\Client(['timeout' => 3]), static fn() => false);
    $response = $internal->get($argv[3] . '/ok');
    $report['administrator_local_policy_allowed'] = ['passed' => $response->getStatusCode() === 200];
    $response = $internal->get($argv[3] . '/redirect', ['allow_redirects' => true]);
    $report['actual_redirect_not_followed'] = ['passed' => $response->getStatusCode() === 302];
}
file_put_contents($argv[2],json_encode($report,JSON_PRETTY_PRINT|JSON_UNESCAPED_SLASHES).PHP_EOL);foreach($report as $name=>$value){echo ($value['passed']?'PASS ':'FAIL ').$name.PHP_EOL;}if(array_any($report,static fn($r)=>!$r['passed']))exit(1);
