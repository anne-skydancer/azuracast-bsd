<?php

declare(strict_types=1);

namespace App\Bootstrap;

use App\Environment;
use App\Service\Acme;
use App\Service\Native\CertificateImport;
use App\Service\Native\Lifecycle;
use App\Service\Native\ProcessIdentity;
use App\Service\Native\Runtime;
use App\Utilities\EnvironmentFile;
use OpenSSLCertificateSigningRequest;
use RuntimeException;
use Throwable;

/** Render the existing native templates under the unprivileged application's data root. */
final readonly class NativeConfiguration
{
    public function __construct(private Environment $environment)
    {
    }

    public static function directory(string $path): void
    {
        self::path($path);
        $ancestor = $path;
        do {
            if (is_link($ancestor)) {
                throw new RuntimeException('Installed data paths cannot traverse symbolic links.');
            }
            $ancestor = dirname($ancestor);
        } while ($ancestor !== '/');
        if (file_exists($path) && !is_dir($path)) {
            throw new RuntimeException('An installed data directory is not a real directory.');
        }
        if (!is_dir($path) && !mkdir($path, 0700, true)) {
            throw new RuntimeException('Cannot create an installed data directory.');
        }
        if (
            fileowner($path) !== (new ProcessIdentity())->getUid() || !is_writable($path)
            || (fileperms($path) & 0022) !== 0
        ) {
            throw new RuntimeException('Installed data must belong to the application service identity.');
        }
    }

    private static function path(string $path): string
    {
        if (
            !preg_match('#^/[A-Za-z0-9_./-]+$#D', $path)
            || preg_match('#(?:^|/)\.\.?(?:/|$)#D', $path)
        ) {
            throw new RuntimeException('A native template path is unsafe or unsupported.');
        }
        return $path;
    }

    public function write(): void
    {
        $environment = $this->environment;
        $parent = self::path($environment->getParentDirectory());
        $base = self::path($environment->getBaseDirectory());
        $settings = $environment->getNativeServicesSettings();
        foreach ($settings as $key => $value) {
            if (is_string($value)) {
                self::path($value);
            }
        }
        $values = Configuration::merge($environment, $environment->toArray(), []);
        if (
            in_array($values['NGINX_BLOCK_BOTS'], [true, 1, '1', 'true'], true)
            && !is_file($parent . '/nginx/conf.d/bot-blocker.conf')
        ) {
            throw new RuntimeException(
                'Bot blocking requires an installed, reviewed native bot-blocker configuration.'
            );
        }
        $internal = $environment->getInternalUri();
        if (
            $internal->getScheme() !== 'http' || $internal->getHost() !== '127.0.0.1'
            || $internal->getPath() !== '' || $internal->getQuery() !== '' || $internal->getUserInfo() !== ''
        ) {
            throw new RuntimeException('Native internal HTTP requires a literal IPv4 loopback endpoint.');
        }
        $internalPort = $internal->getPort() ?? 80;
        $acmeDirectory = is_dir($parent . '/acme') || !is_dir($parent . '/storage/acme')
            ? $parent . '/acme' : $parent . '/storage/acme';
        self::directory($acmeDirectory);
        self::directory($acmeDirectory . '/challenges');
        foreach (
            ['storage', 'storage/uploads', 'storage/sftpgo', 'storage/geoip', 'stations',
            'nginx', 'nginx/conf.d', 'php-fpm', 'centrifugo', 'sftpgo', 'www_tmp', 'www_tmp/sftpgo_temp'] as $directory
        ) {
            self::directory($parent . '/' . $directory);
        }
        foreach (['client', 'fastcgi', 'proxy', 'uwsgi', 'scgi', 'cache'] as $directory) {
            self::directory($environment->getTempDirectory() . '/nginx_' . $directory);
        }
        self::directory($environment->getNativeServiceDirectory());
        $this->certificate();

        $template = $base . '/freebsd/webapp/';
        $nginx = file_get_contents($template . 'nginx.conf');
        if ($nginx === false) {
            throw new RuntimeException('The installed nginx template is missing.');
        }
        $nginx = self::replaceTemplate('/^#.*\n/m', $nginx);
        $systemConfig = self::path($values['NATIVE_NGINX_SYSTEM_CONFIG_DIR'] ?? '/usr/local/etc/nginx');
        // Even nginx -t can chown temp directories to the compiled default (www) when run as root.
        // The normal unprivileged master already runs as this account and ignores the directive.
        [$user, $group] = (new ProcessIdentity())->getAccountNames();
        foreach ([$user, $group] as $name) {
            if (!preg_match('/^[A-Za-z0-9_.-]+$/D', $name)) {
                throw new RuntimeException('Unsupported service account or group name for nginx.');
            }
        }
        $nginx = strtr($nginx, [
            '/usr/local/etc/nginx/mime.types' => $systemConfig . '/mime.types',
            '/usr/local/etc/nginx/fastcgi_params' => $systemConfig . '/fastcgi_params',
            'user azuracast;' => "user $user $group;",
            'worker_rlimit_nofile 65000;' => '',
            'worker_connections 65000;' => 'worker_connections 1024;',
            '/var/azuracast/www/web' => $base . '/web', '/var/azuracast/docs' => $base . '/docs',
            '/var/azuracast/storage/acme' => $acmeDirectory,
            '/var/azuracast/www_tmp' => self::path($environment->getTempDirectory()),
            '/var/azuracast/backups' => self::path($environment->getDefaultBackupDirectory()),
            '/var/azuracast' => $parent,
            '/var/log/azuracast/nginx-error.log' => $parent . '/nginx/error.log',
            '/var/run/nginx.pid' => $parent . '/nginx/nginx.pid',
            '/var/run/php-fpm-internal.sock' => $parent . '/php-fpm/internal.sock',
            '/var/run/php-fpm-www.sock' => $parent . '/php-fpm/www.sock',
            'include fastcgi_params;' => 'include ' . $systemConfig . '/fastcgi_params;',
            'listen 80;' => 'listen ' . $values['AZURACAST_HTTP_PORT'] . ';',
            'listen [::]:80;' => 'listen [::]:' . $values['AZURACAST_HTTP_PORT'] . ';',
            'listen 443 default_server ssl;' => 'listen ' . $values['AZURACAST_HTTPS_PORT'] . ' default_server ssl;',
            'listen [::]:443 default_server ssl;' => 'listen [::]:'
                . $values['AZURACAST_HTTPS_PORT'] . ' default_server ssl;',
            'listen 127.0.0.1:6010;' => 'listen 127.0.0.1:' . $internalPort . ';',
            'listen [::1]:6010;' => '',
            'include /usr/local/etc/nginx/conf.d/*.conf;' => '',
            'include /usr/local/etc/nginx/azuracast.conf.d/*.conf;' => 'include ' . $parent . '/nginx/conf.d/*.conf;',
        ]);
        // Per-station radio/WebDJ fragments use a relative include. Nginx resolves
        // it in this private configuration directory, not the system package directory.
        $proxyParams = file_get_contents($template . 'nginx-proxy_params');
        if ($proxyParams === false) {
            throw new RuntimeException('The installed nginx proxy template is missing.');
        }
        $sftp = json_decode(self::readTemplate($template . 'sftpgo.json'), true, flags: JSON_THROW_ON_ERROR);
        $sftpAssets = self::path($values['NATIVE_SFTPGO_ASSETS_DIR'] ?? '/usr/local/share/sftpgo');
        $sftp['smtp']['templates_path'] = $sftpAssets . '/templates';
        $sftp['httpd']['templates_path'] = $sftpAssets . '/templates';
        $sftp['httpd']['static_files_path'] = $sftpAssets . '/static';
        $sftp['common']['actions']['execute_on'] = ['pre-upload', 'pre-download', 'upload', 'pre-delete', 'rename'];
        $sftp['common']['idle_timeout'] = $values[Environment::SFTP_IDLE_TIMEOUT];
        $sftp['common']['temp_path'] = $parent . '/www_tmp/sftpgo_temp';
        $sftp['common']['actions']['hook'] = (string)$internal . '/api/internal/sftp-event';
        $sftp['sftpd']['bindings'][0]['port'] = $values['AZURACAST_SFTP_PORT'];
        $sftp['sftpd']['host_keys'] = array_map(
            static fn(string $name) => $parent . '/storage/sftpgo/' . $name,
            ['id_rsa', 'id_ecdsa', 'id_ed25519']
        );
        $sftp['data_provider']['users_base_dir'] = $environment->getStationDirectory();
        $sftp['data_provider']['external_auth_hook'] = (string)$internal . '/api/internal/sftp-auth';
        $redis = $environment->getRedisSettings();
        if (!in_array($redis['host'], ['127.0.0.1', 'localhost'], true)) {
            throw new RuntimeException('Native bootstrap requires local Valkey.');
        }
        $centrifugo = self::replaceTemplate(
            '/^#.*\n/m',
            self::readTemplate($template . 'centrifugo-config.toml')
        );
        $centrifugo = strtr($centrifugo, [
            '[http_server]' => "[http_server]\naddress = \"127.0.0.1\"\ninternal_address = \"127.0.0.1\"",
            'redis.address = "127.0.0.1:6379"' => 'redis.address = "127.0.0.1:' . (int)$redis['port'] . '"',
            'redis.db = 0' => 'redis.db = ' . (int)$redis['db']]);
        $fpm = "[global]\nerror_log = $parent/php-fpm/error.log\npid = $parent/php-fpm/php-fpm.pid\ndaemonize = no\n";
        foreach (['www', 'internal'] as $pool) {
            $content = self::replaceTemplate(
                '/^(?:;.*|(?:user|group|listen.owner|listen.group) = .*)\n/m',
                self::readTemplate($template . 'php-fpm.d/' . $pool . '.conf')
            );
            $content = strtr($content, [
                '/var/run/php-fpm-' . $pool . '.sock' => $parent . '/php-fpm/' . $pool . '.sock',
                '/var/log/azuracast/php-errors.log' => $parent . '/php-fpm/php-errors.log']);
            $fpm .= "\n" . $content;
        }
        $files = [$settings['nginx_config'] => $nginx,
            dirname($settings['nginx_config']) . '/proxy_params' => $proxyParams,
            $settings['fpm_config'] => $fpm,
            $settings['sftpgo_config_dir'] . '/sftpgo.json'
                => json_encode($sftp, JSON_THROW_ON_ERROR | JSON_PRETTY_PRINT) . "\n",
            $settings['centrifugo_config'] => $centrifugo];
        $old = [];
        try {
            foreach ($files as $path => $content) {
                self::directory(dirname($path));
                $old[$path] = is_file($path) ? self::readTemplate($path) : null;
                EnvironmentFile::replace($path, $content, true);
            }
            $runtime = new Runtime($environment, new Lifecycle($environment, static function (): never {
                throw new RuntimeException('Native lifecycle required.');
            }));
            $runtime->validate('php-fpm');
            $runtime->validate('nginx');
        } catch (Throwable $error) {
            foreach ($old as $path => $content) {
                if ($content === null) {
                    unlink($path);
                } else {
                    EnvironmentFile::replace($path, $content);
                }
            }
            throw $error;
        }
    }

    private static function readTemplate(string $path): string
    {
        $contents = file_get_contents($path);
        if ($contents === false) {
            throw new RuntimeException('Required configuration or certificate material could not be read.');
        }
        return $contents;
    }

    private static function replaceTemplate(string $pattern, string $contents): string
    {
        $result = preg_replace($pattern, '', $contents);
        if ($result === null) {
            throw new RuntimeException('Configuration or certificate processing failed.');
        }
        return $result;
    }

    private function certificate(): void
    {
        Environment::setInstance($this->environment);
        CertificateImport::withLock(Acme::getAcmeDirectory(), fn() => $this->certificateUnlocked());
    }

    private function certificateUnlocked(): void
    {
        Environment::setInstance($this->environment);
        [$certificate, $key] = Acme::getCertificatePaths();
        if (is_link(Acme::getCombinedPemPath())) {
            throw new RuntimeException('The combined private certificate file must not be a symbolic link.');
        }
        $settings = $this->environment->toArray();
        $sourceCertificate = $settings['NATIVE_TLS_CERTIFICATE'] ?? '';
        $sourceKey = $settings['NATIVE_TLS_PRIVATE_KEY'] ?? '';
        if ((!is_file($certificate) || !is_file($key)) && ($sourceCertificate !== '' || $sourceKey !== '')) {
            if (
                !is_string($sourceCertificate) || !is_string($sourceKey)
                || !str_starts_with($sourceCertificate, '/') || !str_starts_with($sourceKey, '/')
            ) {
                throw new RuntimeException('Supply both administrator certificate/key paths as readable local files.');
            }
            [$certificatePem, $keyPem] = $this->validateCertificatePair($sourceCertificate, $sourceKey, false);
            foreach ([$certificate => $certificatePem, $key => $keyPem] as $path => $pem) {
                if (is_link($path) || (file_exists($path) && file_get_contents($path) !== $pem)) {
                    throw new RuntimeException('Existing partial TLS material differs; explicit recovery is required.');
                }
            }
            // Matching partial import can resume; existing different material is never overwritten.
            EnvironmentFile::replace($key, $keyPem);
            EnvironmentFile::replace($certificate, $certificatePem);
        }
        if (file_exists($certificate) || file_exists($key) || is_link($certificate) || is_link($key)) {
            if (!is_file($certificate) || !is_file($key)) {
                throw new RuntimeException('Existing TLS material is incomplete; restore it before retrying.');
            }
            $this->validateCertificatePair($certificate, $key);
        } else {
            $private = openssl_pkey_new(['private_key_type' => OPENSSL_KEYTYPE_RSA, 'private_key_bits' => 3072]);
            if ($private === false) {
                throw new RuntimeException('Cannot generate the initial fallback TLS private key.');
            }
            $csr = openssl_csr_new(
                ['commonName' => gethostname() ?: 'localhost'],
                $private,
                ['digest_alg' => 'sha256']
            );
            if (!$csr instanceof OpenSSLCertificateSigningRequest) {
                throw new RuntimeException('Cannot generate the initial fallback TLS certificate request.');
            }
            $cert = openssl_csr_sign($csr, null, $private, 365, ['digest_alg' => 'sha256']);
            if (
                $cert === false || !openssl_pkey_export($private, $privatePem)
                || !openssl_x509_export($cert, $certPem)
            ) {
                throw new RuntimeException('Cannot generate the initial fallback TLS certificate.');
            }
            EnvironmentFile::replace($key, $privatePem);
            EnvironmentFile::replace($certificate, $certPem);
        }
        Acme::writeCombinedPem();
    }

    /** @return array{string, string} */
    private function validateCertificatePair(string $certificate, string $key, bool $installed = true): array
    {
        if (
            !is_readable($certificate) || !is_readable($key) || !is_file($certificate) || !is_file($key)
            || filesize($certificate) > 1048576 || filesize($key) > 1048576
        ) {
            throw new RuntimeException('TLS material is unreadable or the combined PEM is linked.');
        }
        $pem = self::readTemplate($certificate);
        $keyPem = self::readTemplate($key);
        preg_match_all('/-----BEGIN CERTIFICATE-----.*?-----END CERTIFICATE-----/s', $pem, $chain);
        $remainder = self::replaceTemplate('/-----BEGIN CERTIFICATE-----.*?-----END CERTIFICATE-----/s', $pem);
        if ($chain[0] === [] || trim($remainder) !== '') {
            throw new RuntimeException('The supplied certificate chain is not PEM certificate data.');
        }
        foreach ($chain[0] as $index => $part) {
            $parsed = openssl_x509_read($part);
            $info = $parsed === false ? false : openssl_x509_parse($parsed);
            if ($info === false || $info['validTo_time_t'] <= time() || $info['validFrom_time_t'] > time()) {
                throw new RuntimeException('The supplied certificate chain contains an invalid certificate.');
            }
            if ($index > 0) {
                $issuer = openssl_pkey_get_public($part);
                if (
                    $issuer === false || openssl_x509_verify($chain[0][$index - 1], $issuer) !== 1
                    || !str_contains($info['extensions']['basicConstraints'] ?? '', 'CA:TRUE')
                ) {
                    throw new RuntimeException('The supplied certificate chain has an unsuitable issuer.');
                }
            }
        }
        $cert = openssl_x509_read($pem);
        $private = openssl_pkey_get_private($keyPem);
        if (
            $cert === false || $private === false || !openssl_x509_check_private_key($cert, $private)
            || ($installed && ((fileperms($key) & 0077) !== 0
                || fileowner($key) !== (new ProcessIdentity())->getUid()))
            || (!$installed && ((fileperms($key) & 0037) !== 0
                || !in_array(fileowner($key), [0, (new ProcessIdentity())->getUid()], true)))
        ) {
            throw new RuntimeException('Existing TLS material is invalid or its key is not private.');
        }
        return [$pem, $keyPem];
    }
}
