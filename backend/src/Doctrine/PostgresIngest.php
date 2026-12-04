<?php

declare(strict_types=1);

namespace App\Doctrine;

use Doctrine\DBAL\Connection;

final class PostgresIngest
{
    /** @param array<string, scalar|null> $row */
    public static function insert(
        Connection $connection,
        string $table,
        array $row,
        bool $ignoreConflicts = false
    ): void {
        $columns = array_map($connection->quoteSingleIdentifier(...), array_keys($row));
        $values = array_map(static fn($v) => is_bool($v) ? ($v ? 'true' : 'false') : $v, array_values($row));
        $sql = 'INSERT INTO ' . $connection->quoteSingleIdentifier($table)
            . ' (' . implode(',', $columns) . ') VALUES (' . implode(',', array_fill(0, count($row), '?')) . ')'
            . ($ignoreConflicts ? ' ON CONFLICT DO NOTHING' : '');
        $connection->executeStatement($sql, $values);
    }
}
