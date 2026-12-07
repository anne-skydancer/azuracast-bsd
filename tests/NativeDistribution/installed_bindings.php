<?php
declare(strict_types=1);

$loader = require $argv[1];
$loader->addPsr4('App\\', dirname(__DIR__, 2) . '/backend/src/', true);
Gettext\TranslatorFunctions::register(new Gettext\Translator());
$root = $argv[2];
if (file_exists($root)) { throw new RuntimeException('Use a new private fixture root.'); }
mkdir($root, 0700, true);
$checks = [];
$cronData = $root . '/cron-data';
mkdir($cronData, 0700);
$cron = new Symfony\Component\Process\Process([$argv[3] . '/bin/php',
    dirname(__DIR__, 2) . '/backend/bin/azuractl', 'schedule'], null, [
        'COMPOSER_VENDOR_DIR' => dirname($argv[1]), 'AZURACAST_DATA_DIR' => $cronData,
        'AZURACAST_ENV_FILE' => $cronData . '/config/application.env', 'APPLICATION_ENV' => 'production', 'LANG' => 'en_US',
    ]);
$cron->mustRun();
check('installed_cron_before_bootstrap_is_read_only', array_diff(scandir($cronData), ['.', '..']) === []
    && (json_decode($cron->getOutput(), true)['phase'] ?? '') === 'bootstrap_incomplete');
$admin = new Symfony\Component\Process\Process(['/bin/sh',
    dirname(__DIR__, 2) . '/freebsd/distribution/azuracast-bootstrap.sh', '--defaults']);
$admin->run();
check('administrator_preparation_is_denied_to_the_application_identity', $admin->getExitCode() === 77);
$helper = new Symfony\Component\Process\Process([$argv[3] . '/bin/php',
    dirname(__DIR__, 2) . '/freebsd/distribution/postgresql-provision.php', '0', '/var/db/postgres/azuracast-socket', '5432']);
$helper->run();
check('postgres_helper_rejects_an_invalid_identity_before_any_connection', $helper->getExitCode() === 1);

function check(string $name, bool $result): void {
    global $checks;
    $checks[$name] = $result;
    echo ($result ? 'PASS ' : 'FAIL ') . $name . PHP_EOL;
    if (!$result) { throw new RuntimeException($name); }
}
function denied(callable $run): bool {
    try { $run(); return false; } catch (RuntimeException) { return true; }
}
$profile = $argv[3];
$systemConfig = $root . '/system-nginx';
mkdir($systemConfig, 0700);
foreach (['mime.types', 'fastcgi_params'] as $name) {
    copy($profile . '/runtime/usr/local/etc/nginx/' . $name . '-dist', $systemConfig . '/' . $name);
}
$environment = new App\Environment([
    'APPLICATION_ENV' => 'production', 'LANG' => 'en_US',
    'AZURACAST_DATA_DIR' => $root . '/data', 'AZURACAST_ENV_FILE' => $root . '/data/config/application.env',
    'NATIVE_NGINX_SYSTEM_CONFIG_DIR' => $systemConfig,
    'NATIVE_NGINX_BINARY' => $profile . '/runtime/usr/local/sbin/nginx',
    'NATIVE_FPM_BINARY' => $profile . '/runtime/usr/local/sbin/php-fpm',
    'AZURACAST_HTTP_PORT' => 18080, 'AZURACAST_HTTPS_PORT' => 18443,
    'NATIVE_DAEMON_LAUNCHER' => $argv[4],
]);
$installation = new App\Bootstrap\Installation($root . '/data', $environment->getEnvironmentFilePath(), $root . '/pg');
$ops = new class implements App\Bootstrap\Operations {
    public function database(): void { throw new App\Bootstrap\AdministratorPreparationRequired(); }
    public function schema(): void { throw new RuntimeException('Unexpected schema mutation'); }
    public function services(): void { throw new RuntimeException('Unexpected service activation'); }
    public function readiness(): array { throw new RuntimeException('Unexpected readiness'); }
};
try { (new App\Bootstrap\Bootstrap($environment, $installation, $ops))->run(['AZURACAST_HTTP_PORT' => 18080, 'AZURACAST_HTTPS_PORT' => 18443]); throw new RuntimeException('Unexpected success'); }
catch (App\Bootstrap\AdministratorPreparationRequired $error) {
    check('fixed_administrator_handoff_preserves_incomplete_state', $installation->inspect()['kind'] === 'incomplete'
        && $installation->inspect()['progress']['failed_stage'] === 'database');
}
$values = App\Utilities\EnvironmentFile::read($environment->getEnvironmentFilePath());
$password = $values['POSTGRES_PASSWORD'];
try { (new App\Bootstrap\Bootstrap($environment, $installation, $ops))->run(); }
catch (App\Bootstrap\AdministratorPreparationRequired) { }
check('repeated_handoff_keeps_the_same_database_password',
    App\Utilities\EnvironmentFile::read($environment->getEnvironmentFilePath())['POSTGRES_PASSWORD'] === $password);
$environment = new App\Environment($environment->toArray());
check('installed_backup_location_uses_selected_data_root', $environment->getDefaultBackupDirectory() === $root . '/data/backups');
$legacy = new App\Environment(['APPLICATION_ENV' => 'production', 'LANG' => 'en_US']);
check('accepted_legacy_backup_location_unchanged', $legacy->getDefaultBackupDirectory() === '/var/azuracast/backups');
$ports = new App\Environment(['APPLICATION_ENV' => 'production', 'LANG' => 'C.UTF-8',
    'AZURACAST_HTTP_PORT' => '9080', 'AZURACAST_HTTPS_PORT' => '9443']);
$merged = App\Bootstrap\Configuration::merge($ports, [], []);
check('unattended_port_inputs_are_validated_and_login_locale_is_not_a_questionnaire_answer',
    $merged['AZURACAST_HTTP_PORT'] === 9080 && $merged['AZURACAST_HTTPS_PORT'] === 9443 && $merged['LANG'] === 'en_US');
check('existing_saved_ports_take_precedence_over_outer_environment',
    App\Bootstrap\Configuration::merge($ports, ['AZURACAST_HTTP_PORT' => '9081'], [])['AZURACAST_HTTP_PORT'] === 9081);
foreach ([5432, 6010, 6020, 6025, 6379] as $port) {
    try { App\Bootstrap\Configuration::merge($ports, [], ['AZURACAST_HTTP_PORT' => $port]); $blocked = false; }
    catch (InvalidArgumentException) { $blocked = true; }
    check('denied_public_listener_on_internal_port_' . $port, $blocked);
}

$backups = $environment->getDefaultBackupDirectory();
App\Bootstrap\NativeConfiguration::directory($backups);
file_put_contents($backups . '/pre_migration_db.sql', 'retained previous recovery data');
$probe = new class('migration-backup-probe') extends App\Console\Command\AbstractDatabaseCommand {
    public function probe(): void {
        $this->saveOrRestoreDatabase(new Symfony\Component\Console\Style\SymfonyStyle(
            new Symfony\Component\Console\Input\ArrayInput([]),
            new Symfony\Component\Console\Output\NullOutput()
        ));
    }
};
$probe->setEnvironment($environment);
check('installed_retry_never_silently_restores_a_leftover_migration_dump', denied(fn() => $probe->probe())
    && file_get_contents($backups . '/pre_migration_db.sql') === 'retained previous recovery data');
$writer = new App\Bootstrap\NativeConfiguration($environment);
$writer->write();
check('real_nginx_and_fpm_accept_the_rendered_configuration', is_file($root . '/data/nginx/nginx.conf')
    && is_file($root . '/data/php-fpm/php-fpm.conf'));
$paths = [$root . '/data/acme/ssl.crt', $root . '/data/acme/ssl.key', $root . '/data/acme/ssl_combined.pem'];
$hashes = array_map(fn($path) => hash_file('sha256', $path), $paths);
$sftp = json_decode(file_get_contents($root . '/data/sftpgo/sftpgo.json'), true, flags: JSON_THROW_ON_ERROR);
check('sftp_retains_application_auth_and_private_persistent_hostkeys',
    $sftp['data_provider']['external_auth_hook'] === 'http://127.0.0.1:6010/api/internal/sftp-auth'
    && $sftp['sftpd']['host_keys'][0] === $root . '/data/storage/sftpgo/id_rsa'
    && $sftp['common']['upload_mode'] === 2);
check('generated_private_keys_and_configuration_are_owner_only',
    (fileperms($paths[1]) & 0777) === 0600
    && (fileperms($root . '/data/sftpgo/sftpgo.json') & 0777) === 0600);
$writer->write();
check('retry_preserves_the_existing_tls_identity', array_map(fn($path) => hash_file('sha256', $path), $paths) === $hashes);
$nginx = file_get_contents($root . '/data/nginx/nginx.conf');
check('external_and_internal_fpm_are_separate_and_only_internal_marks_trusted_requests',
    substr_count($nginx, 'fastcgi_param IS_INTERNAL true;') === 1
    && str_contains($nginx, 'listen 127.0.0.1:6010;')
    && str_contains($nginx, 'listen 18080;') && str_contains($nginx, 'listen 18443 default_server ssl;'));
$centrifugo = file_get_contents($root . '/data/centrifugo/config.toml');
check('centrifugo_administration_binds_loopback', str_contains($centrifugo, 'internal_address = "127.0.0.1"'));
$before = hash_file('sha256', $root . '/data/nginx/nginx.conf');
$bad = new App\Environment([...$environment->toArray(), 'NATIVE_NGINX_SYSTEM_CONFIG_DIR' => $root . '/absent']);
check('configuration_validation_failure_restores_previous_working_files', denied(fn() =>
    (new App\Bootstrap\NativeConfiguration($bad))->write())
    && hash_file('sha256', $root . '/data/nginx/nginx.conf') === $before);
$key = file_get_contents($paths[1]);
file_put_contents($paths[1], 'incomplete key');
check('invalid_existing_tls_is_retained_and_activation_denied', denied(fn() => $writer->write())
    && file_get_contents($paths[1]) === 'incomplete key');
file_put_contents($paths[1], $key);
$cert = file_get_contents($paths[0]);
file_put_contents($paths[0], $cert . "unexpected non-certificate data\n");
check('malformed_supplied_chain_is_preserved_and_denied', denied(fn() => $writer->write())
    && file_get_contents($paths[0]) === $cert . "unexpected non-certificate data\n");
file_put_contents($paths[0], $cert);
rename($root . '/data/acme', $root . '/data/storage/acme');
$writer->write();
check('legacy_certificate_directory_is_preserved_instead_of_shadowed', !file_exists($root . '/data/acme')
    && hash_file('sha256', $root . '/data/storage/acme/ssl.key') === $hashes[1]
    && str_contains(file_get_contents($root . '/data/nginx/nginx.conf'), $root . '/data/storage/acme/ssl.crt'));

symlink($root . '/data/acme', $root . '/linked-directory');
check('linked_directory_is_not_adopted', denied(fn() => App\Bootstrap\NativeConfiguration::directory($root . '/linked-directory/child')));
$provided = $root . '/provided';
mkdir($provided, 0700);
copy($root . '/data/storage/acme/ssl.crt', $provided . '/chain.pem');
copy($root . '/data/storage/acme/ssl.key', $provided . '/private.pem');
chmod($provided . '/private.pem', 0640);
$importEnvironment = new App\Environment([...$environment->toArray(),
    'AZURACAST_DATA_DIR' => $root . '/imported', 'AZURACAST_ENV_FILE' => $root . '/imported/config/application.env',
    'SERVICE_STATE_DIR' => $root . '/imported/service-state',
    'NATIVE_TLS_CERTIFICATE' => $provided . '/chain.pem', 'NATIVE_TLS_PRIVATE_KEY' => $provided . '/private.pem']);
$import = new App\Bootstrap\NativeConfiguration($importEnvironment);
$import->write();
check('administrator_supplied_pair_imports_without_preseeding_persistent_installation_data',
    hash_file('sha256', $root . '/imported/acme/ssl.key') === $hashes[1]
    && (fileperms($root . '/imported/acme/ssl.key') & 0777) === 0600);
unlink($root . '/imported/acme/ssl.crt');
$import->write();
check('matching_interrupted_certificate_import_resumes_without_key_regeneration',
    hash_file('sha256', $root . '/imported/acme/ssl.key') === $hashes[1]
    && hash_file('sha256', $root . '/imported/acme/ssl.crt') === $hashes[0]);
unlink($root . '/imported/acme/ssl.crt');
file_put_contents($root . '/imported/acme/ssl.key', 'different pre-existing partial key');
check('different_preexisting_key_is_not_overwritten_by_import', denied(fn() => $import->write())
    && file_get_contents($root . '/imported/acme/ssl.key') === 'different pre-existing partial key');
chmod($provided . '/private.pem', 0644);
check('world_readable_supplied_private_key_is_denied', denied(fn() => $import->write()));
file_put_contents($root . '/results.json', json_encode($checks, JSON_PRETTY_PRINT | JSON_THROW_ON_ERROR) . "\n");
