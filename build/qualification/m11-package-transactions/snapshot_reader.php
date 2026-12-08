<?php
declare(strict_types=1);

use Doctrine\DBAL\Connection;
use Doctrine\Migrations\Metadata\Storage\TableMetadataStorageConfiguration;

/** Read-only qualification core; the guarded entry supplies actual app configuration. */
final class TransactionSnapshotReader
{
    public static function read(Connection $connection, TableMetadataStorageConfiguration $metadata,
        array $protected, array $expectedStorage, array $identity): array
    {
        $params = $connection->getParams();
        foreach (['host', 'user', 'dbname'] as $name) {
            if (($params[$name] ?? null) !== $identity[$name]) {
                throw new RuntimeException('Unexpected local qualification database identity');
            }
        }
        if ((int)($params['port'] ?? 5432) !== $identity['port']) {
            throw new RuntimeException('Unexpected local qualification database port');
        }
        if ($connection->isTransactionActive()) { throw new RuntimeException('Snapshot requires an independent read-only transaction'); }
        $connection->beginTransaction();
        try {
            $connection->executeStatement('SET TRANSACTION READ ONLY');
            if ($connection->getDatabase() !== $identity['dbname']) { throw new RuntimeException('Connected database differs'); }
            $rows = []; $legacy = []; $usage = []; $proof = null;
            foreach (['users', 'sftp_user', 'storage_location', 'station_media', 'station_playlists', 'station_playlist_media'] as $table) {
                $values = $connection->fetchAllAssociative('SELECT * FROM ' . $table . ' ORDER BY id');
                foreach ($values as &$value) {
                    if ($table === 'station_playlists') { unset($value['played_at'], $value['queue_reset_at']); }
                    if ($table === 'station_playlist_media') { unset($value['last_played'], $value['is_queued']); }
                }
                unset($value);
                $legacy[$table] = hash('sha256', json_encode($values, JSON_THROW_ON_ERROR));
                if ($table === 'storage_location') {
                    foreach ($values as $row) { $usage[] = ['id' => $row['id'], 'storage_used' => $row['storage_used']]; }
                    $proof = StorageConfigurationContract::compare($values, $expectedStorage);
                    $values = StorageConfigurationContract::configuration($values);
                }
                $rows[$table] = hash('sha256', json_encode($values, JSON_THROW_ON_ERROR));
            }
            $migrationTable = $connection->quoteIdentifier($metadata->getTableName());
            $versionColumn = $connection->quoteIdentifier($metadata->getVersionColumnName());
            $schema = [
                $connection->fetchAllAssociative("SELECT table_name,column_name,ordinal_position,data_type,is_nullable,column_default FROM information_schema.columns WHERE table_schema='public' ORDER BY table_name,ordinal_position"),
                $connection->fetchAllAssociative("SELECT c.relname,k.conname,pg_get_constraintdef(k.oid) AS definition FROM pg_constraint k JOIN pg_class c ON c.oid=k.conrelid JOIN pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname='public' ORDER BY c.relname,k.conname"),
                $connection->fetchAllAssociative("SELECT tablename,indexname,indexdef FROM pg_indexes WHERE schemaname='public' ORDER BY tablename,indexname"),
                $connection->fetchAllAssociative('SELECT * FROM ' . $migrationTable . ' ORDER BY ' . $versionColumn),
            ];
            $size = (int)$connection->fetchOne('SELECT pg_database_size(current_database())');
            $connection->rollBack();
            return ['configuration' => ['files' => $protected['files'], 'rows' => $rows],
                'required_file_errors' => $protected['errors'],
                'legacy' => ['files' => $protected['files'], 'rows' => $legacy],
                'storage_usage_observations' => $usage, 'storage_configuration_contract' => $proof,
                'schema_sha256' => hash('sha256', json_encode($schema, JSON_THROW_ON_ERROR)),
                'database_size_bytes' => $size, 'migration_storage' => [
                    'table' => $metadata->getTableName(), 'version_column' => $metadata->getVersionColumnName()]];
        } catch (Throwable $error) {
            if ($connection->isTransactionActive()) { $connection->rollBack(); }
            throw $error;
        }
    }
}
