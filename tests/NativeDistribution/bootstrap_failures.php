<?php
declare(strict_types=1);

$loader = require $argv[1];
$loader->addPsr4('App\\', dirname(__DIR__, 2) . '/backend/src/', true);
$mode = $argv[2];
App\Enums\SupportedLocales::createForCli(new App\Environment(['APPLICATION_ENV' => 'production', 'LANG' => 'en_US']));
$results = [];
mt_srand(314159);
$first = App\Utilities\Strings::generatePassword(64);
mt_srand(314159);
$second = App\Utilities\Strings::generatePassword(64);
$results['credentials_not_reproducible_from_mt_seed'] = $first !== $second;
$results['credential_length_and_alphabet_preserved'] = strlen($first) === 64
    && preg_match('/^[234679ACDEFGHJKLMNPQRTWXYZacdefghjkmnpqrtwxyz]+$/D', $first) === 1;

// The migration must stop setup before these dependencies are ever called.
// Unconstructed dependencies make any accidental continuation observable.
$central = new ReflectionClass(App\Service\AzuraCastCentral::class)->newInstanceWithoutConstructor();
$storage = new ReflectionClass(App\Entity\Repository\StorageLocationRepository::class)->newInstanceWithoutConstructor();
$setup = new App\Console\Command\SetupCommand($central, $storage);
$setup->setName('azuracast:setup');
$events = [];
$application = new Symfony\Component\Console\Application();
$application->setAutoExit(false);
$application->addCommand($setup);
foreach (['azuracast:setup:migrate', 'cache:clear'] as $name) {
    $command = new Symfony\Component\Console\Command\Command($name);
    $command->setCode(function () use ($name, &$events): int {
        $events[] = $name;
        return $name === 'azuracast:setup:migrate' ? 17 : 0;
    });
    $application->addCommand($command);
}
$caught = false;
try {
    $status = $setup->run(new Symfony\Component\Console\Input\ArrayInput(['--init' => true]),
        new Symfony\Component\Console\Output\BufferedOutput());
} catch (Throwable $error) {
    $caught = true; fwrite(STDERR, get_class($error) . ': ' . $error->getMessage() . PHP_EOL);
    $status = null;
}
$results['outer_setup_preserves_migration_failure_exit'] = !$caught && $status === 17;
$results['outer_setup_does_not_run_later_mutations'] = $events === ['azuracast:setup:migrate'];
echo json_encode(['mode' => $mode, 'checks' => $results, 'child_commands_observed' => $events], JSON_PRETTY_PRINT) . PHP_EOL;
if ($mode === 'before') {
    exit(!$results['credentials_not_reproducible_from_mt_seed']
        && !$results['outer_setup_preserves_migration_failure_exit']
        && !$results['outer_setup_does_not_run_later_mutations']
        && $events === ['azuracast:setup:migrate', 'cache:clear'] ? 0 : 1);
}
exit(in_array(false, $results, true) ? 1 : 0);



