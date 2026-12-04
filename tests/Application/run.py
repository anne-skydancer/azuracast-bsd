#!/usr/bin/env python3
"""Own a socket-only PostgreSQL instance; never use deployment configuration or rc services."""
import argparse
import json
import os
import platform
import signal
import socket
import subprocess
import tempfile
import time
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument('cache', type=Path)
parser.add_argument('--port', type=int, default=0, help='Private PostgreSQL port; zero chooses an available port')
parser.add_argument('--vendor', type=Path, default=Path.home()/'.cache/azuracast-qualification/native/vendor/autoload.php')
parser.add_argument('--script', default='tests/Application/bootstrap.php')
args = parser.parse_args()
root = Path(__file__).resolve().parents[2]
cache = args.cache.resolve()
runtime = cache/'runtime/usr/local'
if platform.system() != 'FreeBSD' or os.getuid() == 0:
    raise SystemExit('Use the native unprivileged build account')
if cache == root or cache.is_relative_to(root):
    raise SystemExit('The private runtime cache must be outside the checkout')
if (root/'azuracast.env').exists():
    raise SystemExit('Deployment environment file present; refusing to run')
(cache/'runs').mkdir(exist_ok=True)
run = Path(tempfile.mkdtemp(prefix='app-', dir=cache/'runs'))
run.chmod(0o700)
sock = Path(tempfile.mkdtemp(prefix='az-pg-'))
sock.chmod(0o700)
for name in ['temp', 'uploads']:
    (run/name).mkdir(mode=0o700)
with socket.socket() as probe:
    probe.bind(('127.0.0.1', args.port))
    port = probe.getsockname()[1]
# Ignore inherited deployment database settings. Never discover external servers.
env = {k:v for k,v in os.environ.items() if not k.startswith(('MYSQL_', 'POSTGRES_', 'PG'))}
env.update(
    LD_PRELOAD=str(cache/'icu-data-path.so'),
    AZURACAST_TEST_ICU_DATA=str(next((runtime/'share/icu').iterdir())),
    LD_LIBRARY_PATH=str(runtime/'lib')+':'+str(runtime/'lib/compat'),
    PATH=str(cache/'bin')+':'+str(runtime/'bin')+':'+os.environ['PATH'],
    ENGINE_BINARY=str(root/'engine/target/release/azuracast-engine'), POSTGRES_HOST=str(sock), POSTGRES_PORT=str(port), POSTGRES_DB='app_qualification',
    POSTGRES_USER='app_qualification', POSTGRES_PASSWORD='',
    PGHOST=str(sock), PGPORT=str(port), PGUSER=os.environ['USER'],
)
server = None
log = None
code = 1
(cache/'latest-run.txt').write_text(str(run)+'\n')
print('EVIDENCE', run, flush=True)
try:
    with (run/'init.log').open('w') as init_log:
        subprocess.run([runtime/'bin/initdb', '-D', run/'database', '-L', runtime/'share/postgresql',
                        '--locale=C', '--encoding=UTF8', '--auth-local=trust', '--auth-host=reject'],
                       env=env, stdout=init_log, stderr=subprocess.STDOUT, check=True)
    log = (run/'postgres.log').open('w')
    server = subprocess.Popen([runtime/'bin/postgres', '-D', run/'database', '-k', sock, '-p', str(port),
                               '-c', 'listen_addresses=', '-c', 'timezone=UTC',
                               '-c', 'unix_socket_permissions=0700'], env=env, stdout=log, stderr=subprocess.STDOUT)
    for _ in range(150):
        if server.poll() is not None:
            raise RuntimeError('Private PostgreSQL exited')
        if subprocess.run([runtime/'bin/pg_isready', '-q'], env=env).returncode == 0:
            break
        time.sleep(.1)
    else:
        raise RuntimeError('Private PostgreSQL readiness timeout')
    subprocess.run([runtime/'bin/psql', '-d', 'postgres', '-v', 'ON_ERROR_STOP=1',
                    '-c', 'CREATE ROLE app_qualification LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE;',
                    '-c', 'CREATE DATABASE app_qualification OWNER app_qualification;'], env=env, check=True)
    vendor = args.vendor.resolve()
    result = subprocess.run([cache/'bin/php', root/args.script, vendor, run], env=env, cwd=root,
                            text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    (run/'qualification.log').write_text(result.stdout)
    print(result.stdout, flush=True)
    code = result.returncode
    if code == 0:
        from web_ready import qualify
        qualify(root, cache, run, env, vendor)
except Exception as error:
    (run/'failure.txt').write_text(repr(error)+'\n')
    raise
finally:
    if server is not None and server.poll() is None:
        server.send_signal(signal.SIGINT)
        try:
            server.wait(timeout=15)
        except subprocess.TimeoutExpired:
            server.kill()
            server.wait()
    if log is not None:
        log.close()
    (run/'environment.json').write_text(json.dumps({
        'platform':platform.platform(), 'uid':os.getuid(), 'port':port,
        'head':subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=root, text=True).strip(),
        'dirty':subprocess.check_output(['git', 'status', '--short'], cwd=root, text=True),
        'server_exit':server.returncode if server else None,
        'scope':'socket-only disposable PostgreSQL; non-superuser application role; no production services',
    }, indent=2)+'\n')
    sock.rmdir()
raise SystemExit(code)
