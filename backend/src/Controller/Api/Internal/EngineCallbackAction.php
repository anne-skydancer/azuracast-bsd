<?php

declare(strict_types=1);

namespace App\Controller\Api\Internal;

use App\Container\ContainerAwareTrait;
use App\Container\LoggerAwareTrait;
use App\Controller\SingleActionInterface;
use App\Enums\StationPermissions;
use App\Http\Response;
use App\Http\ServerRequest;
use App\Radio\Backend\Command\AbstractCommand;
use App\Radio\Backend\Command\FeedbackCommand;
use App\Radio\Enums\EngineCommands;
use App\Utilities\Types;
use InvalidArgumentException;
use Psr\Http\Message\ResponseInterface;
use RuntimeException;
use Throwable;

final class EngineCallbackAction implements SingleActionInterface
{
    use LoggerAwareTrait;
    use ContainerAwareTrait;

    public function __invoke(
        ServerRequest $request,
        Response $response,
        array $params
    ): ResponseInterface {
        $action = Types::string($params['action'] ?? '');

        $station = $request->getStation();
        $asAutoDj = false;
        $payload = (array)$request->getParsedBody();

        try {
            $acl = $request->getAcl();
            $authKey = $request->getHeaderLine('X-Engine-Api-Key');

            if (!$acl->isAllowed(StationPermissions::View, $station->id)) {
                if (!$station->validateAdapterApiKey($authKey)) {
                    throw new RuntimeException('Invalid API key.');
                }
                $asAutoDj = true;
            } else {
                // Even ACL-authenticated users must provide valid adapter key for AutoDJ operations
                $asAutoDj = !empty($authKey) && $station->validateAdapterApiKey($authKey);
            }

            $command = EngineCommands::tryFrom($action);
            if (null === $command || !$this->di->has($command->getClass())) {
                throw new InvalidArgumentException('Command not found.');
            }

            /** @var AbstractCommand $commandObj */
            $commandObj = $this->di->get($command->getClass());

            // Reserved handoff fields come only from authenticated transport headers.
            $payload['_engine_instance'] = $request->getHeaderLine('X-Engine-Instance');
            $payload['_engine_claim_id'] = $request->getHeaderLine('X-Engine-Claim-Id');

            $result = $commandObj instanceof FeedbackCommand
                ? $commandObj->runWithEventId(
                    $station,
                    $asAutoDj,
                    $payload,
                    $request->getHeaderLine('X-Engine-Event-Id')
                )
                : $commandObj->run($station, $asAutoDj, $payload);
            return $response->withJson($result);
        } catch (Throwable $e) {
            $this->logger->error(
                sprintf(
                    'Engine command "%s" error: %s',
                    $action,
                    $e->getMessage()
                ),
                [
                    'station' => (string)$station,
                    'payload_fields' => array_keys($payload),
                    'as-autodj' => $asAutoDj,
                ]
            );

            return $response->withStatus(400)->withJson(
                [
                    'message' => $e->getMessage(),
                    'file' => basename($e->getFile()),
                    'line' => $e->getLine(),
                ]
            );
        }
    }
}
