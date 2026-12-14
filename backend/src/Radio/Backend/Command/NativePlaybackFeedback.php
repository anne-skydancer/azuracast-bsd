<?php

declare(strict_types=1);

namespace App\Radio\Backend\Command;

use App\Entity\EngineFeedbackReceipt;
use App\Entity\SongHistory;
use App\Entity\Station;
use App\Entity\StationMedia;
use App\Entity\StationPlaylist;
use App\Entity\StationQueue;
use App\Radio\EngineProtocol;
use App\Radio\PlaybackReporting;
use Carbon\CarbonImmutable;
use RuntimeException;

/** Versioned delivery and recovery use the same station lock and ownership factory. */
trait NativePlaybackFeedback
{
    private function runNative(Station $station, array $payload, string $eventId, string $instance): void
    {
        if (
            ($payload['station_id'] ?? null) !== $station->id
            || strlen(json_encode($payload, JSON_THROW_ON_ERROR)) > 20480
        ) {
            throw new RuntimeException('Invalid native feedback station or size.');
        }
        $hash = hash('sha256', json_encode(self::canonicalFeedback($payload), JSON_THROW_ON_ERROR));
        $this->em->wrapInTransaction(function () use ($station, $payload, $eventId, $instance, $hash): void {
            $db = $this->em->getConnection();
            $db->fetchOne('SELECT id FROM station WHERE id = ? FOR UPDATE', [$station->id]);
            $this->em->refresh($station);
            $now = EngineProtocol::advanceWindow($station, $db);
            $receipt = $this->em->find(
                EngineFeedbackReceipt::class,
                ['station' => $station->id, 'event_key' => $eventId]
            );
            if ($receipt instanceof EngineFeedbackReceipt) {
                if (!hash_equals($receipt->payload_hash, $hash)) {
                    throw new RuntimeException('Feedback identity reused with a different payload.');
                }
                return;
            }
            $sequence = PlaybackReporting::identity($eventId, $instance);
            $issued = EngineProtocol::issuedAt($eventId);
            if (
                $issued > $now + EngineProtocol::FUTURE_SKEW_MS
                || $now - $issued >= EngineProtocol::RETRY_LIFETIME_MS
            ) {
                throw new RuntimeException('Native delivery expired; retained observations require reconciliation.');
            }
            // V2 causal retirement is per execution; a calendar rollback does not reopen a sequence.
            PlaybackReporting::prune($station, $db, $now);
            $state = PlaybackReporting::state($station);
            $execution = PlaybackReporting::execution($state, $instance);
            // Pruned event hashes are not recoverable. Retired sequences cannot mutate history.
            if ($sequence <= $execution['retired_through']) {
                return;
            }
            $history = null;
            if (isset($payload['reporting'])) {
                $report = $payload['reporting'];
                if (
                    ($report['version'] ?? null) !== 2 || !is_array($report['executions'] ?? null)
                    || count($report['executions']) > PlaybackReporting::MAX_EXECUTIONS
                ) {
                    throw new RuntimeException('Invalid reconciliation report.');
                }
                foreach ($report['executions'] as $note) {
                    $source = (string)($note['instance'] ?? '');
                    EngineProtocol::instance($source);
                    $entry = PlaybackReporting::execution($state, $source);
                    $wasClosed = in_array($entry['status'], ['terminated_unknown', 'superseded_unknown'], true);
                    $entry['unknown_tail'] = $entry['unknown_tail'] || ($note['unknown_tail'] ?? false);
                    $entry['loss'] = PlaybackReporting::mergeLoss($entry['loss'], $note['loss'] ?? []);
                    if ($entry['unknown_tail']) {
                        $entry['status'] = 'terminated_unknown';
                    }
                    $state['executions'][$source] = $entry;
                    if ($entry['unknown_tail'] && !$wasClosed) {
                        $station->engine_reporting = $state;
                        PlaybackReporting::closeExecution($station, $db, $source, 'terminated_unknown');
                        $state = PlaybackReporting::state($station);
                    }
                }
                $lossInstance = $report['loss']['instance'] ?? $instance;
                $execution = PlaybackReporting::execution($state, $lossInstance);
                $execution['loss'] = PlaybackReporting::mergeLoss($execution['loss'], $report['loss'] ?? []);
                $state['executions'][$lossInstance] = $execution;
                $original = $report['original'] ?? null;
                if ($original !== null) {
                    if (!is_array($original) || isset($original['payload']['reporting'])) {
                        throw new RuntimeException('Nested or invalid reconciliation evidence.');
                    }
                    $history = $this->mergeNativeObservation(
                        $station,
                        $state,
                        $original['payload'],
                        $original['event_id'],
                        $original['instance'],
                        true,
                        (bool)($report['terminated'] ?? false),
                        $report['start'] ?? null,
                        $report['checkpoint'] ?? null
                    );
                }
            } else {
                $history = $this->mergeNativeObservation($station, $state, $payload, $eventId, $instance);
            }
            $execution = PlaybackReporting::execution($state, $instance);
            $execution['last_sequence'] = max($execution['last_sequence'], $sequence);
            $execution['last_acknowledged_ms'] = $now;
            $state['executions'][$instance] = $execution;
            $state['last_acknowledged_ms'] = $now;
            $station->engine_reporting = $state;
            $this->em->persist($station);
            $receipt = new EngineFeedbackReceipt($station, $eventId, $hash, $history);
            $receipt->protocol_version = 2;
            $receipt->expires_at_ms = $now + EngineProtocol::RETRY_LIFETIME_MS;
            $this->em->persist($receipt);
            $this->em->flush();
            PlaybackReporting::prune($station, $db, $now);
        });
    }

    private static function canonicalFeedback(mixed $value): mixed
    {
        if (is_array($value)) {
            if (!array_is_list($value)) {
                ksort($value);
            }
            return array_map(self::canonicalFeedback(...), $value);
        }
        return $value;
    }

    private function mergeNativeObservation(
        Station $station,
        array &$state,
        array $payload,
        string $eventId,
        string $instance,
        bool $recovered = false,
        bool $terminated = false,
        ?array $start = null,
        ?array $checkpoint = null
    ): ?SongHistory {
        $sequence = PlaybackReporting::identity($eventId, $instance);
        $p = $payload['playback'] ?? null;
        self::validateNativePosition($p, $instance);
        $calendarUncertain = $p['observed_at_ms'] > EngineProtocol::nowMs($this->em->getConnection())
            + EngineProtocol::FUTURE_SKEW_MS;
        if ($calendarUncertain && !$recovered) {
            throw new RuntimeException('Observation is outside the allowed future clock window.');
        }
        if (($payload['station_id'] ?? $station->id) !== $station->id) {
            throw new RuntimeException('Evidence belongs to another station.');
        }
        $start ??= $payload['evidence'] ?? null;
        if ($start !== null) {
            self::validateNativePosition($start['playback'] ?? null, $instance);
            if (
                $start['playback']['kind'] !== 'started'
                || $start['playback']['occurrence_id'] !== $p['occurrence_id']
                || PlaybackReporting::identity($start['event_id'], $instance) > $sequence
                || $start['playback']['output_frame'] > $p['output_frame']
            ) {
                throw new RuntimeException('Invalid retained commencement evidence.');
            }
        }
        if ($p['kind'] === 'started') {
            $start = ['event_id' => $eventId, 'playback' => $p];
        }
        if ($checkpoint !== null) {
            if (
                ($checkpoint['occurrence_id'] ?? '') !== $p['occurrence_id']
                || !is_int($checkpoint['position_frames'] ?? null)
                || $checkpoint['position_frames'] < 0
                || ($p['duration_frames'] !== null && $checkpoint['position_frames'] > $p['duration_frames'])
                || !is_int($checkpoint['observed_at_ms'] ?? null)
                || (!$recovered && $checkpoint['observed_at_ms'] > EngineProtocol::nowMs($this->em->getConnection())
                    + EngineProtocol::FUTURE_SKEW_MS)
            ) {
                throw new RuntimeException('Invalid emitted-position checkpoint.');
            }
        }
        $calendarUncertain = $calendarUncertain || ($checkpoint !== null
            && $checkpoint['observed_at_ms']
                > EngineProtocol::nowMs($this->em->getConnection()) + EngineProtocol::FUTURE_SKEW_MS);
        $execution = PlaybackReporting::execution($state, $instance);
        if ($sequence >= $execution['last_sequence']) {
            $execution['last_observation'] = $p;
        }
        if (
            $checkpoint !== null && ($checkpoint['output_frame'] ?? 0)
            >= ($execution['last_confirmed_position']['output_frame'] ?? 0)
        ) {
            $execution['last_confirmed_position'] = $checkpoint;
        }
        $execution['last_sequence'] = max($execution['last_sequence'], $sequence);
        $state['executions'][$instance] = $execution;
        // M7 suppression remains: filler/jingles/live without song metadata are diagnostics, not invented songs.
        if (
            in_array($p['source'], ['fallback', 'jingle'], true)
            || ($p['source'] === 'live' && empty($payload['artist']) && empty($payload['title']))
        ) {
            return null;
        }
        $history = $this->em->getRepository(SongHistory::class)->findOneBy([
            'station' => $station, 'engine_playback_id' => $p['occurrence_id'],
        ]);
        if ($history instanceof SongHistory) {
            if (!empty($payload['sq_id'])) {
                $ownedQueue = $this->em->find(StationQueue::class, (int)$payload['sq_id']);
                if (
                    isset($payload['request_id']) && ($ownedQueue?->request?->id !== (int)$payload['request_id']
                    || $ownedQueue->request->station->id !== $station->id)
                ) {
                    throw new RuntimeException('Request evidence does not belong to this queue/station.');
                }
                if (
                    ($ownedQueue === null && !$recovered)
                    || ($ownedQueue !== null && ($ownedQueue->station->id !== $station->id
                        || $ownedQueue->media?->id !== $history->media?->id
                        || $ownedQueue->playlist?->id !== $history->playlist?->id))
                ) {
                    throw new RuntimeException('Playback queue evidence does not belong to this occurrence.');
                }
            }
            if (
                (isset($payload['media_id']) && (int)$payload['media_id'] !== $history->media?->id)
                || (isset($payload['playlist_id']) && (int)$payload['playlist_id'] !== $history->playlist?->id)
            ) {
                throw new RuntimeException('Playback evidence changes occurrence ownership.');
            }
        } else {
            $queue = !empty($payload['sq_id']) ? $this->em->find(StationQueue::class, (int)$payload['sq_id']) : null;
            $firstId = $start['event_id'] ?? $eventId;
            if ($queue !== null && $queue->engine_feedback_key !== null && $queue->engine_feedback_key !== $firstId) {
                throw new RuntimeException('Queue already has another playback occurrence.');
            }
            // Retention can remove references before an extended outage is reconciled.
            // Validate every surviving reference before recording an unavailable-evidence disposition.
            $unavailable = false;
            foreach (
                ['sq_id' => StationQueue::class, 'media_id' => StationMedia::class,
                'playlist_id' => StationPlaylist::class] as $field => $class
            ) {
                if (empty($payload[$field])) {
                    continue;
                }
                $reference = $this->em->find($class, $payload[$field]);
                if ($reference === null) {
                    $unavailable = true;
                    continue;
                }
                $owned = $reference instanceof StationMedia
                    ? $reference->storage_location_id === $station->media_storage_location->id
                    : $reference->station->id === $station->id;
                if (!$owned) {
                    throw new RuntimeException('Retained reference belongs to another station.');
                }
            }
            if ($recovered && $unavailable) {
                $entry = PlaybackReporting::execution($state, $instance);
                if ($sequence > ($entry['unrecoverable_through'] ?? 0)) {
                    $entry['unrecoverable_observations'] = ($entry['unrecoverable_observations'] ?? 0) + 1;
                    $entry['unrecoverable_through'] = $sequence;
                    $entry['last_unrecoverable'] = ['occurrence_id' => $p['occurrence_id'],
                        'event_id' => $eventId, 'reason' => 'retained_reference_unavailable'];
                }
                $state['executions'][$instance] = $entry;
                return null;
            }
            // timestamp_start is a legacy required column. start_known=false identifies observation-only rows.
            $observed = $start['playback']['observed_at_ms'] ?? $p['observed_at_ms'];
            $history = $this->getSongHistory(
                $station,
                $payload,
                CarbonImmutable::createFromTimestampMs($observed, 'UTC'),
                true
            );
            $history->engine_playback_id = $p['occurrence_id'];
            if ($queue !== null) {
                $queue->engine_feedback_key = $firstId;
                $this->em->persist($queue);
            }
        }
        $old = $history->engine_playback ?? [];
        $knownStart = $old['start'] ?? null;
        if ($knownStart === null && ($old['version'] ?? null) === 1) {
            // M7 could only create this row after confirmed commencement. Keep that observation;
            // an old row does not establish an otherwise unretained start output-frame position.
            $knownStart = ['observed_at_ms' => (int)CarbonImmutable::instance($history->timestamp_start)->valueOf(),
                'legacy_commencement' => true];
        }
        if ($knownStart === null && $start !== null) {
            $knownStart = $start['playback'];
        }
        if ($knownStart !== null && $history->engine_started_at === null) {
            $history->engine_started_at = CarbonImmutable::createFromTimestampMs($knownStart['observed_at_ms'], 'UTC');
        }
        $lastSequence = $old['event_sequence'] ?? 0;
        $terminal = ($old['kind'] ?? '') === 'completed';
        $interruptedWithoutResume = ($old['kind'] ?? '') === 'interrupted'
            && !in_array($p['kind'], ['resumed', 'completed'], true);
        $merged = $old;
        if ($sequence > $lastSequence && !$terminal && !$interruptedWithoutResume) {
            $merged = $p;
            $merged['event_sequence'] = $sequence;
            $merged['metadata'] = ['title' => $payload['title'] ?? null, 'artist' => $payload['artist'] ?? null];
            if (in_array($p['kind'], ['completed', 'interrupted'], true)) {
                $history->timestamp_end = CarbonImmutable::createFromTimestampMs($p['observed_at_ms'], 'UTC');
                $history->duration = $p['position_frames'] / 44100;
            } elseif ($p['kind'] === 'resumed') {
                $history->timestamp_end = null;
            } else {
                $history->duration ??= $p['duration_frames'] === null ? null : $p['duration_frames'] / 44100;
            }
        }
        $merged['reporting_version'] = 2;
        $merged['calendar_observation_uncertain'] =
            ($old['calendar_observation_uncertain'] ?? false) || $calendarUncertain;
        $merged['out_of_order_seen'] = ($old['out_of_order_seen'] ?? false) || $sequence < $lastSequence;
        $merged['start'] = $knownStart;
        $merged['start_known'] = $knownStart !== null;
        $merged['reconciled'] = ($old['reconciled'] ?? false) || $recovered;
        $ended = in_array($merged['kind'] ?? '', ['completed', 'interrupted'], true);
        $unknownEnd = !$ended && ($terminated
            || in_array($execution['status'], ['terminated_unknown', 'superseded_unknown'], true));
        $finiteEndObserved = ($checkpoint['source_active'] ?? true) === false
            && $p['duration_frames'] !== null && $checkpoint['position_frames'] === $p['duration_frames'];
        $merged['final_position_known'] = $ended || $finiteEndObserved;
        $merged['end_time_known'] = $ended;
        if (!$ended && $finiteEndObserved) {
            $history->duration = $checkpoint['position_frames'] / 44100;
        }
        $merged['reporting_active'] = !$ended && !$unknownEnd;
        $merged['reporting_state'] = $unknownEnd
            ? (in_array($execution['status'], ['terminated_unknown', 'superseded_unknown'], true)
                ? $execution['status'] : 'end_event_unreported')
            : ($ended ? ($knownStart !== null ? 'confirmed_endpoints' : 'commencement_missing') : 'open_pending');
        if ($checkpoint !== null && $checkpoint['position_frames'] >= ($merged['position_frames'] ?? 0) && !$ended) {
            $merged['last_confirmed_position'] = $checkpoint;
        }
        $history->engine_playback = $merged;
        $this->em->persist($history);
        if (
            $merged['reporting_active'] && $knownStart !== null && $station->engine_instance === $instance
            && ($station->current_song === null || $history->timestamp_start >= $station->current_song->timestamp_start)
        ) {
            $this->historyRepo->changeCurrentSong($station, $history);
        }
        return $history;
    }

    private static function validateNativePosition(mixed $p, string $instance): void
    {
        if (
            !is_array($p) || !in_array($p['version'] ?? null, [1, 2], true)
            || ($p['sample_rate'] ?? null) !== 44100
            || !is_string($p['occurrence_id'] ?? null)
            || !preg_match('/^' . preg_quote($instance, '/') . ':[1-9][0-9]{0,19}$/D', $p['occurrence_id'])
            || !in_array($p['source'] ?? '', ['autodj', 'live', 'fallback', 'jingle'], true)
            || !in_array($p['kind'] ?? '', ['started', 'completed', 'interrupted', 'resumed', 'metadata'], true)
            || !array_key_exists('duration_frames', $p)
        ) {
            throw new RuntimeException('Invalid native emitted-frame evidence.');
        }
        foreach (['output_frame', 'position_frames', 'cue_in_frames', 'observed_at_ms'] as $field) {
            if (!is_int($p[$field] ?? null) || $p[$field] < 0) {
                throw new RuntimeException('Invalid native position domain.');
            }
        }
        if (
            $p['duration_frames'] !== null && (!is_int($p['duration_frames'])
            || $p['duration_frames'] < $p['position_frames'])
        ) {
            throw new RuntimeException('Invalid native source endpoint.');
        }
    }
}
