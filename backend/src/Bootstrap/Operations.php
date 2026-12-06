<?php

declare(strict_types=1);

namespace App\Bootstrap;

/** Fixed application/native operations; never arbitrary commands supplied by an interface. */
interface Operations
{
    /** Reconcile existing dedicated local infrastructure; never reinitialize a cluster. */
    public function database(): void;

    /** Explicit installation/upgrade operation using the accepted PostgreSQL migrations. */
    public function schema(): void;

    /** Validate/generate native service configuration and use the accepted lifecycle owner. */
    public function services(): void;

    /** Real observations, not the preceding commands' exit statuses. */
    public function readiness(): array;
}
