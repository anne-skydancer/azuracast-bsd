<?php
declare(strict_types=1);

// Disposable installed application fixture, executed after identity drop. Never a production command.
if ((gethostname() !== 'azuracast-test.skydancerfamily.net'
    && !(gethostname() === 'bsdbuild.skydancerfamily.net' && str_starts_with(getenv('AZURACAST_DATA_DIR') ?: '', '/tmp/azm11-app.')))
    || (int)trim(shell_exec('/usr/bin/id -u')) === 0) {
    throw new RuntimeException('Run only as the disposable jail application identity.');
}
require (getenv('M11_FIXTURE_SOURCE') ?: '/usr/local/share/azuracast') . '/vendor/autoload.php';
Gettext\TranslatorFunctions::register(new Gettext\Translator());
$di = App\AppFactory::createApp()->getContainer();
$em = $di->get(App\Doctrine\ReloadableEntityManagerInterface::class);
$environment = $di->get(App\Environment::class);
$output = $argv[1];
$action = $argv[2];
$manifestFile = $output . '/broadcast-fixture.json';
if ($action === 'setup') {
    if (file_exists($manifestFile)) { throw new RuntimeException('Do not repeat fixture creation.'); }
    $result = [];
    foreach (['a' => [330, 440], 'b' => [770, 880]] as $name => $frequencies) {
        $station = new App\Entity\Station();
        $station->name = 'M11 installed ' . $name;
        $station->short_name = 'm11_installed_' . $name;
        $station->radio_base_dir = $environment->getStationDirectory() . '/m11-installed-' . $name;
        $station->backend_type = App\Radio\Enums\BackendAdapters::None;
        $station->frontend_type = App\Radio\Enums\FrontendAdapters::Remote;
        $di->get(App\Radio\Configuration::class)->initializeConfiguration($station);
        $em->persist($station); $em->flush(); $em->refresh($station);
        $playlist = $station->playlists->first();
        $playlist->order = App\Entity\Enums\PlaylistOrders::Sequential;
        $em->persist($playlist);
        $media = [];
        foreach ($frequencies as $position => $frequency) {
            $filename = 'Qualification - Tone ' . $frequency . '.wav';
            $path = $station->media_storage_location->path . '/' . $filename;
            $process = new Symfony\Component\Process\Process([getenv('M11_FIXTURE_SOURCE') ? 'ffmpeg' : '/usr/local/bin/ffmpeg', '-v', 'error', '-nostdin',
                '-f', 'lavfi', '-i', 'sine=frequency=' . $frequency . ':sample_rate=48000:duration=8',
                '-ac', '2', '-c:a', 'pcm_s16le', $path]);
            $process->setTimeout(20); $process->mustRun();
            $item = new App\Entity\StationMedia($station->media_storage_location, $filename);
            $di->get(App\Entity\Repository\StationMediaRepository::class)->loadFromFile($item, $path);
            $em->persist($item); $em->flush();
            $di->get(App\Entity\Repository\StationPlaylistMediaRepository::class)->addMediaToPlaylist($item, $playlist, $position + 1);
            $em->flush();
            $media[] = ['id' => $item->id, 'song_id' => $item->song_id, 'frequency' => $frequency,
                'sha256' => hash_file('sha256', $path)];
        }
        $station->backend_type = App\Radio\Enums\BackendAdapters::StreamEngine;
        $station->backend_config = ['autodj_queue_length' => 6, 'duplicate_prevention_time_range' => 0,
            'crossfade_type' => 'none', 'crossfade' => 0, 'telnet_port' => $name === 'a' ? 8004 : 8014,
            'hls_segment_length' => 2, 'hls_segments_in_playlist' => 4, 'hls_segments_overhead' => 2];
        $station->frontend_type = App\Radio\Enums\FrontendAdapters::Icecast;
        $station->frontend_config = ['port' => $name === 'a' ? 8000 : 8010,
            'source_pw' => bin2hex(random_bytes(24)), 'admin_pw' => bin2hex(random_bytes(24)),
            'custom_config' => json_encode(['listen-socket' => ['bind-address' => '127.0.0.1']])];
        $mount = new App\Entity\StationMount($station);
        $mount->name = '/qualification.mp3'; $mount->is_default = true; $mount->enable_autodj = true;
        $mount->autodj_bitrate = 128; $em->persist($mount);
        $station->enable_hls = true;
        $hls = new App\Entity\StationHlsStream($station); $hls->name = 'aac'; $hls->bitrate = 128; $em->persist($hls);
        $em->persist($station); $em->flush();
        $result[$name] = ['station_id' => $station->id, 'short_name' => $station->short_name,
            'playlist_id' => $playlist->id, 'storage_id' => $station->media_storage_location->id,
            'media' => $media, 'icecast_port' => $station->frontend_config->port];
    }
    file_put_contents($manifestFile, json_encode($result, JSON_PRETTY_PRINT | JSON_THROW_ON_ERROR));
    chmod($manifestFile, 0600);
    echo "Application media and sequential playlists created; no queue rows or callback responses injected.\n";
    exit(0);
}
$fixture = json_decode(file_get_contents($manifestFile), true, flags: JSON_THROW_ON_ERROR);
if ($action === 'observe') {
    $result = [];
    foreach ($fixture as $name => $station) {
        $queue = $em->getConnection()->fetchAllAssociative('SELECT id,media_id,playlist_id,sent_to_autodj,is_played,engine_claim_key FROM station_queue WHERE station_id=? ORDER BY id', [$station['station_id']]);
        $history = $em->getConnection()->fetchAllAssociative('SELECT id,media_id,playlist_id,engine_playback_id,timestamp_start,timestamp_end FROM song_history WHERE station_id=? ORDER BY id', [$station['station_id']]);
        $receipts = (int)$em->getConnection()->fetchOne('SELECT COUNT(*) FROM engine_feedback_receipt WHERE station_id=?', [$station['station_id']]);
        $allowed = array_column($station['media'], 'id');
        if (count($history) < 3 || $receipts < 3 || !array_filter($queue, static fn(array $q): bool => $q['engine_claim_key'] !== null)) {
            throw new RuntimeException('Insufficient actual queue/feedback/history evidence for ' . $name);
        }
        foreach ($history as $row) {
            if (!in_array($row['media_id'], $allowed, true) || $row['playlist_id'] !== $station['playlist_id'] || $row['engine_playback_id'] === null) {
                throw new RuntimeException('History attribution or native playback identity mismatch.');
            }
        }
        $result[$name] = ['station_id' => $station['station_id'], 'queue' => $queue, 'history' => $history,
            'feedback_receipts' => $receipts];
    }
    echo json_encode($result, JSON_PRETTY_PRINT | JSON_THROW_ON_ERROR) . PHP_EOL;
    exit(0);
}
if ($action === 'preservation') {
    $files = [$environment->getEnvironmentFilePath(), ...App\Service\Acme::getCertificatePaths(),
        App\Service\Acme::getCombinedPemPath()];
    $hashes = [];
    foreach ($files as $path) { if (is_file($path)) { $hashes[$path] = hash_file('sha256', $path); } }
    foreach (glob($environment->getParentDirectory() . '/storage/sftpgo/*') as $path) {
        if (is_file($path) && str_starts_with(basename($path), 'id_')) { $hashes[$path] = hash_file('sha256', $path); }
    }
    $rows = [];
    foreach (['users', 'sftp_user', 'storage_location', 'station_media', 'station_playlists', 'station_playlist_media'] as $table) {
        $values = $em->getConnection()->fetchAllAssociative('SELECT * FROM ' . $table . ' ORDER BY id');
        foreach ($values as &$value) {
            // Playback progress can advance while preservation is observed; retain every configuration/ownership field.
            // Storage usage is maintained asynchronously; retain every storage configuration field.
            if ($table === 'storage_location') { unset($value['storage_used']); }
            if ($table === 'station_playlists') { unset($value['played_at'], $value['queue_reset_at']); }
            if ($table === 'station_playlist_media') { unset($value['last_played'], $value['is_queued']); }
        }
        unset($value);
        $rows[$table] = hash('sha256', json_encode($values, JSON_THROW_ON_ERROR));
    }
    echo json_encode(['files' => $hashes, 'rows' => $rows], JSON_PRETTY_PRINT | JSON_THROW_ON_ERROR) . PHP_EOL;
    exit(0);
}
throw new RuntimeException('Unknown installed qualification action.');
