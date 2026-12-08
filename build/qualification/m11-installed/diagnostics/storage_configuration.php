<?php
declare(strict_types=1);

/** Fixed installed qualification contract, independent of observed runtime counters. */
final class StorageConfigurationContract
{
    public static function configuration(array $rows): array
    {
        foreach ($rows as &$row) {
            if (!array_key_exists('storage_used', $row)) {
                throw new RuntimeException('Storage accounting column is absent');
            }
            $usage = $row['storage_used'];
            if ($usage !== null && !(is_int($usage) && $usage >= 0)
                && !(is_string($usage) && preg_match('/^[0-9]+$/D', $usage))) {
                throw new RuntimeException('Storage accounting value is invalid');
            }
            unset($row['storage_used']);
        }
        unset($row);
        return $rows;
    }

    public static function compare(array $current, array $expected): array
    {
        $current = self::configuration($current);
        $differences = [];
        if (count($current) !== count($expected)) { $differences[] = ['kind' => 'row_count']; }
        foreach ($expected as $index => $wanted) {
            if (!isset($current[$index])) { $differences[] = ['row' => $index, 'kind' => 'missing']; continue; }
            $actual = $current[$index];
            foreach (array_unique([...array_keys($wanted), ...array_keys($actual)]) as $field) {
                if (!array_key_exists($field, $wanted) || !array_key_exists($field, $actual)
                    || $actual[$field] !== $wanted[$field]) {
                    // Never export credentials or arbitrary observed values.
                    $differences[] = ['row' => $index, 'field' => $field, 'kind' => 'configuration_mismatch'];
                }
            }
        }
        return ['matches_fixture_configuration' => $differences === [], 'differences' => $differences,
            'expected_sha256' => hash('sha256', json_encode($expected, JSON_THROW_ON_ERROR)),
            'observed_sha256' => hash('sha256', json_encode($current, JSON_THROW_ON_ERROR))];
    }
}
