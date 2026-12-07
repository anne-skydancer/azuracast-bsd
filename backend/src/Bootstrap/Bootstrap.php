<?php

declare(strict_types=1);

namespace App\Bootstrap;

use App\Environment;
use App\Utilities\EnvironmentFile;
use App\Utilities\Strings;
use RuntimeException;
use Throwable;

/** A short-lived initialization workflow, not an additional process/service controller. */
final readonly class Bootstrap
{
    public const array REQUIRED_READINESS = [
        'postgresql', 'schema', 'valkey', 'storage', 'ownership', 'http', 'services',
    ];

    public function __construct(
        private Environment $environment,
        private Installation $installation,
        private Operations $operations,
    ) {
    }

    public function run(array $input = [], bool $reinstallConfirmed = false, ?callable $progress = null): array
    {
        $initial = $this->installation->inspect();
        if (in_array($initial['kind'], ['configured', 'repair_required'], true) && !$reinstallConfirmed) {
            throw new RuntimeException('Existing installation requires explicit reinstallation confirmation.');
        }
        return $this->installation->locked(function () use ($input, $reinstallConfirmed, $progress): array {
            // Repeat detection after obtaining the lock; a previous invocation may have completed.
            $initial = $this->installation->inspect();
            if (in_array($initial['kind'], ['configured', 'repair_required'], true) && !$reinstallConfirmed) {
                throw new RuntimeException('Existing installation requires explicit reinstallation confirmation.');
            }
            $path = $this->environment->getEnvironmentFilePath();
            $oldProgress = $initial['progress'];
            $origin = $initial['kind'] === 'fresh' ? 'fresh' : ($oldProgress['origin'] ?? 'existing');
            $canCreate = $origin === 'fresh' && !in_array('configuration', $oldProgress['completed'] ?? [], true);
            if (!$initial['configuration_parseable'] && !$canCreate) {
                throw new RuntimeException('Recover the existing application configuration before reinstallation.');
            }
            if ($initial['configuration_present'] && !$initial['configuration_parseable']) {
                throw new RuntimeException('Existing configuration is invalid; refusing to overwrite it.');
            }
            $existing = $initial['configuration_present'] ? EnvironmentFile::read($path) : [];
            $values = Configuration::merge($this->environment, $existing, $input);
            foreach (array_keys($values) as $key) {
                if (str_starts_with($key, 'MYSQL_')) {
                    throw new RuntimeException(
                        'Legacy database configuration needs explicit migration, not fresh initialization.'
                    );
                }
            }
            // No external database is offered or accepted by native bootstrap.
            if (
                !in_array($values['POSTGRES_HOST'] ?? '127.0.0.1', ['127.0.0.1', 'localhost', '::1'], true)
                && !str_starts_with((string)($values['POSTGRES_HOST'] ?? ''), '/')
            ) {
                throw new RuntimeException('Bootstrap requires the dedicated local PostgreSQL instance.');
            }
            if ($canCreate && !$initial['cluster_present']) {
                $values += ['APPLICATION_ENV' => 'production', 'POSTGRES_HOST' => '127.0.0.1',
                    'POSTGRES_PORT' => 5432, 'POSTGRES_DB' => 'azuracast', 'POSTGRES_USER' => 'azuracast'];
                if (!array_key_exists('POSTGRES_PASSWORD', $values)) {
                    $values['POSTGRES_PASSWORD'] = Strings::generatePassword(32);
                }
            } elseif (!array_key_exists('POSTGRES_PASSWORD', $values)) {
                throw new RuntimeException('Existing database credentials are missing; restore them before retrying.');
            }
            $state = ['version' => 1, 'origin' => $origin, 'status' => 'running',
                'completed' => [], 'attempt' => bin2hex(random_bytes(12))];
            $stage = 'configuration';
            $this->installation->save($state);
            try {
                if ($progress !== null) {
                    $progress($stage);
                }
                NativeConfiguration::directory(dirname($path));
                EnvironmentFile::write($path, $values);
                $state['completed'][] = $stage;
                $this->installation->save($state);
                foreach (['database', 'schema', 'services', 'readiness'] as $stage) {
                    if ($progress !== null) {
                        $progress($stage);
                    }
                    $observed = $this->operations->$stage();
                    if ($stage === 'readiness') {
                        foreach (self::REQUIRED_READINESS as $required) {
                            if (($observed[$required] ?? null) !== true) {
                                throw new RuntimeException('Required operational readiness is not established.');
                            }
                        }
                    }
                    $state['completed'][] = $stage;
                    $this->installation->save($state);
                }
                $state['status'] = 'complete';
                $this->installation->save($state);
                return ['status' => 'complete', 'readiness' => $observed];
            } catch (Throwable $error) {
                $state['status'] = 'failed';
                $state['failed_stage'] = $stage;
                $this->installation->save($state);
                if ($error instanceof AdministratorPreparationRequired) {
                    throw $error;
                }
                // Underlying exceptions can include credentials. Expose only the failed stage.
                throw new RuntimeException(
                    'Bootstrap failed during ' . $stage . '; completed work is retained for retry.'
                );
            }
        });
    }
}
