<?php

declare(strict_types=1);

namespace App\Bootstrap;

use RuntimeException;

/** A fixed handoff to an explicitly invoked administrator command, never a privilege request from HTTP. */
final class AdministratorPreparationRequired extends RuntimeException
{
    public const int EXIT_STATUS = 75;

    public function __construct()
    {
        parent::__construct('Local PostgreSQL or Valkey preparation is required. '
            . 'Configuration is retained; use the administrator bootstrap entry point, then resume.');
    }
}
