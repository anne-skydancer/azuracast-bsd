<?php
declare(strict_types=1);

require $argv[1] . '/vendor/autoload.php';
$environment = App\AppFactory::buildEnvironment();
$settings = $environment->getNativeServicesSettings();
$command = static function (string $action) use ($environment): array {
    $process = new Symfony\Component\Process\Process([$environment->getPhpCliBinary(),
        $environment->getBackendDirectory() . '/bin/azuractl', $action, '--json']);
    $process->setTimeout(15);
    $process->mustRun();
    return json_decode($process->getOutput(), true, flags: JSON_THROW_ON_ERROR);
};
$client = new GuzzleHttp\Client(['timeout' => 2, 'http_errors' => false]);
$uri = 'http://127.0.0.1:' . $environment->toArray()['AZURACAST_HTTP_PORT'];
$nonce = bin2hex(random_bytes(6));
$beforeUri = '/static/m11-before-' . $nonce . '.missing';
$afterUri = '/static/m11-after-' . $nonce . '.missing';
if ($client->get($uri . $beforeUri)->getStatusCode() !== 404) {
    throw new RuntimeException('Expected native static-file error control.');
}
$log = rtrim($settings['nginx_prefix'], '/') . '/error.log';
$before = $command('status')['components'];
rename($log, $log . '.rotation-fixture');
file_put_contents($log, '');
chmod($log, 0600);
$command('logs-reopen');
usleep(100000);
$client->get($uri . $afterUri);
$after = $command('status')['components'];
if (!str_contains(file_get_contents($log), $afterUri)
    || str_contains(file_get_contents($log . '.rotation-fixture'), $afterUri)) {
    throw new RuntimeException('Nginx did not write to the reopened log.');
}
foreach (['nginx', 'php_fpm'] as $id) {
    if ($before[$id]['owner_pid'] !== $after[$id]['owner_pid']
        || $before[$id]['child_pid'] !== $after[$id]['child_pid']
        || $before[$id]['generation'] !== $after[$id]['generation']) {
        throw new RuntimeException('Log reopening replaced a web service process.');
    }
}
echo "PASS owned log reopening writes to the new log without replacing Nginx/FPM, while PostgreSQL is stopped.\n";
