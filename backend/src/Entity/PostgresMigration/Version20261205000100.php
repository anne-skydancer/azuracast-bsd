<?php

declare(strict_types=1);

namespace App\Entity\PostgresMigration;

use Doctrine\DBAL\Schema\Schema;
use Doctrine\Migrations\AbstractMigration;

final class Version20261205000100 extends AbstractMigration
{
    public function getDescription(): string
    {
        return 'Restore the upstream administrator-controlled local URL filtering policy, secure by default.';
    }

    public function up(Schema $schema): void
    {
        $this->addSql('ALTER TABLE settings ADD filter_local_user_urls BOOLEAN DEFAULT true NOT NULL');
    }

    public function down(Schema $schema): void
    {
        $this->throwIrreversibleMigrationException('Restore a validated backup to remove the URL security policy.');
    }
}
