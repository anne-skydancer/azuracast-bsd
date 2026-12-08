<?php
declare(strict_types=1);
$loader=require $argv[1];$repo=dirname(__DIR__,2);$loader->setPsr4('App\\',$repo.'/backend/src/');
Gettext\TranslatorFunctions::register(new Gettext\Translator());
$config=new App\Entity\StationBackendConfiguration(['audio_processing_method'=>'stereo_tool','stereo_tool_license_key'=>'legacy-secret','stereo_tool_configuration_path'=>'old.sts']);
if($config->getAudioProcessingMethodEnum()!==App\Radio\Enums\AudioProcessingMethods::None)throw new RuntimeException('Obsolete processor did not map to bypass');
$raw=$config->toArray(true);
if(array_key_exists('stereo_tool_license_key',$raw) || array_key_exists('stereo_tool_configuration_path',$raw))throw new RuntimeException('Removed secrets/settings survive raw serialization');
if(array_map(fn($v)=>$v->value,App\Radio\Enums\AudioProcessingMethods::cases())!==['none','nrj'])throw new RuntimeException('Unexpected processor exposed');
$config->audio_processing_method='nrj';
if($config->getAudioProcessingMethodEnum()!==App\Radio\Enums\AudioProcessingMethods::Nrj)throw new RuntimeException('Native processor no longer selectable');
$request=(new ReflectionClass(App\Http\ServerRequest::class))->newInstanceWithoutConstructor();
$props=(new App\VueComponent\StationFormComponent())->getProps($request);
if(property_exists($props,'isStereoToolInstalled'))throw new RuntimeException('Removed feature is advertised');
if(class_exists(App\Radio\StereoTool::class))throw new RuntimeException('Removed binary integration remains loadable');
echo "PASS: legacy settings bypass safely, secrets removed, native options preserved, station form independent of proprietary binary.\n";
