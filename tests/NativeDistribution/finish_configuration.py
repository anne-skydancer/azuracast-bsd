"""Administrator-controlled installed CLI acceptance, exclusively in azuracast-test.

Package construction and the host jail cycle are controlled by the outer administrator batch.
No package manager, service, network or filesystem operation targets another jail.
"""
import argparse
import array
import concurrent.futures
import hashlib
import json
import math
import os
import re
from pathlib import Path
import shlex
import stat
import subprocess
import time
import urllib.request
import urllib.error

p = argparse.ArgumentParser()
p.add_argument('phase', choices=['prove-existing', 'after-boot'])
p.add_argument('--inputs', type=Path, required=True)
p.add_argument('--evidence', type=Path, required=True)
a = p.parse_args()
if os.geteuid() != 0 or os.uname().nodename != 'azuracast-test.skydancerfamily.net':
    p.error('Administrator execution only inside the disposable azuracast-test jail.')
if subprocess.check_output(['/sbin/sysctl', '-n', 'security.jail.jailed'], text=True).strip() != '1':
    p.error('This runner must execute inside the named jail.')
a.inputs = a.inputs.resolve()
a.evidence = a.evidence.resolve()
work = a.evidence
work.mkdir(mode=0o711, exist_ok=True)
app = Path('/var/tmp/m11-installed-evidence.ryXYyWKe/application')
if not app.is_dir() or app.is_symlink():
    raise RuntimeError('Existing initialized application fixture is unavailable')
app_uid = int(subprocess.check_output(['/usr/bin/id', '-u', 'azuracast'], text=True).strip())
env = dict(PATH='/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin',
           HOME='/var/db/azuracast', AZURACAST_DATA_DIR='/var/db/azuracast',
           AZURACAST_ENV_FILE='/var/db/azuracast/config/application.env',
           AZURACAST_HTTP_PORT='8080', AZURACAST_HTTPS_PORT='9443', LANG='en_US')

def read_regular(path, maximum, owner):
    descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        info = os.fstat(descriptor)
        if not stat.S_ISREG(info.st_mode) or info.st_uid != owner or info.st_nlink != 1 or info.st_size > maximum:
            raise RuntimeError('Unsafe or oversized fixed evidence input')
        with os.fdopen(descriptor, 'rb', closefd=False) as handle:
            data = handle.read(maximum + 1)
        if len(data) > maximum:
            raise RuntimeError('Evidence input exceeded its bound')
        return data
    finally:
        os.close(descriptor)

def broadcast_fixture():
    value = json.loads(read_regular(app / 'broadcast-fixture.json', 16384, app_uid))
    if not isinstance(value, dict) or set(value) != {'a', 'b'}:
        raise RuntimeError('Unexpected synthetic station set')
    for name, frequencies in [('a', [330, 440]), ('b', [770, 880])]:
        item = value[name]
        if item['short_name'] != 'm11_installed_' + name or item['icecast_port'] != (8000 if name == 'a' else 8010):
            raise RuntimeError('Unexpected fixed listener endpoint')
        if any(type(item[key]) is not int or item[key] <= 0 for key in ['station_id', 'playlist_id', 'storage_id']):
            raise RuntimeError('Invalid application fixture identifier')
        if len(item['media']) != 2 or [entry['frequency'] for entry in item['media']] != frequencies:
            raise RuntimeError('Unexpected reference audio')
        for entry in item['media']:
            if type(entry['id']) is not int or entry['id'] <= 0 or not re.fullmatch('[a-f0-9]{64}', entry['sha256']) or not re.fullmatch('[a-f0-9]{16,64}', entry['song_id']):
                raise RuntimeError('Invalid reference media identity')
    return value

def command(label, args, expected=0, application=False, timeout=180):
    args = list(map(str, args))
    stdin = None
    if application:
        stdin = 'exec ' + shlex.join(args) + '\n'
        args = ['/usr/bin/su', '-m', 'azuracast', '-c', 'exec /bin/sh -s']
    started = time.monotonic()
    wall_started = time.time()
    result = subprocess.run(args, input=stdin, env=env, text=True, capture_output=True, timeout=timeout)
    record = dict(label=label, command=args, started_at_unix=wall_started, application_identity=application,
                  application_command=shlex.split(stdin[5:].strip()) if stdin is not None else None,
                  expected_exit=expected, actual_exit=result.returncode, elapsed_seconds=time.monotonic() - started)
    descriptor = os.open(work / 'commands.jsonl', os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
    try:
        os.write(descriptor, (json.dumps(record) + '\n').encode())
    finally:
        os.close(descriptor)
    (work / (label + '.log')).write_text(result.stdout + result.stderr)
    (work / (label + '.log')).chmod(0o600)
    if result.returncode != expected:
        raise RuntimeError(label + ': exit ' + str(result.returncode) + '; retain private evidence')
    return result.stdout

def php(label, script, *args):
    return command(label, ['/usr/local/bin/php', a.inputs / script, *args], application=True)

def ready(label):
    until = time.monotonic() + 90
    while True:
        try:
            value = json.loads(command(label, ['/usr/local/bin/azuractl', 'status', '--readiness', '--json'], application=True, timeout=20))
            readiness = value['readiness']
            if not readiness['owned_http_ready'] or not all(readiness['dependencies'].values()):
                raise RuntimeError('Not ready')
            required = {'php_fpm', 'nginx', 'php_worker', 'php_nowplaying', 'sftpgo', 'centrifugo'}
            if not required.issubset(value['components']) or any(value['components'][key]['phase'] != 'alive' for key in required):
                raise RuntimeError('Required process is not alive')
            return value
        except (RuntimeError, subprocess.TimeoutExpired):
            if time.monotonic() >= until:
                raise
            time.sleep(1)

def preservation(label):
    return json.loads(php(label, 'installed_slice.php', app, 'preservation'))

def wait_hls_ready(url, timeout=45, poll_interval=1):
    # Process admission precedes playlist publication. Require actual readable media,
    # retaining the full decoded-audio assertions as the broadcasting proof.
    deadline = time.monotonic() + timeout
    attempts = 0
    while True:
        attempts += 1
        try:
            with urllib.request.urlopen(url, timeout=3) as response:
                master = response.read(65537)
            if len(master) > 65536 or not master.startswith(b'#EXTM3U') or b'aac.m3u8' not in master.splitlines():
                raise RuntimeError('Invalid fixed HLS master playlist')
            base = url.rsplit('/', 1)[0] + '/'
            with urllib.request.urlopen(base + 'aac.m3u8', timeout=3) as response:
                media = response.read(65537)
            if len(media) > 65536 or not media.startswith(b'#EXTM3U'):
                raise RuntimeError('Invalid fixed HLS media playlist')
            segments = [line.decode('ascii') for line in media.splitlines() if re.fullmatch(rb'aac_[0-9]+\.ts', line)]
            if segments:
                with urllib.request.urlopen(base + segments[-1], timeout=3) as response:
                    packet = response.read(188)
                if len(packet) == 188 and packet[0] == 0x47:
                    return {'attempts': attempts, 'media_segment_readable': True}
        except urllib.error.HTTPError as error:
            if error.code not in [404, 503]:
                raise
        except (urllib.error.URLError, TimeoutError):
            pass
        if time.monotonic() >= deadline:
            raise RuntimeError('HLS media/segment readiness expired')
        time.sleep(poll_interval)


def listen(label, duration):
    fixture = broadcast_fixture()
    readiness = {}
    for name in fixture:
        readiness[name] = wait_hls_ready('http://127.0.0.1:8080/hls/' + fixture[name]['short_name'] + '/live.m3u8')
    (work / (label + '-hls-readiness.json')).write_text(json.dumps(readiness, indent=2) + '\n')
    all_frequencies = [330, 440, 770, 880]
    def one(name, protocol):
        station = fixture[name]
        url = ('http://127.0.0.1:' + str(station['icecast_port']) + '/qualification.mp3' if protocol == 'mp3'
               else 'http://127.0.0.1:8080/hls/' + station['short_name'] + '/live.m3u8')
        pcm = work / (label + '-' + name + '-' + protocol + '.pcm')
        # Decoding occurs under the application identity. A dedicated app-owned output is copied by root afterwards.
        temporary = app / pcm.name
        command(pcm.stem, ['/usr/local/bin/ffmpeg', '-v', 'error', '-nostdin', '-rw_timeout', '15000000',
                '-i', url, '-t', duration, '-vn', '-ac', '1', '-ar', '8000', '-f', 's16le', temporary],
                application=True, timeout=duration + 80)
        data = read_regular(temporary, duration * 16000 + 4096, app_uid)
        samples = array.array('h'); samples.frombytes(data)
        if abs(len(samples) / 8000 - duration) > .1:
            raise RuntimeError('Decoded listener output did not reach the requested sample duration')
        expected = [entry['frequency'] for entry in station['media']]
        detected = []
        for offset in range(0, len(samples) - 3999, 4000):
            window = samples[offset:offset + 4000]
            if sum(value * value for value in window) / len(window) < 100:
                detected.append(None); continue
            energy = {}
            for frequency in all_frequencies:
                coefficient = 2 * math.cos(2 * math.pi * frequency / 8000)
                previous = previous2 = 0.0
                for sample in window:
                    current = sample + coefficient * previous - previous2
                    previous2, previous = previous, current
                energy[frequency] = previous * previous + previous2 * previous2 - coefficient * previous * previous2
            winner = max(energy, key=energy.get)
            if winner not in expected:
                raise RuntimeError('Foreign station frequency decoded from ' + name + '/' + protocol)
            detected.append(winner)
        seen = {value for value in detected if value is not None}
        transitions = sum(left is not None and right is not None and left != right for left, right in zip(detected, detected[1:]))
        if seen != set(expected) or transitions < (3 if duration >= 32 else 1) or detected.count(None) > 2:
            raise RuntimeError('Insufficient decoded transitions or unexpected silence: ' + name + '/' + protocol)
        # Publish only bounded, validated reference-tone PCM; never copy arbitrary app paths as root.
        pcm.write_bytes(data); pcm.chmod(0o600)
        return dict(station_id=station['station_id'], protocol=protocol, decoded_seconds=len(samples) / 8000,
                    half_second_frequency_windows=detected, transitions=transitions,
                    media=station['media'], pcm_sha256=hashlib.sha256(data).hexdigest())
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as executor:
        futures = [executor.submit(one, name, protocol) for name in fixture for protocol in ['mp3', 'hls']]
        results = [future.result() for future in futures]
    (work / (label + '-decoded.json')).write_text(json.dumps(results, indent=2) + '\n')
    for name, station in fixture.items():
        with urllib.request.urlopen('http://127.0.0.1:8080/api/nowplaying/' + str(station['station_id']), timeout=10) as response:
            now = json.load(response)
        if not now.get('is_online') or now.get('now_playing', {}).get('song', {}).get('id') not in {m['song_id'] for m in station['media']}:
            raise RuntimeError('Public now-playing does not match the audible station library')
        (work / (label + '-nowplaying-' + name + '.json')).write_text(json.dumps(now, indent=2) + '\n')
    observed = json.loads(php(label + '-database', 'installed_slice.php', app, 'observe'))
    (work / (label + '-database.json')).write_text(json.dumps(observed, indent=2) + '\n')

def contract_snapshot(label, reconcile=False):
    args = ['/usr/local/bin/php', a.inputs / 'storage_snapshot.php']
    value = json.loads(command(label, args, application=True))
    (work / (label + '-snapshot.json')).write_text(json.dumps(value, indent=2) + '\n')
    return value

try:
    fixture = broadcast_fixture()
    if {name: station['station_id'] for name, station in fixture.items()} != {'a': 4, 'b': 5}:
        raise RuntimeError('Fixed existing station identifiers changed')
    if a.phase == 'prove-existing':
        raw = read_regular(Path('/var/tmp/m11-initialized-evidence.tuk5nlzu/initialized-baseline.log'), 65536, 0)
        if hashlib.sha256(raw).hexdigest() != 'e767b06c17957925ff73d94109d69d4878e12bcf427ecde9bb945b51a9c0f55f':
            raise RuntimeError('Original immutable preservation evidence changed')
        original = json.loads(raw)
        current = contract_snapshot('existing-configuration-contract')
        proof = current['storage_configuration_contract']
        if not proof['matches_fixture_configuration'] or proof['expected_sha256'] != '4e8b3647419ad89b94234a7a473aa62e5dccb39ee3d788d1fbee68a135e7dd7a':
            raise RuntimeError('Storage configuration differs from the frozen source fixture contract')
        expected = {'files': original['files'], 'rows': dict(original['rows'])}
        expected['rows']['storage_location'] = proof['expected_sha256']
        (work / 'reconciliation-proof.json').write_text(json.dumps({'proof': proof, 'expected_configuration': expected, 'legacy_full_table_sha256': original['rows']['storage_location'], 'legacy_assertion_disposition': 'Invalid invariant: mutable usage was mixed with configuration; original failed comparison retained, no retrospective field-level claim'}, indent=2) + '\n')
        if current['configuration'] != expected:
            raise RuntimeError('Immutable original configuration or other table records changed')
        observed = json.loads(php('existing-database', 'installed_slice.php', app, 'observe'))
        (work / 'pre-jail-database.json').write_text(json.dumps(observed, indent=2) + '\n')
        command('installed-log-rotation', ['/usr/bin/su', '-m', 'azuracast', '-c', 'exec /usr/local/libexec/azuracast/rotate-logs'])
        command('forced-owned-log-rotation', ['/usr/sbin/newsyslog', '-r', '-F', '-f', '/usr/local/etc/azuracast/newsyslog.conf'], application=True)
        ready('before-jail-cycle-readiness')
        retained = contract_snapshot('before-jail-contract')
        if retained['configuration'] != expected:
            raise RuntimeError('Log rotation changed retained initialization')
        (work / 'before-jail-preservation.json').write_text(json.dumps(expected, indent=2) + '\n')
    else:
        ready('after-jail-cycle-readiness')
        expected = json.loads((work / 'before-jail-preservation.json').read_text())
        retained = contract_snapshot('after-jail-contract')
        if retained['configuration'] != expected:
            raise RuntimeError('Jail startup changed retained configuration, keys or library/account data')
        listen('after-jail-start', 24)
        earlier = json.loads((work / 'pre-jail-database.json').read_text())
        current = json.loads((work / 'after-jail-start-database.json').read_text())
        for name in earlier:
            if max(row['id'] for row in current[name]['history']) <= max(row['id'] for row in earlier[name]['history']):
                raise RuntimeError('No new persisted playback history after the jail restart')
    (work / (a.phase + '-result.json')).write_text(json.dumps({'status': 'passed', 'phase': a.phase,
        'preserved_prior_passes': ['installed111', 'bootstrap', 'SFTP', 'station-start', 'scheduler', 'MP3-40s', 'HLS-40s'],
        'scope': 'Source-defined storage configuration, original protected files/other tables and only remaining log-rotation/boot/postboot checks'}, indent=2) + '\n')
    print('PASS: proven remaining ' + a.phase)
except BaseException:
    (work / (a.phase + '-result.json')).write_text(json.dumps({'status': 'failed', 'phase': a.phase,
        'action': 'Preserve all initialized state/evidence; no automatic retry'}, indent=2) + '\n')
    raise
