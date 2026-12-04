<?php

declare(strict_types=1);

namespace App\Console\Command\Dev;

use App\Console\Command\AbstractDatabaseCommand;
use Symfony\Component\Console\Attribute\AsCommand;
use Symfony\Component\Console\Input\InputInterface;
use Symfony\Component\Console\Output\OutputInterface;
use Symfony\Component\Console\Style\SymfonyStyle;

#[AsCommand(
    name: 'azuracast:dev:generate-db-fixture',
    description: 'Retired legacy SQL fixture generator.',
)]
final class GenerateDbFixtureCommand extends AbstractDatabaseCommand
{
    protected function execute(InputInterface $input, OutputInterface $output): int
    {
        $io = new SymfonyStyle($input, $output);
        $io->error('Use the PostgreSQL baseline and subsequent migrations. Legacy fixture generation is retired.');
        return 1;
    }
}
