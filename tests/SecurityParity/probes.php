<?php
declare(strict_types=1);
$checks=[];
function probe(string $name,bool $passed):void {global $checks;$checks[$name]=['passed'=>$passed];}
$generic=$di->get(App\Webhook\Connector\Generic::class);
$filter=new ReflectionMethod($generic,'getValidUrl');
foreach(['http://127.0.0.1/','http://[::1]/','http://169.254.169.254/','http://localhost/','http://10.2.3.4/'] as $i=>$url)probe('webhook_internal_'.$i,null===$filter->invoke($generic,$url));
$station=$em->find(App\Entity\Station::class,$manifest['a']['station_id']);
$remote=new App\Entity\StationRemote($station);$remote->source_password='M6-RELAY-CANARY';$station->remotes->add($remote);probe('relay_secret_redacted',in_array('M6-RELAY-CANARY',$station->getFilteredPasswords(),true));$station->remotes->removeElement($remote);
$old=$station->timezone;$station->timezone="UTC\"\n[program:UNAUTHORIZED]";$errors=$di->get(Symfony\Component\Validator\Validator\ValidatorInterface::class)->validate($station);probe('invalid_timezone_rejected',count($errors)>0);$station->timezone=$old;
$method=new ReflectionMethod(App\Radio\Configuration::class,'buildEnvironment');$blocked=false;try{$method->invoke(null,['TZ'=>"UTC\"\n[program:UNAUTHORIZED]"]);}catch(Throwable){$blocked=true;}probe('supervisor_environment_rejected',$blocked);
$playlist=$em->find(App\Entity\StationPlaylist::class,$manifest['a']['playlist_id']);$original=$playlist->remote_url;$type=$playlist->remote_type;$playlist->remote_type=App\Entity\Enums\PlaylistRemoteTypes::Playlist;$playlist->remote_url=$run.'/local-playlist-canary.txt';file_put_contents($playlist->remote_url,"file:///M6-PRIVATE-CANARY\n");$blocked=false;try{$result=(new ReflectionMethod(App\Radio\AutoDJ\QueueBuilder::class,'getMediaFromRemoteUrl'))->invoke($di->get(App\Radio\AutoDJ\QueueBuilder::class),$playlist);$blocked=$result===null;}catch(Throwable){$blocked=true;}probe('remote_playlist_local_read_denied',$blocked);$playlist->remote_url=$original;$playlist->remote_type=$type;
$request=(new App\Http\HttpFactory())->createServerRequest('GET','http://safe.invalid/',['REMOTE_ADDR'=>'203.0.113.1'])->withHeader('X-Forwarded-Host','attacker.invalid');
$handler=new class implements Psr\Http\Server\RequestHandlerInterface {public string $host='';public function handle(Psr\Http\Message\ServerRequestInterface $request):Psr\Http\Message\ResponseInterface{$this->host=$request->getUri()->getHost();return new GuzzleHttp\Psr7\Response();}};
(new App\Middleware\ApplyXForwarded(new App\Environment([])))($request,$handler);probe('untrusted_forwarded_host_ignored',$handler->host==='safe.invalid');
$settingsRepo=$di->get(App\Entity\Repository\SettingsRepository::class);
if (property_exists(App\Entity\Settings::class,'filter_local_user_urls')) {
    $settings=$settingsRepo->readSettings();$settings->filter_local_user_urls=false;$settingsRepo->writeSettings($settings);
    probe('administrator_private_destinations_supported',$filter->invoke($generic,'http://127.0.0.1/')==='http://127.0.0.1');
    $settings->filter_local_user_urls=true;$settingsRepo->writeSettings($settings);
}
file_put_contents($run.'/direct-security-results.json',json_encode($checks,JSON_PRETTY_PRINT));


