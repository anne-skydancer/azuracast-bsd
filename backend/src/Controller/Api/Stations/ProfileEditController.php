<?php

declare(strict_types=1);

namespace App\Controller\Api\Stations;

use App\Controller\Api\Admin\StationsController;
use App\Entity\Api\Status;
use App\Entity\Interfaces\EntityGroupsInterface;
use App\Enums\GlobalPermissions;
use App\Enums\StationPermissions;
use App\Http\Response;
use App\Http\ServerRequest;
use App\OpenApi;
use OpenApi\Attributes as OA;
use Psr\Http\Message\ResponseInterface;
use Symfony\Component\Serializer\Normalizer\AbstractNormalizer;

/**
 * This controller handles the specific "Edit Profile" function on a station's profile, which has different permissions
 * and possible actions than the Admin Station Edit function.
 */
#[
    OA\Get(
        path: '/station/{station_id}/profile/edit',
        operationId: 'getStationProfileEdit',
        summary: 'Get the editable profile for the current station.',
        tags: [OpenApi::TAG_STATIONS],
        parameters: [
            new OA\Parameter(ref: OpenApi::REF_STATION_ID_REQUIRED),
        ],
        responses: [
            // TODO API Response Body
            new OpenApi\Response\Success(),
            new OpenApi\Response\AccessDenied(),
            new OpenApi\Response\NotFound(),
            new OpenApi\Response\GenericError(),
        ]
    ),
    OA\Put(
        path: '/station/{station_id}/profile/edit',
        operationId: 'putStationProfileEdit',
        summary: 'Save the station profile for the current station.',
        tags: [OpenApi::TAG_STATIONS],
        parameters: [
            new OA\Parameter(ref: OpenApi::REF_STATION_ID_REQUIRED),
        ],
        responses: [
            // TODO API Response Body
            new OpenApi\Response\Success(),
            new OpenApi\Response\AccessDenied(),
            new OpenApi\Response\NotFound(),
            new OpenApi\Response\GenericError(),
        ]
    )
]
final class ProfileEditController extends StationsController
{
    public function getProfileAction(
        ServerRequest $request,
        Response $response
    ): ResponseInterface {
        $station = $request->getStation();

        return $response->withJson(
            $this->filterBroadcastConfiguration($this->toArray($station, $this->getContext($request)), $request)
        );
    }

    public function putProfileAction(
        ServerRequest $request,
        Response $response
    ): ResponseInterface {
        $station = $request->getStation();

        $data = $this->filterBroadcastConfiguration((array)$request->getParsedBody(), $request);
        $this->editRecord($data, $station, $this->getContext($request));

        return $response->withJson(Status::updated());
    }

    /** @param array<mixed> $data */
    private function filterBroadcastConfiguration(array $data, ServerRequest $request): array
    {
        if ($request->getAcl()->isAllowed(StationPermissions::Broadcasting, $request->getStation()->id)) {
            return $data;
        }

        unset($data['frontend_type'], $data['backend_type']);
        $restricted = [
            'frontend_config' => ['admin_pw', 'source_pw', 'relay_pw', 'streamer_pw', 'custom_config',
                'host', 'port', 'supervisor_port', 'supervisor_username', 'supervisor_password'],
            'backend_config' => ['custom_config_top', 'custom_config', 'custom_config_pre_playlists',
                'custom_config_pre_live', 'custom_config_pre_fade', 'custom_config_bottom',
                'stereo_tool_license_key', 'stereo_tool_configuration_path', 'telnet_port', 'dj_port'],
        ];
        foreach ($restricted as $group => $fields) {
            if (isset($data[$group])) {
                // Reject malformed nested values before denormalization can reset configuration.
                if (!is_array($data[$group])) {
                    unset($data[$group]);
                    continue;
                }
                foreach ($fields as $field) {
                    unset($data[$group][$field]);
                }
            }
        }
        return $data;
    }

    private function getContext(ServerRequest $request): array
    {
        $context = [
            AbstractNormalizer::GROUPS => [
                EntityGroupsInterface::GROUP_ID,
                EntityGroupsInterface::GROUP_GENERAL,
            ],
        ];

        if ($request->getAcl()->isAllowed(GlobalPermissions::Stations)) {
            $context[AbstractNormalizer::GROUPS][] = EntityGroupsInterface::GROUP_ALL;
        }

        return $context;
    }
}
