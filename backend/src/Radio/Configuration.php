<?php

declare(strict_types=1);

namespace App\Radio;

use App\Container\EntityManagerAwareTrait;
use App\Container\EnvironmentAwareTrait;
use App\Entity\Enums\PlaylistTypes;
use App\Entity\Repository\StationPlaylistMediaRepository;
use App\Entity\Station;
use App\Entity\StationPlaylist;
use App\Exception;
use App\Radio\Enums\BackendAdapters;
use App\Radio\Enums\FrontendAdapters;
use App\Service\Native\Lifecycle;
use InvalidArgumentException;
use RuntimeException;
use Supervisor\Exception\SupervisorException;
use Supervisor\SupervisorInterface;
use Symfony\Component\Filesystem\Filesystem;
use Throwable;

final class Configuration
{
    use EntityManagerAwareTrait;
    use EnvironmentAwareTrait;

    public const int DEFAULT_PORT_MIN = 8000;
    public const int DEFAULT_PORT_MAX = 8499;

    /** Per-adapter supervisord config file names, one per station config dir. */
    public const string SUPERVISOR_CONF_BACKEND = 'supervisord.backend.conf';
    public const string SUPERVISOR_CONF_FRONTEND = 'supervisord.frontend.conf';

    /**
     * The pre-split (backend + frontend combined into one group/file) config file name. No
     * longer written, but a station's config dir may still have one left over from before an
     * upgrade; writeConfiguration()/removeConfiguration() best-effort clean it up.
     */
    public const string LEGACY_SUPERVISOR_CONF = 'supervisord.conf';

    public const array PROTECTED_PORTS = [
        5432, // PostgreSQL
        6010, // Nginx internal
        6379, // Redis
        8080, // Common debug port
        80,   // HTTP
        443,  // HTTPS
        2022, // SFTP
    ];

    public function __construct(
        private readonly Adapters $adapters,
        private readonly StationPlaylistMediaRepository $spmRepo,
        private readonly Lifecycle $lifecycle,
    ) {
    }

    public function initializeConfiguration(Station $station): void
    {
        // Ensure port configuration exists
        $this->assignRadioPorts($station);

        // Clear station caches and generate API adapter key if none exists.
        if (empty($station->adapter_api_key)) {
            $station->generateAdapterApiKey();
        }

        // Ensure all directories exist.
        $station->ensureDirectoriesExist();

        // Check for at least one playlist, and create one if it doesn't exist.
        $defaultPlaylists = $station->playlists->filter(
            function (StationPlaylist $row) {
                return $row->is_enabled && PlaylistTypes::default() === $row->type;
            }
        );

        if (0 === $defaultPlaylists->count()) {
            $defaultPlaylist = new StationPlaylist($station);
            $defaultPlaylist->name = 'default';
            $this->em->persist($defaultPlaylist);
        }

        $this->em->persist($station);
        foreach ($station->getAllStorageLocations() as $storageLocation) {
            $this->em->persist($storageLocation);
        }

        $this->em->flush();

        $this->spmRepo->resetAllQueues($station);
    }

    /**
     * Write all configuration changes to the filesystem and reload supervisord.
     *
     * Each adapter (backend/frontend) gets its own independent supervisord group and config
     * file -- see getSupervisorConfPath() and buildAdapterSupervisorConfig(). This is required
     * because backend and frontend may run under different (local vs. remote) supervisord
     * instances; a single group spanning two supervisord instances isn't a real concept, and
     * writing one combined file into both jails would make each try to launch a program it has
     * no binary for. For the common co-located case (both local, the default), the net
     * externally observable behavior is unchanged: both groups just happen to live on the same
     * supervisord instance.
     */
    public function writeConfiguration(
        Station $station,
        bool $reloadSupervisor = true,
        bool $forceRestart = false,
        bool $attemptReload = true
    ): void {
        if ($this->environment->isTesting()) {
            return;
        }

        $this->initializeConfiguration($station);

        $frontendEnum = $station->frontend_type;
        $backendEnum = $station->backend_type;

        $frontend = $this->adapters->getFrontendAdapter($station);
        $backend = $this->adapters->getBackendAdapter($station);

        // If no processes need to be managed, remove any existing config.
        if (
            (null === $frontend || !$frontend->hasCommand($station))
            && (null === $backend || !$backend->hasCommand($station))
        ) {
            $this->removeLocalServices($station, $reloadSupervisor, true);
            throw new RuntimeException('Station has no local services.');
        }

        if (!$station->has_started) {
            $this->removeLocalServices($station, $reloadSupervisor);
            throw new RuntimeException('Station has not started yet.');
        }

        if (!$station->is_enabled) {
            $this->removeLocalServices($station, $reloadSupervisor);
            throw new RuntimeException('Station is disabled.');
        }

        // Validate before replacing any working adapter/supporting configuration.
        $backend?->verifyConfig($backend->getCurrentConfiguration($station));
        if ($frontend !== null && $frontend->hasCommand($station)) {
            $frontend->verifyConfiguration($frontend->getCurrentConfiguration($station) ?? '');
        }

        if ($this->lifecycle->isNative()) {
            $this->writeNativeConfiguration($station, $frontend, $backend, $reloadSupervisor, $forceRestart);
            return;
        }

        // Build and write each adapter's own supervisord config (or remove any stale file for
        // it, if it no longer has a command to run).
        $backendConfigContent = $this->buildAdapterSupervisorConfig($station, $backend);
        $frontendConfigContent = $this->buildAdapterSupervisorConfig($station, $frontend);

        self::writeOrRemoveAdapterConfigFile(
            self::getSupervisorConfPath($station, 'backend'),
            $backendConfigContent
        );
        self::writeOrRemoveAdapterConfigFile(
            self::getSupervisorConfPath($station, 'frontend'),
            $frontendConfigContent
        );

        // Best-effort cleanup of a pre-split combined config file left over from before an
        // upgrade.
        @unlink(self::getLegacySupervisorConfPath($station));

        // Write supporting configurations.
        $frontend?->write($station);
        $backend?->write($station);

        $this->markAsStarted($station);

        // Reload Supervisord and process groups, once per adapter that has a command, each
        // through that adapter's own resolved (possibly remote) Supervisor client. For the
        // common co-located case, both resolve to the same local instance, so this issues two
        // reloads against the same supervisord -- that's fine and correct, not a bug to
        // optimize away.
        if ($reloadSupervisor) {
            // Matches the pre-split "attempt a soft reload" gate exactly: if reload is allowed
            // at all and either side is reload-capable, prefer reload() (which itself
            // gracefully falls back to a hard restart on adapters that don't override it) over
            // an unconditional stop/start of the whole group.
            $softReloadEligible = $attemptReload
                && ($backendEnum->isEnabled() || $frontendEnum->supportsReload());

            if (null !== $backend && null !== $backendConfigContent) {
                $this->reloadAdapterGroup($station, $backend, $forceRestart, $softReloadEligible);
            }

            if (null !== $frontend && null !== $frontendConfigContent) {
                $this->reloadAdapterGroup($station, $frontend, $forceRestart, $softReloadEligible);
            }
        }
    }

    /** Stage validated adapter configurations before activating either service. */
    private function writeNativeConfiguration(
        Station $station,
        ?AbstractLocalAdapter $frontend,
        ?AbstractLocalAdapter $backend,
        bool $activate,
        bool $force,
    ): void {
        $snapshots = [];
        $changed = [];
        $fs = new Filesystem();
        try {
            foreach (['frontend' => $frontend, 'backend' => $backend] as $role => $adapter) {
                if ($adapter === null || !$adapter->hasCommand($station)) {
                    continue;
                }
                $path = $adapter->getConfigurationPath($station);
                if ($path !== null) {
                    $previous = is_file($path) ? file_get_contents($path) : null;
                    if ($previous === false) {
                        throw new RuntimeException(
                            'Existing station configuration could not be read; refusing replacement.'
                        );
                    }
                    $snapshots[$path] = $previous;
                }
                $changed[$role] = $adapter->write($station);
            }
        } catch (Throwable $error) {
            foreach ($snapshots as $path => $previous) {
                if ($previous === null) {
                    $fs->remove($path);
                } else {
                    $fs->dumpFile($path, $previous);
                }
            }
            throw $error;
        }
        if ($activate) {
            // A changed adapter type must not make its old registered process unreachable.
            foreach (['backend' => $backend, 'frontend' => $frontend] as $role => $adapter) {
                if ($adapter === null || !$adapter->hasCommand($station)) {
                    $status = $this->lifecycle->manager()->stop(self::getSupervisorProgramName($station, $role));
                    if (!in_array($status['phase'], ['stopped', 'unregistered'], true)) {
                        throw new RuntimeException(
                            'Retired station role is still stopping; configuration activation is pending.'
                        );
                    }
                }
            }
            foreach (['frontend' => $frontend, 'backend' => $backend] as $role => $adapter) {
                if ($adapter === null || !array_key_exists($role, $changed)) {
                    continue;
                }
                if (($force || $changed[$role]) && $adapter->isRunning($station)) {
                    $adapter->restart($station);
                } else {
                    $adapter->start($station);
                }
            }
        }
        $this->markAsStarted($station);
    }

    /**
     * Build the supervisord config content (one `[group:]` + one `[program:]` block) for a
     * single adapter.
     *
     * @return string|null The config file content, or null if the adapter has no command to
     *                      run (the caller should remove any stale file for it in that case).
     */
    private function buildAdapterSupervisorConfig(
        Station $station,
        ?AbstractLocalAdapter $adapter
    ): ?string {
        if (null === $adapter || !$adapter->hasCommand($station)) {
            return null;
        }

        // The group is named identically to its one program -- see
        // AbstractLocalAdapter::getSupervisorFullName(), which relies on this exact naming to
        // resolve "group:program" specifiers for start/stop/isRunning.
        $programName = $adapter->getSupervisorProgramName($station);

        $configLines = [
            'user' => $this->environment->getServiceUser(),
            'priority' => 950,
            'startsecs' => 10,
            'startretries' => 5,
            'command' => $adapter->getCommand($station),
            'directory' => $station->getRadioConfigDir(),
            'environment' => self::buildEnvironment([
                'TZ' => $station->timezone,
                ...$adapter->getEnvironmentVariables($station),
            ]),
            // Upstream writes autostart=false for everything and relies on the PHP side
            // starting the group right after writing the config -- fine when PHP and
            // supervisord share one host and one lifetime (Docker). In the split-jail
            // deployment each supervisord has its own boot timeline, and cold host boots
            // proved BOTH halves of the PHP-driven start unreliable (reference install,
            // real power cuts): the frontend's supervisord loads this config long after
            // the webapp rc.d's radio:restart already fired, and that radio:restart
            // itself can abort mid-flight when the remote (still-booting) icecast jail's
            // supervisord refuses its XML-RPC connection -- observed leaving the BACKEND
            // stopped too. So: every generated station program autostarts, and a booted
            // supervisord brings its own programs up with zero cross-jail choreography.
            // Trade-off, accepted deliberately: a station an operator stopped by hand
            // resumes after a jail/host reboot -- for a radio appliance, coming back
            // playing is the right default.
            'autostart' => 'true',
            'autorestart' => 'true',
            'stdout_logfile' => $adapter->getLogPath($station),
            'stdout_logfile_maxbytes' => '5MB',
            'stdout_logfile_backups' => '5',
            'redirect_stderr' => 'true',
            'stdout_events_enabled' => 'true',
            'stderr_events_enabled' => 'true',
        ];

        $supervisorConfig = [
            '[group:' . $programName . ']',
            'programs=' . $programName,
            '',
            '[program:' . $programName . ']',
        ];

        foreach ($configLines as $configKey => $configValue) {
            $supervisorConfig[] = $configKey . '=' . $configValue;
        }
        $supervisorConfig[] = '';

        return implode("\n", $supervisorConfig);
    }

    private static function writeOrRemoveAdapterConfigFile(string $configFile, ?string $content): void
    {
        if (null === $content) {
            @unlink($configFile);
            return;
        }

        file_put_contents($configFile, $content);
    }

    /**
     * Reload supervisord for the given adapter's own group, using its own resolved (possibly
     * remote) Supervisor client, and force-restart it if requested and the reload sweep didn't
     * already pick up the change on its own.
     */
    private function reloadAdapterGroup(
        Station $station,
        AbstractLocalAdapter $adapter,
        bool $forceRestart,
        bool $softReloadEligible
    ): void {
        $groupName = $adapter->getSupervisorProgramName($station);
        $supervisor = $adapter->resolveSupervisor($station);

        $affectedGroups = $this->reloadSupervisor($supervisor);
        $wasRestarted = in_array($groupName, $affectedGroups, true);

        if ($wasRestarted || !$forceRestart) {
            return;
        }

        try {
            if ($softReloadEligible) {
                $adapter->reload($station);
            } else {
                $supervisor->stopProcessGroup($groupName);
                $supervisor->startProcessGroup($groupName);
            }
        } catch (SupervisorException) {
        }
    }

    private function removeLocalServices(
        Station $station,
        bool $reloadSupervisor = true,
        bool $isRemoteOnly = false
    ): void {
        $station->has_started = $isRemoteOnly;
        $station->needs_restart = false;
        $station->current_streamer = null;
        $station->current_song = null;

        $this->em->persist($station);
        $this->em->flush();

        $this->removeConfiguration($station, $reloadSupervisor);
    }

    private function markAsStarted(Station $station): void
    {
        $station->has_started = true;
        $station->needs_restart = false;
        $station->current_streamer = null;
        $station->current_song = null;

        $this->em->persist($station);
        $this->em->flush();
    }

    /**
     * Trigger a supervisord reload (on the given Supervisor client) and restart all relevant
     * services.
     *
     * @return string[] The names of the groups supervisord's own reload sweep added/changed.
     */
    private function reloadSupervisor(SupervisorInterface $supervisor): array
    {
        return $supervisor->reloadAndApplyConfig()->getAffected();
    }

    /**
     * Assign the first available port range to this station, or ensure it already is configured properly.
     */
    public function assignRadioPorts(Station $station, bool $force = false): void
    {
        if (
            $station->frontend_type->isEnabled()
            || $station->backend_type->isEnabled()
        ) {
            $frontendConfig = $station->frontend_config;
            $backendConfig = $station->backend_config;

            // empty() rather than upstream's strict null check: the UI's
            // broadcasting form serializes a blank port field as 0, which
            // the null check treated as "assigned" -- observed live as a
            // station whose engine tried to bind its control API to port
            // 0+4=4 ("Permission denied") and crash-looped. Port 0 is
            // never a real assignment; treat it as absent.
            $basePort = $frontendConfig->port;
            if ($force || empty($basePort)) {
                $basePort = $this->getFirstAvailableRadioPort($station);

                $frontendConfig->port = $basePort;
                $station->frontend_config = $frontendConfig;
            }

            $djPort = $backendConfig->dj_port;
            if ($force || empty($djPort)) {
                $backendConfig->dj_port = $basePort + 5;
                $station->backend_config = $backendConfig;
            }

            $telnetPort = $backendConfig->telnet_port;
            if ($force || empty($telnetPort)) {
                $backendConfig->telnet_port = $basePort + 4;
                $station->backend_config = $backendConfig;
            }

            $this->em->persist($station);
        }
    }

    /**
     * Determine the first available 10-port block that has no stations occupying it.
     */
    public function getFirstAvailableRadioPort(?Station $station = null): int
    {
        $usedPorts = $this->getUsedPorts($station);

        // Iterate from port 8000 to 9000, in increments of 10
        $protectedPorts = self::PROTECTED_PORTS;

        $portMin = $this->environment->getAutoAssignPortMin();
        $portMax = $this->environment->getAutoAssignPortMax();

        for ($port = $portMin; $port <= $portMax; $port += 10) {
            if (in_array($port, $protectedPorts, true)) {
                continue;
            }

            $rangeInUse = false;
            for ($i = $port; $i < $port + 10; $i++) {
                if (isset($usedPorts[$i])) {
                    $rangeInUse = true;
                    break;
                }
            }

            if (!$rangeInUse) {
                return $port;
            }
        }

        throw new Exception('This installation has no available ports for new radio stations.');
    }

    /**
     * Get an array of all used ports across the system, except the ones used by the station specified (if specified).
     *
     * @return array<int, array{
     *   id: int,
     *   name: string
     * }>
     */
    public function getUsedPorts(?Station $exceptStation = null): array
    {
        static $usedPorts;

        if (null === $usedPorts) {
            $usedPorts = [];

            // Get all station used ports.
            $stationConfigs = $this->em->createQuery(
                <<<'DQL'
                    SELECT s.id, s.name, s.frontend_type, s.frontend_config_raw AS frontend_config,
                        s.backend_type, s.backend_config_raw AS backend_config
                    FROM App\Entity\Station s
                DQL
            )->getArrayResult();

            /** @var array<array-key, int|string|array> $row */
            foreach ($stationConfigs as $row) {
                $stationReference = ['id' => $row['id'], 'name' => $row['name']];

                if ($row['frontend_type'] !== FrontendAdapters::Remote->value) {
                    $frontendConfig = (array)$row['frontend_config'];

                    if (!empty($frontendConfig['port'])) {
                        $port = (int)$frontendConfig['port'];
                        $usedPorts[$port] = $stationReference;
                    }
                }

                if ($row['backend_type'] !== BackendAdapters::None->value) {
                    $backendConfig = (array)$row['backend_config'];

                    // For DJ port, consider both the assigned port and port+1 to be reserved and in-use.
                    if (!empty($backendConfig['dj_port'])) {
                        $port = (int)$backendConfig['dj_port'];
                        $usedPorts[$port] = $stationReference;
                        $usedPorts[$port + 1] = $stationReference;
                    }
                    if (!empty($backendConfig['telnet_port'])) {
                        $port = (int)$backendConfig['telnet_port'];
                        $usedPorts[$port] = $stationReference;
                    }
                }
            }
        }

        if (null !== $exceptStation && isset($exceptStation->id)) {
            return array_filter(
                $usedPorts,
                static function ($stationReference) use ($exceptStation) {
                    return ($stationReference['id'] !== $exceptStation->id);
                }
            );
        }

        return $usedPorts;
    }

    /**
     * Remove configuration (i.e. prior to station removal) and trigger a Supervisor refresh.
     *
     * Mirrors the split from writeConfiguration(): each adapter's group/file is stopped,
     * removed, and reloaded independently via its own resolved Supervisor client.
     *
     * @param Station $station
     */
    public function removeConfiguration(
        Station $station,
        bool $reloadSupervisor = true
    ): void {
        if ($this->environment->isTesting()) {
            return;
        }

        if ($this->lifecycle->isNative()) {
            if ($reloadSupervisor) {
                foreach (['backend', 'frontend'] as $role) {
                    $status = $this->lifecycle->manager()->stop(self::getSupervisorProgramName($station, $role));
                    if (!in_array($status['phase'], ['stopped', 'unregistered'], true)) {
                        throw new RuntimeException(
                            'Station shutdown is pending; configuration removal was not completed.'
                        );
                    }
                }
            }
            return;
        }

        $frontend = $this->adapters->getFrontendAdapter($station);
        $backend = $this->adapters->getBackendAdapter($station);

        $this->removeAdapterConfiguration($station, $backend, 'backend', $reloadSupervisor);
        $this->removeAdapterConfiguration($station, $frontend, 'frontend', $reloadSupervisor);

        // Best-effort cleanup of a pre-split combined config file left over from before an
        // upgrade.
        @unlink(self::getLegacySupervisorConfPath($station));
    }

    private function removeAdapterConfiguration(
        Station $station,
        ?AbstractLocalAdapter $adapter,
        string $category,
        bool $reloadSupervisor
    ): void {
        $configPath = self::getSupervisorConfPath($station, $category);

        if (null === $adapter) {
            @unlink($configPath);
            return;
        }

        if ($this->lifecycle->isNative()) {
            if ($reloadSupervisor) {
                $adapter->stop($station);
            }
            // Historical files are left untouched; native control never loads or writes them.
            return;
        }

        $groupName = $adapter->getSupervisorProgramName($station);
        $supervisor = $adapter->resolveSupervisor($station);

        // Try forcing the group to stop, but don't hard-fail if it doesn't.
        if ($reloadSupervisor) {
            try {
                $supervisor->stopProcessGroup($groupName);
                $supervisor->removeProcessGroup($groupName);
            } catch (SupervisorException) {
            }
        }

        @unlink($configPath);

        if ($reloadSupervisor) {
            $this->reloadSupervisor($supervisor);
        }
    }

    protected static function buildEnvironment(array $values): string
    {
        foreach ($values as $key => $value) {
            if (!preg_match('/^[A-Za-z_][A-Za-z0-9_]*$/D', $key) || preg_match('/[\x00-\x1f\x7f"]/u', (string)$value)) {
                throw new InvalidArgumentException('Unsafe service environment value.');
            }
        }
        return implode(
            ',',
            array_map(
                static fn(string $k, mixed $v) => sprintf(
                    '%s="%s"',
                    $k,
                    str_replace('%', '%%', $v)
                ),
                array_keys($values),
                array_values($values)
            )
        );
    }

    /**
     * Path to a single adapter's own supervisord config file within a station's config dir.
     *
     * @param Station|string $configDir
     * @param string $category 'backend' or 'frontend'.
     */
    public static function getSupervisorConfPath(
        Station|string $configDir,
        string $category
    ): string {
        if ($configDir instanceof Station) {
            $configDir = $configDir->getRadioConfigDir();
        }

        $fileName = ('frontend' === $category)
            ? self::SUPERVISOR_CONF_FRONTEND
            : self::SUPERVISOR_CONF_BACKEND;

        return $configDir . '/' . $fileName;
    }

    /**
     * @param Station|string $configDir
     */
    public static function getLegacySupervisorConfPath(Station|string $configDir): string
    {
        if ($configDir instanceof Station) {
            $configDir = $configDir->getRadioConfigDir();
        }

        return $configDir . '/' . self::LEGACY_SUPERVISOR_CONF;
    }

    /**
     * @return int[]
     */
    public static function enumerateDefaultPorts(
        int $rangeMin = self::DEFAULT_PORT_MIN,
        int $rangeMax = self::DEFAULT_PORT_MAX,
    ): array {
        $defaultPorts = [];

        for ($i = $rangeMin; $i < $rangeMax; $i += 10) {
            if (in_array($i, self::PROTECTED_PORTS, true)) {
                continue;
            }

            $defaultPorts[] = $i;
            $defaultPorts[] = $i + 5;
            $defaultPorts[] = $i + 6;
        }

        return $defaultPorts;
    }

    /**
     * The combined, station-wide identifier ("station_{id}") used prior to the backend/frontend
     * supervisord group split. No longer used internally (each adapter now has its own group,
     * named via its own getSupervisorProgramName() -- see AbstractLocalAdapter::
     * getSupervisorFullName()); kept for any external callers that still want a single
     * per-station identifier that isn't tied to a specific adapter/supervisord group.
     */
    public static function getSupervisorGroupName(Station $station): string
    {
        return 'station_' . $station->id;
    }

    public static function getSupervisorProgramName(Station $station, string $category): string
    {
        return 'station_' . $station->id . '_' . $category;
    }
}
