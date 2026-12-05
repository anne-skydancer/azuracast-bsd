<?php

declare(strict_types=1);

namespace App\Service\Native;

use App\Environment;
use Closure;
use RuntimeException;
use Supervisor\SupervisorInterface;

/** Selects native ownership; historical RPC is lazy and explicitly comparison-only. */
final class Lifecycle
{
    private ?ProcessManager $manager = null;

    public function __construct(
        private readonly Environment $environment,
        private readonly Closure $comparisonFactory,
    ) {
    }

    public function isNative(): bool
    {
        return $this->environment->getLifecycleDriver() === 'native';
    }

    public function comparison(): SupervisorInterface
    {
        if ($this->isNative()) {
            throw new RuntimeException('Supervisor control is unavailable in the native lifecycle profile.');
        }
        return ($this->comparisonFactory)();
    }

    public function manager(): ProcessManager
    {
        if (!$this->isNative()) {
            throw new RuntimeException('Native control is unavailable in the historical comparison profile.');
        }
        return $this->manager ??= new ProcessManager(
            $this->environment->getNativeServiceDirectory(),
            $this->environment->getPhpCliBinary(),
            $this->environment->getNativeDaemonLauncher(),
        );
    }
}
