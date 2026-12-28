<?php
declare(strict_types=1);
// Native unprivileged generated-station nginx regression. No DB/bootstrap/service start.
$loader = require $argv[1];
$repo = dirname(__DIR__, 2);
$loader->addPsr4('App\\', $repo . '/backend/src/', true);
Gettext\TranslatorFunctions::register(new Gettext\Translator());
$root = $argv[2]; $profile = $argv[3];
if (file_exists($root)) { throw new RuntimeException('New private fixture root required'); }
mkdir($root, 0700, true); mkdir($root . '/system', 0700);
foreach (['mime.types', 'fastcgi_params'] as $name) {
    copy($profile . '/runtime/usr/local/etc/nginx/' . $name . '-dist', $root . '/system/' . $name);
}
$environment = new App\Environment([
    'APPLICATION_ENV' => 'production', 'LANG' => 'en_US',
    'AZURACAST_DATA_DIR' => $root . '/data', 'AZURACAST_ENV_FILE' => $root . '/data/config/application.env',
    'NATIVE_NGINX_SYSTEM_CONFIG_DIR' => $root . '/system',
    'NATIVE_NGINX_BINARY' => $profile . '/runtime/usr/local/sbin/nginx',
    'NATIVE_FPM_BINARY' => $profile . '/runtime/usr/local/sbin/php-fpm',
    'AZURACAST_HTTP_PORT' => 18080, 'AZURACAST_HTTPS_PORT' => 18443,
]);
$writer = new App\Bootstrap\NativeConfiguration($environment); $writer->write();
// The FreeBSD package defaults to www during a privileged config test. Preserve the actual service identity.
$user = trim((new Symfony\Component\Process\Process(['/usr/bin/id', '-un']))->mustRun()->getOutput());
$group = trim((new Symfony\Component\Process\Process(['/usr/bin/id', '-gn']))->mustRun()->getOutput());
$rendered = file_get_contents($root . '/data/nginx/nginx.conf');
if (preg_match_all('/^user\s+(.+);$/m', $rendered, $users) !== 1 || $users[1][0] !== "$user $group") {
    throw new RuntimeException('nginx must explicitly bind its temporary paths to the service identity');
}
echo "PASS: nginx names the actual unprivileged user and group\n";

$station = new App\Entity\Station();
$station->name = 'Station proxy fixture'; $station->short_name = 'station_proxy_fixture';
$station->radio_base_dir = $root . '/data/stations/fixture';
mkdir($station->radio_base_dir . '/config', 0700, true);
$station->frontend_type = App\Radio\Enums\FrontendAdapters::Icecast;
$station->frontend_config = ['port' => 18000];
$station->backend_type = App\Radio\Enums\BackendAdapters::StreamEngine;
$station->backend_config = ['dj_port' => 18005];
$event = new App\Event\Nginx\WriteNginxConfiguration($station);
// These two production event handlers do not depend on the blocklist parser.
$configWriter = (new ReflectionClass(App\Nginx\ConfigWriter::class))->newInstanceWithoutConstructor();
$configWriter->writeRadioSection($event); $configWriter->writeWebDjSection($event);
file_put_contents($station->getRadioConfigDir() . '/nginx.conf', $event->buildConfiguration());
$helper = $root . '/data/nginx/proxy_params';
if (file_exists($helper)) { unlink($helper); }
$settings = $environment->getNativeServicesSettings();
$test = new Symfony\Component\Process\Process([
    $settings['nginx_binary'], '-e', $root . '/nginx-diagnostic.log', '-p', $settings['nginx_prefix'],
    '-c', $settings['nginx_config'], '-t',
]);
$test->setTimeout(10); $test->run();
$failure = $test->getOutput() . $test->getErrorOutput();
file_put_contents($root . '/missing-include.log', $failure);
if ($test->isSuccessful() || !str_contains($failure, 'proxy_params') || !str_contains($failure, 'No such file')) {
    throw new RuntimeException('Missing station proxy include was not reproduced');
}
echo "PASS: actual generated station radio/WebDJ configuration reproduces missing proxy_params\n";
// Re-render only PRIVATE configuration. This must restore the existing proxy template.
$writer->write();
if (!is_file($helper) || file_get_contents($helper) !== file_get_contents($repo . '/freebsd/webapp/nginx-proxy_params')) {
    throw new RuntimeException('Native renderer did not supply the exact existing proxy template');
}
$test->run();
if (!$test->isSuccessful()) { throw new RuntimeException($test->getErrorOutput()); }
$before = hash_file('sha256', $helper); $writer->write();
if ($before !== hash_file('sha256', $helper)) { throw new RuntimeException('Proxy template rendering is not repeatable'); }
echo "PASS: native nginx accepts generated radio/WebDJ routes; exact proxy template survives repeat\n";
file_put_contents($root . '/result.json', json_encode([
    'missing_include_reproduced' => true, 'real_generated_station_routes' => true,
    'native_nginx_validation_after_repair' => true, 'repeat_preserved' => true,
    'proxy_template_sha256' => $before, 'scope' => 'private config and native parser only; no service start or DB',
], JSON_PRETTY_PRINT | JSON_THROW_ON_ERROR));
