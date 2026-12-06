<?php
declare(strict_types=1);
[$script,$source,$run]=$argv;
$loader=require $source.'/vendor/autoload.php';
$loader->addPsr4('App\\',$source.'/backend/src/',true);
Gettext\TranslatorFunctions::register(new Gettext\Translator());
putenv('POSTGRES_HOST='.$run.'/absent-socket');
putenv('POSTGRES_PORT=15432');putenv('POSTGRES_DB=not_connected');
putenv('POSTGRES_USER=not_connected');putenv('POSTGRES_PASSWORD=');
$environment=App\AppFactory::buildEnvironment([
    App\Environment::APP_ENV=>'development',App\Environment::ENABLE_REDIS=>false,
    App\Environment::TEMP_DIR=>$run.'/temp',App\Environment::UPLOADS_DIR=>$run.'/uploads',
    'AZURACAST_DATA_DIR'=>$run.'/data',
]);
$builder=App\AppFactory::createContainerBuilder($environment);
$di=App\AppFactory::buildContainer($builder);
$app=App\AppFactory::buildAppFromContainer($di);
$em=$di->get(App\Doctrine\ReloadableEntityManagerInterface::class);
$metadata=$em->getMetadataFactory()->getAllMetadata();
$console=$di->get(App\Console\Application::class);
foreach (['azuracast:setup','azuracast:setup:migrate','migrations:migrate'] as $name) {
    if (!$console->has($name)) {throw new RuntimeException('Command missing: '.$name);}
}
if ($em->getConnection()->isConnected()) {throw new RuntimeException('Unexpected database connection.');}
echo json_encode(['container'=>true,'application'=>true,'mappings'=>count($metadata),
    'setup_migration_commands_registered'=>true,'database_connected'=>false],JSON_THROW_ON_ERROR).PHP_EOL;
