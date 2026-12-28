<?php

declare(strict_types=1);

use App\AppFactory;
use App\Bootstrap\Configuration;
use App\Bootstrap\NativeConfiguration;
use App\Bootstrap\NativeOperations;
use App\Entity\ApiKey;
use App\Entity\Role;
use App\Entity\RolePermission;
use App\Entity\User;
use App\Enums\GlobalPermissions;
use App\Environment;
use App\Http\HttpFactory;
use App\Security\SplitToken;
use App\Service\Native\SftpIdleTimeout;
use Symfony\Component\Process\Process;

// Invoked only by bootstrap_native.py in its private, newly provisioned fixture.
$root = $argv[1];
if (!preg_match('#^/tmp/azm11-app\.[a-z0-9_]+$#D', $root)
    || getenv('AZURACAST_ENV_FILE') !== $root . '/data/config/application.env'
    || getenv('AZURACAST_DATA_DIR') !== $root . '/data'
    || !is_dir($root . '/pgsocket') || file_exists($root . '/data/sftpgo')) {
    throw new RuntimeException('Expected an unused private bootstrap fixture.');
}
require getcwd() . '/vendor/autoload.php';
Gettext\TranslatorFunctions::register(new Gettext\Translator());

function check(bool $ok, string $label): void
{
    if (!$ok) {
        throw new RuntimeException($label);
    }
    echo 'PASS ' . $label . PHP_EOL;
}

$env = AppFactory::buildEnvironment();
Environment::setInstance($env);
check(Configuration::merge($env, [], [Environment::SFTP_IDLE_TIMEOUT => '60'])[Environment::SFTP_IDLE_TIMEOUT] === 60,
    'installation input accepts 60');
putenv('AZURACAST_SFTP_IDLE_TIMEOUT=0');
check(Configuration::merge(AppFactory::buildEnvironment(), [], [])[Environment::SFTP_IDLE_TIMEOUT] === 0,
    'zero survives the process environment');
putenv('AZURACAST_SFTP_IDLE_TIMEOUT');
foreach ([-1, 0.5, '2e1', '', ' 1', true, null, SftpIdleTimeout::MAX_MINUTES + 1] as $bad) {
    try {
        Configuration::merge($env, [], [Environment::SFTP_IDLE_TIMEOUT => $bad]);
        throw new RuntimeException('Accepted an invalid installation value.');
    } catch (InvalidArgumentException) {
    }
}
check(true, 'invalid installation values rejected');
(new NativeOperations($env))->schema();
$writer = new NativeConfiguration($env);
$writer->write();
$config = $root . '/data/sftpgo/sftpgo.json';
$override = dirname($config) . '/env.d/azuracast-idle.env';
$original = hash_file('sha256', $config);
$app = AppFactory::createApp();
$em = $app->getContainer()->get(App\Doctrine\ReloadableEntityManagerInterface::class);
foreach (['editor' => GlobalPermissions::Settings, 'viewer' => GlobalPermissions::View] as $name => $permission) {
    $user = new User();
    $user->email = $name . '@timeout.invalid';
    $user->auth_password = bin2hex(random_bytes(24));
    $role = new Role();
    $role->name = $name;
    $em->persist($role);
    $user->roles->add($role);
    $em->persist($user);
    $em->persist(new RolePermission($role, null, $permission));
    $tokens[$name] = SplitToken::generate();
    $em->persist(new ApiKey($user, $tokens[$name], 'disposable settings test'));
}
$em->flush();
$http = new HttpFactory();
$request = function (?array $body = null, int $status = 200, string $as = 'editor', string $group = 'general')
    use ($http, $tokens): array {
    $req = $http->createServerRequest($body === null ? 'GET' : 'PUT',
        'http://127.0.0.1/api/admin/settings/' . $group, ['REMOTE_ADDR' => '127.0.0.1'])
        ->withHeader('Authorization', 'Bearer ' . $tokens[$as])->withHeader('Accept', 'application/json');
    if ($body !== null) {
        $req = $req->withHeader('Content-Type', 'application/json')
            ->withBody($http->createStream(json_encode($body, JSON_THROW_ON_ERROR)));
    }
    $res = AppFactory::createApp()->handle($req);
    if ($res->getStatusCode() !== $status) {
        throw new RuntimeException($as . ' ' . $req->getMethod() . ' expected ' . $status . ', got ' . $res->getStatusCode());
    }
    return json_decode((string)$res->getBody(), true, flags: JSON_THROW_ON_ERROR);
};
check($request()['sftp_idle_timeout'] === 15 && !file_exists($override), 'default with no override');
$request(['sftp_idle_timeout' => 60], 403, 'viewer');
$request(['sftp_idle_timeout' => 60], 400, 'editor', 'branding');
foreach ([-1, 0.5, '60', false, null, 153722868] as $bad) {
    $request(['sftp_idle_timeout' => $bad], 400);
}
check(!file_exists($override), 'permissions, settings group and invalid values protected');
foreach ([60, 0, 15] as $value) {
    $request(['sftp_idle_timeout' => $value]);
    $request(['instance_name' => 'Timeout fixture']);
    check($request()['sftp_idle_timeout'] === $value && (fileperms($override) & 0777) === 0600
        && hash_file('sha256', $config) === $original, 'private override, unrelated saves and unchanged JSON ' . $value);
    $writer->write();
    check($request()['sftp_idle_timeout'] === $value, 'survives native regeneration ' . $value);

    // Keep every listener inside the fixture. The settings file and its env.d are the application's.
    $settings = $env->getNativeServicesSettings();
    $process = new Process([$settings['sftpgo_binary'], '--config-dir=' . dirname($config), 'serve', '-l', ''],
        dirname($config), ['SFTPGO_SFTPD__BINDINGS__0__ADDRESS' => '127.0.0.1', 'SFTPGO_COMMON__IDLE_TIMEOUT' => false]);
    $process->setTimeout(12);
    try {
        $process->start();
        $seen = $process->waitUntil(
            static fn($kind, $line) => str_contains($line, 'server listener registered, address: 127.0.0.1:')
        );
        $log = $process->getOutput() . $process->getErrorOutput();
        check($seen && $process->isRunning() && preg_match('/IdleTimeout:' . $value . '\b/', $log) === 1,
            'real SFTPGo loaded ' . $value);
    } finally {
        $process->stop(3);
    }
}
