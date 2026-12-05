<?php

declare(strict_types=1);

namespace App\Entity\PostgresMigration;

use Doctrine\DBAL\Schema\Schema;
use Doctrine\Migrations\AbstractMigration;

final class Version20261205000300 extends AbstractMigration
{
    public function getDescription(): string
    {
        return 'Bounded native feedback reconciliation state and versioned receipt retention.';
    }

    public function up(Schema $schema): void
    {
        $this->addSql('ALTER TABLE station ADD engine_reporting JSON DEFAULT NULL');
        $this->addSql('ALTER TABLE song_history ADD engine_started_at TIMESTAMP(6) WITHOUT TIME ZONE DEFAULT NULL');
        $this->addSql('ALTER TABLE engine_feedback_receipt ADD protocol_version SMALLINT DEFAULT 1 NOT NULL');
    }

    public function down(Schema $schema): void
    {
        $this->throwIrreversibleMigrationException('Restore a validated backup to remove reconciliation evidence.');
    }
}
