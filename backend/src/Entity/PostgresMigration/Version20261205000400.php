<?php

declare(strict_types=1);

namespace App\Entity\PostgresMigration;

use Doctrine\DBAL\Schema\Schema;
use Doctrine\Migrations\AbstractMigration;

final class Version20261205000400 extends AbstractMigration
{
    public function getDescription(): string
    {
        return 'Administrator-declared native storage mount boundaries.';
    }
    public function up(Schema $schema): void
    {
        $this->addSql("ALTER TABLE storage_location ADD required_mounts TEXT DEFAULT '' NOT NULL");
    }
    public function down(Schema $schema): void
    {
        $this->throwIrreversibleMigrationException(
            'Preserve required mount declarations when restoring a validated backup.'
        );
    }
}
