<?php
declare(strict_types=1);
/** Safe diagnostics only: never serialize exception messages, SQL, paths or traces. */
final class SnapshotFailure
{
    public static function capsule(Throwable $error, string $stage): array
    {
        if (!in_array($stage, ['protected-files','application-bootstrap','migration-configuration','snapshot-query'], true)) {
            $stage = 'snapshot-query';
        }
        $class = get_class($error);
        if (!preg_match('/^Doctrine\\\\DBAL\\\\Exception\\\\[A-Za-z]+Exception$/D', $class)
            && !in_array($class, ['RuntimeException','TypeError','Error','JsonException'], true)) {
            $class = 'Throwable';
        }
        $sqlstate = $error instanceof Doctrine\DBAL\Exception\DriverException ? $error->getSQLState() : null;
        if (!is_string($sqlstate) || !preg_match('/^[A-Z0-9]{5}$/D', $sqlstate)) { $sqlstate = null; }
        return ['status'=>'failed','diagnostic_contract'=>'m11-snapshot-failure-v1',
            'stage'=>$stage,'code'=>'snapshot_failed','exception_class'=>$class,'sqlstate'=>$sqlstate];
    }
}
