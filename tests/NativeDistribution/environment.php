<?php
declare(strict_types=1);
$loader=require $argv[1];$loader->addPsr4('App\\',dirname(__DIR__,2).'/backend/src/',true);
$code=$argv[2];$work=$argv[3];$mode=$argv[4];
require $code.'/backend/src/Environment.php';require $code.'/backend/src/AppFactory.php';
$elements=['APPLICATION_ENV'=>'production','AZURACAST_DATA_DIR'=>$work.'/data','AZURACAST_ENV_FILE'=>$work.'/application.env','POSTGRES_PASSWORD'=>'bootstrap-fixture','TEMP_DIR'=>$work.'/temp'];
$env=new App\Environment($elements);$factory=App\AppFactory::buildEnvironment($elements);$report=[];
function record(string$name,bool$passed,mixed$detail=null):void{global$report;$report[$name]=['passed'=>$passed,'detail'=>$detail];}
record('staged_code_is_read_only',!is_writable($code)&&!is_writable($code.'/backend/src'));
record('external_config_selected',($env->toArray()['APP_NAME']??'')==='external-configuration');
record('data_root_is_separate_from_package_code',$env->getParentDirectory()===$work.'/data'&&$env->getStationDirectory()===$work.'/data/stations',['parent'=>$env->getParentDirectory(),'stations'=>$env->getStationDirectory()]);
record('factory_uses_same_selected_file',($factory->toArray()['APP_NAME']??'')==='external-configuration');
record('trusted_lifecycle_state_cannot_be_retargeted_by_file_contents',$env->getNativeServiceDirectory()===$work.'/data/service-state');
record('zero_disables_mandatory_capability_listener',$env->getNativeServicesSettings()['sftpgo_enabled']===false);
record('explicit_empty_database_password_is_preserved',($env->toArray()['POSTGRES_PASSWORD']??null)==='');
$legacyFactory=App\AppFactory::buildEnvironment(['TEMP_DIR'=>$work.'/temp']);record('legacy_zero_listener_setting_is_preserved',$legacyFactory->getNativeServicesSettings()['sftpgo_enabled']===false);
if($mode==='fixed'){
 record('valid_multiline_configuration_is_preserved',($env->toArray()['TEST_MULTILINE']??'')==="first\nsecond");
 record('file_selector_cannot_be_retargeted_by_file_contents',$factory->getEnvironmentFilePath()===$work.'/application.env'&&($factory->toArray()['AZURACAST_ENV_FILE']??null)===$work.'/application.env');
 $legacy=new App\Environment(['TEMP_DIR'=>$work.'/temp']);record('legacy_defaults_remain_compatible',$legacy->getParentDirectory()===dirname($code)&&$legacy->getStationDirectory()===dirname($code).'/stations'&&($legacy->toArray()['APP_NAME']??'')==='package-decoy');
 foreach(['missing','invalid','unreadable']as$name){
  $raw=[...$elements,'AZURACAST_ENV_FILE'=>$work.'/'.$name.'.env'];$e=new App\Environment($raw);record($name.'_configuration_status_is_explicit',$e->getEnvironmentFileStatus()===($name==='missing'?'missing':'invalid'),['status'=>$e->getEnvironmentFileStatus(),'path'=>$e->getEnvironmentFilePath()]);$denied=false;
  try{App\AppFactory::createApp($raw);}catch(Throwable$ex){$denied=$ex instanceof RuntimeException&&$ex->getMessage()==='The selected application configuration is missing or invalid; complete local configuration before startup.';}
  record($name.'_application_rejected_before_container_or_database',$denied);
 }
 $control=$work.'/control';$state=$control.'/service-state';$manager=new App\Service\Native\ProcessManager($state,$argv[5],$argv[6]);
 try{
  $manager->start('installed_contract',['/bin/sleep','60'],dirname(__DIR__,2),restarts:0);
  $cliEnv=['COMPOSER_VENDOR_DIR'=>dirname($argv[1]),'AZURACAST_ENV_FILE'=>$work.'/invalid.env','AZURACAST_DATA_DIR'=>$control,'SERVICE_STATE_DIR'=>false,'TEMP_DIR'=>$work.'/temp'];
  $start=new Symfony\Component\Process\Process([$argv[5],dirname(__DIR__,2).'/backend/bin/azuractl','start','--json'],null,$cliEnv);$start->setTimeout(8);$start->run();record('invalid_configuration_start_rejected_before_dependency_probes',$start->getExitCode()===1&&str_contains($start->getErrorOutput(),'selected application configuration is missing or invalid'));
  $stop=new Symfony\Component\Process\Process([$argv[5],dirname(__DIR__,2).'/backend/bin/azuractl','stop','--json'],null,$cliEnv);$stop->setTimeout(10);$stop->run();record('malformed_config_does_not_prevent_verified_owned_stop',$stop->isSuccessful()&&$manager->status('installed_contract')['phase']==='stopped'&&$manager->status('installed_contract')['processes']===[]);
  $status=new Symfony\Component\Process\Process([$argv[5],dirname(__DIR__,2).'/backend/bin/azuractl','status','--json'],null,$cliEnv);$status->run();record('malformed_config_still_allows_database_independent_status',$status->getExitCode()===3&&json_decode($status->getOutput(),true)!==null);
 }finally{$manager->stop('installed_contract',.5);}
 $relative=false;try{new App\Environment([...$elements,'AZURACAST_DATA_DIR'=>'relative/data']);}catch(RuntimeException){$relative=true;}record('relative_data_root_rejected',$relative);
}
file_put_contents($work.'/environment-results.json',json_encode($report,JSON_PRETTY_PRINT|JSON_UNESCAPED_SLASHES).PHP_EOL);
foreach($report as$name=>$value)echo($value['passed']?'PASS ':'FAIL ').$name.PHP_EOL;
if($mode==='fixed'&&in_array(false,array_column($report,'passed'),true))throw new RuntimeException('Installed configuration contract regression');
if($mode==='before'&&$report['external_config_selected']['passed'])throw new RuntimeException('Expected pre-repair external-file reproduction did not occur');
