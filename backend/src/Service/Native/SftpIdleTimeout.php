<?php

declare(strict_types=1);

namespace App\Service\Native;

use App\Bootstrap\NativeConfiguration;
use App\Environment;
use App\Utilities\EnvironmentFile;
use InvalidArgumentException;
use RuntimeException;

/** SFTPGo reads env.d at startup. Keep the UI override outside regenerated configuration. */
final readonly class SftpIdleTimeout
{
    public const int DEFAULT_MINUTES = 15;
    // SFTPGo multiplies whole minutes by 60 billion to get a signed 64-bit duration.
    public const int MAX_MINUTES = 153_722_867;
    private const string KEY = 'SFTPGO_COMMON__IDLE_TIMEOUT';
    private const string FILE = '/env.d/azuracast-idle.env';

    public function __construct(private Environment $environment)
    {
    }

    public static function minutes(mixed $value): int
    {
        if (
            !(is_int($value) || is_string($value))
            || !preg_match('/^(0|[1-9][0-9]{0,8})$/D', (string)$value)
            || (int)$value > self::MAX_MINUTES
        ) {
            throw new InvalidArgumentException('SFTP idle timeout must be a non-negative whole number of minutes.');
        }
        return (int)$value;
    }

    private function directory(): ?string
    {
        $services = $this->environment->getNativeServicesSettings();
        if (!$services['sftpgo_enabled'] || $this->environment->getLifecycleDriver() !== 'native') {
            return null;
        }
        $dir = $services['sftpgo_config_dir'];
        return is_file($dir . '/sftpgo.json') ? $dir : null;
    }

    /** Return the configured value for the next start, including pre-upgrade installations. */
    public function read(): ?int
    {
        $dir = $this->directory();
        if ($dir === null) {
            return null;
        }
        $override = $dir . self::FILE;
        if (is_link($dir) || is_link($dir . '/env.d') || is_link($override) || is_link($dir . '/sftpgo.json')) {
            throw new RuntimeException('Linked SFTP configuration is unsupported.');
        }
        if (file_exists($override)) {
            $values = EnvironmentFile::read($override);
            if (array_keys($values) !== [self::KEY]) {
                throw new RuntimeException('Unexpected SFTP idle override contents.');
            }
            return self::minutes($values[self::KEY]);
        }
        $contents = file_get_contents($dir . '/sftpgo.json');
        if ($contents === false) {
            throw new RuntimeException('Cannot read the SFTP configuration.');
        }
        $json = json_decode($contents, true, flags: JSON_THROW_ON_ERROR);
        return self::minutes($json['common']['idle_timeout'] ?? self::DEFAULT_MINUTES);
    }

    public function save(int $minutes): void
    {
        self::minutes($minutes);
        $current = $this->read();
        $dir = $this->directory();
        if ($current === null || $dir === null) {
            throw new RuntimeException('Native SFTP configuration is unavailable.');
        }
        if ($current === $minutes) {
            return;
        }
        NativeConfiguration::directory($dir . '/env.d');
        // SFTPGo loads every regular file in env.d, including backups. Publish just one key.
        EnvironmentFile::replace($dir . self::FILE, self::KEY . '=' . $minutes . "\n");
    }
}
