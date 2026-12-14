<?php

declare(strict_types=1);

namespace App\Service\Native;

use App\Bootstrap\NativeConfiguration;
use RuntimeException;
use SensitiveParameter;
use Throwable;

/** Application-owned TLS pair generations; no root, shell commands, database or audio control. */
final readonly class CertificateImport
{
    public function __construct(private string $directory, private string $hostname)
    {
        NativeConfiguration::directory($directory);
    }

    public static function withLock(string $directory, callable $operation): mixed
    {
        NativeConfiguration::directory($directory);
        $path = $directory . '/certificate.lock';
        if (is_link($path)) {
            throw new RuntimeException('Unsafe certificate lock.');
        }
        $mask = umask(0077);
        try {
            $lock = fopen($path, 'c+e');
        } finally {
            umask($mask);
        }
        if ($lock === false) {
            throw new RuntimeException('Cannot open certificate lock.');
        }
        try {
            $s = fstat($lock);
            $l = lstat($path);
            if (
                $s === false || $l === false
                || $s['uid'] !== (new ProcessIdentity())->getUid()
                || $s['nlink'] !== 1 || ($s['mode'] & 0077) !== 0
                || ($s['mode'] & 0170000) !== 0100000
                || $s['ino'] !== $l['ino'] || $s['dev'] !== $l['dev']
            ) {
                throw new RuntimeException('Unsafe certificate lock.');
            }
            if (!flock($lock, LOCK_EX | LOCK_NB)) {
                throw new RuntimeException('Another certificate operation is in progress.');
            }
            return $operation();
        } finally {
            fclose($lock);
        }
    }

    public static function validate(
        #[SensitiveParameter] string $chain,
        #[SensitiveParameter] string $key,
        ?string $hostname = null
    ): array {
        if (strlen($chain) > 1048576 || strlen($key) > 65536) {
            throw new RuntimeException('Certificate input exceeds its size limit.');
        }
        preg_match_all('/-----BEGIN CERTIFICATE-----.*?-----END CERTIFICATE-----/s', $chain, $parts);
        $remainder = preg_replace('/-----BEGIN CERTIFICATE-----.*?-----END CERTIFICATE-----/s', '', $chain);
        if ($remainder === null || !$parts[0] || count($parts[0]) > 8 || trim($remainder) !== '') {
            throw new RuntimeException('Supply a PEM certificate chain, leaf first.');
        }
        $previous = null;
        $leaf = null;
        $leafInfo = null;
        $canonical = '';
        foreach ($parts[0] as $part) {
            $cert = @openssl_x509_read($part);
            $info = $cert === false ? false : openssl_x509_parse($cert);
            if ($info === false || $info['validFrom_time_t'] > time() || $info['validTo_time_t'] <= time()) {
                throw new RuntimeException('Certificate is malformed, expired or not yet valid.');
            }
            $publicKey = openssl_pkey_get_public($cert);
            if (
                $previous !== null && ($publicKey === false || @openssl_x509_verify($previous, $publicKey) !== 1
                || !str_contains($info['extensions']['basicConstraints'] ?? '', 'CA:TRUE'))
            ) {
                throw new RuntimeException('Certificate chain signatures or order are invalid.');
            }
            if ($leaf === null) {
                $leaf = $cert;
                $leafInfo = $info;
            }
            openssl_x509_export($cert, $normalized);
            $canonical .= $normalized;
            $previous = $cert;
        }
        $private = @openssl_pkey_get_private($key);
        if (
            $private === false || !openssl_x509_check_private_key($leaf, $private)
            || !openssl_pkey_export($private, $privatePem)
        ) {
            throw new RuntimeException('Supply an unencrypted PEM private key matching the leaf certificate.');
        }
        if ($hostname !== null && !self::covers($leafInfo, $hostname)) {
            throw new RuntimeException('Certificate SAN does not cover the configured server hostname.');
        }
        $usage = $leafInfo['extensions']['extendedKeyUsage'] ?? null;
        if (
            $usage !== null && !str_contains($usage, 'TLS Web Server Authentication')
            && !str_contains($usage, '1.3.6.1.5.5.7.3.1')
            && !str_contains($usage, 'Any Extended Key Usage')
        ) {
            throw new RuntimeException('Certificate is not authorized for TLS server authentication.');
        }
        if (str_contains($leafInfo['extensions']['basicConstraints'] ?? '', 'CA:TRUE')) {
            throw new RuntimeException('A CA certificate cannot be used as the server leaf.');
        }
        return [
            $canonical,
            $privatePem,
            [
                'sha256' => openssl_x509_fingerprint($leaf, 'sha256'),
                'valid_until' => $leafInfo['validTo_time_t'],
                'subject_alt_name' => $leafInfo['extensions']['subjectAltName'] ?? '',
            ],
        ];
    }

    private static function covers(array $certificate, string $hostname): bool
    {
        $hostname = strtolower(rtrim($hostname, '.'));
        foreach (explode(',', $certificate['extensions']['subjectAltName'] ?? '') as $entry) {
            $entry = trim($entry);
            if (
                str_starts_with($entry, 'IP Address:') && filter_var($hostname, FILTER_VALIDATE_IP)
                && @inet_pton(substr($entry, 11)) === @inet_pton($hostname)
            ) {
                return true;
            }
            if (!str_starts_with($entry, 'DNS:')) {
                continue;
            }
            $name = strtolower(rtrim(substr($entry, 4), '.'));
            if ($name === $hostname) {
                return true;
            }
            if (
                str_starts_with($name, '*.') && substr_count($name, '.') === substr_count($hostname, '.')
                && str_ends_with($hostname, substr($name, 1)) && !str_contains(substr($name, 2), '*')
            ) {
                return true;
            }
        }
        return false;
    }

    public static function readInput(string $path, bool $private = false): string
    {
        if (!str_starts_with($path, '/') || is_link($path)) {
            throw new RuntimeException('Supply a regular absolute local PEM file.');
        }
        $file = @fopen($path, 'rbe');
        if ($file === false) {
            throw new RuntimeException('Certificate input is unreadable by the application identity.');
        }
        try {
            $s = fstat($file);
            $l = lstat($path);
            $uid = (new ProcessIdentity())->getUid();
            if (
                $s === false || $l === false
                || ($s['mode'] & 0170000) !== 0100000 || $s['nlink'] !== 1
                || $s['ino'] !== $l['ino'] || $s['dev'] !== $l['dev']
                || $s['size'] > ($private ? 65536 : 1048576)
                || ($private && (($s['mode'] & 0037) !== 0 || !in_array($s['uid'], [0, $uid], true)))
            ) {
                throw new RuntimeException('Unsafe certificate input ownership, type, permissions or size.');
            }
            $value = stream_get_contents($file, ($private ? 65536 : 1048576) + 1);
            if ($value === false || strlen($value) !== $s['size']) {
                throw new RuntimeException('Certificate input changed while reading.');
            }
            return $value;
        } finally {
            fclose($file);
        }
    }

    private function write(string $path, #[SensitiveParameter] string $data): void
    {
        $temporary = $this->directory . '/.certificate-write-' . bin2hex(random_bytes(12));
        $mask = umask(0077);
        try {
            $file = fopen($temporary, 'x+be');
            if ($file === false) {
                throw new RuntimeException('Cannot stage certificate file.');
            }
            try {
                for ($offset = 0; $offset < strlen($data); $offset += $written) {
                    $written = fwrite($file, substr($data, $offset));
                    if (!$written) {
                        throw new RuntimeException('Cannot write certificate file.');
                    }
                }
                fflush($file);
                fsync($file);
            } finally {
                fclose($file);
            }
            chmod($temporary, 0600);
            if (!rename($temporary, $path)) {
                throw new RuntimeException('Cannot commit certificate file.');
            }
        } finally {
            umask($mask);
            if (is_file($temporary)) {
                unlink($temporary);
            }
        }
    }

    private function link(string $target, string $path): void
    {
        $temporary = $this->directory . '/.certificate-link-' . bin2hex(random_bytes(12));
        if (!symlink($target, $temporary)) {
            throw new RuntimeException('Cannot stage certificate reference.');
        }
        if (!rename($temporary, $path)) {
            unlink($temporary);
            throw new RuntimeException('Cannot commit certificate reference.');
        }
    }

    private function generation(#[SensitiveParameter] string $chain, #[SensitiveParameter] string $key): string
    {
        NativeConfiguration::directory($this->directory . '/custom-certificates');
        $name = 'custom-certificates/g' . bin2hex(random_bytes(12));
        NativeConfiguration::directory($this->directory . '/' . $name);
        $this->write($this->directory . '/' . $name . '/ssl.crt', $chain);
        $this->write($this->directory . '/' . $name . '/ssl.key', $key);
        return $name;
    }

    private function reference(string $path): ?string
    {
        if (!file_exists($path) && !is_link($path)) {
            return null;
        }
        $target = is_link($path) ? readlink($path) : false;
        if ($target === false || !preg_match('#^custom-certificates/g[a-f0-9]{24}$#D', $target)) {
            throw new RuntimeException('Unsafe custom certificate reference.');
        }
        NativeConfiguration::directory($this->directory . '/' . $target);
        return $target;
    }

    private function snapshot(string $name): ?array
    {
        $path = $this->directory . '/' . $name;
        if (!file_exists($path) && !is_link($path)) {
            return null;
        }
        $resolved = realpath($path);
        $root = realpath($this->directory) . '/';
        if (
            !$resolved || !str_starts_with($resolved, $root)
            || fileowner($resolved) !== (new ProcessIdentity())->getUid()
            || !is_file($resolved)
            || (fileperms($resolved) & (str_ends_with($name, '.crt') ? 0022 : 0077)) !== 0
            || filesize($resolved) > 2097152
        ) {
            throw new RuntimeException('Unsafe installed certificate material.');
        }
        $link = is_link($path) ? readlink($path) : null;
        $bytes = file_get_contents($resolved);
        if ($link === false || $bytes === false) {
            throw new RuntimeException('Installed certificate material could not be read.');
        }
        return ['link' => $link, 'bytes' => $bytes];
    }

    private function requiredBytes(string $name): string
    {
        $snapshot = $this->snapshot($name);
        if ($snapshot === null) {
            throw new RuntimeException('Required certificate generation is incomplete.');
        }
        return $snapshot['bytes'];
    }

    /** The callback must validate nginx configuration, reload it and observe the expected leaf. */
    public function import(
        #[SensitiveParameter] string $chain,
        #[SensitiveParameter] string $key,
        callable $activate
    ): array {
        [$chain, $key, $info] = self::validate($chain, $key, $this->hostname);
        return self::withLock($this->directory, function () use ($chain, $key, $info, $activate) {
            $names = ['ssl.crt', 'ssl.key', 'ssl_combined.pem'];
            $before = [];
            foreach ($names as $name) {
                $before[$name] = $this->snapshot($name);
            }
            if ($before['ssl.crt'] === null || $before['ssl.key'] === null) {
                throw new RuntimeException('Initialize the existing native TLS pair before importing.');
            }
            $current = $this->reference($this->directory . '/custom-tls-current');
            $previous = $this->reference($this->directory . '/custom-tls-previous');
            $old = $current ?? $this->generation($before['ssl.crt']['bytes'], $before['ssl.key']['bytes']);
            $new = $this->generation($chain, $key);
            try {
                $this->link($old, $this->directory . '/custom-tls-current');
                foreach (['ssl.crt', 'ssl.key'] as $name) {
                    $this->link('custom-tls-current/' . $name, $this->directory . '/' . $name);
                }
                $this->link($new, $this->directory . '/custom-tls-current');
                $this->write($this->directory . '/ssl_combined.pem', rtrim($chain) . "\n" . rtrim($key) . "\n");
                $activate($info['sha256']);
                $this->link($old, $this->directory . '/custom-tls-previous');
            } catch (Throwable) {
                foreach ($before as $name => $item) {
                    $path = $this->directory . '/' . $name;
                    if ($item === null) {
                        if (file_exists($path) || is_link($path)) {
                            unlink($path);
                        }
                    } elseif ($item['link'] !== null) {
                        $this->link($item['link'], $path);
                    } else {
                        $this->write($path, $item['bytes']);
                    }
                }
                foreach (['custom-tls-current' => $current, 'custom-tls-previous' => $previous] as $name => $target) {
                    if ($target === null) {
                        if (is_link($this->directory . '/' . $name)) {
                            unlink($this->directory . '/' . $name);
                        }
                    } else {
                        $this->link($target, $this->directory . '/' . $name);
                    }
                }
                try {
                    $activate(openssl_x509_fingerprint($before['ssl.crt']['bytes'], 'sha256'));
                } catch (Throwable) {
                    throw new RuntimeException(
                        'Certificate activation failed; previous files restored, '
                        . 'but nginx requires administrator recovery.'
                    );
                }
                $this->prune(array_filter([$current, $previous]));
                throw new RuntimeException(
                    'Certificate activation failed; previous certificate restored and reloaded.'
                );
            }
            $cleanupPending = false;
            try {
                $this->prune([$new, $old]);
            } catch (Throwable) {
                $cleanupPending = true;
            }
            return [
                'cleanup_pending' => $cleanupPending,
                'status' => 'passed',
                'certificate' => $info,
                'previous_retained' => true,
                'nginx_reloaded' => true,
                'audio_restarted' => false,
            ];
        });
    }

    public function rollback(callable $activate): array
    {
        return self::withLock($this->directory, function () use ($activate) {
            $previous = $this->reference($this->directory . '/custom-tls-previous');
            $current = $this->reference($this->directory . '/custom-tls-current');
            if ($previous === null || $current === null) {
                throw new RuntimeException('No complete previous certificate generation is available.');
            }
            $chain = $this->requiredBytes($previous . '/ssl.crt');
            $key = $this->requiredBytes($previous . '/ssl.key');
            $this->link($previous, $this->directory . '/custom-tls-current');
            $this->write($this->directory . '/ssl_combined.pem', rtrim($chain) . "\n" . rtrim($key) . "\n");
            try {
                $activate(openssl_x509_fingerprint($chain, 'sha256'));
            } catch (Throwable) {
                $this->link($current, $this->directory . '/custom-tls-current');
                $this->write(
                    $this->directory . '/ssl_combined.pem',
                    rtrim($this->requiredBytes('ssl.crt')) . "\n" . rtrim($this->requiredBytes('ssl.key')) . "\n"
                );
                try {
                    $activate(openssl_x509_fingerprint($this->requiredBytes('ssl.crt'), 'sha256'));
                } catch (Throwable) {
                    throw new RuntimeException(
                        'Previous files restored but certificate rollback requires administrator recovery.'
                    );
                }
                throw new RuntimeException(
                    'Certificate rollback could not be activated; current certificate retained.'
                );
            }
            $this->link($current, $this->directory . '/custom-tls-previous');
            return [
                'status' => 'passed',
                'rolled_back' => true,
                'sha256' => openssl_x509_fingerprint($chain, 'sha256'),
            ];
        });
    }

    private function prune(array $keep): void
    {
        foreach (glob($this->directory . '/custom-certificates/g*') ?: [] as $path) {
            if (
                !preg_match('#/g[a-f0-9]{24}$#D', $path)
                || in_array('custom-certificates/' . basename($path), $keep, true)
            ) {
                continue;
            }
            NativeConfiguration::directory($path);
            $entries = array_values(array_diff(scandir($path), ['.', '..']));
            sort($entries);
            if ($entries !== ['ssl.crt', 'ssl.key']) {
                throw new RuntimeException('Unexpected certificate generation contents; cleanup refused.');
            }
            foreach ($entries as $name) {
                if (
                    is_link($path . '/' . $name) || !is_file($path . '/' . $name)
                    || fileowner($path . '/' . $name) !== (new ProcessIdentity())->getUid()
                ) {
                    throw new RuntimeException('Unsafe certificate generation cleanup.');
                }
            }
            foreach ($entries as $name) {
                unlink($path . '/' . $name);
            }
            rmdir($path);
        }
    }
}
