<?php

declare(strict_types=1);

namespace App\Middleware;

use App\Enums\StationPermissions;
use App\Exception\NotFoundException;
use App\Http\ServerRequest;
use Exception;
use Psr\Http\Message\ResponseInterface;
use Psr\Http\Server\RequestHandlerInterface;

/**
 * Require that the user be logged in to view non-public station API.
 */
final class StationPublicApi extends RequireLogin
{
    public function __invoke(ServerRequest $request, RequestHandlerInterface $handler): ResponseInterface
    {
        try {
            $station = $request->getStation();
        } catch (Exception) {
            throw NotFoundException::station();
        }

        if (!$station->enable_public_api) {
            return (new Permissions(StationPermissions::View, true))($request, $handler);
        }

        return $handler->handle($request);
    }
}
