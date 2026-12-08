<?php
declare(strict_types=1);
$repo = dirname(__DIR__, 2);
require $repo . '/build/qualification/m11-installed/diagnostics/storage_configuration.php';
$expected = json_decode(file_get_contents($repo . '/build/qualification/m11-installed/diagnostics/expected-storage.json'), true, flags: JSON_THROW_ON_ERROR);
$loader = require $argv[1];
$loader->addPsr4('App\\', $repo . '/backend/src/', true);
$checks = [];
foreach ($expected as $wanted) {
    $entity = new App\Entity\StorageLocation(App\Entity\Enums\StorageLocationTypes::from($wanted['type']), App\Entity\Enums\StorageLocationAdapters::Local);
    $entity->path = $wanted['path'];
    $derived = [];
    foreach ((new ReflectionClass($entity))->getProperties() as $property) {
        $attributes = $property->getAttributes(Doctrine\ORM\Mapping\Column::class);
        if (!$attributes) { continue; }
        $column = $attributes[0]->newInstance()->name ?? $property->getName();
        if ($column === 'storage_used') { continue; }
        $value = $column === 'id' ? $wanted['id'] : $property->getValue($entity);
        $derived[$column] = $value instanceof BackedEnum ? $value->value : $value;
    }
    ksort($derived); $sorted = $wanted; ksort($sorted);
    if ($derived !== $sorted) { throw new RuntimeException('Fixture expectation differs from production entity defaults'); }
}
$checks['all_sixteen_rows_match_production_entity_defaults'] = true;
$expectedHash = hash('sha256', json_encode($expected, JSON_THROW_ON_ERROR));
if ($expectedHash !== '4e8b3647419ad89b94234a7a473aa62e5dccb39ee3d788d1fbee68a135e7dd7a') { throw new RuntimeException('Source expectation does not match exported installed configuration fingerprint'); }
$checks['independent_source_contract_matches_actual_installed_fingerprint'] = true;
$current = $expected;
foreach ($current as $index => &$row) { $row['storage_used'] = $index * 1234; }
unset($row);
if (!StorageConfigurationContract::compare($current, $expected)['matches_fixture_configuration']) { throw new RuntimeException('Runtime usage improperly treated as configuration'); }
$checks['runtime_usage_does_not_change_configuration'] = true;
foreach (['path','adapter','s3_credential_secret','storage_quota','required_mounts','id'] as $field) {
    $bad = $current; $bad[0][$field] = $field === 'id' || $field === 'storage_quota' ? 999 : 'unauthorized';
    $result = StorageConfigurationContract::compare($bad, $expected);
    if ($result['matches_fixture_configuration'] || str_contains(json_encode($result), 'unauthorized')) { throw new RuntimeException('Configuration mutation accepted or exposed'); }
    $checks['reject_' . $field] = true;
}
$bad = $current; unset($bad[0]); $bad = array_values($bad);
if (StorageConfigurationContract::compare($bad, $expected)['matches_fixture_configuration']) { throw new RuntimeException('Missing row accepted'); }
$bad = $current; $bad[0]['unexpected_column'] = 'unauthorized';
if (StorageConfigurationContract::compare($bad, $expected)['matches_fixture_configuration']) { throw new RuntimeException('Unknown field accepted'); }
$bad = $current; $bad[0]['storage_used'] = -1;
try { StorageConfigurationContract::compare($bad, $expected); $denied = false; } catch (RuntimeException) { $denied = true; }
if (!$denied) { throw new RuntimeException('Invalid usage accepted'); }
$checks['missing_rows_unknown_fields_and_invalid_counters_rejected'] = true;
echo json_encode($checks, JSON_PRETTY_PRINT | JSON_THROW_ON_ERROR) . PHP_EOL;
