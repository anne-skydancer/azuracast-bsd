<?php

declare(strict_types=1);

namespace App\Entity\ApiGenerator;

use App\Cache\NowPlayingCache;
use App\Container\LoggerAwareTrait;
use App\Entity\Api\NowPlaying\CurrentSong;
use App\Entity\Api\NowPlaying\Listeners;
use App\Entity\Api\NowPlaying\Live;
use App\Entity\Api\NowPlaying\NowPlaying;
use App\Entity\Api\ResolvableUrl;
use App\Entity\Repository\SongHistoryRepository;
use App\Entity\Repository\StationQueueRepository;
use App\Entity\Repository\StationStreamerBroadcastRepository;
use App\Entity\Song;
use App\Entity\SongHistory;
use App\Entity\Station;
use App\Entity\StationQueue;
use App\Http\Router;
use App\Radio\Adapters;
use App\Radio\Backend\StreamEngine;
use App\Radio\Enums\BackendAdapters;
use Exception;
use GuzzleHttp\Psr7\Uri;
use NowPlaying\Result\Result;
use Psr\Http\Message\UriInterface;
use RuntimeException;

final class NowPlayingApiGenerator
{
    use LoggerAwareTrait;

    public function __construct(
        private readonly SongApiGenerator $songApiGenerator,
        private readonly SongHistoryApiGenerator $songHistoryApiGenerator,
        private readonly StationApiGenerator $stationApiGenerator,
        private readonly StationQueueApiGenerator $stationQueueApiGenerator,
        private readonly SongHistoryRepository $historyRepo,
        private readonly StationQueueRepository $queueRepo,
        private readonly StationStreamerBroadcastRepository $broadcastRepo,
        private readonly Adapters $adapters,
        private readonly Router $router,
        private readonly NowPlayingCache $nowPlayingCache
    ) {
    }

    /** Align a sampled engine occurrence with committed history before publishing its position. */
    public function applyEnginePlayback(Station $station, NowPlaying $np, ?array $snapshot): void
    {
        if ($snapshot !== null) {
            foreach (array_reverse($snapshot['active']) as $position) {
                if ($position['occurrence_id'] === $np->now_playing?->engine_playback_id) {
                    break;
                }
                $history = $this->historyRepo->getRepository()->findOneBy([
                    'station' => $station, 'engine_playback_id' => $position['occurrence_id'],
                ]);
                if ($history instanceof SongHistory && $history->is_visible) {
                    $np->now_playing = $this->songHistoryApiGenerator->__invoke(
                        record: $history,
                        allowRemoteArt: true,
                        isNowPlaying: true,
                        objectToPopulate: new CurrentSong()
                    );
                    break;
                }
            }
        }
        $np->applyPlayback($snapshot);
        if ($np->now_playing?->playback_reporting !== null && $np->now_playing->playback === null) {
            $np->last_confirmed_playback = ['history_id' => $np->now_playing->sh_id,
                'occurrence_id' => $np->now_playing->engine_playback_id,
                'reporting' => $np->now_playing->playback_reporting];
            $previous = $np->now_playing;
            $np->now_playing = null;
            if (!array_filter($np->song_history, static fn($row) => $row->sh_id === $previous->sh_id)) {
                $np->song_history = array_slice([$previous, ...$np->song_history], 0, $station->api_history_items);
            }
        } elseif ($np->now_playing !== null && $np->now_playing->playback !== null) {
            $np->last_confirmed_playback = null;
            $np->song_history = array_values(array_filter(
                $np->song_history,
                static fn($row) => $row->sh_id !== $np->now_playing->sh_id
            ));
        }
    }

    public function __invoke(
        Station $station,
        Result $npResult,
        ?NowPlaying $npOld
    ): NowPlaying {
        $baseUri = new Uri('');

        // Only update songs directly from NP results if we're not getting them fed to us from the backend.
        $updateSongFromNowPlaying = !$station->backend_type->isEnabled();

        if ($updateSongFromNowPlaying && empty($npResult->currentSong->text)) {
            return $this->offlineApi($station, $baseUri);
        }

        $np = new NowPlaying();

        if ($updateSongFromNowPlaying) {
            $np->is_online = $npResult->meta->online;
        } else {
            $np->is_online = $station->backend_type === BackendAdapters::StreamEngine
                ? $npResult->meta->online
                : ($this->adapters->getBackendAdapter($station)?->isRunning($station) ?? false);
        }

        $np->station = $this->stationApiGenerator->__invoke($station, $baseUri);
        $np->listeners = new Listeners(
            total: $npResult->listeners->total,
            unique: $npResult->listeners->unique
        );

        try {
            if ($updateSongFromNowPlaying) {
                $this->historyRepo->updateSongFromNowPlaying(
                    $station,
                    Song::createFromNowPlayingSong($npResult->currentSong)
                );
            }

            $this->historyRepo->updateListenersFromNowPlaying(
                $station,
                $np->listeners->current
            );

            $history = $this->historyRepo->getVisibleHistory(
                $station,
                $station->api_history_items + 1
            );

            $currentSong = array_shift($history);

            if (null === $currentSong) {
                throw new RuntimeException('No current song.');
            }
        } catch (Exception $e) {
            $this->logger->error($e->getMessage(), ['exception' => $e]);

            return $this->offlineApi($station, $baseUri);
        }

        $apiCurrentSong = new CurrentSong();
        $apiCurrentSong = $this->songHistoryApiGenerator->__invoke(
            record: $currentSong,
            baseUri: $baseUri,
            allowRemoteArt: true,
            isNowPlaying: true,
            objectToPopulate: $apiCurrentSong
        );

        $np->now_playing = $apiCurrentSong;
        $np->song_history = $this->songHistoryApiGenerator->fromArray(
            $history,
            $baseUri,
            true
        );
        $engine = $this->adapters->getBackendAdapter($station);
        if ($engine instanceof StreamEngine) {
            $this->applyEnginePlayback($station, $np, $engine->getPlayback($station));
        }

        $nextVisibleSong = $this->queueRepo->getNextVisible($station);
        if (null === $nextVisibleSong) {
            $np->playing_next = $npOld->playing_next ?? null;
        } else {
            $np->playing_next = ($this->stationQueueApiGenerator)(
                $nextVisibleSong,
                $baseUri,
                true
            );
        }

        // Detect and report live DJ status
        $currentStreamer = $station->current_streamer;

        if (null !== $currentStreamer) {
            $live = new Live();
            $live->is_live = true;
            $live->streamer_name = $currentStreamer->display_name;
            $live->broadcast_start = $this->broadcastRepo->getLatestBroadcast($station)
                ?->timestampStart?->getTimestamp();

            if (0 !== $currentStreamer->art_updated_at) {
                $live->art = new ResolvableUrl(
                    $this->router->namedAsUri(
                        routeName: 'api:stations:streamer:art',
                        routeParams: [
                            'station_id' => $station->short_name,
                            'id' => $currentStreamer->id,
                            'timestamp' => $currentStreamer->art_updated_at,
                        ],
                    )
                );
            }

            $np->live = $live;

            // If a live streamer is connected, the stream is always online.
            $np->is_online = true;
        } else {
            $np->live = new Live();
        }

        $np->update();
        return $np;
    }

    public function currentOrEmpty(
        Station $station
    ): NowPlaying {
        $np = $this->nowPlayingCache->getForStation($station);
        return $np ?? $this->offlineApi($station);
    }

    private function offlineApi(
        Station $station,
        ?UriInterface $baseUri = null
    ): NowPlaying {
        $np = new NowPlaying();

        $np->station = $this->stationApiGenerator->__invoke($station, $baseUri);
        $np->listeners = new Listeners();

        $songObj = Song::createOffline($station->branding_config->offline_text);

        $offlineApiNowPlaying = new CurrentSong();
        $offlineApiNowPlaying->sh_id = 0;
        $offlineApiNowPlaying->song = $this->songApiGenerator->__invoke(
            song: $songObj,
            station: $station,
            baseUri: $baseUri
        );
        $np->now_playing = $offlineApiNowPlaying;

        $np->song_history = $this->songHistoryApiGenerator->fromArray(
            $this->historyRepo->getVisibleHistory($station),
            $baseUri,
            true
        );

        $nextVisible = $this->queueRepo->getNextVisible($station);
        if ($nextVisible instanceof StationQueue) {
            $np->playing_next = ($this->stationQueueApiGenerator)(
                $nextVisible,
                $baseUri,
                true
            );
        }

        $np->live = new Live();

        $np->update();
        return $np;
    }
}
