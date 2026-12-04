<?php

declare(strict_types=1);

namespace App\Entity\PostgresMigration;

use Doctrine\DBAL\Platforms\PostgreSQLPlatform;
use Doctrine\DBAL\Schema\Schema;
use Doctrine\Migrations\AbstractMigration;

final class Version20261204000200 extends AbstractMigration
{
    public function getDescription(): string
    {
        return 'Persist station-scoped engine feedback acknowledgements atomically with history.';
    }

    public function up(Schema $schema): void
    {
        $this->abortIf(!$this->connection->getDatabasePlatform() instanceof PostgreSQLPlatform, 'PostgreSQL required.');
        $this->addSql(<<<'SQL'
            CREATE TABLE engine_feedback_receipt (
                event_key VARCHAR(200) NOT NULL,
                payload_hash VARCHAR(64) NOT NULL,
                acknowledged_at TIMESTAMP(6) WITHOUT TIME ZONE NOT NULL,
                station_id INT NOT NULL,
                history_id INT DEFAULT NULL,
                PRIMARY KEY (station_id, event_key)
            )
            SQL);
        $this->addSql('CREATE INDEX IDX_FEEDBACK_HISTORY ON engine_feedback_receipt (history_id)');
        $this->addSql(<<<'SQL'
            ALTER TABLE engine_feedback_receipt ADD CONSTRAINT FK_FEEDBACK_STATION
            FOREIGN KEY (station_id) REFERENCES station (id) ON DELETE CASCADE NOT DEFERRABLE INITIALLY IMMEDIATE
            SQL);
        $this->addSql(<<<'SQL'
            ALTER TABLE engine_feedback_receipt ADD CONSTRAINT FK_FEEDBACK_HISTORY
            FOREIGN KEY (history_id) REFERENCES song_history (id) ON DELETE SET NULL NOT DEFERRABLE INITIALLY IMMEDIATE
            SQL);
    }

    public function down(Schema $schema): void
    {
        $this->throwIrreversibleMigrationException(
            'Restore a validated PostgreSQL backup to avoid losing acknowledgement state.'
        );
    }
}
