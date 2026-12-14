<?php

declare(strict_types=1);

namespace App\Radio;

use App\Doctrine\ReloadableEntityManagerInterface;
use App\Entity\Station;
use Doctrine\DBAL\Connection;
use RuntimeException;

/** Authenticated native-engine handoff and bounded feedback retry contract. */
final class EngineProtocol
{
    public const int RETRY_LIFETIME_MS = 300_000;
    public const int FUTURE_SKEW_MS = 30_000;

    /** @return array{int, string} */
    public static function instance(string $value): array
    {
        if (!preg_match('/^v1\.([0-9]{13})\.([a-f0-9]{32})$/D', $value, $parts)) {
            throw new RuntimeException('Invalid engine instance identity.');
        }
        return [(int)$parts[1], $parts[2]];
    }

    public static function issuedAt(string $event): ?int
    {
        if (!str_starts_with($event, 'v1.')) {
            return null;
        }
        if (!preg_match('/^v1\.([0-9]{13})\.[a-f0-9]{32}\.[1-9][0-9]{0,19}$/D', $event, $parts)) {
            throw new RuntimeException('Invalid versioned feedback identity.');
        }
        return (int)$parts[1];
    }

    public static function nowMs(Connection $db): int
    {
        return (int)$db->fetchOne('SELECT floor(extract(epoch FROM clock_timestamp()) * 1000)::bigint');
    }

    /** Caller holds the station row lock; the watermark never moves backwards. */
    public static function advanceWindow(Station $station, Connection $db): int
    {
        $now = self::nowMs($db);
        $station->engine_feedback_cutoff_ms = max($station->engine_feedback_cutoff_ms, $now - self::RETRY_LIFETIME_MS);
        $db->executeStatement(
            'DELETE FROM engine_feedback_receipt WHERE station_id = ? AND protocol_version = 1 AND expires_at_ms <= ?',
            [$station->id, $station->engine_feedback_cutoff_ms + self::RETRY_LIFETIME_MS]
        );
        PlaybackReporting::prune($station, $db, $now);
        return $now;
    }

    public static function validateTime(int $issued, Station $station, int $now): void
    {
        if ($issued <= $station->engine_feedback_cutoff_ms || $issued > $now + self::FUTURE_SKEW_MS) {
            throw new RuntimeException('Feedback is expired or outside the allowed clock window.');
        }
    }

    /** Caller holds the station row lock and has refreshed its entity. */
    public static function registerInstance(
        Station $station,
        string $instance,
        ReloadableEntityManagerInterface $em,
        ?string $previous = null
    ): void {
        if ($instance === '') {
            if ($station->engine_instance !== null) {
                throw new RuntimeException('A versioned engine instance is required.');
            }
            return;
        }
        [$started] = self::instance($instance);
        if ($started > self::nowMs($em->getConnection()) + self::FUTURE_SKEW_MS) {
            throw new RuntimeException('Engine instance is outside the allowed clock window.');
        }
        if ($station->engine_instance === $instance) {
            return;
        }
        $known = $station->engine_reporting['executions'][$instance]['status'] ?? null;
        if (in_array($known, ['superseded_unknown', 'terminated_unknown'], true)) {
            throw new RuntimeException('A retired execution cannot reclaim the station.');
        }
        if (
            $station->engine_instance !== null && $previous !== $station->engine_instance
            && $started <= self::instance($station->engine_instance)[0]
        ) {
            throw new RuntimeException('Engine instance has been superseded.');
        }
        if ($station->engine_instance !== null) {
            PlaybackReporting::closeExecution(
                $station,
                $em->getConnection(),
                $station->engine_instance,
                'superseded_unknown'
            );
        }
        // A new boot recovers prepared/unplayed rows, never completed playback.
        $em->getConnection()->executeStatement(
            'UPDATE station_queue SET sent_to_autodj = false, engine_claim_key = NULL'
            . ' WHERE station_id = ? AND is_played = false',
            [$station->id]
        );
        $station->engine_instance = $instance;
        $em->persist($station);
    }
}
