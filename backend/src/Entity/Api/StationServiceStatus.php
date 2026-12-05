<?php

declare(strict_types=1);

namespace App\Entity\Api;

use OpenApi\Attributes as OA;

#[OA\Schema(
    schema: 'Api_StationServiceStatus',
    required: ['*'],
    type: 'object'
)]
final readonly class StationServiceStatus
{
    public function __construct(
        #[OA\Property(example: true)]
        public bool $backendRunning,
        #[OA\Property(example: true)]
        public bool $frontendRunning,
        #[OA\Property(example: true)]
        public ?bool $backendReady = null,
        #[OA\Property(type: 'object', additionalProperties: true)]
        public ?array $feedback = null,
        #[OA\Property(type: 'object', additionalProperties: true)]
        public ?array $playbackReporting = null,
        #[OA\Property(type: 'object', additionalProperties: true)]
        public ?array $backendLifecycle = null,
        #[OA\Property(type: 'object', additionalProperties: true)]
        public ?array $frontendLifecycle = null
    ) {
    }
}
