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
parser.add_argument('--script', default='tests/ApplicationLifecycle/setup.php')
parser.add_argument('--scenario',choices=['probe','shutdown-probe','hls-probe','faults','endurance'],default='probe')
parser.add_argument('--duration',type=int,default=900)
parser.add_argument('--icecast',type=Path,default=Path.home()/'.cache/azuracast-qualification/broadcast/bin/icecast')
parser.add_argument('--engine',type=Path,default=Path(__file__).resolve().parents[2]/'engine/target/release/azuracast-engine')
parser.add_argument('--diagnostics-only',action='store_true')
parser.add_argument('--expect-defects',action='store_true')
parser.add_argument('--order',choices=['sequential','shuffle','random'],default='sequential')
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
(cache/'lifecycle-runs').mkdir(exist_ok=True)
run = Path(tempfile.mkdtemp(prefix='lifecycle-', dir=cache/'lifecycle-runs'))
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
    ENGINE_BINARY=str(args.engine.resolve()), POSTGRES_HOST=str(sock), POSTGRES_PORT=str(port), POSTGRES_DB='app_qualification',
    POSTGRES_USER='app_qualification', POSTGRES_PASSWORD='',
    PGHOST=str(sock), PGPORT=str(port), PGUSER=os.environ['USER'],
)
# Every media file is a real, distinct audio signal; the PHP scheduler builds all queue rows.
import math,struct,wave
(run/'media').mkdir()
for hz in [330,440,550,660,770,880,990]:
    with wave.open(str(run/'media'/f'Native - Tone {hz}.wav'),'wb') as wav:
        wav.setparams((1,2,44100,0,'NONE','not compressed'))
        wav.writeframes(b''.join(struct.pack('<h',int(10000*math.sin(2*math.pi*hz*i/44100))) for i in range(8*44100)))
def private_port():
    with socket.socket() as probe:
        probe.bind(('127.0.0.1',0))
        return probe.getsockname()[1]
http,ice,control,redis=[private_port() for _ in range(4)]
env_ports={'LIFECYCLE_ICE2':str(private_port()),'LIFECYCLE_CONTROL2':str(private_port()),'LIFECYCLE_PROXY':str(private_port())}
env.update(env_ports)
env.update(APP_ENV='development',TEMP_DIR=str(run/'temp'),UPLOADS_DIR=str(run/'uploads'),
           ENABLE_REDIS='true',REDIS_HOST='127.0.0.1',REDIS_PORT=str(redis),
           SLICE_SOCKET_DIR=str(sock),SUPERVISOR_SOCKET=str(sock/'supervisor.sock'),SERVICE_USER=os.environ['USER'],
           INTERNAL_API_URL=f'http://127.0.0.1:{env_ports["LIFECYCLE_PROXY"]}',SLICE_HTTP_PORT=str(http),
           SLICE_ICECAST_PORT=str(ice),SLICE_CONTROL_PORT=str(control),
           SLICE_SOURCE_PASSWORD=__import__('secrets').token_hex(24),
           PATH=str(Path.home()/'.cache/azuracast-qualification/broadcast/bin')+':'+env['PATH'])
cache_server = None
import hashlib
binary=hashlib.sha256(args.engine.resolve().read_bytes()).hexdigest()
accepted=json.loads((root/'audit/2026-12-03/milestone-4/native-environment.json').read_text())['binary_sha256']
if not args.engine.is_file():raise SystemExit('An explicit qualified/candidate engine is required')
source_paths=subprocess.check_output(['git','diff','e1b0db8bf','--name-only'],cwd=root,text=True).splitlines()
source_paths+=subprocess.check_output(['git','ls-files','--others','--exclude-standard'],cwd=root,text=True).splitlines()
source_paths=sorted({p for p in source_paths if p.startswith(('backend/','engine/src/','tests/ApplicationLifecycle/','build/patches/')) and '__pycache__' not in p})
(run/'source-hashes.json').write_text(json.dumps({p:hashlib.sha256((root/p).read_bytes()).hexdigest() for p in source_paths},indent=2)+'\n')
(run/'working-source.patch').write_bytes(subprocess.check_output(['git','diff','e1b0db8bf','--','backend','engine','tests/ApplicationLifecycle','build'],cwd=root))
(run/'binary.json').write_text(json.dumps({'sha256':binary,'matches_accepted_m4':binary==accepted})+'\n')
env.update(LIFECYCLE_SCENARIO=args.scenario,LIFECYCLE_DURATION=str(args.duration),ICECAST_BINARY=str(args.icecast.resolve()),LIFECYCLE_ICECAST_ASSETS=str(Path.home()/'.cache/azuracast-qualification/broadcast/runtime/usr/local/share/icecast'),WORKFLOW_ORDER=args.order,WORKFLOW_EXPECT_DEFECTS='1' if args.expect_defects else '0')
server = None
log = None
code = 1
(cache/'latest-lifecycle-run.txt').write_text(str(run)+'\n')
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
    cache_log=(run/'valkey.log').open('w')
    cache_server=subprocess.Popen([runtime/'bin/valkey-server','--bind','127.0.0.1','--port',str(redis),'--save','','--appendonly','no','--dir',run],env=env,stdout=cache_log,stderr=subprocess.STDOUT)
    for _ in range(100):
        if subprocess.run([runtime/'bin/valkey-cli','-p',str(redis),'PING'],env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL).returncode==0:break
        time.sleep(.05)
    else:raise RuntimeError('Private cache readiness failed')
    vendor = args.vendor.resolve()
    import re
    classmap={}
    for file in (root/'backend/src').rglob('*.php'):
        text=file.read_text()
        namespace=re.search(r'^namespace ([^;]+);',text,re.M)
        declaration=re.search(r'^(?:(?:final|abstract|readonly)\s+)*(?:class|interface|enum|trait)\s+(\w+)',text,re.M)
        if namespace and declaration:classmap[namespace[1]+'\\'+declaration[1]]=str(file)
    (run/'application-classmap.json').write_text(json.dumps(classmap))
    env.update(SLICE_VENDOR_AUTOLOAD=str(vendor),SLICE_RUN_DIR=str(run))
    result = subprocess.run([cache/'bin/php', root/args.script, vendor, run], env=env, cwd=root,
                            text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    (run/'qualification.log').write_text(result.stdout)
    print(result.stdout, flush=True)
    code = result.returncode
    if code == 0:
        from broadcast import qualify
        qualify(root, cache, run, env, vendor)
except Exception as error:
    (run/'failure.txt').write_text(repr(error)+'\n')
    raise
finally:
    if cache_server is not None and cache_server.poll() is None:
        cache_server.terminate();cache_server.wait(timeout=10);cache_log.close()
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
        'scope':'one real application-to-engine broadcasting slice; socket-only private PostgreSQL; no production services',
    }, indent=2)+'\n')
    sock.rmdir()
raise SystemExit(code)
