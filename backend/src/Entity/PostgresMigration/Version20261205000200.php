<?php

declare(strict_types=1);

namespace App\Entity\PostgresMigration;

use Doctrine\DBAL\Schema\Schema;
use Doctrine\Migrations\AbstractMigration;

final class Version20261205000200 extends AbstractMigration
{
    public function getDescription(): string
    {
        return 'Persist sample-timeline playback occurrences independently of metadata selection.';
    }

    public function up(Schema $schema): void
    {
        $this->addSql('ALTER TABLE song_history ADD engine_playback_id VARCHAR(200) DEFAULT NULL');
        $this->addSql('ALTER TABLE song_history ADD engine_playback JSON DEFAULT NULL');
        $this->addSql(
            'CREATE UNIQUE INDEX uniq_history_engine_playback ON song_history (station_id, engine_playback_id)'
        );
    }

    public function down(Schema $schema): void
    {
        $this->throwIrreversibleMigrationException(
            'Restore a validated backup to remove playback occurrence evidence.'
        );
    }
}
