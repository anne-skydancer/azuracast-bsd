"""Private unprivileged integration of the installed bindings; no package/service installation.

Uses the accepted private development profile. Actual installed identities, rc startup,
normal library paths and package transactions belong to consolidated administrator acceptance.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import secrets
import shutil
import socket
import subprocess
import tempfile
import shlex

p = argparse.ArgumentParser()
p.add_argument('--profile', type=Path, required=True)
p.add_argument('--vendor', type=Path, required=True)
p.add_argument('--helper', type=Path, required=True)
p.add_argument('--go-binaries', type=Path, required=True)
p.add_argument('--output', type=Path, required=True)
p.add_argument('--icu-adapter', type=Path)
p.add_argument('--icu-data', type=Path)
p.add_argument('--comparison-sftp-source')
p.add_argument('--media-profile', type=Path)
p.add_argument('--skip-storage-interruption', action='store_true')
p.add_argument('--comparison-schema-source')
p.add_argument('--installed-fixtures', action='store_true')
p.add_argument('--sftp-idle-only', action='store_true', help='Only exercise the SFTP settings and native reader')
a = p.parse_args()
source = Path(__file__).resolve().parents[2]
out = a.output.resolve()
out.mkdir(mode=0o700, parents=True, exist_ok=False)
short = Path(tempfile.mkdtemp(prefix='azm11-app.', dir='/tmp'))
code = out / 'code'
code.mkdir()
for name in ['backend', 'freebsd', 'resources', 'translations', 'web', 'util']:
    shutil.copytree(source / name, code / name)
(code / 'plugins').mkdir()
if a.comparison_sftp_source:
    for name in ['backend/src/Controller/Api/Internal/SftpAuthAction.php',
                 'backend/src/Controller/Api/Internal/SftpEventAction.php',
                 'backend/src/Bootstrap/NativeConfiguration.php']:
        (code / name).write_bytes(subprocess.check_output(['git', 'show', a.comparison_sftp_source + ':' + name], cwd=source))

if a.comparison_schema_source:
    (code / 'backend/bin/azuractl').write_bytes(subprocess.check_output(
        ['git', 'show', a.comparison_schema_source + ':backend/bin/azuractl'], cwd=source))
for name in ['composer.json', 'composer.lock']:
    shutil.copyfile(source / name, code / name)
revision = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=source, text=True).strip()
(code / '.gitinfo').write_text('COMMIT_LONG=' + revision + '\nBRANCH=milestone11/native-distribution\n')
shutil.copytree(a.vendor, code / 'vendor')
runtime = a.profile / 'runtime/usr/local'
php = a.profile / 'bin/php'
env = dict(os.environ, LD_LIBRARY_PATH=str(runtime / 'lib') + ':' + str(runtime / 'lib/compat'),
           COMPOSER_VENDOR_DIR=str(code / 'vendor'), PHPRC=str(a.profile / 'php.ini'),
           PHP_INI_SCAN_DIR=str(a.profile / 'php-conf'), AZURACAST_DATA_DIR=str(short / 'data'),
           AZURACAST_ENV_FILE=str(short / 'data/config/application.env'),
           AZURACAST_POSTGRES_DATA=str(short / 'postgres'),
           PHP_CLI_BINARY=str(php), APPLICATION_ENV='production', LANG='en_US')

if a.media_profile is not None:
    tools = out / 'bin'
    tools.mkdir(mode=0o700)
    media_runtime = a.media_profile / 'runtime/usr/local'
    libraries = ':'.join(str(path) for path in [media_runtime / 'lib', media_runtime / 'lib/compat',
                                              runtime / 'lib', runtime / 'lib/compat'])
    for name in ['ffmpeg', 'ffprobe']:
        wrapper = tools / name
        wrapper.write_text('#!/bin/sh\nexec /usr/bin/env LD_LIBRARY_PATH=' + shlex.quote(libraries) + ' '
                           + shlex.quote(str(media_runtime / 'bin' / name)) + ' "$@"\n')
        wrapper.chmod(0o555)
    env['PATH'] = str(tools) + ':' + env['PATH']
if a.icu_adapter is not None:
    if a.icu_data is None:
        p.error('--icu-data is required with the private development adapter')
    env.update(LD_PRELOAD=str(a.icu_adapter), AZURACAST_TEST_ICU_DATA=str(a.icu_data))


def command(label, args, stdin=None, timeout=120, expect=0):
    result = subprocess.run(list(map(str, args)), input=stdin, env=env, cwd=code,
                            capture_output=True, text=True, timeout=timeout)
    (out / (label + '.log')).write_text(result.stdout + result.stderr)
    if result.returncode != expect:
        raise RuntimeError(label + ' failed, exit ' + str(result.returncode) + '; see private log')
    return result


def port():
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        return sock.getsockname()[1]


dbport, cacheport, httpport, httpsport = (port() for _ in range(4))
password = secrets.token_urlsafe(32)
cache = None
postgres_started = False
try:
    owner_password = short / 'owner-password'
    owner_password.write_text(secrets.token_urlsafe(32) + '\n')
    owner_password.chmod(0o600)
    command('initdb', [runtime / 'bin/initdb', '-D', short / 'postgres', '-U', 'm11_control',
                       '--auth-local=trust', '--auth-host=scram-sha-256', '--pwfile=' + str(owner_password),
                       '--encoding=UTF8', '--no-locale'])
    (short / 'pgsocket').mkdir(mode=0o700)
    with (short / 'postgres/postgresql.conf').open('a') as configuration:
        configuration.write("\nlisten_addresses = '127.0.0.1'\nport = " + str(dbport)
                            + "\nunix_socket_directories = '" + str(short / 'pgsocket')
                            + "'\nunix_socket_permissions = 0700\nlog_destination = 'stderr'\nlogging_collector = off\n")
    command('postgres-start', [runtime / 'bin/pg_ctl', '-D', short / 'postgres', '-l', short / 'postgres.log',
        '-o', '-k ' + str(short / 'pgsocket') + ' -p ' + str(dbport) + ' -h 127.0.0.1', '-w', 'start'])
    postgres_started = True
    command('database-provision', [runtime / 'bin/psql', '-X', '--set=ON_ERROR_STOP=1', '-h', short / 'pgsocket',
        '-p', dbport, '-U', 'm11_control', '-d', 'postgres'],
        "CREATE ROLE azuracast LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE PASSWORD '" + password + "';\n"
        "CREATE DATABASE azuracast OWNER azuracast ENCODING 'UTF8';\n")
    cachelog = (out / 'valkey.log').open('w')
    cache = subprocess.Popen([str(runtime / 'bin/valkey-server'), '--bind', '127.0.0.1', '--port', str(cacheport),
                              '--save', '', '--appendonly', 'no'], env=env, stdout=cachelog, stderr=subprocess.STDOUT)
    data = short / 'data'
    (data / 'config').mkdir(mode=0o700, parents=True)
    system = short / 'nginx-system'
    system.mkdir()
    for name in ['mime.types', 'fastcgi_params']:
        shutil.copyfile(runtime / 'etc/nginx' / (name + '-dist'), system / name)
    # Explicit synthetic settings for an isolated development fixture. No infrastructure ports/databases.
    settings = {'APPLICATION_ENV': 'production', 'LANG': 'en_US', 'POSTGRES_HOST': '127.0.0.1',
        'POSTGRES_PORT': dbport, 'POSTGRES_DB': 'azuracast', 'POSTGRES_USER': 'azuracast',
        'POSTGRES_PASSWORD': password, 'REDIS_HOST': '127.0.0.1', 'REDIS_PORT': cacheport, 'REDIS_DB': 0,
        'PHP_CLI_BINARY': str(php), 'NATIVE_NGINX_SYSTEM_CONFIG_DIR': str(system),
        'NATIVE_NGINX_BINARY': str(runtime / 'sbin/nginx'), 'NATIVE_FPM_BINARY': str(runtime / 'sbin/php-fpm'),
        'NATIVE_DAEMON_LAUNCHER': str(a.helper),
        'NATIVE_CENTRIFUGO_BINARY': str(a.go_binaries / 'centrifugo'),
        'NATIVE_SFTPGO_BINARY': str(a.go_binaries / 'sftpgo'),
        'NATIVE_SFTPGO_ASSETS_DIR': str(a.go_binaries / 'sftpgo-assets'),
        'AZURACAST_HTTP_PORT': httpport, 'AZURACAST_HTTPS_PORT': httpsport,
        'AZURACAST_SFTP_PORT': port()}
    # Values here are generated alphanumerics/absolute fixture paths, not a second application parser.
    (data / 'config/application.env').write_text(''.join(k + '=' + str(v) + '\n' for k, v in settings.items()))
    (data / 'config/application.env').chmod(0o600)
    if a.sftp_idle_only:
        result = command('sftp-idle', [php, source / 'tests/NativeDistribution/sftp_idle.php', short])
        print(result.stdout, end='')
        raise SystemExit(0)
    command('bootstrap', [php, code / 'backend/bin/bootstrap', '--defaults', '--reinstall'], timeout=180)
    state = json.loads((data / 'bootstrap/state.json').read_text())
    if state['status'] != 'complete':
        raise RuntimeError('The shared bootstrap did not establish complete readiness')
    command('readiness', [php, code / 'backend/bin/azuractl', 'status', '--readiness', '--json'])
    env['PGPASSWORD'] = 'deliberately-invalid-qualification-password'
    try:
        command('denied-database-password', [runtime / 'bin/psql', '-X', '-w', '-h', '127.0.0.1',
            '-p', dbport, '-U', 'azuracast', '-d', 'azuracast', '-c', 'SELECT 1'], expect=2)
    finally:
        del env['PGPASSWORD']
    command('sftp-fixtures', [php, source / 'tests/NativeDistribution/sftp_slice.php', code, out, 'setup'])
    if not a.skip_storage_interruption:
        command('sftp-storage-guard', [php, source / 'tests/NativeDistribution/sftp_slice.php', code, out,
                                      'missing-mount-reproduce' if a.comparison_sftp_source else 'missing-mount-check'])
    if a.media_profile is not None:
        command('sftp-workflows', [php, source / 'tests/NativeDistribution/sftp_slice.php', code, out, 'workflows'])
    if a.installed_fixtures:
        env['M11_FIXTURE_SOURCE'] = str(code)
        command('installed-fixture-setup', [php, source / 'tests/NativeDistribution/installed_slice.php', out, 'setup'])
        command('installed-preservation-shape', [php, source / 'tests/NativeDistribution/installed_slice.php', out, 'preservation'])
    command('postgres-log-control-stop', [runtime / 'bin/pg_ctl', '-D', short / 'postgres', '-m', 'fast', '-w', 'stop'])
    postgres_started = False
    try:
        command('log-rotation', [php, source / 'tests/NativeDistribution/log_rotation.php', code])
    finally:
        command('postgres-log-control-start', [runtime / 'bin/pg_ctl', '-D', short / 'postgres', '-l', short / 'postgres.log', '-w', 'start'])
        postgres_started = True
    command('schema-readiness', [php, source / 'tests/NativeDistribution/schema_readiness.php', code,
                                 'before' if a.comparison_schema_source else 'after'])
    before = hashlib.sha256((data / 'config/application.env').read_bytes()).hexdigest()
    command('unconfirmed-repeat', [php, code / 'backend/bin/bootstrap', '--defaults'], expect=3)
    if hashlib.sha256((data / 'config/application.env').read_bytes()).hexdigest() != before:
        raise RuntimeError('Unconfirmed repeat changed existing configuration')
    sentinel = out / 'preservation.php'
    sentinel.write_text("""<?php
+require __DIR__ . '/code/vendor/autoload.php';
+Gettext\\TranslatorFunctions::register(new Gettext\\Translator());
+$em=App\\AppFactory::createApp()->getContainer()->get(App\\Doctrine\\ReloadableEntityManagerInterface::class);
+if (($argv[1]??'')==='create') {
+    $user=new App\\Entity\\User();
+    $user->email='m11-preservation@qualification.invalid';
+    $user->auth_password=bin2hex(random_bytes(32));
+    $em->persist($user);$em->flush();
+}
+echo hash('sha256',json_encode($em->getConnection()->fetchAllAssociative('SELECT * FROM users ORDER BY id'),JSON_THROW_ON_ERROR));
+""".replace('\n+', '\n'))
    preserved = command('sentinel-create', [php, sentinel, 'create']).stdout
    command('confirmed-repeat', [php, code / 'backend/bin/bootstrap', '--defaults', '--reinstall'], timeout=180)
    if command('sentinel-after-repeat', [php, sentinel]).stdout != preserved:
        raise RuntimeError('Explicit repeat changed the existing application user record')
    command('schema-current', [php, code / 'backend/bin/console', 'migrations:up-to-date', '--no-interaction'])
    (out / 'result.json').write_text(json.dumps({'status': 'passed', 'source_revision': revision,
        'scope': 'Private source integration, synthetic preconfigured local infrastructure; not installed acceptance',
        'fixture': str(short), 'readiness': True, 'repeat_preserved': True, 'user_record_preserved': True}, indent=2) + '\n')
    print('PASS: shared bootstrap, full native service readiness, preserved decline and explicit repeat')
finally:
    # Always attempt every cleanup operation, even if a failed application stop remains fenced.
    cleanup_errors = []
    if not a.sftp_idle_only and (short / 'data/service-state').exists():
        try:
            command('application-stop', [php, code / 'backend/bin/azuractl', 'stop', '--json'])
        except Exception as error:
            cleanup_errors.append(str(error))
    if cache is not None:
        try:
            cache.terminate()
            cache.wait(timeout=15)
        except Exception as error:
            cleanup_errors.append(str(error))
        finally:
            cachelog.close()
    if postgres_started:
        try:
            command('postgres-stop', [runtime / 'bin/pg_ctl', '-D', short / 'postgres', '-m', 'fast', '-w', 'stop'])
        except Exception as error:
            cleanup_errors.append(str(error))
    for name in ['schema', 'services']:
        path = short / 'data/bootstrap' / (name + '.log')
        if path.is_file():
            shutil.copyfile(path, out / ('bootstrap-' + name + '.log'))
    for name in ['readiness.json', 'schema-diff.json', 'services-configuration.log']:
        path = short / 'data/bootstrap' / name
        if path.is_file():
            shutil.copyfile(path, out / name)
    if cleanup_errors:
        (out / 'cleanup-errors.json').write_text(json.dumps(cleanup_errors, indent=2) + '\n')
        raise RuntimeError('Private fixture cleanup needs review; see cleanup-errors.json')
