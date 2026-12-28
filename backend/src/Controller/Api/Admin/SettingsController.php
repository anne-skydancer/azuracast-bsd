<?php

declare(strict_types=1);

namespace App\Controller\Api\Admin;

use App\Container\EnvironmentAwareTrait;
use App\Container\SettingsAwareTrait;
use App\Controller\Api\AbstractApiCrudController;
use App\Entity\Api\Error;
use App\Entity\Api\Status;
use App\Entity\Settings;
use App\Http\Response;
use App\Http\ServerRequest;
use App\OpenApi;
use App\Service\Native\SftpIdleTimeout;
use OpenApi\Attributes as OA;
use Psr\Http\Message\ResponseInterface;
use Symfony\Component\Serializer\Normalizer\AbstractNormalizer;

/** @extends AbstractApiCrudController<Settings> */
#[
    OA\Get(
        path: '/admin/settings',
        operationId: 'getSettings',
        summary: 'List the current values of all editable system settings.',
        tags: [OpenApi::TAG_ADMIN_SETTINGS],
        responses: [
            new OpenApi\Response\Success(
                content: new OA\JsonContent(ref: Settings::class)
            ),
            new OpenApi\Response\AccessDenied(),
            new OpenApi\Response\GenericError(),
        ]
    ),
    OA\Put(
        path: '/admin/settings',
        operationId: 'editSettings',
        summary: 'Update settings to modify any settings provided.',
        requestBody: new OA\RequestBody(
            content: new OA\JsonContent(ref: Settings::class)
        ),
        tags: [OpenApi::TAG_ADMIN_SETTINGS],
        responses: [
            new OpenApi\Response\Success(),
            new OpenApi\Response\AccessDenied(),
            new OpenApi\Response\GenericError(),
        ]
    )
]
final class SettingsController extends AbstractApiCrudController
{
    use EnvironmentAwareTrait;
    use SettingsAwareTrait;

    protected string $entityClass = Settings::class;

    public function listAction(
        ServerRequest $request,
        Response $response,
        array $params
    ): ResponseInterface {
        /** @var string|null $group */
        $group = $params['group'] ?? null;

        $context = [];
        if (null !== $group && in_array($group, Settings::VALID_GROUPS, true)) {
            $context[AbstractNormalizer::GROUPS] = [$group];
        }

        $data = $this->toArray($this->readSettings(), $context);
        if ($group === Settings::GROUP_GENERAL || $group === null) {
            $minutes = (new SftpIdleTimeout($this->environment))->read();
            if ($minutes !== null) {
                $data['sftp_idle_timeout'] = $minutes;
            }
        }
        return $response->withJson($data);
    }

    public function updateAction(
        ServerRequest $request,
        Response $response,
        array $params
    ): ResponseInterface {
        /** @var string|null $group */
        $group = $params['group'] ?? null;

        $context = [];
        if (null !== $group && in_array($group, Settings::VALID_GROUPS, true)) {
            $context[AbstractNormalizer::GROUPS] = [$group];
        }

        $data = (array)$request->getParsedBody();
        $timeout = null;
        if (array_key_exists('sftp_idle_timeout', $data)) {
            $timeout = $data['sftp_idle_timeout'];
            $sftp = new SftpIdleTimeout($this->environment);
            if (
                !in_array($group, [null, Settings::GROUP_GENERAL], true)
                || !is_int($timeout) || $timeout < 0 || $timeout > SftpIdleTimeout::MAX_MINUTES
                || $sftp->read() === null
            ) {
                return $response->withStatus(400)->withJson(
                    new Error(400, __('Invalid or unavailable SFTP idle timeout.'))
                );
            }
            unset($data['sftp_idle_timeout']);
        }

        $settings = $this->settingsRepo->readSettings();

        if ($group === Settings::GROUP_GENERAL && !$settings->isSetupComplete()) {
            $settings->updateSetupComplete();
        }

        if (isset($sftp, $timeout)) {
            // Validate and flush first. A failed override write rolls back the database changes.
            $this->em->getConnection()->transactional(function () use ($data, $settings, $context, $sftp, $timeout) {
                $this->editRecord($data, $settings, $context);
                $sftp->save($timeout);
            });
        } else {
            $this->editRecord($data, $settings, $context);
        }

        return $response->withJson(Status::success());
    }
}
