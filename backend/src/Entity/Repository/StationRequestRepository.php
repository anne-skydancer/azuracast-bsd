<?php

declare(strict_types=1);

namespace App\Entity\Repository;

use App\Entity\Api\StationPlaylistQueue;
use App\Entity\Station;
use App\Entity\StationMedia;
use App\Entity\StationRequest;
use App\Radio\AutoDJ;
use App\Utilities\Time;
use DateTimeImmutable;

/**
 * @extends AbstractStationBasedRepository<StationRequest>
 */
final class StationRequestRepository extends AbstractStationBasedRepository
{
    protected string $entityClass = StationRequest::class;

    public function __construct(
        private readonly AutoDJ\DuplicatePrevention $duplicatePrevention,
        private readonly AutoDJ\Scheduler $scheduler,
    ) {
    }

    public function isRequestableForStation(
        StationMedia $media,
        Station $station,
        ?DateTimeImmutable $now = null
    ): bool {
        if ($media->storage_location_id !== $station->media_storage_location->id) {
            return false;
        }
        $now ??= Time::nowUtc();
        foreach ($media->playlists as $membership) {
            $playlist = $membership->playlist;
            if (
                $playlist->station->id === $station->id && $playlist->isRequestable()
                && $this->scheduler->isPlaylistScheduledToPlayNow($playlist, $now, true)
            ) {
                return true;
            }
        }
        return false;
    }

    public function getPendingRequest(int|string $id, Station $station): ?StationRequest
    {
        return $this->repository->findOneBy(
            [
                'id' => $id,
                'station' => $station,
                'played_at' => null,
            ]
        );
    }

    public function clearPendingRequests(Station $station): void
    {
        $this->em->createQuery(
            <<<'DQL'
                DELETE FROM App\Entity\StationRequest sr
                WHERE sr.station = :station
                AND sr.played_at IS NULL
            DQL
        )->setParameter('station', $station)
            ->execute();
    }

    /**
     * Check if the song is already enqueued as a request.
     */
    public function isTrackPending(StationMedia $media, Station $station): bool
    {
        $pendingRequestThreshold = Time::nowUtc()->subMinutes(10);

        return null !== $this->em->createQuery(
            <<<'DQL'
                SELECT sr.id FROM App\Entity\StationRequest sr
                WHERE sr.track = :track AND sr.station = :station
                AND (sr.timestamp >= :threshold OR sr.played_at IS NULL)
                ORDER BY sr.timestamp DESC
            DQL
        )->setParameter('track', $media)
            ->setParameter('station', $station)
            ->setParameter('threshold', $pendingRequestThreshold)
            ->setMaxResults(1)
            ->getOneOrNullResult();
    }

    public function getNextPlayableRequest(
        Station $station,
        ?DateTimeImmutable $now = null
    ): ?StationRequest {
        $tz = $station->getTimezoneObject();
        $now = Time::nowInTimezone($tz, $now);

        // Look up all requests that have at least waited as long as the threshold.
        $requests = $this->em->createQuery(
            <<<'DQL'
                SELECT sr, sm
                FROM App\Entity\StationRequest sr JOIN sr.track sm
                WHERE sr.played_at IS NULL
                AND sr.station = :station
                ORDER BY sr.skip_delay DESC, sr.id ASC
            DQL
        )->setParameter('station', $station)
            ->execute();

        return array_find(
            $requests,
            fn(StationRequest $request) => $this->isRequestableForStation($request->track, $station, $now)
                && $request->shouldPlayNow($now)
                && !$this->hasPlayedRecently($request->track, $station)
        );
    }

    /**
     * Check the most recent song history.
     */
    public function hasPlayedRecently(StationMedia $media, Station $station): bool
    {
        $lastPlayThresholdMins = $station->request_threshold ?? 15;

        if (0 === $lastPlayThresholdMins) {
            return false;
        }

        $lastPlayThreshold = Time::nowUtc()->subMinutes($lastPlayThresholdMins);

        $recentTracks = $this->em->createQuery(
            <<<'DQL'
                SELECT sh FROM App\Entity\SongHistory sh
                WHERE sh.station = :station
                AND sh.timestamp_start >= :threshold
                ORDER BY sh.timestamp_start DESC
            DQL
        )->setParameter('station', $station)
            ->setParameter('threshold', $lastPlayThreshold)
            ->getArrayResult();

        $eligibleTrack = new StationPlaylistQueue();
        $eligibleTrack->media_id = $media->id;
        $eligibleTrack->song_id = $media->song_id;
        $eligibleTrack->title = $media->title ?? '';
        $eligibleTrack->artist = $media->artist ?? '';

        return (null === $this->duplicatePrevention->getDistinctTrack([$eligibleTrack], $recentTracks));
    }
}
