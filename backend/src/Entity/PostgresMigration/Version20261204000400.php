<?php

declare(strict_types=1);

namespace App\Entity\PostgresMigration;

use Doctrine\DBAL\Schema\Schema;
use Doctrine\Migrations\AbstractMigration;

final class Version20261204000400 extends AbstractMigration
{
    public function getDescription(): string
    {
        return 'Persist engine boot/claim identity and a replay-safe bounded feedback window.';
    }

    public function up(Schema $schema): void
    {
        $this->addSql('ALTER TABLE station ADD engine_instance VARCHAR(96) DEFAULT NULL');
        $this->addSql('ALTER TABLE station ADD engine_feedback_cutoff_ms BIGINT DEFAULT 0 NOT NULL');
        $this->addSql('ALTER TABLE station_queue ADD engine_claim_key VARCHAR(128) DEFAULT NULL');
        $this->addSql('ALTER TABLE station_queue ADD engine_feedback_key VARCHAR(200) DEFAULT NULL');
        $this->addSql('CREATE UNIQUE INDEX station_queue_engine_claim_unique'
            . ' ON station_queue (station_id, engine_claim_key)');
        $this->addSql('ALTER TABLE engine_feedback_receipt ADD queue_id INT DEFAULT NULL');
        $this->addSql('ALTER TABLE engine_feedback_receipt ADD expires_at_ms BIGINT DEFAULT NULL');
        $this->addSql('ALTER TABLE engine_feedback_receipt ADD CONSTRAINT fk_feedback_queue'
            . ' FOREIGN KEY (queue_id) REFERENCES station_queue (id) ON DELETE SET NULL');
        $this->addSql('CREATE UNIQUE INDEX uniq_feedback_queue ON engine_feedback_receipt (queue_id)');
        $this->addSql('CREATE INDEX idx_feedback_expiry ON engine_feedback_receipt (station_id, expires_at_ms)');
    }

    public function down(Schema $schema): void
    {
        $this->throwIrreversibleMigrationException('Restore a validated backup to remove lifecycle integrity state.');
    }
}
