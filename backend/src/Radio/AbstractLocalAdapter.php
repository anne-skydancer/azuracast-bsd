<?php

declare(strict_types=1);

namespace App\Radio;

use App\Container\EntityManagerAwareTrait;
use App\Container\EnvironmentAwareTrait;
use App\Container\LoggerAwareTrait;
use App\Entity\Api\LogType;
use App\Entity\Station;
use App\Exception\Supervisor\AlreadyRunningException;
use App\Exception\Supervisor\NotRunningException;
use App\Exception\SupervisorException;
use App\Http\Router;
use App\Radio\Backend\BackendInterface;
use App\Service\Native\Lifecycle;
use GuzzleHttp\Client;
use Psr\EventDispatcher\EventDispatcherInterface;
use RuntimeException;
use Supervisor\Exception\Fault;
use Supervisor\Exception\SupervisorException as SupervisorLibException;
use Supervisor\ProcessStates;
use Supervisor\SupervisorInterface;
use Symfony\Component\Filesystem\Filesystem;
use Throwable;

abstract class AbstractLocalAdapter
{
    use LoggerAwareTrait;
    use EntityManagerAwareTrait;
    use EnvironmentAwareTrait;

    public function __construct(
        protected Lifecycle $lifecycle,
        protected EventDispatcherInterface $dispatcher,
        protected Router $router,
        protected Client $httpClient,
    ) {
    }

    /**
     * Write configuration from Station object to the external service.
     *
     * @param Station $station
     *
     * @return bool Whether the newly written configuration differs from what was already on disk.
     */
    public function write(Station $station): bool
    {
        $configPath = $this->getConfigurationPath($station);
        if (null === $configPath) {
            return false;
        }

        $fsUtils = new Filesystem();

        try {
            $currentConfig = $fsUtils->readFile($configPath);
        } catch (Throwable) {
            $currentConfig = '';
        }

        $newConfig = $this->getCurrentConfiguration($station) ?? '';
        $this->verifyConfiguration($newConfig);

        $fsUtils->dumpFile(
            $configPath,
            $newConfig
        );

        if ($this->usesNativeLifecycle()) {
            chmod($configPath, 0600);
        }

        return 0 !== strcmp($currentConfig, $newConfig);
    }

    public function verifyConfiguration(string $configuration): void
    {
        if ($this instanceof BackendInterface) {
            $this->verifyConfig($configuration);
        }
    }

    /**
     * Generate the configuration for this adapter as it would exist with current database settings.
     *
     * @param Station $station
     *
     */
    public function getCurrentConfiguration(Station $station): ?string
    {
        return null;
    }

    /**
     * Returns the main path where configuration data is stored for this adapter.
     *
     */
    public function getConfigurationPath(Station $station): ?string
    {
        return null;
    }

    /**
     * Resolve the Supervisor client to use for a given station.
     *
     * Extension point: the default implementation always returns the DI-injected, same-host
     * supervisor instance. Subclasses (e.g. Icecast) may override this to build a client
     * pointed at a remote supervisord when the station's frontend runs in a different jail/host.
     */
    protected function getSupervisor(Station $station): SupervisorInterface
    {
        return $this->lifecycle->comparison();
    }

    /**
     * Public accessor for {@see getSupervisor()}.
     *
     * Configuration manages the supervisord config files/groups/reloads for both the backend
     * and frontend adapters of a station, but isn't a subclass of either, so it needs a way to
     * resolve each adapter's own (possibly remote) Supervisor client from the outside.
     * getSupervisor() itself stays protected -- this is a thin public wrapper around it, not a
     * visibility change to the extension point.
     */
    public function resolveSupervisor(Station $station): SupervisorInterface
    {
        return $this->getSupervisor($station);
    }

    public function usesNativeLifecycle(): bool
    {
        return $this->lifecycle->isNative();
    }

    /** Structured commands are defined by typed adapters, never by HTTP parameters. */
    public function isExternallyManaged(Station $station): bool
    {
        return false;
    }

    public function getCommandArguments(Station $station): ?array
    {
        return null;
    }

    public function getLifecycleStatus(Station $station): ?array
    {
        if (!$this->usesNativeLifecycle()) {
            return null;
        }
        $status = $this->lifecycle->manager()->status($this->getSupervisorProgramName($station));
        if (
            $this->isExternallyManaged($station) && $status['processes'] === []
            && in_array($status['phase'], ['unregistered', 'stopped', 'owner_exited', 'restart_limit_reached'], true)
        ) {
            return ['desired' => 'external', 'phase' => 'externally_managed', 'processes' => [],
                'child_pid' => null, 'ready' => null];
        }
        return $status;
    }

    /** Unknown ownership is never proof that the old playback execution ended. */
    public function isConfirmedDead(Station $station): bool
    {
        if (!$this->usesNativeLifecycle()) {
            $payload = $this->getSupervisor($station)->getProcess($this->getSupervisorFullName($station))->getPayload();
            return (int)($payload['pid'] ?? -1) === 0
                && in_array($payload['statename'] ?? '', ['STOPPED', 'EXITED', 'FATAL', 'BACKOFF'], true);
        }
        $status = $this->getLifecycleStatus($station);
        return $status !== null && $status['processes'] === []
            && in_array($status['phase'], ['stopped', 'unregistered', 'restart_limit_reached', 'owner_exited'], true);
    }

    /**
     * Indicate if the adapter in question is installed on the server.
     */
    public function isInstalled(): bool
    {
        return (null !== $this->getBinary());
    }

    /**
     * Return the binary executable location for this item.
     *
     * @return string|null Returns either the path to the binary if it exists or null for no binary.
     */
    public function getBinary(): ?string
    {
        return null;
    }

    /**
     * Check if the service is running.
     *
     * @param Station $station
     */
    public function isRunning(Station $station): bool
    {
        if (!$this->hasCommand($station)) {
            return false;
        }

        if ($this->usesNativeLifecycle()) {
            $status = $this->getLifecycleStatus($station);
            return $status !== null && $status['phase'] === 'alive' && $status['child_pid'] !== null;
        }

        $programName = $this->getSupervisorFullName($station);

        try {
            $process = $this->getSupervisor($station)->getProcess($programName);
            return $process->isRunning()
                || ($process->getState() === ProcessStates::Starting
                    && ($process->getPayload()['pid'] ?? 0) > 0);
        } catch (Fault\BadNameException) {
            return false;
        }
    }

    /**
     * Return a boolean indicating whether the adapter has an executable command associated with it.
     *
     * @param Station $station
     */
    public function hasCommand(Station $station): bool
    {
        if ($this->environment->isTesting() || !$station->is_enabled) {
            return false;
        }

        return $this->usesNativeLifecycle()
            ? $this->getCommandArguments($station) !== null
            : $this->getCommand($station) !== null;
    }

    /**
     * Return the shell command required to run the program.
     */
    public function getCommand(Station $station): ?string
    {
        return null;
    }

    /**
     * Return a list of environment variables to be attached to the process when it runs.
     * Value is in the form of "Env var name" => "Env var value", both as strings.
     *
     * @return array<string, string>
     */
    public function getEnvironmentVariables(Station $station): array
    {
        return [];
    }

    /**
     * Return the program's fully qualified supervisord name.
     *
     * @param Station $station
     */
    abstract public function getSupervisorProgramName(Station $station): string;

    public function getSupervisorFullName(Station $station): string
    {
        // Each adapter (backend/frontend) has its own single-program supervisord group, named
        // identically to its program -- a common supervisord convention for single-program
        // groups. This is required (not just cosmetic): a single combined group can't span two
        // supervisord instances, which backend and frontend now may do (e.g. a remote frontend
        // jail) -- see Configuration::writeConfiguration(), which writes/reloads each adapter's
        // group independently and relies on this exact naming matching what it wrote.
        $programName = $this->getSupervisorProgramName($station);

        return sprintf('%s:%s', $programName, $programName);
    }

    /**
     * Restart the executable service.
     *
     * @param Station $station
     */
    public function restart(Station $station): void
    {
        $this->verifyConfiguration($this->getCurrentConfiguration($station) ?? '');
        if ($this->usesNativeLifecycle()) {
            if (!$this->hasCommand($station)) {
                throw new RuntimeException('Station role is disabled or externally managed.');
            }
            $arguments = $this->getCommandArguments($station);
            if ($arguments === null) {
                throw new RuntimeException('Station role has no native command.');
            }
            $this->lifecycle->manager()->restart(
                $this->getSupervisorProgramName($station),
                $arguments,
                $station->getRadioConfigDir(),
                ['TZ' => $station->timezone, ...$this->getEnvironmentVariables($station)]
            );
            return;
        }
        $this->stop($station);
        $this->start($station);
    }

    /**
     * Execute a non-destructive reload if the adapter supports it.
     *
     * @param Station $station
     */
    public function reload(Station $station): void
    {
        $this->restart($station);
    }

    /**
     * Stop the executable service.
     *
     * @param Station $station
     *
     * @throws SupervisorException
     * @throws NotRunningException
     */
    public function stop(Station $station): void
    {
        if ($this->usesNativeLifecycle()) {
            if (
                $this->isExternallyManaged($station)
                && ($this->getLifecycleStatus($station)['phase'] ?? null) === 'externally_managed'
            ) {
                throw new RuntimeException(
                    'External frontend administration is not managed by the local service account.'
                );
            }
            $status = $this->lifecycle->manager()->stop($this->getSupervisorProgramName($station));
            if ($status['phase'] !== 'stopped' && $status['phase'] !== 'unregistered') {
                throw new RuntimeException('Service shutdown is pending; replacement remains fenced.');
            }
            return;
        }
        if ($this->hasCommand($station)) {
            $programName = $this->getSupervisorFullName($station);

            try {
                $this->getSupervisor($station)->stopProcess($programName);
                $this->logger->info(
                    'Adapter "' . static::class . '" stopped.',
                    ['station_id' => $station->id, 'station_name' => $station->name]
                );
            } catch (SupervisorLibException $e) {
                $this->handleSupervisorException($e, $programName, $station);
            }
        }
    }

    /**
     * Start the executable service.
     *
     * @param Station $station
     *
     * @throws SupervisorException
     * @throws AlreadyRunningException
     */
    public function start(Station $station): void
    {
        if ($this->usesNativeLifecycle()) {
            if (!$this->hasCommand($station)) {
                throw new RuntimeException(
                    'Station role is disabled or externally managed; no local service was started.'
                );
            }
            $path = $this->getConfigurationPath($station);
            if ($path !== null && !is_file($path)) {
                $this->write($station);
            }
            if ($path !== null) {
                $this->verifyConfiguration((string)file_get_contents($path));
            }
            $arguments = $this->getCommandArguments($station);
            if ($arguments === null) {
                throw new RuntimeException('Station role has no native command.');
            }
            $this->lifecycle->manager()->start(
                $this->getSupervisorProgramName($station),
                $arguments,
                $station->getRadioConfigDir(),
                ['TZ' => $station->timezone, ...$this->getEnvironmentVariables($station)],
            );
            return;
        }
        if ($this->hasCommand($station)) {
            $programName = $this->getSupervisorFullName($station);

            try {
                $this->getSupervisor($station)->startProcess($programName);
                $this->logger->info(
                    'Adapter "' . static::class . '" started.',
                    ['station_id' => $station->id, 'station_name' => $station->name]
                );
            } catch (SupervisorLibException $e) {
                $this->handleSupervisorException($e, $programName, $station);
            }
        }
    }

    /**
     * Internal handling of any Supervisor-related exception, to add richer data to it.
     *
     * @param SupervisorLibException $e
     * @param string $programName
     * @param Station $station
     *
     * @throws SupervisorException
     */
    protected function handleSupervisorException(
        SupervisorLibException $e,
        string $programName,
        Station $station
    ): void {
        $eNew = SupervisorException::fromSupervisorLibException($e, $programName);
        $eNew->addLoggingContext('station_id', $station->id);
        $eNew->addLoggingContext('station_name', $station->name);

        throw $eNew;
    }

    /**
     * Return the logs available for this adapter for the given station.
     *
     * @return LogType[]
     */
    public function getLogTypes(Station $station): array
    {
        return [];
    }

    /**
     * Return the path where logs are written to.
     *
     * @param Station $station
     */
    public function getLogPath(Station $station): string
    {
        $configDir = $station->getRadioConfigDir();

        $classParts = explode('\\', static::class);
        $className = array_pop($classParts);

        return $configDir . '/' . strtolower($className) . '.log';
    }
}
