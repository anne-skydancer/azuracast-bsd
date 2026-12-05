<?php

declare(strict_types=1);

namespace App\Service\Native;

use RuntimeException;
use Symfony\Component\Process\Process;

/** Same-UID native daemon ownership; no shell commands or PID numbers accepted from HTTP. */
final class ProcessManager
{
    private readonly ProcessIdentity $identity;
    private readonly string $source;

    public function __construct(
        private readonly string $root,
        private readonly string $php = '/usr/local/bin/php',
        private readonly string $launcher = '/usr/local/libexec/azuracast/daemon-launch',
    ) {
        $this->identity = new ProcessIdentity();
        $this->source = dirname(__DIR__, 4);
        if (is_link($root) || (!is_dir($root) && !@mkdir($root, 0700, true) && !is_dir($root))) {
            throw new RuntimeException('Cannot establish private native service state.');
        }
        clearstatcache(true, $root);
        if (is_link($root) || fileowner($root) !== $this->identity->getUid() || (fileperms($root) & 0077) !== 0) {
            throw new RuntimeException('Native service state must be private and owned by the application user.');
        }
    }

    public function start(
        string $id,
        array $arguments,
        string $cwd,
        array $environment = [],
        bool $cycle = false,
        int $restarts = 3,
        int $delay = 2,
    ): array {
        $dir = $this->directory($id);
        $lock = $this->lock($dir . '/action.lock');
        try {
            if (!is_executable($this->launcher) || $arguments === [] || count($arguments) > 64 || !is_string($arguments[0]) || !str_starts_with($arguments[0], '/') || !is_executable($arguments[0]) || !is_dir($cwd)) {
                throw new RuntimeException('Registered service executable or working directory is unavailable.');
            }
            foreach ($arguments as $argument) {
                if (!is_string($argument) || str_contains($argument, "\0") || strlen($argument) > 16384) {
                    throw new RuntimeException('Invalid registered service arguments.');
                }
            }
            if ($restarts < 0 || $restarts > 16 || $delay < 1 || $delay > 60) {
                throw new RuntimeException('Native restart policy is outside its bounded range.');
            }
            $old = $this->read($dir . '/state.json');
            if ($old !== []) {
                $status = $this->status($id);
                if ($status['processes'] !== [] || $this->locked($dir . '/owner.pid')) {
                    if (($old['desired'] ?? '') === 'running') {
                        return $status;
                    }
                    throw new RuntimeException('A previous service generation is still stopping; replacement is fenced.');
                }
            }
            $launch = bin2hex(random_bytes(16));
            $this->write($dir . '/state.json', ['desired' => 'running', 'launch' => $launch, 'phase' => 'starting', 'attempts' => 0, 'cycles' => 0, 'session' => null, 'restart_limit' => $restarts, 'registered_at' => time()]);
            // Private registration is written only by trusted typed application adapters.
            $this->write($dir . '/registration.json', ['id' => $id, 'arguments' => $arguments, 'cwd' => $cwd, 'cycle' => $cycle]);
            $policy = $restarts === 0 ? [] : ['-r', '-R', (string)$delay, '-C', (string)$restarts];
            $command = [$this->launcher, '/usr/sbin/daemon', '-f', ...$policy,
                '-H', '-P', $dir . '/owner.pid', '-p', $dir . '/child.pid', '-o', $dir . '/output.log',
                '-t', 'azuracast-' . $id . '-' . $launch, '/bin/sh', $this->source . '/freebsd/native-services/launch.sh',
                $this->php, $this->source . '/backend/bin/native-service-guard', $id, $cycle ? 'cycle' : 'once', ...$arguments];
            $vendor = getenv('COMPOSER_VENDOR_DIR') ?: $this->source . '/vendor';
            $process = new Process($command, $cwd, [...$environment, 'AZURACAST_SERVICE_RUNTIME' => $this->root,
                'AZURACAST_LAUNCH_ID' => $launch, 'COMPOSER_VENDOR_DIR' => $vendor]);
            $process->setTimeout(5);
            $process->run();
            if (!$process->isSuccessful()) {
                $state = $this->read($dir . '/state.json');
                $state['phase'] = 'launch_failed';
                $this->write($dir . '/state.json', $state);
                throw new RuntimeException('Native service launch failed; inspect the private service log.');
            }
            $until = hrtime(true) + 3_000_000_000;
            do {
                if ($this->locked($dir . '/owner.pid')) {
                    return $this->status($id);
                }
                usleep(20000);
            } while (hrtime(true) < $until);
            return $this->status($id);
        } finally {
            fclose($lock);
        }
    }

    public function status(string $id): array
    {
        $dir = $this->directory($id);
        $state = $this->read($dir . '/state.json');
        if ($state === []) {
            return ['desired' => 'stopped', 'phase' => 'unregistered', 'processes' => [], 'child_pid' => null, 'ready' => null];
        }
        $ownerIdentity = $this->owner($dir, $state);
        $owner = $ownerIdentity['pid'] ?? null;
        $session = $state['session'] ?? ($ownerIdentity['session'] ?? null);
        $members = $this->members($session, $state['launch']);
        $child = $this->pid($dir . '/child.pid');
        $childIdentity = $child ? $this->identity->owned($child, $state['launch']) : null;
        $phase = $state['phase'];
        if ($ownerIdentity === null && $this->locked($dir . '/owner.pid')) {
            $phase = 'ownership_unknown';
        } elseif ($state['desired'] === 'stopped') {
            $phase = $members === [] ? 'stopped' : 'stop_pending';
        } elseif ($ownerIdentity === null) {
            $phase = $members !== [] ? 'orphaned' : (($state['attempts'] ?? 0) >= $state['restart_limit'] + 1 ? 'restart_limit_reached' : 'owner_exited');
        } elseif ($childIdentity === null) {
            $phase = 'retry_wait';
        } else {
            $phase = 'alive';
        }
        return ['desired' => $state['desired'], 'phase' => $phase, 'processes' => $members,
            'owner_pid' => $ownerIdentity['pid'] ?? null, 'child_pid' => $childIdentity['pid'] ?? null,
            'attempts' => $state['attempts'], 'normal_cycles' => $state['cycles'], 'ready' => null];
    }

    public function stop(string $id, float $grace = 15): array
    {
        if ($grace < .1 || $grace > 120) {
            throw new RuntimeException('Invalid service shutdown deadline.');
        }
        $dir = $this->directory($id);
        $lock = $this->lock($dir . '/action.lock');
        try {
            $stateLock = $this->lock($dir . '/state.lock');
            try {
                $state = $this->read($dir . '/state.json');
                if ($state === []) {
                    return $this->status($id);
                }
                $state['desired'] = 'stopped';
                $state['phase'] = 'stop_pending';
                $this->write($dir . '/state.json', $state);
            } finally {
                fclose($stateLock);
            }
            $owner = $this->owner($dir, $state)['pid'] ?? null;
            if ($owner) {
                $this->identity->signalOwned($owner, $state['launch'], 'TERM');
            }
            $until = hrtime(true) + (int)($grace * 1_000_000_000);
            do {
                $status = $this->status($id);
                if ($status['processes'] === [] && !$this->locked($dir . '/owner.pid')) {
                    return $status;
                }
                usleep(100000);
            } while (hrtime(true) < $until);
            // Preserve a live native owner as a fence while terminating only verified owned descendants.
            foreach ($status['processes'] as $member) {
                if ($member['pid'] !== $owner && $this->identity->owned($member['pid'], $state['launch']) !== null) {
                    try {
                        $this->identity->signalOwned($member['pid'], $state['launch'], 'KILL');
                    } catch (RuntimeException) {
                    }
                }
            }
            $until = hrtime(true) + 2_000_000_000;
            do {
                $status = $this->status($id);
                if ($status['processes'] === []) {
                    return $status;
                }
                usleep(100000);
            } while (hrtime(true) < $until);
            return $status; // stop_pending is deliberately not success; blocked kernel I/O can survive signals.
        } finally {
            fclose($lock);
        }
    }

    /** Called only by the nonresident launch guard / normal-success worker cycle. */
    public function admit(string $id, bool $normalCycle = false): void
    {
        $dir = $this->directory($id);
        $lock = $this->lock($dir . '/state.lock');
        try {
            $state = $this->read($dir . '/state.json');
            $launch = getenv('AZURACAST_LAUNCH_ID');
            if ($state === [] || $state['desired'] !== 'running' || !is_string($launch) || !hash_equals($state['launch'], $launch)) {
                throw new RuntimeException('Service is intentionally stopped or its launch has been superseded.');
            }
            $self = $this->identity->snapshot(getmypid());
            if ($self === null || $self['uid'] !== $this->identity->getUid()) {
                throw new RuntimeException('Launch ownership unavailable.');
            }
            $shell = $this->identity->snapshot($self['ppid']);
            $owner = $shell ? $this->identity->snapshot($shell['ppid']) : null;
            if ($shell === null || $owner === null || $this->pid($dir . '/owner.pid') !== $owner['pid'] || $this->identity->owned($owner['pid'], $launch) === null || $this->identity->executable($owner['pid']) !== '/usr/sbin/daemon') {
                throw new RuntimeException('Native launch owner does not match registration.');
            }
            $session = $state['session'] ?? $self['session'];
            $allow = [$self['pid'], $shell['pid'], $owner['pid']];
            foreach ($this->members($session, $launch) as $member) {
                if (!in_array($member['pid'], $allow, true)) {
                    throw new RuntimeException('An owned descendant is still present; replacement is fenced.');
                }
            }
            $state['session'] = $self['session'];
            $state['phase'] = 'spawned';
            $state[$normalCycle ? 'cycles' : 'attempts']++;
            $this->write($dir . '/state.json', $state);
        } finally {
            fclose($lock);
        }
    }

    private function owner(string $dir, array $state): ?array
    {
        $pid = $this->pid($dir . '/owner.pid');
        if ($pid === null || !$this->locked($dir . '/owner.pid')) {
            return null;
        }
        $identity = $this->identity->owned($pid, $state['launch']);
        return $identity !== null && $this->identity->executable($pid) === '/usr/sbin/daemon' ? $identity : null;
    }

    private function members(?int $session, string $launch): array
    {
        if ($session === null) {
            return [];
        }
        $members = [];
        foreach ($this->identity->processes() as $process) {
            if ($process['session'] === $session && $this->identity->owned($process['pid'], $launch) !== null) {
                $members[] = $process;
            }
        }
        return $members;
    }

    private function directory(string $id): string
    {
        if (!preg_match('/^[a-z][a-z0-9_]{0,62}$/D', $id)) {
            throw new RuntimeException('Invalid native service identifier.');
        }
        $path = $this->root . '/' . $id;
        if (is_link($path) || (!is_dir($path) && !@mkdir($path, 0700) && !is_dir($path))) {
            throw new RuntimeException('Invalid native service state directory.');
        }
        clearstatcache(true, $path);
        if (is_link($path) || fileowner($path) !== $this->identity->getUid() || (fileperms($path) & 0077) !== 0) {
            throw new RuntimeException('Native service state ownership is invalid.');
        }
        return $path;
    }

    private function pid(string $path): ?int
    {
        if (!is_file($path)) {
            return null;
        }
        if (is_link($path)) {
            throw new RuntimeException('Invalid native PID file.');
        }
        $value = trim((string)file_get_contents($path));
        return ctype_digit($value) && (int)$value > 1 ? (int)$value : null;
    }

    private function locked(string $path): bool
    {
        if (!is_file($path)) {
            return false;
        }
        if (is_link($path)) {
            throw new RuntimeException('Invalid native PID file.');
        }
        $file = fopen($path, 'r+e');
        if ($file === false) {
            throw new RuntimeException('Native PID lock is unreadable.');
        }
        $available = flock($file, LOCK_EX | LOCK_NB);
        fclose($file);
        return !$available;
    }

    /** @return resource */
    private function lock(string $path): mixed
    {
        if (is_link($path)) {
            throw new RuntimeException('Invalid native action lock.');
        }
        $file = fopen($path, 'c+e');
        if ($file === false) {
            throw new RuntimeException('Cannot open native action lock.');
        }
        chmod($path, 0600);
        $until = hrtime(true) + 5_000_000_000;
        do {
            if (flock($file, LOCK_EX | LOCK_NB)) {
                return $file;
            }
            usleep(20000);
        } while (hrtime(true) < $until);
        fclose($file);
        throw new RuntimeException('Another service lifecycle operation is in progress.');
    }

    private function read(string $path): array
    {
        if (!is_file($path)) {
            return [];
        }
        if (is_link($path) || filesize($path) > 65536) {
            throw new RuntimeException('Invalid native service state file.');
        }
        return json_decode((string)file_get_contents($path), true, flags: JSON_THROW_ON_ERROR);
    }

    private function write(string $path, array $value): void
    {
        $temporary = $path . '.' . bin2hex(random_bytes(8));
        $file = fopen($temporary, 'x+be');
        if ($file === false) {
            throw new RuntimeException('Cannot write native service state.');
        }
        chmod($temporary, 0600);
        try {
            $json = json_encode($value, JSON_THROW_ON_ERROR);
            if (fwrite($file, $json) !== strlen($json) || !fflush($file) || !fsync($file)) {
                throw new RuntimeException('Cannot persist native service state.');
            }
        } finally {
            fclose($file);
        }
        if (!rename($temporary, $path)) {
            unlink($temporary);
            throw new RuntimeException('Cannot publish native service state.');
        }
    }
}
