<?php

declare(strict_types=1);

namespace App\Bootstrap;

use App\Service\Native\ProcessIdentity;
use App\Utilities\EnvironmentFile;
use RuntimeException;
use Throwable;

/** Local durable infrastructure progress, independent of application setup_complete_time. */
final class Installation
{
    private bool $locked = false;
    public function __construct(
        private readonly string $dataDirectory,
        private readonly string $configurationPath,
        private readonly string $clusterDirectory,
    ) {
        foreach ([$dataDirectory, $configurationPath, $clusterDirectory] as $path) {
            if (
                !str_starts_with($path, '/') || str_contains($path, "\0")
                || preg_match('#(?:^|/)\.\.?(?:/|$)#D', $path)
            ) {
                throw new RuntimeException('Bootstrap paths must be trusted absolute local paths.');
            }
        }
    }

    public function inspect(): array
    {
        $state = $this->load();
        $configuration = file_exists($this->configurationPath) || is_link($this->configurationPath);
        $valid = false;
        if ($configuration && !is_link($this->configurationPath)) {
            try {
                EnvironmentFile::read($this->configurationPath);
                $valid = true;
            } catch (RuntimeException) {
            }
        }
        $cluster = file_exists($this->clusterDirectory) || is_link($this->clusterDirectory);
        if (is_dir($this->dataDirectory) && !is_readable($this->dataDirectory)) {
            throw new RuntimeException('Persistent data cannot be inspected; refusing fresh initialization.');
        }
        if (is_link($this->dataDirectory) || (file_exists($this->dataDirectory) && !is_dir($this->dataDirectory))) {
            throw new RuntimeException('Persistent data root must be a trusted directory.');
        }
        $entries = is_dir($this->dataDirectory) ? array_diff(
            scandir($this->dataDirectory) ?: [],
            ['.', '..', 'bootstrap']
        ) : [];
        $persistent = $configuration || $cluster || $entries !== [];
        $kind = match (true) {
            ($state['status'] ?? '') === 'complete' => $valid ? 'configured' : 'repair_required',
            $state !== [] => 'incomplete',
            $persistent => 'repair_required',
            default => 'fresh',
        };
        return ['kind' => $kind, 'configuration_present' => $configuration,
            'configuration_parseable' => $valid, 'cluster_present' => $cluster,
            'progress' => $state];
    }

    /** The lock is held for the complete invocation, not merely for individual JSON writes. */
    public function locked(callable $operation): mixed
    {
        $directory = $this->directory();
        $mask = umask(0077);
        try {
            if (!is_dir($directory) && !mkdir($directory, 0700, true)) {
                throw new RuntimeException('Cannot create private bootstrap state directory.');
            }
            if (
                is_link($directory) || fileowner($directory) !== (new ProcessIdentity())->getUid()
                || (fileperms($directory) & 0077) !== 0 || is_link($directory . '/lock')
            ) {
                throw new RuntimeException('Bootstrap state requires a private owned local directory.');
            }
            $handle = fopen($directory . '/lock', 'c+e');
            if ($handle === false) {
                throw new RuntimeException('Cannot open bootstrap lock.');
            }
            try {
                if (!flock($handle, LOCK_EX | LOCK_NB)) {
                    throw new RuntimeException('Another bootstrap invocation is already active.');
                }
                $this->locked = true;
                return $operation($this);
            } finally {
                $this->locked = false;
                fclose($handle);
            }
        } finally {
            umask($mask);
        }
    }

    public function save(array $progress): void
    {
        if (!$this->locked) {
            throw new RuntimeException('Bootstrap progress must be written under its invocation lock.');
        }
        // Journal keys are fixed stage names/status, never credentials.
        EnvironmentFile::replace(
            $this->directory() . '/state.json',
            json_encode($progress, JSON_THROW_ON_ERROR | JSON_PRETTY_PRINT) . "\n"
        );
    }

    private function load(): array
    {
        $path = $this->directory() . '/state.json';
        if (!file_exists($path) && !is_link($path)) {
            return [];
        }
        if (is_link($path) || !is_file($path) || !is_readable($path)) {
            throw new RuntimeException('Bootstrap progress is unreadable; explicit repair is required.');
        }
        try {
            $contents = file_get_contents($path);
            if ($contents === false) {
                throw new RuntimeException('Bootstrap progress could not be read.');
            }
            $state = json_decode($contents, true, flags: JSON_THROW_ON_ERROR);
        } catch (Throwable) {
            throw new RuntimeException('Bootstrap progress is invalid; refusing fresh initialization.');
        }
        if (
            !is_array($state) || ($state['version'] ?? null) !== 1
            || !in_array($state['status'] ?? '', ['running', 'failed', 'complete'], true)
        ) {
            throw new RuntimeException('Unrecognized bootstrap progress; explicit repair is required.');
        }
        return $state;
    }

    private function directory(): string
    {
        return rtrim($this->dataDirectory, '/') . '/bootstrap';
    }
}
