<?php

declare(strict_types=1);

namespace App\Service\Native;

use RuntimeException;
use Symfony\Component\Process\Process;

/** Base FreeBSD process observations. Never returns argv, environment values or credentials. */
final class ProcessIdentity
{
    private readonly int $uid;

    public function __construct()
    {
        $this->uid = (int)trim($this->run(['/usr/bin/id', '-u']));
        if ($this->uid === 0) {
            throw new RuntimeException('Run application-owned services as the configured unprivileged user.');
        }
    }

    public function getUid(): int
    {
        return $this->uid;
    }

    /** @return array{string, string} Effective account and group of the unprivileged service. */
    public function getAccountNames(): array
    {
        return [
            trim($this->run(['/usr/bin/id', '-un'])),
            trim($this->run(['/usr/bin/id', '-gn'])),
        ];
    }

    public function snapshot(int $pid): ?array
    {
        if ($pid < 2) {
            return null;
        }
        $data = $this->json([
            '/bin/ps', '--libxo', 'json', '-p', (string)$pid,
            '-o', 'pid,ppid,uid,jid,pgid,sid,lstart,state,comm',
        ], true);
        $rows = $data['process-information']['process'] ?? null;
        if (!is_array($rows)) {
            throw new RuntimeException('Native process identity is unavailable.');
        }
        return isset($rows[0]) ? $this->normalize($rows[0]) : null;
    }

    /** Inspect only the launch marker, not general process environment data. */
    public function owned(int $pid, string $launch): ?array
    {
        $this->validateLaunch($launch);
        $before = $this->snapshot($pid);
        if ($before === null || $before['uid'] !== $this->uid || str_starts_with($before['state'], 'Z')) {
            return null;
        }
        try {
            $data = $this->json(['/usr/bin/procstat', '--libxo', 'json', '-e', (string)$pid]);
        } catch (RuntimeException $error) {
            if ($this->snapshot($pid) === null) {
                return null;
            }
            throw $error;
        }
        $values = $data['procstat']['environment'][(string)$pid]['environment'] ?? null;
        if (!is_array($values)) {
            if ($this->snapshot($pid) === null) {
                return null;
            }
            // Some native daemon parents expose their exact title but no environment
            // vector. This was reproduced with full application environments. A PID or
            // name alone is insufficient: require the actual base binary and exact token.
            if ($before['name'] !== 'daemon' || $this->executable($pid) !== '/usr/sbin/daemon') {
                throw new RuntimeException('Native process ownership cannot be verified.');
            }
            $arguments = $this->json(['/usr/bin/procstat', '--libxo', 'json', '-c', (string)$pid]);
            $title = $arguments['procstat']['arguments'][(string)$pid]['arguments'] ?? null;
            $matches = is_array($title) && count($title) === 1
                && preg_match('/^daemon: azuracast-[a-z][a-z0-9_]{0,62}-'
                    . preg_quote($launch, '/') . '\\[[0-9]+\\]$/D', $title[0]) === 1;
            unset($title, $arguments);
        } else {
            $matches = in_array('AZURACAST_LAUNCH_ID=' . $launch, $values, true);
        }
        unset($values, $data);
        $after = $this->snapshot($pid);
        if (
            !$matches
            || $after === null
            || array_diff_assoc(array_diff_key($before, ['state' => true, 'name' => true]), $after) !== []
        ) {
            return null;
        }
        return $after;
    }

    /** List metadata only; callers still verify launch ownership before any signal. */
    public function processes(): array
    {
        $data = $this->json([
            '/bin/ps', '--libxo', 'json', '-U', (string)$this->uid,
            '-o', 'pid,ppid,uid,jid,pgid,sid,lstart,state,comm',
        ]);
        $rows = $data['process-information']['process'] ?? null;
        if (!is_array($rows)) {
            throw new RuntimeException('Native process enumeration is unavailable.');
        }
        return array_map($this->normalize(...), $rows);
    }

    public function executable(int $pid): ?string
    {
        if ($this->snapshot($pid) === null) {
            return null;
        }
        $data = $this->json(['/usr/bin/procstat', '--libxo', 'json', '-b', (string)$pid]);
        $path = $data['procstat']['binary'][(string)$pid]['pathname'] ?? null;
        return is_string($path) ? $path : null;
    }

    public function signalOwned(int $pid, string $launch, string $signal): void
    {
        if (!in_array($signal, ['TERM', 'KILL', 'HUP', 'USR1'], true)) {
            throw new RuntimeException('Unsupported service signal.');
        }
        if ($this->owned($pid, $launch) === null) {
            throw new RuntimeException('Refusing to signal a process outside this service launch.');
        }
        $this->run(['/bin/kill', '-' . $signal, (string)$pid]);
    }

    /** Corroborate a previously observed member of an anchored, kernel-enforced session. */
    public function corroborate(array $observed): ?array
    {
        $current = $this->snapshot($observed['pid']);
        if ($current === null || $current['uid'] !== $this->uid || str_starts_with($current['state'], 'Z')) {
            return null;
        }
        foreach (['pid', 'uid', 'jail', 'group', 'session', 'started'] as $key) {
            if ($current[$key] !== $observed[$key]) {
                return null;
            }
        }
        return $current;
    }

    /** Internal controller use only, after validating the native parent/session anchor. */
    public function signalSessionMember(array $observed, int $session, string $signal): void
    {
        if (
            !in_array($signal, ['TERM', 'KILL', 'HUP', 'USR1'], true)
            || $observed['session'] !== $session || $this->corroborate($observed) === null
        ) {
            throw new RuntimeException('Refusing to signal an uncorroborated service session member.');
        }
        $this->run(['/bin/kill', '-' . $signal, (string)$observed['pid']]);
    }

    /** Listener ownership metadata only; no connection credentials or process arguments. */
    public function listeningPids(?int $tcpPort = null, ?string $address = null): array
    {
        $arguments = ['/usr/bin/sockstat', '--libxo', 'json', '-l'];
        if ($tcpPort !== null) {
            if ($tcpPort < 1 || $tcpPort > 65535) {
                throw new RuntimeException('Invalid native readiness port.');
            }
            $arguments = [...$arguments, '-P', 'tcp', '-p', (string)$tcpPort];
        }
        $data = $this->json($arguments);
        $rows = $data['sockstat']['socket'] ?? null;
        if (!is_array($rows)) {
            throw new RuntimeException('Native listener ownership is unavailable.');
        }
        $pids = [];
        foreach ($rows as $row) {
            if (
                $address !== null && !in_array(
                    $row['local']['address'] ?? null,
                    [$address, '*', '0.0.0.0', '::'],
                    true
                )
            ) {
                continue;
            }
            if (isset($row['pid'])) {
                $pids[] = (int)$row['pid'];
            }
        }
        return array_values(array_unique($pids));
    }

    private function normalize(array $row): array
    {
        foreach (['pid', 'ppid', 'uid', 'jail-id', 'process-group', 'sid', 'start-time', 'state', 'command'] as $key) {
            if (!array_key_exists($key, $row)) {
                throw new RuntimeException('Unsupported native process identity format.');
            }
        }
        return [
            'pid' => (int)$row['pid'], 'ppid' => (int)$row['ppid'], 'uid' => (int)$row['uid'],
            'jail' => (int)$row['jail-id'], 'group' => (int)$row['process-group'], 'session' => (int)$row['sid'],
            'started' => (string)$row['start-time'],
                'state' => (string)$row['state'],
                'name' => basename(explode(' ', (string)$row['command'], 2)[0]),
        ];
    }

    private function validateLaunch(string $launch): void
    {
        if (strlen($launch) !== 32 || !ctype_xdigit($launch)) {
            throw new RuntimeException('Invalid native service launch identity.');
        }
    }

    private function json(array $arguments, bool $allowEmpty = false): array
    {
        $value = json_decode($this->run($arguments, $allowEmpty), true, flags: JSON_THROW_ON_ERROR);
        if ($allowEmpty && $value === []) {
            return ['process-information' => ['process' => []]];
        }
        if (!is_array($value)) {
            throw new RuntimeException('Invalid native process inspection response.');
        }
        return $value;
    }

    private function run(array $arguments, bool $allowEmpty = false): string
    {
        $process = new Process($arguments, env: ['LD_PRELOAD' => false, 'LD_LIBRARY_PATH' => false]);
        $process->setTimeout(2);
        $process->run();
        // Never propagate stderr/argv/environment: these are observations, not operator-visible secrets.
        if (
            !$process->isSuccessful()
            && !($allowEmpty
            && $process->getExitCode() === 1
            && $process->getErrorOutput() === '')
        ) {
            throw new RuntimeException('Native process inspection or signalling failed.');
        }
        $output = $process->getOutput();
        if (strlen($output) > 1048576) {
            throw new RuntimeException('Native process inspection exceeded its output bound.');
        }
        return $output;
    }
}
