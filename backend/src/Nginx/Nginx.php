<?php

declare(strict_types=1);

namespace App\Nginx;

use App\Entity\Station;
use App\Event\Nginx\WriteNginxConfiguration;
use App\Service\Native\Lifecycle;
use App\Service\Native\Runtime;
use Psr\EventDispatcher\EventDispatcherInterface;
use RuntimeException;
use Symfony\Component\Filesystem\Filesystem;
use Throwable;

final class Nginx
{
    private const string PROCESS_NAME = 'nginx';

    public function __construct(
        private readonly Lifecycle $lifecycle,
        private readonly Runtime $runtime,
        private readonly EventDispatcherInterface $eventDispatcher
    ) {
    }

    public function writeConfiguration(
        Station $station,
        bool $reloadIfChanged = true,
    ): void {
        $configPath = $this->getConfigPath($station);

        $currentConfig = (is_file($configPath))
            ? file_get_contents($configPath)
            : null;
        if ($currentConfig === false) {
            throw new RuntimeException('Existing nginx configuration could not be read; refusing replacement.');
        }

        $newConfig = $this->getConfiguration($station, true);

        if ($currentConfig === $newConfig) {
            return;
        }

        (new Filesystem())->dumpFile($configPath, $newConfig);

        if ($reloadIfChanged) {
            try {
                $this->reload();
            } catch (Throwable $error) {
                if ($currentConfig === null) {
                    @unlink($configPath);
                } else {
                    (new Filesystem())->dumpFile($configPath, $currentConfig);
                }
                throw $error;
            }
        }
    }

    public function getConfiguration(
        Station $station,
        bool $writeToDisk = false
    ): string {
        $event = new WriteNginxConfiguration(
            $station,
            $writeToDisk
        );

        $this->eventDispatcher->dispatch($event);

        return $event->buildConfiguration();
    }

    public function reload(): void
    {
        if ($this->lifecycle->isNative()) {
            $this->runtime->signal('nginx', 'HUP');
        } else {
            $this->lifecycle->comparison()->signalProcess(self::PROCESS_NAME, 'HUP');
        }
    }

    public function reopenLogs(): void
    {
        if ($this->lifecycle->isNative()) {
            $this->runtime->signal('nginx', 'USR1');
        } else {
            $this->lifecycle->comparison()->signalProcess(self::PROCESS_NAME, 'USR1');
        }
    }

    private function getConfigPath(Station $station): string
    {
        return $station->getRadioConfigDir() . '/nginx.conf';
    }
}
