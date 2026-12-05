<?php

declare(strict_types=1);

namespace App\Middleware;

use App\Environment;
use App\Http\ServerRequest;
use GuzzleHttp\Psr7\Uri;
use InvalidArgumentException;
use Psr\Http\Message\ResponseInterface;
use Psr\Http\Server\RequestHandlerInterface;

/**
 * Apply the "X-Forwarded-*" headers if they exist.
 */
final class ApplyXForwarded extends AbstractMiddleware
{
    public function __construct(private readonly Environment $environment)
    {
    }

    public function __invoke(ServerRequest $request, RequestHandlerInterface $handler): ResponseInterface
    {
        $peer = (string)($request->getServerParams()['REMOTE_ADDR'] ?? '');
        $trusted = $this->environment->getTrustedProxyIps();
        if (!in_array($peer, $trusted, true) || !filter_var($peer, FILTER_VALIDATE_IP)) {
            return $handler->handle($request);
        }

        $uri = $request->getUri();
        // Header chains are ordered by the administrator's trusted edge proxy.
        $first = static fn(string $value): string => trim(explode(',', $value)[0]);
        $scheme = strtolower($first($request->getHeaderLine('X-Forwarded-Proto')));
        if (in_array($scheme, ['http', 'https'], true)) {
            $uri = $uri->withScheme($scheme);
        }
        $host = $first($request->getHeaderLine('X-Forwarded-Host'));
        if ($host !== '' && !preg_match('/[\s\/\\\\?#@]/', $host)) {
            try {
                $forwarded = new Uri($uri->getScheme() . '://' . $host);
                if ($forwarded->getHost() !== '') {
                    $uri = $uri->withHost($forwarded->getHost())->withPort($forwarded->getPort());
                }
            } catch (InvalidArgumentException) {
                // Ignore malformed forwarded values, retaining the functioning request URI.
            }
        }
        $port = $first($request->getHeaderLine('X-Forwarded-Port'));
        if (ctype_digit($port) && (int)$port > 0 && (int)$port <= 65535) {
            $uri = $uri->withPort((int)$port);
        }
        $request = $request->withUri($uri);

        return $handler->handle($request);
    }
}
