<?php

declare(strict_types=1);

namespace App\Console\Command;

use App\Console\Command\Traits\PassThruProcess;
use App\Container\EntityManagerAwareTrait;
use App\Container\EnvironmentAwareTrait;
use Exception;
use RuntimeException;
use Symfony\Component\Console\Output\OutputInterface;
use Symfony\Component\Console\Style\SymfonyStyle;
use Symfony\Component\Filesystem\Filesystem;

abstract class AbstractDatabaseCommand extends CommandAbstract
{
    use PassThruProcess;
    use EntityManagerAwareTrait;
    use EnvironmentAwareTrait;

    public const string DB_BACKUP_PATH = '/tmp/azuracast_backup_postgres/db.sql';

    protected function getDatabaseSettingsAsCliFlags(): array
    {
        $settings = $this->environment->getDatabaseSettings();
        return [
            ['--host=' . $settings['host'], '--port=' . $settings['port'], '--username=' . $settings['user']],
            ['PGPASSWORD' => $settings['password']],
        ];
    }

    protected function dumpDatabase(OutputInterface $output, string $path): void
    {
        [$flags, $env] = $this->getDatabaseSettingsAsCliFlags();
        $this->passThruProcess($output, [
            'pg_dump', ...$flags, '--no-owner', '--no-acl', '--clean', '--if-exists',
            '--file=' . $path, $this->environment->getDatabaseSettings()['dbname'],
        ], dirname($path), $env);
    }

    protected function restoreDatabaseDump(SymfonyStyle $io, string $path): void
    {
        if (!is_file($path)) {
            throw new RuntimeException('Database backup file not found.');
        }
        [$flags, $env] = $this->getDatabaseSettingsAsCliFlags();
        $this->em->clear();
        $this->em->getConnection()->close();
        $this->passThruProcess($io, [
            'psql', ...$flags, '--no-psqlrc', '--set=ON_ERROR_STOP=1', '--single-transaction',
            '--dbname=' . $this->environment->getDatabaseSettings()['dbname'], '--file=' . $path,
        ], dirname($path), $env);
    }

    protected function saveOrRestoreDatabase(
        SymfonyStyle $io,
    ): string {
        $io->section(__('Backing up initial database state...'));

        $tempDir = $this->environment->getDefaultBackupDirectory();
        $dbDumpPath = $tempDir . '/pre_migration_db.sql';

        $fs = new Filesystem();

        if ($fs->exists($dbDumpPath)) {
            if ($this->environment->hasNativeDataDirectory()) {
                throw new RuntimeException(
                    'A previous migration backup is retained. Review and explicitly recover or archive it '
                    . 'before retrying; bootstrap will not restore old data automatically.'
                );
            }
            $io->info([
                __('We detected a database restore file from a previous (possibly failed) migration.'),
                __('Attempting to restore that now...'),
            ]);

            $this->restoreDatabaseDump($io, $dbDumpPath);
        } else {
            $this->dumpDatabase($io, $dbDumpPath);
        }

        return $dbDumpPath;
    }

    protected function tryEmergencyRestore(
        SymfonyStyle $io,
        string $dbDumpPath
    ): int {
        $io->section(__('Attempting to roll back to previous database state...'));

        try {
            $this->restoreDatabaseDump($io, $dbDumpPath);

            $io->warning([
                __('Your database was restored due to a failed migration.'),
                __('Please report this bug to our developers.'),
            ]);
            return 0;
        } catch (Exception $e) {
            $io->error(
                sprintf(
                    __('Restore failed: %s'),
                    $e->getMessage()
                )
            );
            return 1;
        }
    }
}
