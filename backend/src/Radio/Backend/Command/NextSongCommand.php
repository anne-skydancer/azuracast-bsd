<?php

declare(strict_types=1);

namespace App\Radio\Backend\Command;

use App\Entity\Station;
use App\Radio\AutoDJ\Annotations;

final class NextSongCommand extends AbstractCommand
{
    public function __construct(
        private readonly Annotations $annotations
    ) {
    }

    protected function doRun(
        Station $station,
        bool $asAutoDj = false,
        array $payload = []
    ): array {
        return [
            'uri' => $this->annotations->annotateNextSong(
                $station,
                $asAutoDj,
                (string)($payload['_engine_instance'] ?? ''),
                (string)($payload['_engine_claim_id'] ?? ''),
                ($payload['protocol_version'] ?? null) === 2 ? ($payload['previous_instance'] ?? null) : null
            ),
        ];
    }
}
