<?php

declare(strict_types=1);

namespace App\Bootstrap;

use InvalidArgumentException;

/** Selection policy only: never opens a browser or starts a listener. */
final class InterfaceSelection
{
    public static function select(string $requested, array $environment, bool $interactive, callable $choose): string
    {
        if (!in_array($requested, ['auto', 'console', 'web'], true)) {
            throw new InvalidArgumentException('Choose auto, console or web bootstrap.');
        }
        if ($requested !== 'auto') {
            return $requested;
        }
        $display = trim((string)($environment['DISPLAY'] ?? '')) !== ''
            || trim((string)($environment['WAYLAND_DISPLAY'] ?? '')) !== '';
        if (!$interactive || !$display) {
            return 'console';
        }
        $selected = $choose(['console', 'web'], 'console');
        if (!in_array($selected, ['console', 'web'], true)) {
            throw new InvalidArgumentException('Invalid bootstrap interface selection.');
        }
        return $selected;
    }
}
