<?php

declare(strict_types=1);

/** Fixed native identity observation before Composer/application loading; no optional PHP POSIX extension. */
function azuracastBootstrapIdentity(): int
{
    $values = [];
    foreach (['-u', '-ru', '-g', '-rg'] as $option) {
        $lines = [];
        exec('/usr/bin/id ' . $option, $lines, $status);
        if ($status !== 0 || count($lines) !== 1 || !preg_match('/^[0-9]+$/D', $lines[0])) {
            throw new RuntimeException('Cannot establish the native process identity.');
        }
        $values[] = (int)$lines[0];
    }
    if ($values[0] === 0 || $values[0] !== $values[1] || $values[2] !== $values[3]) {
        throw new RuntimeException('A matching unprivileged process identity is required.');
    }
    return $values[0];
}
