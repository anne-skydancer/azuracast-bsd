<?php

declare(strict_types=1);

namespace App\Doctrine\Platform;

use Doctrine\DBAL\Platforms\PostgreSQLPlatform;

final class PostgresPlatform extends PostgreSQLPlatform
{
    public const string DB_DATETIME_FORMAT = 'Y-m-d H:i:s.u';

    public function getDateTimeFormatString(): string
    {
        return self::DB_DATETIME_FORMAT;
    }

    public function getDateTimeTypeDeclarationSQL(array $column): string
    {
        // DBAL does not introspect timestamp precision; use one stable native declaration.
        return 'TIMESTAMP(6) WITHOUT TIME ZONE';
    }
}
