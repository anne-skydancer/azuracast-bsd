<?php
declare(strict_types=1);
$loader=require $argv[1];$repo=dirname(__DIR__,2);$loader->addPsr4('App\\',$repo.'/backend/src/',true);
Gettext\TranslatorFunctions::register(new Gettext\Translator());
if (gethostname()!=='bsdbuild.skydancerfamily.net' || (int)trim(shell_exec('/usr/bin/id -u'))!==1001) {throw new RuntimeException('Ordinary private fixture only');}
$root=$argv[2];if (file_exists($root) || !str_starts_with($root,'/home/anne/.cache/azuracast-qualification/application/milestone11/optional-stereo.')) {throw new RuntimeException('New private test directory required');}
mkdir($root,0700,true);
$environment=new App\Environment(['AZURACAST_DATA_DIR'=>$root,'APPLICATION_ENV'=>'testing','LANG'=>'en_US']);App\Environment::setInstance($environment);
if (($argv[3]??'')==='--expect-regression') {
 try {App\Radio\StereoTool::isInstalled();throw new LogicException('Expected directory failure was absent');}
 catch (InvalidArgumentException $e) {if ($e->getMessage()!=='No existing directories found.')throw $e;echo "PASS reproduced exact optional-component directory exception\n";exit;}
}
if (App\Radio\StereoTool::isInstalled() || App\Radio\StereoTool::getVersion()!==null || App\Radio\StereoTool::isReady(new App\Entity\Station())) {throw new RuntimeException('Absent optional component must be unavailable without failure');}
$request=(new ReflectionClass(App\Http\ServerRequest::class))->newInstanceWithoutConstructor();
$props=(new App\VueComponent\StationFormComponent())->getProps($request);
if ($props->isStereoToolInstalled) {throw new RuntimeException('Absent tool advertised by actual station form');}
mkdir($root.'/servers',0700);mkdir($root.'/servers/stereo_tool',0700);file_put_contents($root.'/servers/stereo_tool/stereo_tool','synthetic marker, never executed');
if (!App\Radio\StereoTool::isInstalled() || App\Radio\StereoTool::getVersion()!=='Legacy CLI') {throw new RuntimeException('Valid legacy installation no longer detected');}
mkdir($root.'/storage',0700);mkdir($root.'/storage/stereo_tool',0700);
if (App\Radio\StereoTool::isInstalled() || App\Radio\StereoTool::getVersion()!==null) {throw new RuntimeException('Preferred empty directory must retain existing precedence');}
mkdir($root.'/storage/geoip',0700);
if (App\Service\IpGeolocator\GeoLite::isAvailable() || App\Service\IpGeolocator\GeoLite::getVersion()!==null) {throw new RuntimeException('Empty optional GeoLite directory must mean unavailable');}
file_put_contents($root.'/storage/stereo_tool/.currentversion','synthetic-version');
if (!App\Radio\StereoTool::isInstalled() || App\Radio\StereoTool::getVersion()!=='synthetic-version (Plugin)') {throw new RuntimeException('Valid plugin no longer detected');}
echo json_encode(['status'=>'passed','absent_tool_is_optional'=>true,'actual_station_form_props_succeed_without_directories'=>true,'legacy_and_plugin_detection_preserved'=>true,'preferred_directory_precedence_preserved'=>true,'processes_databases_installed_state_touched'=>false],JSON_PRETTY_PRINT|JSON_THROW_ON_ERROR).PHP_EOL;
