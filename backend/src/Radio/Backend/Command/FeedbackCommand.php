<?php

declare(strict_types=1);

namespace App\Radio\Backend\Command;

use App\Cache\NowPlayingCache;
use App\Container\EntityManagerAwareTrait;
use App\Entity\EngineFeedbackReceipt;
use App\Entity\Repository\SongHistoryRepository;
use App\Entity\Repository\StationQueueRepository;
use App\Entity\Song;
use App\Entity\SongHistory;
use App\Entity\Station;
use App\Entity\StationMedia;
use App\Entity\StationPlaylist;
use App\Entity\StationQueue;
use App\Radio\EngineProtocol;
use App\Utilities\Types;
use Carbon\CarbonImmutable;
use DateTimeImmutable;
use DateTimeZone;
use RuntimeException;

final class FeedbackCommand extends AbstractCommand
{
    use EntityManagerAwareTrait;
    use NativePlaybackFeedback;

    public function __construct(
        private readonly StationQueueRepository $queueRepo,
        private readonly SongHistoryRepository $historyRepo,
        private readonly NowPlayingCache $nowPlayingCache
    ) {
    }

    /**
     * Only the authenticated HTTP boundary supplies the acknowledgement identity.
     * @param array<string, mixed> $payload
     */
    public function runWithEventId(Station $station, bool $asAutoDj, array $payload, string $eventId): bool
    {
        if ($asAutoDj && !preg_match('/^[A-Za-z0-9._:-]{1,200}$/D', $eventId)) {
            throw new RuntimeException('A valid engine feedback event ID is required.');
        }
        // Never allow request JSON to forge the reserved internal field.
        unset($payload['_engine_event_id']);
        $payload['_engine_event_id'] = $eventId;
        return $this->run($station, $asAutoDj, $payload);
    }

    /** @param array<string, mixed> $payload */
    protected function doRun(
        Station $station,
        bool $asAutoDj = false,
        array $payload = []
    ): bool {
        if (!$asAutoDj) {
            return false;
        }

        $eventId = (string)($payload['_engine_event_id'] ?? '');
        $instance = (string)($payload['_engine_instance'] ?? '');
        unset($payload['_engine_event_id'], $payload['_engine_instance'], $payload['_engine_claim_id']);
        ksort($payload);
        $hash = hash('sha256', json_encode($payload, JSON_THROW_ON_ERROR));

        if (($payload['playback']['version'] ?? null) === 2 || isset($payload['reporting'])) {
            $this->runNative($station, $payload, $eventId, $instance);
            $this->nowPlayingCache->forceUpdate($station);
            return true;
        }

        $this->em->wrapInTransaction(function () use ($station, $payload, $eventId, $hash, $instance): void {
            // Serialize current-song/history changes per station, including retries.
            $this->em->getConnection()->fetchOne('SELECT id FROM station WHERE id = ? FOR UPDATE', [$station->id]);
            $this->em->refresh($station);
            $issued = EngineProtocol::issuedAt($eventId);
            $now = EngineProtocol::advanceWindow($station, $this->em->getConnection());
            if ($issued !== null) {
                EngineProtocol::validateTime($issued, $station, $now);
            }
            if ($eventId !== '') {
                $receipt = $this->em->find(EngineFeedbackReceipt::class, [
                    'station' => $station->id,
                    'event_key' => $eventId,
                ]);
                if (null !== $receipt) {
                    if (!hash_equals($receipt->payload_hash, $hash)) {
                        throw new RuntimeException('Feedback event ID was reused with a different payload.');
                    }
                    return;
                }
            }
            if ($issued === null && $station->engine_instance !== null) {
                throw new RuntimeException('Unversioned feedback cannot create new receipts for a versioned engine.');
            }
            if ($issued !== null) {
                [, $nonce] = EngineProtocol::instance($instance);
                if (explode('.', $eventId)[2] !== $nonce) {
                    throw new RuntimeException('Feedback identity does not match engine instance.');
                }
                if (
                    $station->engine_instance !== null && $station->engine_instance !== $instance
                    && $issued >= EngineProtocol::instance($station->engine_instance)[0]
                ) {
                    throw new RuntimeException('Feedback engine instance has been superseded.');
                }
            }
            $playback = $payload['playback'] ?? null;
            if ($playback !== null) {
                if (
                    $issued === null || !is_array($playback) || ($playback['version'] ?? null) !== 1
                    || ($playback['sample_rate'] ?? null) !== 44100
                    || !is_string($playback['occurrence_id'] ?? null)
                    || !str_starts_with($playback['occurrence_id'], $instance . ':')
                    || !in_array(
                        $playback['kind'] ?? '',
                        ['started', 'completed', 'interrupted', 'resumed', 'metadata'],
                        true
                    )
                ) {
                    throw new RuntimeException('Invalid native playback timeline.');
                }
                foreach (['output_frame', 'position_frames', 'cue_in_frames', 'observed_at_ms'] as $field) {
                    if (!is_int($playback[$field] ?? null) || $playback[$field] < 0) {
                        throw new RuntimeException('Invalid native playback frame accounting.');
                    }
                }
                if (
                    !is_null($playback['duration_frames'] ?? null)
                    && (!is_int($playback['duration_frames']) || $playback['duration_frames'] < 0)
                ) {
                    throw new RuntimeException('Invalid native playback duration.');
                }
                if (
                    $playback['observed_at_ms'] > $now + EngineProtocol::FUTURE_SKEW_MS
                    || ($playback['duration_frames'] !== null
                        && $playback['position_frames'] > $playback['duration_frames'])
                ) {
                    throw new RuntimeException('Playback position or observation time is outside its domain.');
                }
                $playback['event_sequence'] = (int)substr($eventId, strrpos($eventId, '.') + 1);
                $playback['metadata'] = [
                    'title' => $payload['title'] ?? null, 'artist' => $payload['artist'] ?? null,
                ];
                if ($playback['kind'] !== 'started') {
                    $history = $this->em->getRepository(SongHistory::class)->findOneBy([
                        'station' => $station, 'engine_playback_id' => $playback['occurrence_id'],
                    ]);
                    if (!$history instanceof SongHistory) {
                        throw new RuntimeException('Playback commencement has not been committed.');
                    }
                    if (
                        (isset($payload['media_id']) && (int)$payload['media_id'] !== $history->media?->id)
                        || (isset($payload['playlist_id']) && (int)$payload['playlist_id'] !== $history->playlist?->id)
                    ) {
                        throw new RuntimeException('Playback identifiers do not match persisted occurrence.');
                    }
                    $previous = $history->engine_playback;
                    if (
                        ($previous['kind'] ?? '') === 'completed'
                        || $playback['event_sequence'] <= ($previous['event_sequence'] ?? 0)
                    ) {
                        $receipt = new EngineFeedbackReceipt($station, $eventId, $hash, $history);
                        $receipt->expires_at_ms = $issued + EngineProtocol::RETRY_LIFETIME_MS;
                        $this->em->persist($receipt);
                        return;
                    }
                    $playback['start'] = $history->engine_playback['start'] ?? $history->engine_playback;
                    unset($playback['start']['start']);
                    $history->engine_playback = $playback;
                    if (in_array($playback['kind'], ['completed', 'interrupted'], true)) {
                        $history->timestamp_end = CarbonImmutable::createFromTimestampMs(
                            $playback['observed_at_ms'],
                            'UTC'
                        );
                        $history->duration = $playback['position_frames'] / $playback['sample_rate'];
                    } elseif ($playback['kind'] === 'resumed') {
                        $history->timestamp_end = null;
                    }
                    $this->em->persist($history);
                    $receipt = new EngineFeedbackReceipt($station, $eventId, $hash, $history);
                    $receipt->expires_at_ms = $issued + EngineProtocol::RETRY_LIFETIME_MS;
                    $this->em->persist($receipt);
                    return;
                }
            }
            // Normalize the engine's stringly-typed key/value payload into proper JSON types.
            $payload = array_map(
                fn($dataVal) => match (true) {
                    'true' === $dataVal || 'false' === $dataVal => Types::bool(
                        $dataVal,
                        false,
                        true
                    ),
                    is_numeric($dataVal) => Types::float($dataVal),
                    default => $dataVal
                },
                $payload
            );

            $queue = !empty($payload['sq_id']) ? $this->em->find(StationQueue::class, (int)$payload['sq_id']) : null;
            if ($queue !== null && $queue->station->id !== $station->id) {
                throw new RuntimeException('Queue does not belong to station.');
            }
            if (
                $issued !== null && $queue?->engine_feedback_key !== null
                && $queue->engine_feedback_key !== $eventId
            ) {
                throw new RuntimeException('Queue playback already has a feedback identity.');
            }
            if (
                $issued !== null && $queue !== null
                && $this->em->getRepository(EngineFeedbackReceipt::class)->findOneBy(['queue' => $queue]) !== null
            ) {
                throw new RuntimeException('Queue playback already has a different feedback identity.');
            }
            $started = $issued !== null
                ? CarbonImmutable::createFromTimestampMs(min($issued, $now), 'UTC')
                : null;
            if ($playback !== null) {
                $started = CarbonImmutable::createFromTimestampMs($playback['observed_at_ms'], 'UTC');
            }
            $historyRow = $this->getSongHistory($station, $payload, $started, $issued !== null);
            if ($playback !== null) {
                $historyRow->engine_playback_id = $playback['occurrence_id'];
                $historyRow->engine_playback = $playback;
                $historyRow->duration = $playback['duration_frames'] === null
                    ? null : $playback['duration_frames'] / 44100;
            }
            $this->em->persist($historyRow);
            if (
                $station->current_song === null
                || $historyRow->timestamp_start >= $station->current_song->timestamp_start
            ) {
                $this->historyRepo->changeCurrentSong($station, $historyRow);
            } else {
                // A late, previously unseen event is historical evidence, not a rewind.
                $nextStart = $this->em->getConnection()->fetchOne(
                    'SELECT MIN(timestamp_start) FROM song_history WHERE station_id = ? AND timestamp_start > ?',
                    [$station->id, $historyRow->timestamp_start->format('Y-m-d H:i:s.u')]
                );
                $historyRow->timestamp_end = $nextStart ? new DateTimeImmutable($nextStart, new DateTimeZone('UTC'))
                    : $station->current_song->timestamp_start;
            }
            if ($eventId !== '') {
                $receipt = new EngineFeedbackReceipt($station, $eventId, $hash, $historyRow);
                if ($issued !== null) {
                    $receipt->expires_at_ms = $issued + EngineProtocol::RETRY_LIFETIME_MS;
                    $receipt->queue = $queue;
                    if ($queue !== null) {
                        $queue->engine_feedback_key = $eventId;
                        $this->em->persist($queue);
                    }
                }
                $this->em->persist($receipt);
            }
        });

        // A retry after commit also retries this disposable cache invalidation.
        $this->nowPlayingCache->forceUpdate($station);
        return true;
    }

    /** @param array<string, mixed> $payload */
    private function getSongHistory(
        Station $station,
        array $payload,
        ?DateTimeImmutable $started = null,
        bool $versioned = false
    ): SongHistory {
        if (isset($payload['request_id']) && (empty($payload['sq_id']) || (int)$payload['request_id'] < 1)) {
            throw new RuntimeException('Request identifier requires a matching queue identifier.');
        }
        if (!empty($payload['playlist_id'])) {
            $playlist = $this->em->find(StationPlaylist::class, $payload['playlist_id']);
            if (!$playlist instanceof StationPlaylist || $playlist->station->id !== $station->id) {
                throw new RuntimeException('Playlist does not belong to station.');
            }
        }
        if (!empty($payload['sq_id'])) {
            $queue = $this->em->find(StationQueue::class, $payload['sq_id']);
            if (
                !$queue instanceof StationQueue || $queue->station->id !== $station->id
                || ($queue->playlist !== null && $queue->playlist->station->id !== $station->id)
                || ($queue->request !== null && $queue->request->station->id !== $station->id)
                || (!empty($payload['request_id']) && $queue->request?->id !== (int)$payload['request_id'])
                || $queue->media?->id !== (int)($payload['media_id'] ?? 0)
                || (!empty($payload['playlist_id']) && $queue->playlist?->id !== (int)$payload['playlist_id'])
            ) {
                throw new RuntimeException('Queue identifiers do not belong to station/media/playlist.');
            }
        }
        if (empty($payload['media_id'])) {
            if (empty($payload['artist']) && empty($payload['title'])) {
                throw new RuntimeException('No payload provided.');
            }

            $newSong = Song::createFromArray([
                'artist' => $payload['artist'] ?? '',
                'title' => $payload['title'] ?? '',
            ]);

            if (!$versioned && !$this->historyRepo->isDifferentFromCurrentSong($station, $newSong)) {
                throw new RuntimeException('Song is not different from current song.');
            }

            return new SongHistory(
                $station,
                $newSong,
                $started
            );
        }

        $media = $this->em->find(StationMedia::class, $payload['media_id']);
        if (
            !$media instanceof StationMedia
            || $media->storage_location_id !== $station->media_storage_location->id
        ) {
            throw new RuntimeException('Media ID does not exist for station.');
        }

        if (!$versioned && !$this->historyRepo->isDifferentFromCurrentSong($station, $media)) {
            throw new RuntimeException('Song is not different from current song.');
        }

        if (!empty($payload['sq_id'])) {
            $sq = $this->em->find(StationQueue::class, $payload['sq_id']);
        } else {
            $sq = $this->queueRepo->findRecentlyCuedSong($station, $media);

            if (null !== $sq) {
                // If there's an existing record, ensure it has all the proper metadata.
                if (null === $sq->media) {
                    $sq->media = $media;
                }

                if (!empty($payload['playlist_id']) && null === $sq->playlist) {
                    $playlist = $this->em->find(StationPlaylist::class, $payload['playlist_id']);
                    if ($playlist instanceof StationPlaylist) {
                        $sq->playlist = $playlist;
                    }
                }

                $this->em->persist($sq);
                $this->em->flush();
            }
        }

        if (null !== $sq) {
            $this->queueRepo->trackPlayed($station, $sq);
            return SongHistory::fromQueue($sq, $started);
        }

        $history = new SongHistory($station, $media, $started);
        $history->media = $media;

        if (!empty($payload['playlist_id'])) {
            $playlist = $this->em->find(StationPlaylist::class, $payload['playlist_id']);
            if ($playlist instanceof StationPlaylist) {
                $history->playlist = $playlist;
            }
        }

        return $history;
    }
}
