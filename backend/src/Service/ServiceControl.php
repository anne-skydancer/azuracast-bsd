<?php

declare(strict_types=1);

namespace App\Service;

use App\Container\EnvironmentAwareTrait;
use App\Entity\Api\Admin\ServiceData;
use App\Exception\SupervisorException;
use App\Service\Native\Application;
use App\Service\Native\Lifecycle;
use App\Service\Native\Runtime;
use InvalidArgumentException;
use Supervisor\Exception\Fault\BadNameException;
use Supervisor\Exception\Fault\NotRunningException;
use Supervisor\Exception\SupervisorException as SupervisorLibException;
use Supervisor\ProcessStates;

final class ServiceControl
{
    use EnvironmentAwareTrait;

    public function __construct(
        private readonly Lifecycle $lifecycle,
        private readonly Runtime $runtime,
        private readonly Application $nativeApplication,
        private readonly Centrifugo $centrifugo
    ) {
    }

    /** @return ServiceData[] */
    public function getServices(): array
    {
        $services = [];

        if ($this->lifecycle->isNative()) {
            foreach ($this->runtime->names() as $name => $description) {
                $status = $this->runtime->status($name);
                $services[] = new ServiceData(
                    $name,
                    $description,
                    $status['phase'] === 'alive',
                    $name !== 'php-fpm',
                    $status
                );
            }
            foreach ($this->nativeApplication->dependencies() as $name => $ready) {
                $services[] = new ServiceData(
                    $name,
                    $name === 'postgresql' ? 'PostgreSQL' : 'Valkey',
                    $ready,
                    false,
                    ['owner' => 'operating_system',
                    'phase' => $ready ? 'authenticated_ready' : 'dependency_unavailable',
                    'ready' => $ready]
                );
            }
            return $services;
        }

        foreach ($this->getServiceNames() as $name => $description) {
            try {
                $isRunning = in_array(
                    $this->lifecycle->comparison()->getProcess($name)->getState(),
                    [
                        ProcessStates::Running,
                        ProcessStates::Starting,
                    ],
                    true
                );
            } catch (BadNameException) {
                $isRunning = false;
            }

            $services[] = new ServiceData(
                $name,
                $description,
                $isRunning
            );
        }

        return $services;
    }

    public function restart(string $service): void
    {
        if ($this->lifecycle->isNative()) {
            if ($service === 'php-fpm') {
                throw new InvalidArgumentException(
                    'Use native administrator control to restart the HTTP request runtime.'
                );
            }
            $this->runtime->restart($service);
            return;
        }
        $serviceNames = $this->getServiceNames();
        if (!isset($serviceNames[$service])) {
            throw new InvalidArgumentException(
                sprintf('Service "%s" is not managed by AzuraCast.', $service)
            );
        }

        try {
            $this->lifecycle->comparison()->stopProcess($service);
        } catch (NotRunningException) {
        }

        try {
            $this->lifecycle->comparison()->startProcess($service);
        } catch (SupervisorLibException $e) {
            throw SupervisorException::fromSupervisorLibException($e, $service);
        }
    }

    public function getServiceNames(): array
    {
        if ($this->lifecycle->isNative()) {
            return $this->runtime->names();
        }
        $services = [
            'cron' => __('Runs routine synchronized tasks'),
            'postgresql' => __('Database'),
            'nginx' => __('Web server'),
            'php-fpm' => __('PHP FastCGI Process Manager'),
            'php-nowplaying' => __('Now Playing manager service'),
            'php-worker' => __('PHP queue processing worker'),
            'redis' => __('Cache'),
            'sftpgo' => __('SFTP service'),
            'centrifugo' => __('Live Now Playing updates'),
            'vite' => __('Frontend Assets'),
        ];

        if (!$this->centrifugo->isSupported()) {
            unset($services['centrifugo']);
        }

        if (!$this->environment->useLocalDatabase()) {
            unset($services['postgresql']);
        }

        if (!$this->environment->useLocalRedis()) {
            unset($services['redis']);
        }

        // Outside Docker (i.e. the FreeBSD jail deployment), cron and
        // Valkey/Redis run as native OS services (cron(8), rc.d valkey)
        // rather than supervisord programs, so the supervisord-backed
        // health check and restart controls cannot see or manage them.
        // Listing them here would permanently flag healthy services as
        // "Not Running" on the admin dashboard.
        if (!$this->environment->isDocker()) {
            unset($services['cron'], $services['redis'], $services['postgresql']);
        }

        if (!$this->environment->isDevelopment()) {
            unset($services['vite']);
        }

        return $services;
    }
}
