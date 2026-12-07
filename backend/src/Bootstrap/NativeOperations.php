<?php

declare(strict_types=1);

namespace App\Bootstrap;

use App\AppFactory;
use App\Doctrine\ReloadableEntityManagerInterface;
use App\Environment;
use App\Service\Native\Application;
use App\Service\Native\Lifecycle;
use App\Service\Native\ProcessIdentity;
use App\Service\Native\Runtime;
use App\Service\RedisFactory;
use App\Utilities\EnvironmentFile;
use Doctrine\DBAL\DriverManager;
use Doctrine\ORM\Tools\SchemaTool;
use Doctrine\ORM\Tools\SchemaValidator;
use RuntimeException;
use Symfony\Component\Console\Input\ArrayInput;
use Symfony\Component\Console\Output\NullOutput;
use Symfony\Component\Process\Process;
use Throwable;

/** Installed, unprivileged bindings. OS-owned dependency provisioning is never done here. */
final class NativeOperations implements Operations
{
    public function __construct(private readonly Environment $initialEnvironment)
    {
    }

    private function environment(): Environment
    {
        // The shared coordinator may just have created/replaced application.env.
        $environment = new Environment($this->initialEnvironment->toArray());
        $environment->assertEnvironmentFileReady();
        Environment::setInstance($environment);
        return $environment;
    }

    public function database(): void
    {
        $environment = $this->environment();
        $settings = $environment->getDatabaseSettings();
        if (!in_array($settings['host'], ['127.0.0.1', '::1', 'localhost'], true)) {
            throw new RuntimeException('Installed bootstrap requires local PostgreSQL.');
        }
        try {
            $db = DriverManager::getConnection([...$settings, 'driver' => 'pdo_pgsql', 'charset' => 'UTF8']);
            try {
                if ((int)$db->fetchOne('SELECT 1') !== 1) {
                    throw new RuntimeException('PostgreSQL is unavailable.');
                }
                $leastPrivilege = $db->fetchOne('SELECT (rolcanlogin AND NOT rolsuper AND NOT rolcreatedb '
                    . 'AND NOT rolcreaterole AND NOT rolreplication AND NOT rolbypassrls '
                    . 'AND NOT EXISTS (SELECT 1 FROM pg_auth_members WHERE member=r.oid))::int '
                    . 'FROM pg_roles r WHERE rolname=current_user');
                if ((int)$leastPrivilege !== 1) {
                    throw new RuntimeException('The application database role has unexpected privileges.');
                }
            } finally {
                $db->close();
            }
            $factory = new RedisFactory();
            $factory->setEnvironment($environment);
            if (!$factory->isSupported() || $factory->getInstance()->ping() === false) {
                throw new RuntimeException('The installed cache is unavailable.');
            }
        } catch (Throwable) {
            throw new AdministratorPreparationRequired();
        }
    }

    public function schema(): void
    {
        $environment = $this->environment();
        NativeConfiguration::directory($environment->getDefaultBackupDirectory());
        NativeConfiguration::directory($environment->getTempDirectory());
        NativeConfiguration::directory($environment->getParentDirectory() . '/storage/uploads');
        $this->command(['console', 'azuracast:setup', '--bootstrap', '--no-interaction'], 'schema', 600);
    }

    public function services(): void
    {
        $environment = $this->environment();
        $configuration = new NativeConfiguration($environment);
        try {
            $configuration->write();
        } catch (Throwable $error) {
            EnvironmentFile::replace(
                $environment->getParentDirectory() . '/bootstrap/services-configuration.log',
                $error->getMessage() . PHP_EOL
            );
            throw $error;
        }
        // The existing controller validates configuration and fences process generations.
        $this->command(['azuractl', 'restart', '--json'], 'services', 120);
    }

    public function readiness(): array
    {
        $environment = $this->environment();
        $lifecycle = new Lifecycle($environment, static function (): never {
            throw new RuntimeException('Only the native lifecycle is available.');
        });
        $runtime = new Runtime($environment, $lifecycle);
        $observed = (new Application($environment, $lifecycle, $runtime))->readiness();
        $application = AppFactory::createCli($environment->toArray());
        $input = new ArrayInput(['command' => 'migrations:up-to-date']);
        $input->setInteractive(false);
        $application->setAutoExit(false);
        $current = $application->run($input, new NullOutput()) === 0;
        $em = AppFactory::createApp($environment->toArray())->getContainer()
            ->get(ReloadableEntityManagerInterface::class);
        // Match the accepted native schema check: migration metadata is intentionally not an ORM entity.
        $diff = array_values(array_filter(
            (new SchemaTool($em))->getUpdateSchemaSql($em->getMetadataFactory()->getAllMetadata()),
            static fn(string $sql): bool => $sql !== 'DROP TABLE app_migrations'
        ));
        $schema = $current && (new SchemaValidator($em))->validateMapping() === [] && $diff === [];
        EnvironmentFile::replace(
            $environment->getParentDirectory() . '/bootstrap/schema-diff.json',
            json_encode($diff, JSON_THROW_ON_ERROR | JSON_PRETTY_PRINT) . PHP_EOL
        );
        $services = false;
        $until = hrtime(true) + 5_000_000_000;
        do {
            $services = true;
            foreach (array_keys($runtime->names()) as $name) {
                $status = $runtime->status($name);
                $ready = $status['phase'] === 'alive';
                if ($ready && in_array($name, ['sftpgo', 'centrifugo'], true)) {
                    $ports = $name === 'sftpgo' ? [$environment->getSftpPort()] : [6020, 6025];
                    foreach ($ports as $port) {
                        $ready = $ready && array_intersect(
                            array_column($status['processes'], 'pid'),
                            (new ProcessIdentity())->listeningPids($port, '127.0.0.1')
                        ) !== [];
                    }
                }
                $services = $services && $ready;
            }
            if (!$services) {
                usleep(100000);
            }
        } while (!$services && hrtime(true) < $until);
        $directories = [$environment->getDefaultBackupDirectory(), $environment->getTempDirectory(),
            $environment->getUploadsDirectory(), $environment->getStationDirectory()];
        $storage = true;
        foreach ($directories as $directory) {
            $storage = $storage && is_dir($directory) && is_readable($directory) && is_writable($directory);
        }
        $configuration = $environment->getEnvironmentFilePath();
        $ownership = fileowner($configuration) === (new ProcessIdentity())->getUid()
            && (fileperms($configuration) & 0077) === 0;
        $result = ['postgresql' => $observed['dependencies']['postgresql'], 'schema' => $schema,
            'valkey' => $observed['dependencies']['valkey'], 'storage' => $storage,
            'ownership' => $ownership, 'http' => $observed['owned_http_ready'], 'services' => $services];
        EnvironmentFile::replace(
            $environment->getParentDirectory() . '/bootstrap/readiness.json',
            json_encode($result, JSON_THROW_ON_ERROR | JSON_PRETTY_PRINT) . PHP_EOL
        );
        return $result;
    }

    private function command(array $arguments, string $stage, int $timeout): void
    {
        $environment = $this->environment();
        $process = new Process(
            [$environment->getPhpCliBinary(),
            $environment->getBackendDirectory() . '/bin/' . array_shift($arguments), ...$arguments],
            $environment->getBaseDirectory(),
            [
                'AZURACAST_ENV_FILE' => $environment->getEnvironmentFilePath(),
                'AZURACAST_DATA_DIR' => $environment->getParentDirectory(),
            ]
        );
        $process->setTimeout($timeout);
        $directory = $environment->getParentDirectory() . '/bootstrap';
        NativeConfiguration::directory($directory);
        $log = $directory . '/' . $stage . '.log';
        if (is_link($log)) {
            throw new RuntimeException('Refusing a linked bootstrap log.');
        }
        $mask = umask(0077);
        try {
            $handle = fopen($log, 'ab');
            if ($handle === false) {
                throw new RuntimeException('Cannot write the private bootstrap log.');
            }
            try {
                $process->run(static function (string $type, string $data) use ($handle): void {
                    if (fwrite($handle, $data) === false) {
                        throw new RuntimeException('Cannot preserve bootstrap diagnostics.');
                    }
                });
            } finally {
                fclose($handle);
            }
        } finally {
            umask($mask);
        }
        if (!$process->isSuccessful()) {
            throw new RuntimeException('Native bootstrap command failed; inspect the private stage log.');
        }
    }
}
