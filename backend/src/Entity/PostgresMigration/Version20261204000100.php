<?php

declare(strict_types=1);

namespace App\Entity\PostgresMigration;

use Doctrine\DBAL\Platforms\PostgreSQLPlatform;
use Doctrine\DBAL\Schema\Schema;
use Doctrine\Migrations\AbstractMigration;

final class Version20261204000100 extends AbstractMigration
{
    public function getDescription(): string
    {
        return 'Native PostgreSQL current-schema baseline; legacy data import is separate.';
    }

    public function up(Schema $schema): void
    {
        $this->abortIf(
            !$this->connection->getDatabasePlatform() instanceof PostgreSQLPlatform,
            'PostgreSQL is required.'
        );
        $tables = array_diff($this->connection->createSchemaManager()->listTableNames(), ['app_migrations']);
        $this->abortIf(
            $tables !== [],
            'Baseline requires an empty database. Existing installations require explicit migration.'
        );
        $this->abortIf(!is_file(__DIR__ . '/baseline-schema.json'), 'Validated PostgreSQL baseline file is missing.');
        $contents = file_get_contents(__DIR__ . '/baseline-schema.json');
        if ($contents === false) {
            $this->abortIf(true, 'Validated PostgreSQL baseline could not be read.');
            return;
        }
        $sql = json_decode($contents, true, flags: JSON_THROW_ON_ERROR);
        foreach ($sql as $statement) {
            $this->addSql($statement);
        }
    }

    public function down(Schema $schema): void
    {
        $this->throwIrreversibleMigrationException(
            'Restore a validated PostgreSQL backup; automatic destructive rollback is unsupported.'
        );
    }
}
