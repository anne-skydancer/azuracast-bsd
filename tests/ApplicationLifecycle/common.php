<?php
declare(strict_types=1);
$loader=require getenv('SLICE_VENDOR_AUTOLOAD');
$loader->addClassMap(json_decode(file_get_contents(getenv('SLICE_RUN_DIR').'/application-classmap.json'),true,flags:JSON_THROW_ON_ERROR));
Gettext\TranslatorFunctions::register(new Gettext\Translator());
$run=getenv('SLICE_RUN_DIR');
$app=App\AppFactory::createApp();
$di=$app->getContainer();
$em=$di->get(App\Doctrine\ReloadableEntityManagerInterface::class);
$db=$em->getConnection();
