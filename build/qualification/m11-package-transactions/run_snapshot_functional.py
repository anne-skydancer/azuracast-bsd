#!/usr/bin/env python3
"""Own one private socket-only PostgreSQL test process; never touch installed services."""
import hashlib,json,os,platform,signal,socket,subprocess,tempfile,time
from pathlib import Path
repo=Path(__file__).resolve().parents[3]
cache=Path.home()/'.cache/azuracast-qualification/application'
runtime=cache/'runtime/usr/local'
if platform.system()!='FreeBSD' or os.getuid()!=1001 or socket.gethostname()!='bsdbuild.skydancerfamily.net':
    raise SystemExit('Existing ordinary build account only')
run=Path(tempfile.mkdtemp(prefix='snapshot-functional.',dir=cache/'milestone11'));run.chmod(0o700)
sock=Path(tempfile.mkdtemp(prefix='az-snapshot-'));sock.chmod(0o700)
(run/'temp').mkdir(mode=0o700)
with socket.socket() as probe:
    probe.bind(('127.0.0.1',0));port=probe.getsockname()[1]
env={k:v for k,v in os.environ.items() if not k.startswith(('PG','POSTGRES_','MYSQL_'))}
env.update(LD_LIBRARY_PATH=f'{runtime}/lib:{runtime}/lib/compat',
    LD_PRELOAD=str(cache/'icu-data-path.so'),AZURACAST_TEST_ICU_DATA=str(next((runtime/'share/icu').iterdir())),
    PGHOST=str(sock),PGPORT=str(port),PGUSER='anne')
settings={'APPLICATION_ENV':'testing','ENABLE_REDIS':'false','POSTGRES_HOST':str(sock),
    'POSTGRES_PORT':str(port),'POSTGRES_DB':'app_snapshot','POSTGRES_USER':'app_snapshot','POSTGRES_PASSWORD':''}
(run/'application.env').write_text(''.join(f'{k}={v}\n' for k,v in settings.items()));(run/'application.env').chmod(0o600)
env.update(settings)
server=None
print('EVIDENCE '+str(run),flush=True)
try:
    with (run/'init.log').open('w') as log:
        subprocess.run([runtime/'bin/initdb','-D',run/'database','-L',runtime/'share/postgresql',
            '--locale=C','--encoding=UTF8','--auth-local=trust','--auth-host=reject'],env=env,stdout=log,stderr=subprocess.STDOUT,check=True)
    with (run/'postgres.log').open('w') as log:
        server=subprocess.Popen([runtime/'bin/postgres','-D',run/'database','-k',sock,'-p',str(port),
            '-c','listen_addresses=','-c','timezone=UTC','-c','unix_socket_permissions=0700'],env=env,stdout=log,stderr=subprocess.STDOUT)
    for _ in range(150):
        if server.poll() is not None: raise RuntimeError('Private PostgreSQL exited')
        if subprocess.run([runtime/'bin/pg_isready','-q'],env=env).returncode==0:break
        time.sleep(.1)
    else: raise RuntimeError('Private readiness timeout')
    subprocess.run([runtime/'bin/psql','-d','postgres','-v','ON_ERROR_STOP=1',
        '-c','CREATE ROLE app_snapshot LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE;',
        '-c','CREATE DATABASE app_snapshot OWNER app_snapshot;'],env=env,stdout=(run/'provision.log').open('w'),stderr=subprocess.STDOUT,check=True)
    php=cache/'milestone6/profile/bin/php';vendor=cache/'milestone10/production-vendor/autoload.php'
    result=subprocess.run([php,Path(__file__).with_name('snapshot_functional.php'),vendor,run],env=env,cwd=repo,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=120)
    (run/'functional.log').write_text(result.stdout)
    print(result.stdout,flush=True)
    result.check_returncode()
finally:
    if server is not None and server.poll() is None:
        server.send_signal(signal.SIGINT)
        try:server.wait(timeout=20)
        except subprocess.TimeoutExpired:
            server.kill();server.wait()
    (run/'environment.json').write_text(json.dumps({'uid':os.getuid(),'platform':platform.platform(),
        'postgres_pid':server.pid if server else None,'postgres_exit':server.returncode if server else None,
        'socket':str(sock),'tcp_listener':False,'port':port,
        'head':subprocess.check_output(['git','rev-parse','HEAD'],cwd=repo,text=True).strip(),
        'binary_hashes':{str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in [runtime/'bin/postgres',cache/'milestone6/profile/bin/php']},
        'source_hashes':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in Path(__file__).parent.glob('*snapshot*.php')},
        'scope':'Own disposable unprivileged PostgreSQL only; no installed state or package construction'},indent=2)+'\n')
