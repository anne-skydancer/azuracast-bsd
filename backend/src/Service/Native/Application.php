<?php

declare(strict_types=1);

namespace App\Service\Native;

use App\AppFactory;
use App\Doctrine\ReloadableEntityManagerInterface;
use App\Entity\Station;
use App\Environment;
use App\Radio\Adapters;
use GuzzleHttp\Client;
use RuntimeException;
use Symfony\Component\Process\Process;
use Throwable;

/** Administrator entry point, not a resident controller. No migrations or certificate work at boot. */
final class Application
{
    public function __construct(
        private readonly Environment $environment,
        private readonly Lifecycle $lifecycle,
        private readonly Runtime $runtime,
    ) {
    }

    public function dependencies(): array
    {
        $results = [];
        foreach (['postgresql', 'valkey'] as $name) {
            $process = new Process([$this->environment->getPhpCliBinary(),
                $this->environment->getBackendDirectory() . '/bin/azuractl', 'probe', '-s', $name]);
            $process->setTimeout(3);
            try {
                $process->run();
                $results[$name] = $process->isSuccessful()
                    && (json_decode($process->getOutput(), true)['ready'] ?? false) === true;
            } catch (Throwable) {
                $results[$name] = false;
            }
        }
        return $results;
    }

    /** Explicit operational probe; bare stop/status remain independent of dependencies. */
    public function readiness(): array
    {
        $dependencies = $this->dependencies();
        $httpReady = false;
        try {
            $this->awaitHttp();
            $httpReady = true;
        } catch (Throwable) {
        }
        return ['dependencies' => $dependencies, 'owned_http_ready' => $httpReady];
    }

    public function start(): array
    {
        $this->environment->assertEnvironmentFileReady();
        $manager = $this->lifecycle->manager();
        $lock = fopen($this->environment->getNativeServiceDirectory() . '/application.lock', 'c+e');
        if ($lock === false || !flock($lock, LOCK_EX | LOCK_NB)) {
            throw new RuntimeException('An application lifecycle operation is already in progress.');
        }
        $started = [];
        try {
            $until = hrtime(true) + 30_000_000_000;
            do {
                $dependencies = $this->dependencies();
                if (!in_array(false, $dependencies, true)) {
                    break;
                }
                usleep(100000);
            } while (hrtime(true) < $until);
            if (in_array(false, $dependencies, true)) {
                throw new RuntimeException(
                    'Required dependency authentication or current application schema is unavailable.'
                );
            }
            // Validate static shared configuration before disrupting any existing service.
            foreach (array_keys($this->runtime->names()) as $name) {
                $this->runtime->validate($name);
            }
            $manager->setAdmission(true);
            foreach (array_keys($this->runtime->names()) as $name) {
                $before = $this->runtime->status($name);
                try {
                    $status = $this->runtime->start($name);
                } finally {
                    $observed = $this->runtime->status($name);
                    if (
                        isset($observed['generation'])
                        && $observed['generation'] !== ($before['generation'] ?? null)
                    ) {
                        $started[str_replace('-', '_', $name)] = $observed['generation'];
                    }
                }
                if ($name === 'nginx') {
                    $this->awaitHttp();
                }
            }
            $app = AppFactory::createApp();
            $di = $app->getContainer();
            $em = $di->get(ReloadableEntityManagerInterface::class);
            $adapters = $di->get(Adapters::class);
            $stations = [];
            $enabledStations = $em->getRepository(Station::class)->findBy([
                'is_enabled' => true,
                'has_started' => true,
            ]);
            foreach ($enabledStations as $station) {
                $stations[$station->id] = [];
                $stationAdapters = [
                    $adapters->getFrontendAdapter($station),
                    $adapters->getBackendAdapter($station),
                ];
                foreach ($stationAdapters as $adapter) {
                    if ($adapter === null || !$adapter->hasCommand($station)) {
                        continue;
                    }
                    $before = $adapter->getLifecycleStatus($station);
                    if (
                        $before === null
                        || ($before['desired'] === 'stopped' && !($before['resume'] ?? false)
                            && $before['phase'] !== 'unregistered')
                    ) {
                        continue; // An intentional station stop survives an application restart.
                    }
                    try {
                        $adapter->start($station);
                        $status = $adapter->getLifecycleStatus($station);
                        if (isset($status['generation']) && $status['generation'] !== ($before['generation'] ?? null)) {
                            $started[$adapter->getSupervisorProgramName($station)] = $status['generation'];
                        }
                        $stations[$station->id][] = $status;
                    } catch (Throwable) {
                        // One station's invalid configuration/storage does not take down independent stations.
                        $stations[$station->id][] = ['phase' => 'activation_failed', 'ready' => false];
                    }
                }
            }
            return ['dependencies' => $dependencies, 'application_http_ready' => true, 'stations' => $stations];
        } catch (Throwable $error) {
            foreach (array_reverse($started, true) as $id => $generation) {
                try {
                    $manager->stop($id, expectedGeneration: $generation);
                } catch (Throwable) {
                    // A concurrent replacement or blocked task must remain fenced, never blindly killed.
                }
            }
            throw $error;
        } finally {
            fclose($lock);
        }
    }

    private function awaitHttp(): void
    {
        $uri = $this->environment->getNativeReadinessUri()->withPath('/api/status');
        $address = trim($uri->getHost(), '[]');
        if (
            !in_array($address, ['127.0.0.1', '::1'], true)
            || !in_array($uri->getScheme(), ['http', 'https'], true)
        ) {
            throw new RuntimeException('Configure a literal loopback NATIVE_READINESS_URL for the owned web server.');
        }
        $identity = new ProcessIdentity();
        $client = new Client(['connect_timeout' => .3, 'timeout' => .5]);
        $port = $uri->getPort() ?? ($uri->getScheme() === 'https' ? 443 : 80);
        $until = hrtime(true) + 10_000_000_000;
        do {
            $nginx = $this->runtime->status('nginx');
            $fpm = $this->runtime->status('php-fpm');
            if ($nginx['phase'] === 'unregistered' || $fpm['phase'] === 'unregistered') {
                throw new RuntimeException('Owned HTTP services have not been started.');
            }
            try {
                $nginxPids = array_column($nginx['processes'], 'pid');
                $fpmPids = array_column($fpm['processes'], 'pid');
                if (
                    $nginx['phase'] === 'alive' && $fpm['phase'] === 'alive'
                    && array_intersect($nginxPids, $identity->listeningPids($port, $address)) !== []
                    && array_intersect($fpmPids, $identity->listeningPids()) !== []
                ) {
                    $response = $client->get($uri);
                    $body = json_decode((string)$response->getBody(), true);
                    if (
                        $response->getStatusCode() === 200 && ($body['online'] ?? false) === true
                        && isset($body['timestamp'])
                    ) {
                        return;
                    }
                }
            } catch (Throwable) {
            }
            usleep(100000);
        } while (hrtime(true) < $until);
        throw new RuntimeException(
            'Owned listener/application readiness failed; new components are being rolled back.'
        );
    }
}
