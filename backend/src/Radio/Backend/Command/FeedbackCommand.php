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
use App\Utilities\Types;
use RuntimeException;

final class FeedbackCommand extends AbstractCommand
{
    use EntityManagerAwareTrait;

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
        unset($payload['_engine_event_id']);
        ksort($payload);
        $hash = hash('sha256', json_encode($payload, JSON_THROW_ON_ERROR));

        $this->em->wrapInTransaction(function () use ($station, $payload, $eventId, $hash): void {
            // Serialize current-song/history changes per station, including retries.
            $this->em->getConnection()->fetchOne('SELECT id FROM station WHERE id = ? FOR UPDATE', [$station->id]);
            $this->em->refresh($station);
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

            $historyRow = $this->getSongHistory($station, $payload);
            $this->em->persist($historyRow);
            $this->historyRepo->changeCurrentSong($station, $historyRow);
            if ($eventId !== '') {
                $this->em->persist(new EngineFeedbackReceipt($station, $eventId, $hash, $historyRow));
            }
        });

        // A retry after commit also retries this disposable cache invalidation.
        $this->nowPlayingCache->forceUpdate($station);
        return true;
    }

    /** @param array<string, mixed> $payload */
    private function getSongHistory(
        Station $station,
        array $payload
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

            if (!$this->historyRepo->isDifferentFromCurrentSong($station, $newSong)) {
                throw new RuntimeException('Song is not different from current song.');
            }

            return new SongHistory(
                $station,
                $newSong
            );
        }

        $media = $this->em->find(StationMedia::class, $payload['media_id']);
        if (
            !$media instanceof StationMedia
            || $media->storage_location_id !== $station->media_storage_location->id
        ) {
            throw new RuntimeException('Media ID does not exist for station.');
        }

        if (!$this->historyRepo->isDifferentFromCurrentSong($station, $media)) {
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
            return SongHistory::fromQueue($sq);
        }

        $history = new SongHistory($station, $media);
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
