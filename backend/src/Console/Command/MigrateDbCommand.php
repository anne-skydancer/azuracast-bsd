<?php

declare(strict_types=1);

namespace App\Console\Command;

use Exception;
use RuntimeException;
use Symfony\Component\Console\Attribute\AsCommand;
use Symfony\Component\Console\Input\InputInterface;
use Symfony\Component\Console\Output\NullOutput;
use Symfony\Component\Console\Output\OutputInterface;
use Symfony\Component\Console\Style\SymfonyStyle;
use Symfony\Component\Filesystem\Filesystem;

#[AsCommand(
    name: 'azuracast:setup:migrate',
    description: 'Migrate the database to the latest revision.',
)]
final class MigrateDbCommand extends AbstractDatabaseCommand
{
    protected function execute(InputInterface $input, OutputInterface $output): int
    {
        $io = new SymfonyStyle($input, $output);

        $io->title(__('Database Migrations'));

        $fresh = $this->em->getConnection()->createSchemaManager()->listTableNames() === [];
        $dbDumpPath = null;
        $this->runCommand(
            $output,
            'migrations:sync-metadata-storage'
        );

        if (
            0 === $this->runCommand(
                new NullOutput(),
                'migrations:up-to-date'
            )
        ) {
            $io->success(__('Database is already up to date!'));
            return 0;
        }

        // Back up current DB state.
        try {
            if (!$fresh) {
                $dbDumpPath = $this->saveOrRestoreDatabase($io);
            }
        } catch (Exception $e) {
            $io->error($e->getMessage());
            return 1;
        }

        // Attempt DB migration.
        $io->section(__('Running database migrations...'));

        try {
            $originalVerbosity = $output->getVerbosity();
            if ($originalVerbosity <= OutputInterface::VERBOSITY_VERY_VERBOSE) {
                $output->setVerbosity(OutputInterface::VERBOSITY_VERY_VERBOSE);
            }

            set_time_limit(0);

            if ($this->runCommand($output, 'migrations:migrate --allow-no-migration') !== 0) {
                throw new RuntimeException('PostgreSQL migration failed.');
            }

            $output->setVerbosity($originalVerbosity);
        } catch (Exception $e) {
            // Rollback to the DB dump from earlier.
            $io->error(
                sprintf(
                    __('Database migration failed: %s'),
                    $e->getMessage()
                )
            );

            if ($dbDumpPath !== null) {
                $this->tryEmergencyRestore($io, $dbDumpPath);
            }
            return 1;
        }

        if ($dbDumpPath !== null) {
            new Filesystem()->remove($dbDumpPath);
        }

        $io->newLine();
        $io->success(
            __('Database migration completed!')
        );
        return 0;
    }
}
