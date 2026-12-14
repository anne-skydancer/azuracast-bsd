<?php

declare(strict_types=1);

namespace App\Nginx;

use App\Entity\Station;
use GuzzleHttp\Psr7\Uri;
use Psr\Http\Message\UriInterface;

/** Canonical listener-facing URLs; never used to generate internal routing paths. */
final class StationPublicUrls
{
    public static function get(Station $station, string $path): ?UriInterface
    {
        $hostname = $station->frontend_config->public_hostname;
        if (null === $hostname) {
            return null;
        }

        return (new Uri('https://' . $hostname))->withPath($path);
    }
}
