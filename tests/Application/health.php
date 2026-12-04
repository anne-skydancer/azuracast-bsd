<?php

declare(strict_types=1);

require $argv[1];
Gettext\TranslatorFunctions::register(new Gettext\Translator());
$app = App\AppFactory::createApp();
$di = $app->getContainer();
$processes = [];
foreach ($di->get(Supervisor\SupervisorInterface::class)->getAllProcesses() as $process) {
    $processes[$process->getName()] = $process->getState()->value;
}
ksort($processes);
if ($processes !== ['nginx'=>20,'php-fpm'=>20,'valkey'=>20]) {
    throw new RuntimeException('Unexpected private Supervisor readiness: '.json_encode($processes));
}
$cache = $di->get(Symfony\Contracts\Cache\CacheInterface::class);
$key = 'm5a_readiness_' . bin2hex(random_bytes(6));
$value = $cache->get($key, static fn() => 'native-private-cache');
if ($value !== 'native-private-cache') { throw new RuntimeException('Application cache readiness failed'); }
$cache->delete($key);
echo json_encode(['supervisor'=>$processes,'application_cache'=>'private Redis adapter']) . PHP_EOL;
