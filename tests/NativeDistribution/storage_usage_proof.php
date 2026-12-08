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
// Actual installed table cardinality and counter distribution, with realistic
// fixed configuration/credential columns. No installed rows or secrets needed.
$actualCounters = [0,192088,0,0,96044,0,0,0,0,0,3072156,0,0,3072156,0,0];
$large = [];
foreach ($actualCounters as $index => $counter) {
    $large[] = ['id' => $index + 1, 'type' => 'local', 'path' => '/fixed/media/' . $index,
        'storage_used' => $counter, 'storage_quota' => null, 'credential' => str_repeat('private-canary', 20)];
}
$oldLarge = $large; $oldLarge[10]['storage_used'] = null; $oldLarge[13]['storage_used'] = null;
$started = hrtime(true);
$largeProof = StorageUsageProof::reconcile($large, StorageUsageProof::fingerprint($oldLarge));
if (count($largeProof['changes']) !== 2 || $largeProof['bounded_search_states'] > 20000) {
    throw new RuntimeException('Sparse real-cardinality proof search regressed');
}
$checks['sixteen_rows_sparse_changes_proven'] = true;
$checks['sixteen_rows_search_states'] = $largeProof['bounded_search_states'];
$checks['sixteen_rows_elapsed_seconds'] = (hrtime(true) - $started) / 1e9;
// Several different initialization states still preserve the exact original hash.
$oldLarge[1]['storage_used'] = 0; $oldLarge[4]['storage_used'] = null;
StorageUsageProof::reconcile($large, StorageUsageProof::fingerprint($oldLarge));
$checks['sixteen_rows_four_counter_changes_proven'] = true;
$mostlyUninitialized = $large;
foreach ($mostlyUninitialized as &$row) { $row['storage_used'] = null; }
unset($row);
$mostlyUninitialized[1]['storage_used'] = 192088;
$mostlyUninitialized[4]['storage_used'] = 96044;
$nullProof = StorageUsageProof::reconcile($large, StorageUsageProof::fingerprint($mostlyUninitialized));
if ($nullProof['bounded_search_states'] > 20000) { throw new RuntimeException('Initialization-base search regressed'); }
$checks['sixteen_rows_mixed_old_null_and_existing_usage_proven'] = true;
try { StorageUsageProof::reconcile($large, str_repeat('a',64), 0); $bounded = false; }
catch (RuntimeException) { $bounded = true; }
if (!$bounded) { throw new RuntimeException('Deadline did not reject unproven preservation'); }
$checks['unproven_search_stops_at_bound'] = true;

echo json_encode($checks, JSON_PRETTY_PRINT | JSON_THROW_ON_ERROR) . PHP_EOL;
