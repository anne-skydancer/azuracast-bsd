<?php
declare(strict_types=1);

require $argv[1] . '/vendor/autoload.php';
Gettext\TranslatorFunctions::register(new Gettext\Translator());
$di = App\AppFactory::createApp()->getContainer();
$environment = $di->get(App\Environment::class);
$db = $di->get(App\Doctrine\ReloadableEntityManagerInterface::class)->getConnection();
$expected = ($argv[2] ?? '') === 'before';
$results = [];
$probe = static function () use ($environment, $db, &$results, $expected): void {
    $before = $db->fetchAllAssociative('SELECT * FROM app_migrations ORDER BY version');
    $process = new Symfony\Component\Process\Process([$environment->getPhpCliBinary(),
        $environment->getBackendDirectory() . '/bin/azuractl', 'probe', '-s', 'postgresql', '--json']);
    $process->setTimeout(10);
    $process->run();
    $ready = $process->isSuccessful() && (json_decode($process->getOutput(), true)['ready'] ?? false) === true;
    $results[] = ['ready' => $ready, 'exit' => $process->getExitCode(),
        'metadata_unchanged_by_probe' => $db->fetchAllAssociative('SELECT * FROM app_migrations ORDER BY version') === $before];
    if ($ready !== $expected || ($process->getExitCode() === 0) !== $expected
        || !$results[array_key_last($results)]['metadata_unchanged_by_probe']) {
        throw new RuntimeException('Schema readiness or read-only contract failed.');
    }
};
$last = $db->fetchAssociative('SELECT * FROM app_migrations ORDER BY version DESC LIMIT 1');
try {
    $db->delete('app_migrations', ['version' => $last['version']]);
    $probe();
} finally {
    $db->insert('app_migrations', $last);
}
try {
    $db->insert('app_migrations', ['version' => 'App\Entity\PostgresMigration\Version29991231000000', 'execution_time' => 0]);
    $probe();
} finally {
    $db->delete('app_migrations', ['version' => 'App\Entity\PostgresMigration\Version29991231000000']);
}
try {
    $db->executeStatement('ALTER TABLE sftp_user RENAME COLUMN username TO m11_probe_username');
    $probe();
} finally {
    $db->executeStatement('ALTER TABLE sftp_user RENAME COLUMN m11_probe_username TO username');
}
echo json_encode(['comparison_before' => $expected, 'pending_unknown_and_incompatible_schema' => $results],
    JSON_PRETTY_PRINT | JSON_THROW_ON_ERROR) . PHP_EOL;
