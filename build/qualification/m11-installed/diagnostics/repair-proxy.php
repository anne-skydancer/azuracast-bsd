<?php
declare(strict_types=1);
// One narrowly scoped existing-template repair, under the application UID.
if (gethostname() !== 'azuracast-test.skydancerfamily.net' || (int)trim(shell_exec('/usr/bin/id -u')) !== 1002) {
    throw new RuntimeException('Fixed disposable installed application identity only');
}
require '/usr/local/share/azuracast/vendor/autoload.php';
$target = '/var/db/azuracast/nginx/proxy_params';
$source = '/usr/local/share/azuracast/freebsd/webapp/nginx-proxy_params';
$expected = 'b86d9c4b450dcb4a0d30f7df13b243d14e53e11aca52b5c1fcb1ecba12b67990';
$content = file_get_contents($source);
if ($content === false || hash('sha256', $content) !== $expected) { throw new RuntimeException('Existing proxy template hash differs'); }
App\Bootstrap\NativeConfiguration::directory(dirname($target));
if (is_link($target) || (file_exists($target) && file_get_contents($target) !== $content)) {
    throw new RuntimeException('Unknown existing proxy settings; preserve and stop');
}
App\Utilities\EnvironmentFile::replace($target, $content);
if (hash_file('sha256', $target) !== $expected) { throw new RuntimeException('Proxy template repair differs'); }
echo "Existing proxy template restored; no bootstrap or service action invoked.\n";
