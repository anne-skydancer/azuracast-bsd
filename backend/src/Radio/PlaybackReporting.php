<?php

declare(strict_types=1);

namespace App\Radio;

use App\Entity\Station;
use Doctrine\DBAL\ArrayParameterType;
use Doctrine\DBAL\Connection;
use Doctrine\DBAL\ParameterType;
use RuntimeException;

/** Bounded feedback bookkeeping; caller holds the station row lock. */
final class PlaybackReporting
{
    public const int MAX_EXECUTIONS = 16;
    public const int MAX_RECEIPTS = 4096;

    public static function identity(string $event, string $instance): int
    {
        [, $nonce] = EngineProtocol::instance($instance);
        if (EngineProtocol::issuedAt($event) === null) {
            throw new RuntimeException('A versioned feedback identity is required.');
        }
        $parts = explode('.', $event);
        $number = $parts[3] ?? '';
        if (
            ($parts[2] ?? '') !== $nonce || strlen($number) > strlen((string)PHP_INT_MAX)
            || (strlen($number) === strlen((string)PHP_INT_MAX) && strcmp($number, (string)PHP_INT_MAX) > 0)
        ) {
            throw new RuntimeException('Invalid native causal identity.');
        }
        return (int)$number;
    }

    public static function state(Station $station): array
    {
        return $station->engine_reporting ?? ['version' => 2, 'executions' => [], 'unknown_older_history' => false];
    }

    public static function execution(array &$state, string $instance): array
    {
        EngineProtocol::instance($instance);
        if (!isset($state['executions'][$instance])) {
            if (count($state['executions']) >= self::MAX_EXECUTIONS) {
                array_shift($state['executions']);
                $state['unknown_older_history'] = true;
            }
            $state['executions'][$instance] = [
                'last_sequence' => 0,
                'retired_through' => 0,
                'status' => 'observed',
                'unknown_tail' => false,
                'loss' => [],
            ];
        }
        $entry = $state['executions'][$instance];
        unset($state['executions'][$instance]);
        $state['executions'][$instance] = $entry;
        return $entry;
    }

    public static function mergeLoss(array $old, array $new): array
    {
        foreach (
            ['unadmitted_events', 'expired_events', 'capacity_compactions', 'evicted_occurrences',
            'first_sequence', 'last_sequence'] as $field
        ) {
            if (isset($new[$field]) && (!is_int($new[$field]) || $new[$field] < 0)) {
                throw new RuntimeException('Invalid reporting loss bound.');
            }
            $value = $new[$field] ?? 0;
            if ($field === 'first_sequence' && ($old[$field] ?? 0) > 0 && $value > 0) {
                $old[$field] = min($old[$field], $value);
            } else {
                $old[$field] = max($old[$field] ?? 0, $value);
            }
        }
        $old['unknown_older_history'] = ($old['unknown_older_history'] ?? false)
            || ($new['unknown_older_history'] ?? false);
        return $old;
    }

    public static function prune(Station $station, Connection $db, int $now): void
    {
        $rows = $db->fetchFirstColumn(
            'SELECT event_key FROM engine_feedback_receipt WHERE station_id = ? AND protocol_version = 2'
            . ' AND (expires_at_ms <= ? OR event_key IN (SELECT event_key FROM engine_feedback_receipt'
            . ' WHERE station_id = ? AND protocol_version = 2'
            . ' ORDER BY acknowledged_at DESC, event_key DESC OFFSET 4096))'
            . ' LIMIT 4096',
            [$station->id, $now, $station->id]
        );
        if ($rows === []) {
            return;
        }
        $state = self::state($station);
        foreach ($rows as $event) {
            $nonce = explode('.', $event)[2];
            foreach ($state['executions'] as $instance => &$entry) {
                if (explode('.', $instance)[2] === $nonce) {
                    $entry['retired_through'] = max($entry['retired_through'], self::identity($event, $instance));
                }
            }
            unset($entry);
        }
        $station->engine_reporting = $state;
        // DBAL arrays keep the statement bounded to the configured per-station receipt cap.
        $db->executeStatement(
            'DELETE FROM engine_feedback_receipt WHERE station_id = ? AND protocol_version = 2 AND event_key IN (?)',
            [$station->id, $rows],
            [ParameterType::INTEGER, ArrayParameterType::STRING]
        );
    }

    public static function closeExecution(Station $station, Connection $db, string $instance, string $reason): void
    {
        $state = self::state($station);
        $entry = self::execution($state, $instance);
        $entry['status'] = $reason;
        $entry['unknown_tail'] = true;
        $state['executions'][$instance] = $entry;
        $station->engine_reporting = $state;
        // No guessed end timestamp/position. Older rows also inherit the execution's unknown state on read.
        $db->executeStatement(
            "UPDATE song_history SET engine_playback = (engine_playback::jsonb || ?::jsonb)::json"
            . " WHERE id IN (SELECT id FROM song_history WHERE station_id = ? AND engine_playback_id LIKE ?"
            . " AND timestamp_end IS NULL ORDER BY id DESC LIMIT 512)",
            [json_encode(['reporting_state' => $reason, 'reporting_active' => false, 'final_position_known' => false]),
                $station->id, $instance . ':%']
        );
    }
}
