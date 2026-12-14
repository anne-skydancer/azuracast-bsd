<?php

declare(strict_types=1);

namespace App\Service\Native;

use DirectoryIterator;
use RuntimeException;
use Symfony\Component\Process\Process;

/** Same-UID native daemon ownership; no shell commands or PID numbers accepted from HTTP. */
final class ProcessManager
{
    private readonly ProcessIdentity $identity;
    private readonly string $source;
    /** @var array<string, true> */
    private array $restarting = [];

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
        $admission = isset($this->restarting[$id]) ? null
            : $this->lock($this->root . '/admission.lock', LOCK_SH);
        $dir = $this->directory($id);
        $lock = isset($this->restarting[$id]) ? null : $this->lock($dir . '/action.lock');
        try {
            if (!$this->admissionOpen()) {
                throw new RuntimeException('Application shutdown is in progress; new launches are disabled.');
            }
            $this->validateStart($arguments, $cwd, $restarts, $delay);
            $old = $this->read($dir . '/state.json');
            if ($old !== []) {
                $status = $this->status($id);
                if (
                    $status['processes'] !== [] || $status['phase'] === 'ownership_unknown'
                    || $this->locked($dir . '/owner.pid')
                ) {
                    if (($old['desired'] ?? '') === 'running') {
                        return $status;
                    }
                    throw new RuntimeException(
                        'A previous service generation is still stopping; replacement is fenced.'
                    );
                }
            }
            $launch = bin2hex(random_bytes(16));
            $this->write($dir . '/state.json', ['desired' => 'running',
                'launch' => $launch,
                'phase' => 'starting',
                'attempts' => 0,
                'cycles' => 0,
                'resume' => false,
                'session' => null,
                'restart_limit' => $restarts,
                'registered_at' => time()]);
            // Private registration is written only by trusted typed application adapters.
            $this->write($dir . '/registration.json', ['id' => $id,
                'arguments' => $arguments,
                'cwd' => $cwd,
                'cycle' => $cycle]);
            $policy = $restarts === 0 ? [] : ['-r', '-R', (string)$delay, '-C', (string)$restarts];
            $command = [$this->launcher, '/usr/sbin/daemon', '-f', ...$policy,
                '-H', '-M', '600', '-P', $dir . '/owner.pid', '-p', $dir . '/child.pid', '-o', $dir . '/output.log',
                '-t',
                    'azuracast-' . $id . '-' . $launch,
                    '/bin/sh', $this->source . '/freebsd/native-services/launch.sh',
                $this->php, $this->source . '/backend/bin/native-service-guard',
                $id, $cycle ? 'cycle' : 'once', ...$arguments];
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
                    $status = $this->status($id);
                    if ($status['owner_pid'] !== null && $status['phase'] !== 'ownership_unknown') {
                        return $status;
                    }
                }
                usleep(20000);
            } while (hrtime(true) < $until);
            return $this->status($id);
        } finally {
            if ($lock !== null) {
                fclose($lock);
            }
            if ($admission !== null) {
                fclose($admission);
            }
        }
    }

    /** One serialized operation: a concurrent intentional stop cannot be overtaken by stale restart work. */
    public function restart(
        string $id,
        array $arguments,
        string $cwd,
        array $environment = [],
        bool $cycle = false,
        int $restarts = 3,
        int $delay = 2,
    ): array {
        $admission = $this->lock($this->root . '/admission.lock', LOCK_SH);
        $lock = null;
        try {
            $dir = $this->directory($id);
            $lock = $this->lock($dir . '/action.lock');
            $this->validateStart($arguments, $cwd, $restarts, $delay);
            $this->restarting[$id] = true;
            $status = $this->stop($id, preserveIntent: true);
            if (!in_array($status['phase'], ['stopped', 'unregistered'], true)) {
                throw new RuntimeException('Shutdown is pending; restart remains fenced.');
            }
            return $this->start($id, $arguments, $cwd, $environment, $cycle, $restarts, $delay);
        } finally {
            unset($this->restarting[$id]);
            if ($lock !== null) {
                fclose($lock);
            }
            fclose($admission);
        }
    }

    public function status(string $id): array
    {
        $dir = $this->directory($id);
        $state = $this->read($dir . '/state.json');
        if ($state === []) {
            return ['desired' => 'stopped',
                'phase' => 'unregistered',
                'processes' => [],
                'child_pid' => null,
                'ready' => null];
        }
        try {
            $ownerIdentity = $this->owner($dir, $state);
            $owner = $ownerIdentity['pid'] ?? null;
            $session = $state['session'] ?? ($ownerIdentity['session'] ?? null);
            $root = $this->root($dir, $state, $ownerIdentity);
            $members = $this->members($session, $state['launch'], $ownerIdentity, $root ?? ($state['root'] ?? null));
            $child = $this->pid($dir . '/child.pid');
            $childIdentity = null;
            foreach ($members as $member) {
                if ($member['pid'] === $child) {
                    $childIdentity = $member;
                    break;
                }
            }
            $phase = $state['phase'];
            if ($ownerIdentity === null && $this->locked($dir . '/owner.pid')) {
                $phase = 'ownership_unknown';
            } elseif ($state['desired'] === 'stopped') {
                $phase = $members === [] ? 'stopped' : 'stop_pending';
            } elseif ($ownerIdentity === null) {
                $phase = $members !== [] ? 'orphaned' : (
                    $state['restart_limit'] > 0 && ($state['attempts'] ?? 0) >= $state['restart_limit'] + 1
                        ? 'restart_limit_reached' : 'owner_exited'
                );
            } elseif ($childIdentity === null) {
                $phase = 'retry_wait';
            } else {
                $phase = 'alive';
            }
            return ['desired' => $state['desired'], 'phase' => $phase, 'processes' => $members,
            'owner_pid' => $ownerIdentity['pid'] ?? null, 'child_pid' => $childIdentity['pid'] ?? null,
            'attempts' => $state['attempts'], 'normal_cycles' => $state['cycles'],
            'resume' => $state['resume'] ?? false,
            'generation' => hash('sha256', $state['launch']), 'ready' => null,
            'observation_complete' => $phase !== 'ownership_unknown'];
        } catch (RuntimeException) {
            // Newly exec'd processes can temporarily lack readable environment metadata.
            // Unknown identity never authorizes a signal, a replacement, or a death conclusion.
            return ['desired' => $state['desired'], 'phase' => 'ownership_unknown',
                'processes' => [], 'owner_pid' => null, 'child_pid' => null, 'ready' => false,
                'observation_complete' => false, 'attempts' => $state['attempts'],
                'normal_cycles' => $state['cycles'], 'resume' => $state['resume'] ?? false,
                'generation' => hash('sha256', $state['launch'])];
        }
    }

    public function stop(
        string $id,
        float $grace = 15,
        bool $preserveIntent = false,
        ?string $expectedGeneration = null,
    ): array {
        if ($grace < .1 || $grace > 120) {
            throw new RuntimeException('Invalid service shutdown deadline.');
        }
        $dir = $this->directory($id);
        $lock = isset($this->restarting[$id]) ? null : $this->lock($dir . '/action.lock');
        try {
            $stateLock = $this->lock($dir . '/state.lock');
            try {
                $state = $this->read($dir . '/state.json');
                if ($state === []) {
                    return $this->status($id);
                }
                if (
                    $expectedGeneration !== null
                    && !hash_equals(hash('sha256', $state['launch']), $expectedGeneration)
                ) {
                    throw new RuntimeException('Service generation changed; refusing stale rollback.');
                }
                $state['resume'] = $preserveIntent
                    && ($state['desired'] === 'running' || ($state['resume'] ?? false));
                $state['desired'] = 'stopped';
                $state['phase'] = 'stop_pending';
                $this->write($dir . '/state.json', $state);
            } finally {
                fclose($stateLock);
            }
            $owner = $this->owner($dir, $state)['pid'] ?? null;
            if ($owner) {
                $this->identity->signalOwned($owner, $state['launch'], 'TERM');
            } else {
                // Losing the native parent must not skip the engine's durable graceful shutdown.
                // The old child PID is only a candidate, corroborated by the launch identity.
                $child = $this->pid($dir . '/child.pid');
                if ($child !== null) {
                    $this->signalMember($child, $dir, $state, 'TERM');
                }
            }
            $until = hrtime(true) + (int)($grace * 1_000_000_000);
            do {
                $status = $this->status($id);
                if ($status['phase'] === 'stopped' && !$this->locked($dir . '/owner.pid')) {
                    return $status;
                }
                usleep(100000);
            } while (hrtime(true) < $until);
            // Preserve a live native owner as a fence while terminating only verified owned descendants.
            foreach ($status['processes'] as $member) {
                if ($member['pid'] !== $owner) {
                    try {
                        $this->signalMember($member['pid'], $dir, $state, 'KILL');
                    } catch (RuntimeException) {
                    }
                }
            }
            $until = hrtime(true) + 2_000_000_000;
            do {
                $status = $this->status($id);
                if ($status['phase'] === 'stopped') {
                    return $status;
                }
                usleep(100000);
            } while (hrtime(true) < $until);
            return $status; // stop_pending is deliberately not success; blocked kernel I/O can survive signals.
        } finally {
            if ($lock !== null) {
                fclose($lock);
            }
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
            if (
                !$this->admissionOpen()
                || $state === []
                || $state['desired'] !== 'running'
                || !is_string($launch)
                || !hash_equals($state['launch'], $launch)
            ) {
                throw new RuntimeException('Service is intentionally stopped or its launch has been superseded.');
            }
            $pid = getmypid();
            if ($pid === false) {
                throw new RuntimeException('Launch process identity unavailable.');
            }
            $self = $this->identity->snapshot($pid);
            if ($self === null || $self['uid'] !== $this->identity->getUid()) {
                throw new RuntimeException('Launch ownership unavailable.');
            }
            $shell = $this->identity->snapshot($self['ppid']);
            $owner = $shell ? $this->identity->snapshot($shell['ppid']) : null;
            if (
                $shell === null
                || $owner === null
                || !is_int($owner['pid'] ?? null)
                || $this->pid($dir . '/owner.pid') !== $owner['pid']
                || $this->identity->owned($owner['pid'], $launch) === null
                || $this->identity->executable($owner['pid']) !== '/usr/sbin/daemon'
            ) {
                throw new RuntimeException('Native launch owner does not match registration.');
            }
            $session = $state['session'] ?? $self['session'];
            $allow = [$self['pid'], $shell['pid'], $owner['pid']];
            foreach ($this->members($session, $launch, $owner, $state['root'] ?? $shell) as $member) {
                if (!in_array($member['pid'], $allow, true)) {
                    throw new RuntimeException('An owned descendant is still present; replacement is fenced.');
                }
            }
            $state['session'] = $self['session'];
            $state['root'] = $shell;
            $state['phase'] = 'spawned';
            $state[$normalCycle ? 'cycles' : 'attempts']++;
            $this->write($dir . '/state.json', $state);
        } finally {
            fclose($lock);
        }
    }

    public function setAdmission(bool $open): void
    {
        $lock = $this->lock($this->root . '/admission.lock');
        try {
            $this->write($this->root . '/admission.json', ['open' => $open]);
        } finally {
            fclose($lock);
        }
    }

    public function admissionOpen(): bool
    {
        return ($this->read($this->root . '/admission.json')['open'] ?? true) === true;
    }

    /** Private registered component names only; never returns command or environment data. */
    public function registered(): array
    {
        $ids = [];
        foreach (new DirectoryIterator($this->root) as $entry) {
            $id = $entry->getFilename();
            if (
                !$entry->isLink() && $entry->isDir()
                && preg_match('/^[a-z][a-z0-9_]{0,62}$/D', $id)
                && is_file($entry->getPathname() . '/state.json')
            ) {
                $ids[] = $id;
            }
        }
        sort($ids);
        return $ids;
    }

    /** Only callers with typed shared-service roles use safe reload / log-reopen signals. */
    /** Reopen daemon(8)'s own output file using its accepted -H contract. */
    public function reopenOutputLog(string $id): void
    {
        $dir = $this->directory($id);
        $lock = $this->lock($dir . '/action.lock');
        try {
            $state = $this->read($dir . '/state.json');
            $owner = $state === [] ? null : $this->owner($dir, $state);
            if ($owner !== null && $state['desired'] === 'running') {
                $this->identity->signalOwned($owner['pid'], $state['launch'], 'HUP');
            }
        } finally {
            fclose($lock);
        }
    }

    public function signal(string $id, string $signal, ?string $expectedExecutable = null): void
    {
        if (!in_array($signal, ['HUP', 'USR1'], true)) {
            throw new RuntimeException('Unsupported service reload operation.');
        }
        $dir = $this->directory($id);
        $lock = $this->lock($dir . '/action.lock');
        try {
            $state = $this->read($dir . '/state.json');
            $child = $this->pid($dir . '/child.pid');
            if (
                $state === [] || $state['desired'] !== 'running' || $child === null
                || $this->owner($dir, $state) === null
            ) {
                throw new RuntimeException('Service is unavailable for reload.');
            }
            if ($expectedExecutable !== null && $this->identity->executable($child) !== realpath($expectedExecutable)) {
                throw new RuntimeException('Service executable identity is unavailable or unexpected.');
            }
            $this->signalMember($child, $dir, $state, $signal);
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

    /** Same-UID processes cannot join another existing session through setsid/setpgid. */
    private function members(?int $session, string $launch, ?array $owner = null, ?array $root = null): array
    {
        if ($session === null) {
            return [];
        }
        $sessions = [$session => false];
        if ($owner !== null) {
            $sessions[$owner['session']] = true;
        }
        if ($root !== null) {
            $sessions[$root['session']] = ($sessions[$root['session']] ?? false)
                || $this->identity->corroborate($root) !== null;
        }
        $members = [];
        foreach ($this->identity->processes() as $process) {
            if (!array_key_exists($process['session'], $sessions)) {
                continue;
            }
            $current = $this->identity->corroborate($process);
            if ($current === null) {
                continue; // Includes an observation subprocess that already exited.
            }
            if ($sessions[$current['session']] || $this->identity->owned($current['pid'], $launch) !== null) {
                $members[] = $current;
            } else {
                throw new RuntimeException('An earlier session member cannot be corroborated; replacement is fenced.');
            }
        }
        return $members;
    }

    /** Follow only the recorded native child, never an arbitrary process-name match. */
    private function root(string $dir, array $state, ?array $owner): ?array
    {
        $saved = $state['root'] ?? null;
        $pid = $owner !== null ? $this->pid($dir . '/child.pid') : ($saved['pid'] ?? null);
        $current = $pid !== null ? $this->identity->snapshot($pid) : null;
        if (
            $current === null || $current['uid'] !== $this->identity->getUid()
            || str_starts_with($current['state'], 'Z')
        ) {
            return $saved !== null ? $this->identity->corroborate($saved) : null;
        }
        $direct = $owner !== null && $current['ppid'] === $owner['pid'] && $current['jail'] === $owner['jail'];
        if (!$direct) {
            return $saved !== null ? $this->identity->corroborate($saved) : null;
        }
        // Foreground PHP-FPM calls setsid. Persist its observed session while its
        // direct native parent is verified, so shutdown/parent-loss recovery includes workers.
        $keys = array_flip(['pid', 'uid', 'jail', 'group', 'session', 'started']);
        if ($saved === null || array_intersect_key($saved, $keys) !== array_intersect_key($current, $keys)) {
            $lock = $this->lock($dir . '/state.lock');
            try {
                $latest = $this->read($dir . '/state.json');
                if (hash_equals($latest['launch'] ?? '', $state['launch'])) {
                    $latest['root'] = $current;
                    $this->write($dir . '/state.json', $latest);
                }
            } finally {
                fclose($lock);
            }
        }
        return $current;
    }

    private function signalMember(int $pid, string $dir, array $state, string $signal): void
    {
        $owner = $this->owner($dir, $state);
        $root = $this->root($dir, $state, $owner);
        $session = $state['session'] ?? ($owner['session'] ?? null);
        foreach ($this->members($session, $state['launch'], $owner, $root ?? ($state['root'] ?? null)) as $member) {
            if ($member['pid'] !== $pid) {
                continue;
            }
            $anchored = ($owner !== null && $member['session'] === $owner['session'])
                || ($root !== null && $member['session'] === $root['session']);
            if ($anchored) {
                $this->identity->signalSessionMember($member, $member['session'], $signal);
            } else {
                $this->identity->signalOwned($pid, $state['launch'], $signal);
            }
            return;
        }
        if ($this->identity->snapshot($pid) !== null) {
            throw new RuntimeException('Service child ownership cannot be corroborated.');
        }
    }

    private function validateStart(array $arguments, string $cwd, int $restarts, int $delay): void
    {
        if (
            !is_executable($this->launcher)
            || !is_executable($this->php)
            || $arguments === []
            || count($arguments) > 64
            || !is_string($arguments[0])
            || !str_starts_with($arguments[0], '/')
            || !is_executable($arguments[0])
            || !is_dir($cwd)
        ) {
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
    private function lock(string $path, int $operation = LOCK_EX): mixed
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
        $mode = match ($operation) {
            LOCK_SH => LOCK_SH | LOCK_NB,
            LOCK_EX => LOCK_EX | LOCK_NB,
            default => throw new RuntimeException('Invalid native lock mode.'),
        };
        do {
            if (flock($file, $mode)) {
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
