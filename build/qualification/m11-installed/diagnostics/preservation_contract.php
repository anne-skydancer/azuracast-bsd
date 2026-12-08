<?php
declare(strict_types=1);
// Fixed read-only application snapshot. Runtime counters are observations, not settings.
if (gethostname() !== 'azuracast-test.skydancerfamily.net' || (int)trim(shell_exec('/usr/bin/id -u')) !== 1002) {
    throw new RuntimeException('Fixed qualification application identity only');
}
require '/usr/local/share/azuracast/vendor/autoload.php';
require __DIR__ . '/storage_usage_proof.php';
Gettext\TranslatorFunctions::register(new Gettext\Translator());
$di = App\AppFactory::createApp()->getContainer();
$em = $di->get(App\Doctrine\ReloadableEntityManagerInterface::class);
$environment = $di->get(App\Environment::class);
$connection = $em->getConnection();
$connection->beginTransaction();
$connection->executeStatement('SET TRANSACTION READ ONLY');
try {
    $files = [$environment->getEnvironmentFilePath(), ...App\Service\Acme::getCertificatePaths(), App\Service\Acme::getCombinedPemPath()];
    foreach (glob($environment->getParentDirectory() . '/storage/sftpgo/*') as $path) {
        if (is_file($path) && str_starts_with(basename($path), 'id_')) { $files[] = $path; }
    }
    $hashes = [];
    foreach ($files as $path) { if (is_file($path)) { $hashes[$path] = hash_file('sha256', $path); } }
    $rows = []; $legacy = []; $usage = []; $proof = null;
    foreach (['users', 'sftp_user', 'storage_location', 'station_media', 'station_playlists', 'station_playlist_media'] as $table) {
        $values = $connection->fetchAllAssociative('SELECT * FROM ' . $table . ' ORDER BY id');
        foreach ($values as &$value) {
            if ($table === 'station_playlists') { unset($value['played_at'], $value['queue_reset_at']); }
            if ($table === 'station_playlist_media') { unset($value['last_played'], $value['is_queued']); }
        }
        unset($value);
        $legacy[$table] = StorageUsageProof::fingerprint($values);
        if ($table === 'storage_location') {
            foreach ($values as $row) { $usage[] = ['id' => $row['id'], 'storage_used' => $row['storage_used']]; }
            if (($argv[1] ?? '') === 'reconcile') {
                try {
                    $proof = StorageUsageProof::reconcile($values, $argv[2] ?? '');
                } catch (RuntimeException $error) {
                    // Export only safe fingerprints/counters even on an unproven match.
                    // The runner rejects this before any lifecycle operation.
                    $proof = ['old_full_table_sha256' => $argv[2] ?? '',
                        'only_storage_used_changed' => false,
                        'failure_fingerprint' => hash('sha256', $error->getMessage())];
                }
            }
            $values = StorageUsageProof::configuration($values);
        }
        $rows[$table] = StorageUsageProof::fingerprint($values);
    }
    $connection->rollBack();
    echo json_encode(['configuration' => ['files' => $hashes, 'rows' => $rows],
        'legacy' => ['files' => $hashes, 'rows' => $legacy], 'storage_usage_observations' => $usage,
        'reconciliation' => $proof], JSON_PRETTY_PRINT | JSON_THROW_ON_ERROR) . PHP_EOL;
} catch (Throwable $error) {
    if ($connection->isTransactionActive()) { $connection->rollBack(); }
    throw $error;
}
