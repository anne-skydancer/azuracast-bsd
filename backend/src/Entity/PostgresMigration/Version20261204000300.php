<?php

declare(strict_types=1);

namespace App\Entity\PostgresMigration;

use Doctrine\DBAL\Schema\Schema;
use Doctrine\Migrations\AbstractMigration;

final class Version20261204000300 extends AbstractMigration
{
    public function getDescription(): string
    {
        return 'Enforce one pending request per station/track and one queue entry per request.';
    }

    public function up(Schema $schema): void
    {
        $this->abortIf(false !== $this->connection->fetchOne(
            'SELECT 1 FROM station_requests WHERE played_at IS NULL'
            . ' GROUP BY station_id, track_id HAVING COUNT(*) > 1 LIMIT 1'
        ), 'Existing duplicate pending requests need explicit reconciliation. No data was removed.');
        $this->abortIf(false !== $this->connection->fetchOne(
            'SELECT 1 FROM station_queue WHERE request_id IS NOT NULL GROUP BY request_id HAVING COUNT(*) > 1 LIMIT 1'
        ), 'Existing duplicate request queue entries need explicit reconciliation. No data was removed.');
        $this->addSql('CREATE UNIQUE INDEX station_requests_pending_unique'
            . ' ON station_requests (station_id, track_id) WHERE played_at IS NULL');
        $this->addSql('CREATE UNIQUE INDEX station_queue_request_unique ON station_queue (request_id)');
        $this->addSql('DROP INDEX IDX_277B0055427EB8A5');
    }

    public function down(Schema $schema): void
    {
        $this->throwIrreversibleMigrationException('Restore a validated backup to remove request integrity guards.');
    }
}
