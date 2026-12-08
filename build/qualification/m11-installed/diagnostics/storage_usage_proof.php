<?php
declare(strict_types=1);

/** Qualification-only proof: no database writes, no ignored configuration fields. */
final class StorageUsageProof
{
    public static function fingerprint(array $rows): string
    {
        return hash('sha256', json_encode($rows, JSON_THROW_ON_ERROR));
    }

    public static function configuration(array $rows): array
    {
        foreach ($rows as &$row) {
            unset($row['storage_used']);
        }
        unset($row);
        return $rows;
    }

    /** Match the EXACT old full-table hash by changing only the derived counter. */
    public static function reconcile(array $current, string $expected, float $seconds = 60): array
    {
        if (!preg_match('/^[a-f0-9]{64}$/D', $expected) || count($current) > 24) {
            throw new RuntimeException('Invalid bounded storage preservation input');
        }
        foreach ($current as $row) {
            if (!array_key_exists('storage_used', $row) || !isset($row['id'])) {
                throw new RuntimeException('Storage preservation lacks fixed columns');
            }
            $v = $row['storage_used'];
            if ($v !== null && !(is_int($v) && $v >= 0) && !(is_string($v) && preg_match('/^[0-9]+$/D', $v))) {
                throw new RuntimeException('Invalid derived storage counter');
            }
        }
        $matched = null; $bases = [];
        // Fast model-defined initialization cases before bounded per-row reconciliation.
        foreach (['current', 'null', 'zero', 'string_zero', 'empty_to_null', 'nonempty_to_null'] as $mode) {
            $rows = $current;
            foreach ($rows as &$row) {
                $v = $row['storage_used'];
                $row['storage_used'] = match ($mode) {
                    'null' => null, 'zero' => 0, 'string_zero' => '0',
                    'empty_to_null' => $v === 0 || $v === '0' ? null : $v,
                    'nonempty_to_null' => $v !== null && $v !== 0 && $v !== '0' ? null : $v,
                    default => $v,
                };
            }
            unset($row);
            $bases[] = $rows;
            if (self::fingerprint($rows) === $expected) { $matched = $rows; break; }
        }
        $attempts = 0;
        if ($matched === null) {
            $deadline = hrtime(true) + (int)($seconds * 1_000_000_000);
            // Visit sparse counter changes first. The previous null-first product
            // exhausted its bound on 16 rows before reaching a two-row change.
            $options = [];
            $search = function (int $offset, int $remaining, array $rows) use (&$search, &$matched, &$attempts, $current, &$options, $expected, $deadline): void {
                if ($matched !== null) { return; }
                if (hrtime(true) >= $deadline) {
                    throw new RuntimeException('Storage reconciliation bound reached; preservation not proven');
                }
                if ($remaining === 0) {
                    if (++$attempts > 1000000) {
                        throw new RuntimeException('Storage reconciliation bound reached; preservation not proven');
                    }
                    if (self::fingerprint($rows) === $expected) { $matched = $rows; }
                    return;
                }
                for ($index = $offset; $index <= count($current) - $remaining; $index++) {
                    foreach ($options[$index] as $counter) {
                        $copy = $rows; $copy[$index]['storage_used'] = $counter;
                        $search($index + 1, $remaining - 1, $copy);
                        if ($matched !== null) { return; }
                    }
                }
            };
            for ($changed = 1; $changed <= count($current) && $matched === null; $changed++) {
                foreach ($bases as $base) {
                    $options = [];
                    foreach ($base as $index => $row) {
                        $seen = [json_encode($row['storage_used'], JSON_THROW_ON_ERROR) => true];
                        $alternatives = [];
                        foreach ([$current[$index]['storage_used'], null, 0, '0'] as $candidate) {
                            $key = json_encode($candidate, JSON_THROW_ON_ERROR);
                            if (!isset($seen[$key])) { $alternatives[] = $candidate; $seen[$key] = true; }
                        }
                        $options[] = $alternatives;
                    }
                    $search(0, $changed, $base);
                    if ($matched !== null) { break; }
                }
            }
        }
        if ($matched === null) {
            throw new RuntimeException('Storage configuration preservation cannot be established');
        }
        if (self::configuration($matched) !== self::configuration($current)) {
            throw new RuntimeException('Non-counter storage data changed');
        }
        $changes = [];
        foreach ($current as $index => $row) {
            if ($row['storage_used'] !== $matched[$index]['storage_used']) {
                $changes[] = ['storage_id' => $row['id'], 'before' => $matched[$index]['storage_used'], 'after' => $row['storage_used']];
            }
        }
        return ['old_full_table_sha256' => $expected, 'current_full_table_sha256' => self::fingerprint($current),
            'configuration_sha256' => self::fingerprint(self::configuration($current)),
            'only_storage_used_changed' => true, 'changes' => $changes, 'bounded_search_states' => $attempts];
    }
}
