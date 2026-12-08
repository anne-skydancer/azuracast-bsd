<?php
declare(strict_types=1);
require dirname(__DIR__, 2) . '/build/qualification/m11-installed/diagnostics/storage_usage_proof.php';
$before = [
    ['id' => 1, 'path' => '/fixed/media', 'storage_used' => 123, 'storage_quota' => 10000, 'credential' => 'private-canary'],
    ['id' => 2, 'path' => '/fixed/recordings', 'storage_used' => null, 'storage_quota' => null, 'credential' => null],
];
$current = $before; $current[1]['storage_used'] = 0;
$target = StorageUsageProof::fingerprint($before);
$proof = StorageUsageProof::reconcile($current, $target);
if ($proof['changes'] !== [['storage_id' => 2, 'before' => null, 'after' => 0]]) { throw new RuntimeException('Wrong counter proof'); }
$checks = ['exact_old_full_hash_reconstructed' => true, 'all_other_columns_retained' => true];
foreach (['path', 'storage_quota', 'credential', 'id'] as $field) {
    $bad = $current; $bad[0][$field] = $field === 'storage_quota' || $field === 'id' ? 999 : 'changed';
    try { StorageUsageProof::reconcile($bad, $target); $denied = false; }
    catch (RuntimeException) { $denied = true; }
    if (!$denied) { throw new RuntimeException('Unauthorized configuration drift accepted: ' . $field); }
    $checks['reject_' . $field . '_change'] = true;
}
$bad = $current; unset($bad[0]); $bad = array_values($bad);
try { StorageUsageProof::reconcile($bad, $target); $denied = false; } catch (RuntimeException) { $denied = true; }
if (!$denied) { throw new RuntimeException('Missing row accepted'); }
$checks['missing_row_rejected'] = true;
if (str_contains(json_encode($proof), 'private-canary')) { throw new RuntimeException('Private data leaked'); }
$checks['private_fields_not_exported'] = true;
$mixed = $before; $mixed[0]['storage_used'] = 0; $mixed[1]['storage_used'] = null;
$now = $mixed; $now[0]['storage_used'] = 128; $now[1]['storage_used'] = '0';
StorageUsageProof::reconcile($now, StorageUsageProof::fingerprint($mixed));
$checks['mixed_initialized_counter_states_proven'] = true;
echo json_encode($checks, JSON_PRETTY_PRINT | JSON_THROW_ON_ERROR) . PHP_EOL;
