<?php
declare(strict_types=1);

$loader = require $argv[1];
$loader->addPsr4('App\\', dirname(__DIR__, 2) . '/backend/src/', true);
putenv('COMPOSER_VENDOR_DIR=' . dirname($argv[1]));
$environment = new App\Environment(['APPLICATION_ENV' => 'production', 'LANG' => 'en_US',
    'SERVICE_LIFECYCLE_DRIVER' => 'native', 'SERVICE_STATE_DIR' => $argv[2],
    'PHP_CLI_BINARY' => $argv[3], 'NATIVE_DAEMON_LAUNCHER' => $argv[4]]);
$lifecycle = new App\Service\Native\Lifecycle($environment, static function (): never {
    throw new RuntimeException('Native qualification only.');
});
$manager = $lifecycle->manager();
try {
    $manager->start('station_123_frontend', ['/bin/sleep', '60'], dirname(__DIR__, 2), restarts: 0);
    $until = microtime(true) + 5;
    do {
        $before = $manager->status('station_123_frontend');
        if ($before['phase'] === 'alive' && $before['attempts'] === 1) { break; }
        usleep(20000);
    } while (microtime(true) < $until);
    $result = (new App\Service\Native\Runtime($environment, $lifecycle))->reopenLogs();
    usleep(100000);
    $after = $manager->status('station_123_frontend');
    if (isset($result['station_123_frontend']['error']) || $after['phase'] !== 'alive'
        || $before['owner_pid'] !== $after['owner_pid'] || $before['child_pid'] !== $after['child_pid']) {
        throw new RuntimeException('Generic output-log reopening must not reload the station executable.');
    }
    echo "PASS daemon output log reopens without a station reload or process replacement.\n";
} finally {
    $manager->stop('station_123_frontend', 1);
}
