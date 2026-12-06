<?php

declare(strict_types=1);

namespace App\Utilities;

use Dotenv\Dotenv;
use RuntimeException;
use Symfony\Component\Filesystem\Filesystem;
use Throwable;

/** The existing dotenv grammar, with complete-input validation and private atomic writes. */
final class EnvironmentFile
{
    public static function parse(string $contents): array
    {
        $marker = '__AZURACAST_CONFIG_END_' . bin2hex(random_bytes(12));
        try {
            $values = Dotenv::parse($contents . "\n" . $marker . "=1\n");
            if (($values[$marker] ?? null) !== '1') {
                throw new RuntimeException('Incomplete environment configuration.');
            }
            unset($values[$marker]);
            return $values;
        } catch (Throwable) {
            // Parser exceptions may contain credentials from the offending input.
            throw new RuntimeException('Environment configuration is malformed or incomplete.');
        }
    }

    public static function read(string $path): array
    {
        if (!is_file($path) || !is_readable($path)) {
            throw new RuntimeException('Environment configuration is missing or unreadable.');
        }
        $contents = file_get_contents($path);
        if ($contents === false) {
            throw new RuntimeException('Environment configuration cannot be read.');
        }
        return self::parse($contents);
    }

    public static function encode(array $values): string
    {
        $normalized = [];
        $lines = ['# AzuraCast native application configuration.'];
        foreach ($values as $key => $value) {
            if (
                !is_string($key) || !preg_match('/^[A-Z_][A-Z0-9_]*$/D', $key)
                || !(is_string($value) || is_int($value) || is_bool($value))
                || (is_string($value) && str_contains($value, "\0"))
            ) {
                throw new RuntimeException('Invalid environment key or value type.');
            }
            $value = is_bool($value) ? ($value ? 'true' : 'false') : (string)$value;
            $normalized[$key] = $value;
            $escaped = strtr($value, ["\\" => "\\\\", '"' => '\\"', '$' => '\\$']);
            $lines[] = $key . '="' . $escaped . '"';
        }
        $content = implode("\n", $lines) . "\n";
        if (self::parse($content) !== $normalized) {
            throw new RuntimeException('Environment serialization cannot preserve these values.');
        }
        return $content;
    }

    /** Returns the private backup path when replacing an existing different file. */
    public static function write(string $path, array $values): ?string
    {
        $content = self::encode($values);
        return self::replace($path, $content, true);
    }

    /** Same-filesystem rename; the previous target remains intact if preparation fails. */
    public static function replace(string $path, string $content, bool $backup = false): ?string
    {
        $parent = dirname($path);
        if (
            !str_starts_with($path, '/') || is_link($path) || !is_dir($parent)
            || is_link($parent) || !is_writable($parent)
        ) {
            throw new RuntimeException('A writable local configuration directory and regular target are required.');
        }
        if (file_exists($path) && !is_file($path)) {
            throw new RuntimeException('Configuration target is not a regular file.');
        }
        $old = is_file($path) ? file_get_contents($path) : null;
        if ($old === false) {
            throw new RuntimeException('Existing configuration cannot be read; refusing replacement.');
        }
        if ($old === $content) {
            return null;
        }
        $temporary = $parent . '/.azuracast-write-' . bin2hex(random_bytes(12));
        $previousMask = umask(0077);
        $backupPath = null;
        try {
            $fs = new Filesystem();
            $fs->dumpFile($temporary, $content);
            chmod($temporary, 0600);
            $handle = fopen($temporary, 'r+');
            if ($handle === false) {
                throw new RuntimeException('Cannot open staged configuration.');
            }
            try {
                if (!fflush($handle) || !fsync($handle)) {
                    throw new RuntimeException('Cannot synchronize staged configuration.');
                }
            } finally {
                fclose($handle);
            }
            if ($backup && $old !== null) {
                $backupPath = $path . '.backup-' . gmdate('Ymd-His') . '-' . bin2hex(random_bytes(6));
                $fs->dumpFile($backupPath, $old);
                chmod($backupPath, 0600);
            }
            $fs->rename($temporary, $path, true);
            return $backupPath;
        } finally {
            if (is_file($temporary)) {
                unlink($temporary);
            }
            umask($previousMask);
        }
    }
}
