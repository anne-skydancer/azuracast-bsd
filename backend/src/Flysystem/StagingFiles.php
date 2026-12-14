<?php

declare(strict_types=1);

namespace App\Flysystem;

use DirectoryIterator;
use RuntimeException;
use Throwable;

/** Bounded local leases. Published files are immutable and unique to one consumer. */
final readonly class StagingFiles
{
    public const int DEFAULT_FILE_BYTES = 536870912;
    public const int DEFAULT_TOTAL_BYTES = 2147483648;
    public const int DEFAULT_FILES = 16;
    public const int ORPHAN_SECONDS = 300;
    private string $directory;
    private int $fileLimit;
    private int $totalLimit;
    private int $countLimit;

    public function __construct(string $root, private bool $allowEmpty = false)
    {
        $this->directory = rtrim($root, '/') . '/.media-staging';
        $this->fileLimit = self::limit('AZURACAST_STAGING_FILE_BYTES', self::DEFAULT_FILE_BYTES, 8589934592);
        $this->totalLimit = self::limit('AZURACAST_STAGING_TOTAL_BYTES', self::DEFAULT_TOTAL_BYTES, 34359738368);
        $this->countLimit = self::limit('AZURACAST_STAGING_FILES', self::DEFAULT_FILES, 128);
    }

    private static function limit(string $name, int $default, int $maximum): int
    {
        $raw = getenv($name);
        if ($raw === false || $raw === '') {
            return $default;
        }
        if (!ctype_digit($raw) || strlen($raw) > 11 || (int)$raw < 1 || (int)$raw > $maximum) {
            throw new RuntimeException('Invalid staging limit: ' . $name);
        }
        return (int)$raw;
    }

    public function receive(ExtendedFilesystemInterface $fs, string $source): string
    {
        $size = $fs->fileSize($source);
        $mtime = $fs->lastModified($source);
        if ($size < 0 || ($size === 0 && !$this->allowEmpty) || $size > $this->fileLimit) {
            throw new RuntimeException('Remote media exceeds the configured per-file staging limit or is empty');
        }
        if (is_link($this->directory)) {
            throw new RuntimeException('Staging directory cannot be a symbolic link');
        }
        if (!is_dir($this->directory) && !@mkdir($this->directory, 0700, true)) {
            throw new RuntimeException('Cannot create private staging directory');
        }
        $guard = fopen($this->directory . '/.admission', 'c');
        if ($guard === false || !flock($guard, LOCK_EX)) {
            throw new RuntimeException('Cannot lock staging admission');
        }
        $file = null;
        $part = null;
        $published = null;
        try {
            $this->cleanOrphans();
            $stats = $this->inspect();
            // Reserve full maximum bytes for each active transfer; partial files cannot over-admit disk space.
            if ($stats['files'] >= $this->countLimit || $stats['reserved_bytes'] + $size > $this->totalLimit) {
                throw new RuntimeException('Station staging capacity is exhausted');
            }
            $free = @disk_free_space($this->directory);
            if ($free !== false && $free < $size) {
                throw new RuntimeException('Insufficient local space to stage remote media');
            }
            $token = bin2hex(random_bytes(16));
            $part = $this->directory . '/' . $token . '.part';
            $file = fopen($part, 'x+b');
            if ($file === false || !flock($file, LOCK_EX)) {
                throw new RuntimeException('Cannot reserve staging file');
            }
            chmod($part, 0600);
        } catch (Throwable $error) {
            if (is_resource($file)) {
                fclose($file);
            }if ($part !== null && is_file($part)) {
                unlink($part);
            }throw $error;
        } finally {
            flock($guard, LOCK_UN);
            fclose($guard);
        }
        $stream = null;
        try {
            $stream = $fs->readStream($source);
            @stream_set_timeout($stream, 20);
            $bytes = 0;
            $began = hrtime(true);
            while (!feof($stream)) {
                if (hrtime(true) - $began > 20_000_000_000) {
                    throw new RuntimeException('Media staging deadline exceeded');
                }
                $chunk = fread($stream, 65536);
                // phpseclib's wrapper returns false at EOF; accept it only after every expected byte.
                if ($chunk === false && feof($stream) && $bytes === $size) {
                    break;
                }
                if ($chunk === false || ($chunk === '' && !feof($stream))) {
                    throw new RuntimeException('Remote media read failed or timed out');
                }
                $bytes += strlen($chunk);
                if ($bytes > $size) {
                    throw new RuntimeException('Remote media changed size during transfer');
                }
                $offset = 0;
                while ($offset < strlen($chunk)) {
                    $written = fwrite($file, substr($chunk, $offset));
                    if ($written === false || $written === 0) {
                        throw new RuntimeException('Staging write failed; local storage may be full');
                    }$offset += $written;
                }
            }
            if ($bytes !== $size || $fs->fileSize($source) !== $size || $fs->lastModified($source) !== $mtime) {
                throw new RuntimeException('Remote media transfer is incomplete or source changed');
            }
            if (!fflush($file) || !fsync($file)) {
                throw new RuntimeException('Cannot durably finish staged media');
            }
            $extension = strtolower(pathinfo($source, PATHINFO_EXTENSION));
            $extension = preg_match('/^[a-z0-9]{1,10}$/D', $extension) ? '.' . $extension : '';
            $published = $this->directory . '/' . $token . '.ready' . $extension;
            if (!rename($part, $published)) {
                throw new RuntimeException('Cannot atomically publish staged media');
            }
            return $published;
        } finally {
            if (is_resource($stream)) {
                fclose($stream);
            }if (is_resource($file)) {
                fclose($file);
            }
            if (is_file($part)) {
                unlink($part);
            }
        }
    }

    public function inspect(): array
    {
        $stats = [
            'files' => 0,
            'pending' => 0,
            'ready' => 0,
            'bytes' => 0,
            'reserved_bytes' => 0,
            'file_limit' => $this->fileLimit,
            'total_limit' => $this->totalLimit,
            'count_limit' => $this->countLimit,
        ];
        if (!is_dir($this->directory)) {
            return $stats;
        }
        $count = 0;
        foreach (new DirectoryIterator($this->directory) as $entry) {
            if (++$count > 1024) {
                throw new RuntimeException('Unexpected staging directory entry count');
            }
            if (!preg_match('/^[a-f0-9]{32}\.(part|ready(?:\.[a-z0-9]{1,10})?)$/D', $entry->getFilename(), $match)) {
                continue;
            }
            if ($entry->isLink()) {
                throw new RuntimeException('Unexpected staging symbolic link');
            }
            $stats['files']++;
            $size = $entry->getSize();
            $stats['bytes'] += $size;
            $pending = $match[1] === 'part';
            $stats[$pending ? 'pending' : 'ready']++;
            $stats['reserved_bytes'] += $pending ? $this->fileLimit : $size;
        }
        return $stats;
    }

    public function cleanOrphans(): void
    {
        if (!is_dir($this->directory)) {
            return;
        }
        if (is_link($this->directory)) {
            throw new RuntimeException('Invalid staging directory link');
        }
        foreach (new DirectoryIterator($this->directory) as $entry) {
            if (
                !preg_match('/^[a-f0-9]{32}\.(?:part|ready(?:\.[a-z0-9]{1,10})?)$/D', $entry->getFilename())
                || $entry->isLink()
                || $entry->getMTime() > time() - self::ORPHAN_SECONDS
            ) {
                continue;
            }
            $file = @fopen($entry->getPathname(), 'r+b');
            if ($file !== false) {
                if (flock($file, LOCK_EX | LOCK_NB)) {
                    unlink($entry->getPathname());
                }fclose($file);
            }
        }
    }
}
