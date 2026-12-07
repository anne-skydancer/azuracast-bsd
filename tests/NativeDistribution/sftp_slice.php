<?php
declare(strict_types=1);

require $argv[1] . '/vendor/autoload.php';
Gettext\TranslatorFunctions::register(new Gettext\Translator());
$di = App\AppFactory::createApp()->getContainer();
$em = $di->get(App\Doctrine\ReloadableEntityManagerInterface::class);
$file = $argv[2] . '/sftp-fixture-private.json';
$action = $argv[3];

if ($action === 'setup') {
    $result = [];
    foreach (['a', 'b', 'shared'] as $name) {
        $station = new App\Entity\Station();
        $station->name = 'M11 SFTP ' . $name;
        $station->short_name = 'm11_sftp_' . $name;
        $station->radio_base_dir = $di->get(App\Environment::class)->getStationDirectory() . '/sftp-' . $name;
        $station->backend_type = App\Radio\Enums\BackendAdapters::None;
        $station->frontend_type = App\Radio\Enums\FrontendAdapters::Remote;
        $di->get(App\Radio\Configuration::class)->initializeConfiguration($station);
        if ($name === 'shared') {
            $station->media_storage_location = $em->find(App\Entity\StorageLocation::class, $result['a']['storage_id']);
        }
        $em->persist($station);
        $em->flush();
        $user = new App\Entity\SftpUser($station);
        $user->username = 'm11-qualification-' . $name;
        $password = bin2hex(random_bytes(24));
        $user->password = $password;
        $em->persist($user);
        $em->flush();
        $result[$name] = ['station_id' => $station->id, 'storage_id' => $station->media_storage_location->id,
            'root' => $station->media_storage_location->path, 'username' => $user->username, 'password' => $password];
    }
    file_put_contents($file, json_encode($result, JSON_THROW_ON_ERROR));
    chmod($file, 0600);
    echo "Synthetic independent/shared application SFTP identities created.\n";
    exit(0);
}
$fixture = json_decode(file_get_contents($file), true, flags: JSON_THROW_ON_ERROR);
$port = $di->get(App\Environment::class)->getSftpPort();
function client(array $user, int $port): phpseclib3\Net\SFTP {
    $connection = new phpseclib3\Net\SFTP('127.0.0.1', $port, 10);
    if (!$connection->login($user['username'], $user['password'])) {
        throw new RuntimeException('Expected application-managed SFTP login failed.');
    }
    return $connection;
}
if (in_array($action, ['missing-mount-reproduce', 'missing-mount-check'], true)) {
    $storage = $em->find(App\Entity\StorageLocation::class, $fixture['a']['storage_id']);
    $marker = $storage->path . '/.azuracast-volume-id';
    $identity = 'm11-qualification-' . bin2hex(random_bytes(12));
    file_put_contents($marker, $identity);
    $storage->requiredMounts = '.|' . $identity;
    $em->persist($storage);
    $em->flush();
    $persisted = $em->getConnection()->fetchOne('SELECT required_mounts FROM storage_location WHERE id=?', [$storage->id]);
    if ($persisted !== $storage->requiredMounts) { throw new RuntimeException('Mount requirement was not persisted.'); }
    $existing = client($fixture['a'], $port);
    $existing->setTimeout(60);
    unlink($marker); // Declared-volume identity loss, not an actual mount/network failure.
    $probe = 'm11-storage-unavailable-probe.txt';
    try {
        $login = new phpseclib3\Net\SFTP('127.0.0.1', $port, 60);
        $newLogin = $login->login($fixture['a']['username'], $fixture['a']['password']);
        $written = $existing->put($probe, 'new disposable qualification probe');
        echo json_encode(['declared_storage_unavailable' => !(new App\Flysystem\LocalStorageGuard(
            $storage->path, $storage->requiredMounts))->status()['available'],
            'new_login_accepted' => $newLogin, 'existing_session_upload_accepted' => $written,
            'file_created' => is_file($storage->path . '/' . $probe)], JSON_THROW_ON_ERROR) . PHP_EOL;
    } finally {
        file_put_contents($marker, $identity);
        if (is_file($storage->path . '/' . $probe)) { unlink($storage->path . '/' . $probe); }
        $storage->requiredMounts = '';
        $em->persist($storage);
        $em->flush();
    }
    if ($action === 'missing-mount-check') {
        if ($newLogin || $written) {
            throw new RuntimeException('Unavailable-storage SFTP admission/write was not denied.');
        }
        $recovered = client($fixture['a'], $port);
        if (!$recovered->put($probe, 'restored disposable qualification probe')) {
            throw new RuntimeException('Restored library did not accept a valid SFTP upload.');
        }
        if (is_file($storage->path . '/' . $probe)) { unlink($storage->path . '/' . $probe); }
        echo "PASS unavailable-storage login/upload denied and restored valid operations succeed.\n";
    }
    exit(0);
}
if ($action === 'workflows') {
    $checks = [];
    $check = static function (string $name, bool $passed) use (&$checks): void {
        $checks[$name] = $passed;
        echo ($passed ? 'PASS ' : 'FAIL ') . $name . PHP_EOL;
        if (!$passed) { throw new RuntimeException($name); }
    };
    $wave = static function (int $frequency): string {
        $pcm = '';
        for ($i = 0; $i < 48000; $i++) {
            $pcm .= pack('v', (int)(12000 * sin(2 * M_PI * $frequency * $i / 48000)) & 65535);
        }
        return 'RIFF' . pack('V', strlen($pcm) + 36) . 'WAVEfmt ' . pack('VvvVVvv', 16, 1, 1, 48000, 96000, 2, 16)
            . 'data' . pack('V', strlen($pcm)) . $pcm;
    };
    $a = client($fixture['a'], $port);
    $b = client($fixture['b'], $port);
    $shared = client($fixture['shared'], $port);
    $aBytes = $wave(440);
    $bBytes = $wave(880);
    $check('recursive_bulk_upload', $a->mkdir('Disc one/Bonus', -1, true)
        && $a->put('Disc one/Track.wav', $aBytes) && $a->put('Disc one/Bonus/Track.wav', $aBytes));
    $check('independent_station_library_upload', $b->put('Independent.wav', $bBytes)
        && $a->get('Independent.wav') === false && $b->get('Disc one/Track.wav') === false);
    $check('explicit_shared_library_reads_identical_content', $shared->get('Disc one/Track.wav') === $aBytes);
    $check('foreign_absolute_path_denied', $a->get($fixture['b']['root'] . '/Independent.wav') === false
        && $b->get('Independent.wav') === $bBytes);
    $a->symlink($fixture['b']['root'] . '/Independent.wav', 'foreign-link.wav');
    $check('foreign_symlink_does_not_expose_other_station_audio', $a->get('foreign-link.wav') === false
        && $a->get('Disc one/Track.wav') === $aBytes);
    $until = microtime(true) + 15;
    do {
        $catalogue = (int)$em->getConnection()->fetchOne('SELECT COUNT(*) FROM station_media WHERE storage_location_id IN (?,?)',
            [$fixture['a']['storage_id'], $fixture['b']['storage_id']]);
        if ($catalogue >= 3) { break; }
        usleep(100000);
    } while (microtime(true) < $until);
    $check('completed_upload_callbacks_reach_the_actual_catalogue_worker', $catalogue >= 3);

    $replacement = $wave(660);
    $temporary = 'Disc one/Track.wav.filepart';
    $sent = 0;
    try {
        $a->put($temporary, static function (int $length) use (&$sent, $replacement): string {
            if ($sent >= 32768) { throw new UnexpectedValueException('Controlled interrupted transfer'); }
            $part = substr($replacement, $sent, min($length, 8192));
            $sent += strlen($part);
            return $part;
        }, phpseclib3\Net\SFTP::SOURCE_CALLBACK);
    } catch (UnexpectedValueException) {
        // Deliberately do not complete/close the file protocol; terminate this disposable client connection.
    } finally {
        $a->disconnect();
    }
    $a = client($fixture['a'], $port);
    $until = microtime(true) + 5;
    do {
        $a->clearStatCache();
        $partial = $a->filesize($temporary);
        if ($partial > 0) { break; }
        usleep(100000);
    } while (microtime(true) < $until);
    $check('interrupted_staged_transfer_preserves_valid_destination', $partial > 0 && $partial < strlen($replacement)
        && $a->get('Disc one/Track.wav') === $aBytes);
    $stream = fopen('php://temp', 'w+');
    fwrite($stream, $replacement);
    rewind($stream);
    try {
        $resumed = $a->put($temporary, $stream, phpseclib3\Net\SFTP::RESUME);
    } finally {
        fclose($stream);
    }
    $check('resume_completes_the_same_staging_file', $resumed && $a->get($temporary) === $replacement);
    $check('client_completion_rename_publishes_only_complete_replacement',
        $a->rename($temporary, 'Disc one/Track.wav') && $a->get('Disc one/Track.wav') === $replacement);
    $check('temporary_transfer_paths_are_not_playable_catalogue_rows',
        (int)$em->getConnection()->fetchOne('SELECT COUNT(*) FROM station_media WHERE path LIKE ?', ['%.filepart']) === 0);

    $user = $em->getRepository(App\Entity\SftpUser::class)->findOneBy(['username' => $fixture['a']['username']]);
    $newPassword = bin2hex(random_bytes(24));
    $user->password = $newPassword;
    $em->persist($user);
    $em->flush();
    $old = new phpseclib3\Net\SFTP('127.0.0.1', $port, 60);
    $check('rotated_old_password_is_denied', !$old->login($fixture['a']['username'], $fixture['a']['password']));
    $fixture['a']['password'] = $newPassword;
    file_put_contents($file, json_encode($fixture, JSON_THROW_ON_ERROR));
    chmod($file, 0600);
    $fresh = client($fixture['a'], $port);
    $check('rotated_new_password_preserves_valid_access', $fresh->get('Disc one/Track.wav') === $replacement);
    file_put_contents($argv[2] . '/sftp-workflows.json', json_encode($checks, JSON_PRETTY_PRINT | JSON_THROW_ON_ERROR));
    exit(0);
}
throw new RuntimeException('Unknown private SFTP scenario.');
