<?php

declare(strict_types=1);

namespace App\Service\Native;

use App\Environment;
use RuntimeException;
use Symfony\Component\Process\Process;
use Throwable;

/** Fixed application-owned services; OS dependency daemons are observation-only. */
final class Runtime
{
    public function __construct(
        private readonly Environment $environment,
        private readonly Lifecycle $lifecycle,
    ) {
    }

    public function names(): array
    {
        $names = ['php-fpm' => 'PHP FastCGI', 'nginx' => 'Web server',
            'php-worker' => 'PHP queue worker', 'php-nowplaying' => 'Now-playing manager'];
        $settings = $this->environment->getNativeServicesSettings();
        foreach (['centrifugo' => 'Live now-playing updates', 'sftpgo' => 'SFTP'] as $name => $description) {
            if ($settings[$name . '_enabled']) {
                $names[$name] = $description;
            }
        }
        return $names;
    }

    /** Native cron starts one owned finite task; shutdown uses the same component registry. */
    public function schedule(): array
    {
        $manager = $this->lifecycle->manager();
        if (
            !$manager->admissionOpen()
            || $manager->status('php_worker')['desired'] !== 'running'
        ) {
            return ['phase' => 'scheduler_disabled', 'ready' => false];
        }
        return $manager->start(
            'php_scheduler',
            [$this->environment->getPhpCliBinary(),
            $this->environment->getBackendDirectory() . '/bin/console', 'azuracast:sync:run'],
            $this->environment->getBaseDirectory(),
            restarts: 0
        );
    }

    public function status(string $name): array
    {
        return $this->lifecycle->manager()->status($this->id($name));
    }

    public function start(string $name): array
    {
        [$arguments, $cwd, $cycle] = $this->definition($name);
        $this->validate($name);
        $manager = $this->lifecycle->manager();
        $status = $manager->start($this->id($name), $arguments, $cwd, cycle: $cycle);
        $until = hrtime(true) + 5_000_000_000;
        do {
            if ($status['phase'] === 'alive' && $status['attempts'] > 0) {
                return $status; // Process admission only; HTTP/dependency/audio readiness is separate.
            }
            if (in_array($status['phase'], ['restart_limit_reached', 'owner_exited', 'orphaned'], true)) {
                break;
            }
            usleep(20000);
            $status = $manager->status($this->id($name));
        } while (hrtime(true) < $until);
        throw new RuntimeException('Native service did not reach verified process admission: ' . $name . '.');
    }

    public function stop(string $name): array
    {
        return $this->lifecycle->manager()->stop($this->id($name));
    }

    public function restart(string $name): array
    {
        $this->validate($name);
        [$arguments, $cwd, $cycle] = $this->definition($name);
        return $this->lifecycle->manager()->restart($this->id($name), $arguments, $cwd, cycle: $cycle);
    }

    public function signal(string $name, string $signal): void
    {
        if ($name !== 'nginx' || !in_array($signal, ['HUP', 'USR1'], true)) {
            throw new RuntimeException('This service does not provide a qualified safe reload operation.');
        }
        if ($signal === 'HUP') {
            $this->validate($name);
        }
        $this->lifecycle->manager()->signal($this->id($name), $signal);
    }

    /** Native log rotation does not restart services or depend on database availability. */
    public function reopenLogs(): array
    {
        $manager = $this->lifecycle->manager();
        $settings = $this->environment->getNativeServicesSettings();
        $results = [];
        foreach ($manager->registered() as $id) {
            $status = $manager->status($id);
            $results[$id] = ['phase' => $status['phase']];
            if ($status['phase'] !== 'alive') {
                continue;
            }
            try {
                $manager->reopenOutputLog($id);
                if ($id === 'nginx') {
                    $manager->signal($id, 'USR1', $settings['nginx_binary']);
                } elseif ($id === 'php_fpm') {
                    $manager->signal($id, 'USR1', $settings['fpm_binary']);
                } elseif (preg_match('/^station_[1-9][0-9]*_frontend$/D', $id)) {
                    $manager->signal($id, 'HUP', $this->environment->getIcecastBinary());
                }
            } catch (Throwable) {
                $results[$id]['error'] = 'owned_log_reopen_failed';
            }
        }
        return $results;
    }

    public function validate(string $name): void
    {
        [$arguments, $cwd] = $this->definition($name);
        $test = match ($name) {
            'nginx' => [...$arguments, '-t'],
            'php-fpm' => [...$arguments, '-t'],
            default => null,
        };
        if ($test === null) {
            return;
        }
        $process = new Process($test, $cwd);
        $process->setTimeout(5);
        $process->run();
        if (!$process->isSuccessful()) {
            // Parser output can contain private paths/configuration; keep it in private operator logs.
            throw new RuntimeException('Service configuration validation failed for ' . $name . '.');
        }
    }

    /** Stops without constructing the PHP application, database, cache or station entities. */
    public function shutdown(): array
    {
        $manager = $this->lifecycle->manager();
        $lock = fopen($this->environment->getNativeServiceDirectory() . '/application.lock', 'c+e');
        if ($lock === false || !flock($lock, LOCK_EX | LOCK_NB)) {
            throw new RuntimeException('An application lifecycle operation is already in progress.');
        }
        try {
            $manager->setAdmission(false);
            $ids = $manager->registered();
        // Keep callback HTTP/FPM available until engines have flushed durable feedback.
            $priority = static fn(string $id): int => match (true) {
                str_ends_with($id, '_backend') => 0,
                str_ends_with($id, '_frontend') => 1,
                $id === 'nginx' => 3,
                $id === 'php_fpm' => 4,
                default => 2,
            };
            usort($ids, static fn($a, $b) => $priority($a) <=> $priority($b));
            $results = [];
            foreach ($ids as $id) {
                try {
                    $results[$id] = $manager->stop($id, preserveIntent: true);
                } catch (Throwable) {
                    $results[$id] = ['phase' => 'observation_failed', 'ready' => false];
                }
            }
            return $results;
        } finally {
            fclose($lock);
        }
    }

    private function id(string $name): string
    {
        if (!isset($this->names()[$name])) {
            throw new RuntimeException('Service is not enabled or managed by this application.');
        }
        return str_replace('-', '_', $name);
    }

    private function definition(string $name): array
    {
        $this->id($name);
        $settings = $this->environment->getNativeServicesSettings();
        $base = $this->environment->getBaseDirectory();
        $console = [$this->environment->getPhpCliBinary(), $this->environment->getBackendDirectory() . '/bin/console'];
        return match ($name) {
            'nginx' => [[$settings['nginx_binary'], '-e', rtrim($settings['nginx_prefix'], '/') . '/error.log',
                '-p', $settings['nginx_prefix'],
                '-c', $settings['nginx_config'], '-g', 'daemon off;'], $base, false],
            'php-fpm' => [[$settings['fpm_binary'], '-F', '-y', $settings['fpm_config']], $base, false],
            'php-worker' => [[...$console, 'azuracast:queue:process'], $base, true],
            'php-nowplaying' => [[...$console, 'azuracast:sync:nowplaying'], $base, true],
            'centrifugo' => [[$settings['centrifugo_binary'], '-c', $settings['centrifugo_config']], $base, false],
            'sftpgo' => [[$settings['sftpgo_binary'], '--config-dir=' . $settings['sftpgo_config_dir'],
                'serve', '-l', ''], $settings['sftpgo_config_dir'], false],
            default => throw new RuntimeException('Unknown application service.'),
        };
    }
}
