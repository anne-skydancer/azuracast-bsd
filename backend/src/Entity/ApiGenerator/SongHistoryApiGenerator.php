<?php

declare(strict_types=1);

namespace App\Entity\ApiGenerator;

use App\Entity\Api\DetailedSongHistory;
use App\Entity\Api\NowPlaying\SongHistory;
use App\Entity\SongHistory as SongHistoryEntity;
use App\Entity\StationPlaylist;
use App\Entity\StationStreamer;
use App\Radio\Enums\BackendAdapters;
use Carbon\CarbonImmutable;
use Psr\Http\Message\UriInterface;

final readonly class SongHistoryApiGenerator
{
    public function __construct(
        private SongApiGenerator $songApiGenerator
    ) {
    }

    /**
     * @template T of SongHistory
     * @phpstan-param T|null $objectToPopulate
     * @phpstan-return ($objectToPopulate is not null ? T : SongHistory)
     */
    public function __invoke(
        SongHistoryEntity $record,
        ?UriInterface $baseUri = null,
        bool $allowRemoteArt = false,
        bool $isNowPlaying = false,
        ?SongHistory $objectToPopulate = null
    ): SongHistory {
        $response = $objectToPopulate ?? new SongHistory();
        $response->sh_id = $record->id;

        $response->native_timeline = $record->engine_playback_id !== null
            || $record->station->backend_type === BackendAdapters::StreamEngine;
        $response->engine_playback_id = $record->engine_playback_id;
        $response->played_at = CarbonImmutable::instance($record->timestamp_start)
            ->addSeconds($response->native_timeline ? 0 : SongHistoryEntity::PLAYBACK_DELAY_SECONDS)
            ->getTimestamp();

        if (($record->engine_playback['reporting_version'] ?? null) === 2) {
            $native = $record->engine_playback;
            $instance = $record->engine_playback_id === null ? null : explode(':', $record->engine_playback_id)[0];
            $execution = $instance === null
                ? null
                : ($record->station->engine_reporting['executions'][$instance] ?? null);
            $state = $native['reporting_state'];
            if (
                !($native['final_position_known'] ?? false)
                && in_array($execution['status'] ?? '', ['terminated_unknown', 'superseded_unknown'], true)
            ) {
                $state = $execution['status'];
            }
            $response->played_at = ($native['calendar_observation_uncertain'] ?? false)
                ? 0 : ($record->engine_started_at?->getTimestamp() ?? 0);
            $response->playback_reporting = [
                'state' => $state,
                'calendar_observation_uncertain' => $native['calendar_observation_uncertain'] ?? false,
                'start_known' => $record->engine_started_at !== null,
                'observed_start_at' => $record->engine_started_at?->getTimestamp(),
                'final_position_known' => $native['final_position_known'] ?? false,
                'end_time_known' => $native['end_time_known'] ?? false,
                'last_confirmed_position' => $native['last_confirmed_position'] ?? [
                    'position_frames' => $native['position_frames'], 'sample_rate' => 44100,
                    'observed_at_ms' => $native['observed_at_ms'],
                ],
                'reconciled' => $native['reconciled'] ?? false,
                'event_detail_incomplete' => ($native['reconciled'] ?? false) || ($native['out_of_order_seen'] ?? false)
                    || $execution === null || ($execution['loss']['unadmitted_events'] ?? 0) > 0
                    || ($execution['loss']['expired_events'] ?? 0) > 0
                    || ($execution['loss']['capacity_compactions'] ?? 0) > 0
                    || ($execution['loss']['evicted_occurrences'] ?? 0) > 0
                    || ($execution['loss']['unknown_older_history'] ?? false),
            ];
        }

        $response->duration = $response->native_timeline ? (int)ceil($record->duration ?? 0) : (int)$record->duration;
        $response->is_request = ($record->request !== null);
        if ($record->playlist instanceof StationPlaylist) {
            $response->playlist = $record->playlist->name;
        } else {
            $response->playlist = '';
        }

        if ($record->streamer instanceof StationStreamer) {
            $response->streamer = $record->streamer->display_name;
        } else {
            $response->streamer = '';
        }

        if (null !== $record->media) {
            $response->song = ($this->songApiGenerator)(
                song: $record->media,
                station: $record->station,
                baseUri: $baseUri,
                allowRemoteArt: $allowRemoteArt,
                isNowPlaying: $isNowPlaying
            );
        } else {
            $response->song = ($this->songApiGenerator)(
                song: $record,
                station: $record->station,
                baseUri: $baseUri,
                allowRemoteArt: $allowRemoteArt,
                isNowPlaying: $isNowPlaying
            );
        }

        return $response;
    }

    /**
     * @param SongHistoryEntity[] $records
     * @param UriInterface|null $baseUri
     * @param bool $allowRemoteArt
     *
     * @return SongHistory[]
     */
    public function fromArray(
        array $records,
        ?UriInterface $baseUri = null,
        bool $allowRemoteArt = false
    ): array {
        $apiRecords = [];
        foreach ($records as $record) {
            $apiRecords[] = ($this)($record, $baseUri, $allowRemoteArt);
        }
        return $apiRecords;
    }

    public function detailed(
        SongHistoryEntity $record,
        ?UriInterface $baseUri = null
    ): DetailedSongHistory {
        $response = new DetailedSongHistory();

        $this->__invoke($record, $baseUri, objectToPopulate: $response);

        $response->listeners_start = (int)$record->listeners_start;
        $response->listeners_end = (int)$record->listeners_end;
        $response->delta_total = $record->delta_total;
        $response->is_visible = $record->is_visible;

        return $response;
    }
}
