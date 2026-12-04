<?php
declare(strict_types=1);
$root = getenv('AZURACAST_PATH') ?: '/var/azuracast/www';
require $root . '/vendor/autoload.php';
$path = $root . '/azuracast.env';
$values = is_file($path) ? Dotenv\Dotenv::parse(file_get_contents($path)) : [];
foreach (array_keys($values) as $key) {
    if (str_starts_with($key, 'MYSQL_')) { unset($values[$key]); }
}
foreach (['POSTGRES_HOST','POSTGRES_PORT','POSTGRES_DB','POSTGRES_USER','POSTGRES_PASSWORD'] as $key) {
    $value = fgets(STDIN);
    if ($value === false) { throw new RuntimeException('Incomplete database settings.'); }
    $values[$key] = rtrim($value, "\r\n");
}
$lines = ['# Native PostgreSQL configuration; restart the application after changes.'];
foreach ($values as $key => $value) {
    $escaped = strtr($value, ["\\" => "\\\\", '"' => '\\"', '$' => '\\$']);
    $lines[] = $key . '="' . $escaped . '"';
}
$content = implode("\n", $lines) . "\n";
if (Dotenv\Dotenv::parse($content) !== $values) { throw new RuntimeException('Environment serialization failed.'); }
umask(0077);
if (file_put_contents($path, $content, LOCK_EX) === false || !chmod($path, 0600)) {
    throw new RuntimeException('Cannot write private database configuration.');
}
echo "PostgreSQL settings saved. Align azuracast_db_host/azuracast_db_port in rc.conf before startup.\n";
