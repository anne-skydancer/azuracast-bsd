<?php

declare(strict_types=1);

namespace App\Service\Native;

use App\AppFactory;
use App\Doctrine\ReloadableEntityManagerInterface;
use App\Environment;
use Doctrine\ORM\Tools\SchemaTool;
use Doctrine\ORM\Tools\SchemaValidator;
use Symfony\Component\Console\Input\ArrayInput;
use Symfony\Component\Console\Output\NullOutput;

/** Read-only observation shared by explicit bootstrap and ordinary native service readiness. */
final class SchemaReadiness
{
    /** @return array{ready: bool, diff: list<string>} */
    public static function observe(Environment $environment): array
    {
        // This Doctrine command reads metadata; it never runs sync-metadata-storage or migrations.
        $application = AppFactory::createCli($environment->toArray());
        $input = new ArrayInput(['command' => 'migrations:up-to-date', '--fail-on-unregistered' => true]);
        $input->setInteractive(false);
        $application->setAutoExit(false);
        $current = $application->run($input, new NullOutput()) === 0;
        $em = AppFactory::createApp($environment->toArray())->getContainer()
            ->get(ReloadableEntityManagerInterface::class);
        // The accepted native oracle excludes only Doctrine's intentionally non-ORM metadata table.
        $diff = array_values(array_filter(
            (new SchemaTool($em))->getUpdateSchemaSql($em->getMetadataFactory()->getAllMetadata()),
            static fn(string $sql): bool => $sql !== 'DROP TABLE app_migrations'
        ));
        return ['ready' => $current && (new SchemaValidator($em))->validateMapping() === [] && $diff === [],
            'diff' => $diff];
    }
}
