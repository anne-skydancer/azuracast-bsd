<?php

declare(strict_types=1);

namespace App\Flysystem;

use League\Flysystem\UnableToListContents;
use RuntimeException;
use Symfony\Component\Filesystem\Path;
use Symfony\Component\Process\Process;
use Throwable;

/** Observes administrator-declared mount boundaries; never provisions a filesystem. */
final readonly class LocalStorageGuard
{
    public function __construct(private string $root, private string $required = '')
    {
    }

    public function assertAvailable(): void
    {
        $status = $this->status();
        if (!$status['available']) {
            throw UnableToListContents::atLocation('/', true, new RuntimeException($status['reason']));
        }
    }

    public function status(): array
    {
        $root = Path::canonicalize($this->root);
        clearstatcache(true, $root);
        $free = is_dir($root) ? @disk_free_space($root) : false;
        $result = [
            'available' => is_dir($root) && is_readable($root) && is_executable($root),
            'read_only' => !is_writable($root),
            'reason' => 'Storage root is missing or unreadable',
            'required_mounts' => [],
            'free_bytes' => $free === false ? null : (int)$free,
        ];
        if (!$result['available']) {
            return $result;
        }
        $declarations = preg_split('/\R/', $this->required);
        if ($declarations === false) {
            return [...$result, 'available' => false, 'reason' => 'Required mount declarations could not be parsed'];
        }
        $paths = array_values(array_filter(array_map('trim', $declarations)));
        if (count($paths) > 32) {
            return [...$result,'available' => false,'reason' => 'At most 32 required mount boundaries are supported'];
        }
        if ($paths !== []) {
            $process = new Process(['/sbin/mount','-p']);
            $process->setTimeout(2);
            try {
                $process->mustRun();
                $table = $process->getOutput();
            } catch (Throwable) {
                $table = '';
            }
            $mounts = [];
            foreach (explode("\n", $table) as $line) {
                $fields = preg_split('/\s+/', trim($line));
                if ($fields !== false && count($fields) >= 4) {
                    $mounts[stripcslashes($fields[1])] = explode(',', $fields[3]);
                }
            }
            foreach ($paths as $declaration) {
                $parts = explode('|', $declaration, 2);
                $path = trim($parts[0]);
                $identity = $parts[1] ?? null;
                $target = Path::canonicalize(Path::isAbsolute($path) ? $path : $root . '/' . $path);
                clearstatcache(true, $target);
                $device = @stat($target);
                $parentDevice = @stat(dirname($target));
                // FreeBSD enforce_statfs may hide nullfs table entries while stat still exposes the boundary.
                $boundary = $device !== false && $parentDevice !== false && $device['dev'] !== $parentDevice['dev'];
                $marker = $target . '/.azuracast-volume-id';
                $identified = $identity !== null && preg_match('/^[a-zA-Z0-9-]{16,64}$/D', $identity)
                    && !is_link($marker) && is_file($marker) && filesize($marker) <= 128
                    && hash_equals($identity, trim((string)file_get_contents($marker)));
                if (
                    !Path::isBasePath($root, $target) || is_link($target) || !is_readable($target)
                    || !is_executable($target)
                    || ($identity !== null ? !$identified : (!isset($mounts[$target]) && !$boundary))
                ) {
                    return [
                        ...$result,
                        'available' => false,
                        'reason' => 'A required mount is absent or invalid: ' . $path,
                    ];
                }
                $result['required_mounts'][] = $path;
                $result['read_only'] = $result['read_only'] || !is_writable($target)
                    || in_array('ro', $mounts[$target] ?? [], true);
            }
        }
        $result['reason'] = 'Storage is available';
        return $result;
    }
}
