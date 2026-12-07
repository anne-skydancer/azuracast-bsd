<?php

declare(strict_types=1);

/** Fixed, administrator-invoked helper. No Composer, application config parser or plugin loading. */
$stage = 'identity';
try {
    require __DIR__ . '/process-identity.php';
    $uid = azuracastBootstrapIdentity();
    if (PHP_SAPI !== 'cli' || count($argv) !== 3 || !preg_match('/^[0-9]+$/D', $argv[1]) || (int)$argv[1] === 0
        || $uid !== (int)$argv[1]
        || $argv[2] !== '/var/db/postgres/azuracast-socket') {
        throw new RuntimeException('Invalid provisioning identity or socket.');
    }
    $stage = 'input';
    $input = stream_get_contents(STDIN, 16385);
    if (strlen($input) > 16384) {
        throw new RuntimeException('Oversized input.');
    }
    $data = json_decode($input, true, flags: JSON_THROW_ON_ERROR);
    if (!is_array($data) || ($data['host'] ?? null) !== '127.0.0.1' || ($data['port'] ?? null) !== 5432
        || ($data['dbname'] ?? null) !== 'azuracast' || ($data['user'] ?? null) !== 'azuracast'
        || !is_string($data['password'] ?? null) || strlen($data['password']) < 24
        || strlen($data['password']) > 256 || str_contains($data['password'], "\0")) {
        throw new RuntimeException('Only the dedicated local application database can be provisioned.');
    }
    $stage = 'connection';
    $db = new PDO('pgsql:host=/var/db/postgres/azuracast-socket;port=5432;dbname=postgres', 'postgres', null,
        [PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION]);
    $db->exec("SET statement_timeout = '15s'; SET lock_timeout = '5s'");
    $db->query('SELECT pg_advisory_lock(192648013, 11)');
    try {
        $stage = 'role';
        $role = $db->query("SELECT rolsuper, rolcreatedb, rolcreaterole, rolreplication, rolbypassrls, rolcanlogin,
            (SELECT COUNT(*) FROM pg_auth_members WHERE member=r.oid) AS memberships
            FROM pg_roles r WHERE rolname='azuracast'")->fetch(PDO::FETCH_ASSOC);
        if ($role === false) {
            $db->exec('CREATE ROLE azuracast LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS PASSWORD '
                . $db->quote($data['password']));
        } elseif ($role['rolsuper'] || $role['rolcreatedb'] || $role['rolcreaterole'] || $role['rolreplication']
            || $role['rolbypassrls'] || !$role['rolcanlogin'] || (int)$role['memberships'] !== 0) {
            throw new RuntimeException('Existing application role has unexpected privileges.');
        }
        $stage = 'database';
        $database = $db->query("SELECT pg_get_userbyid(datdba) AS owner, pg_encoding_to_char(encoding) AS encoding
            FROM pg_database WHERE datname='azuracast'")->fetch(PDO::FETCH_ASSOC);
        if ($database === false) {
            $db->exec("CREATE DATABASE azuracast OWNER azuracast ENCODING 'UTF8' TEMPLATE template0");
        } elseif ($database['owner'] !== 'azuracast' || $database['encoding'] !== 'UTF8') {
            throw new RuntimeException('Existing database has an unexpected owner or encoding.');
        }
        // A retry never changes an existing password, drops objects, or reinitializes data.
        $stage = 'authentication';
        $application = new PDO('pgsql:host=127.0.0.1;port=5432;dbname=azuracast;connect_timeout=3',
            'azuracast', $data['password'], [PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION]);
        if ((int)$application->query('SELECT 1')->fetchColumn() !== 1) {
            throw new RuntimeException('Application authentication failed.');
        }
    } finally {
        $db->query('SELECT pg_advisory_unlock(192648013, 11)');
    }
    echo "Dedicated application role and database verified; existing data preserved.\n";
} catch (Throwable) {
    fwrite(STDERR, "Database provisioning stopped during " . $stage . ". Existing data and credentials were retained; review the dedicated cluster.\n");
    exit(1);
}
