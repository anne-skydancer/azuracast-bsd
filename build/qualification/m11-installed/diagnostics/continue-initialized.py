"""One fixed initialized azuracast-test correction/continuation, never fresh installation."""
import hashlib,json,os,re,resource,shutil,stat,subprocess,sys,tarfile,tempfile,time
from pathlib import Path
PINS = {'azuractl.php': '100caac2fe12a1f0cbc31c6128fbc53bc39a44c041a42b91578f9a29760434fd', 'NativeConfiguration.php': '6c1d733ebc2ff11972b2a27c8d4c949efae94cbac33d8debfcf59ac2596a76e6', 'initialized_continuation.py': '90464cf4acef40a0ab21f0f4b4b5720f099e35e6e12bea92af1db64524255bf7', 'installed_slice.php': 'e7bd356efd3e7c473f5edcbdd410b4cb249b899cf9534e86a5ac63060e98f8af', 'repair-proxy.php': '44d855eb25d3851708e9f38d9d2874f7b5534bab09ae977345e929eca164b266'}
PATCHES = {'azuractl.php': {'target': 'usr/local/share/azuracast/backend/bin/azuractl', 'old': 'e39c61dded6a667ab707ee8a1d0a3a789a9d03587b0e8a20eff6e7653e0c13a0'}, 'NativeConfiguration.php': {'target': 'usr/local/share/azuracast/backend/src/Bootstrap/NativeConfiguration.php', 'old': 'a40b37e507c2d40ddb964345f4bcf0eca57864669af081eede518705a10fc951'}}
REVISION = '31616223bdb5602f47707e071496674cac176d2e'
BASE = Path('/jails/azuracast-test')
ORIGINAL = '/var/tmp/m11-installed-evidence.ryXYyWKe'
SAFE_ERRORS = ['azuractl: A previous service generation is still stopping; replacement is fenced.', 'azuractl: An application lifecycle operation is already in progress.', 'azuractl: An earlier session member cannot be corroborated; replacement is fenced.', 'azuractl: An owned descendant is still present; replacement is fenced.', 'azuractl: Another service lifecycle operation is in progress.', 'azuractl: Application shutdown is in progress; new launches are disabled.', 'azuractl: Cannot establish private native service state.', 'azuractl: Cannot open native action lock.', 'azuractl: Cannot persist native service state.', 'azuractl: Cannot publish native service state.', 'azuractl: Cannot write native service state.', 'azuractl: Configure a literal loopback NATIVE_READINESS_URL for the owned web server.', 'azuractl: Dependency or application operation failed (verify private configuration and logs).', 'azuractl: Historical control is unavailable in azuractl.', 'azuractl: Invalid native PID file.', 'azuractl: Invalid native action lock.', 'azuractl: Invalid native process inspection response.', 'azuractl: Invalid native readiness port.', 'azuractl: Invalid native service identifier.', 'azuractl: Invalid native service launch identity.', 'azuractl: Invalid native service state directory.', 'azuractl: Invalid native service state file.', 'azuractl: Invalid registered service arguments.', 'azuractl: Invalid service shutdown deadline.', 'azuractl: Invalid station identifier.', 'azuractl: Invalid station role.', 'azuractl: Launch ownership unavailable.', 'azuractl: Log reopening does not accept arbitrary service or station selectors.', 'azuractl: Native PID lock is unreadable.', 'azuractl: Native control is unavailable in the historical comparison profile.', 'azuractl: Native launch owner does not match registration.', 'azuractl: Native listener ownership is unavailable.', 'azuractl: Native process enumeration is unavailable.', 'azuractl: Native process identity is unavailable.', 'azuractl: Native process inspection exceeded its output bound.', 'azuractl: Native process inspection or signalling failed.', 'azuractl: Native process ownership cannot be verified.', 'azuractl: Native restart policy is outside its bounded range.', 'azuractl: Native service launch failed; inspect the private service log.', 'azuractl: Native service state must be private and owned by the application user.', 'azuractl: Native service state ownership is invalid.', 'azuractl: Owned HTTP services have not been started.', 'azuractl: Owned listener/application readiness failed; new components are being rolled back.', 'azuractl: Readiness is an explicit application status option.', 'azuractl: Refusing to signal a process outside this service launch.', 'azuractl: Refusing to signal an uncorroborated service session member.', 'azuractl: Registered service executable or working directory is unavailable.', 'azuractl: Required dependency authentication or current application schema is unavailable.', 'azuractl: Run application-owned services as the configured unprivileged user.', 'azuractl: Select a service supporting safe reload.', 'azuractl: Select one known dependency probe.', 'azuractl: Select shared services or a station, not both.', 'azuractl: Selected station role is not locally managed.', 'azuractl: Service child ownership cannot be corroborated.', 'azuractl: Service executable identity is unavailable or unexpected.', 'azuractl: Service generation changed; refusing stale rollback.', 'azuractl: Service is intentionally stopped or its launch has been superseded.', 'azuractl: Service is not enabled or managed by this application.', 'azuractl: Service is unavailable for reload.', 'azuractl: Shutdown is pending; application replacement remains fenced.', 'azuractl: Shutdown is pending; restart remains fenced.', 'azuractl: Station is absent or disabled.', 'azuractl: Station services require restart; safe reload is unsupported.', 'azuractl: Supervisor control is unavailable in the native lifecycle profile.', 'azuractl: Supply one service selector.', 'azuractl: The application configuration file must have an absolute path.', 'azuractl: The application data directory must have an absolute path.', 'azuractl: The scheduler does not accept service or station arguments.', 'azuractl: The selected application configuration is missing or invalid; complete local configuration before startup.', 'azuractl: This service does not provide a qualified safe reload operation.', 'azuractl: Unknown or disabled application service.', 'azuractl: Unsupported native process identity format.', 'azuractl: Unsupported operation.', 'azuractl: Unsupported option; arbitrary server arguments are not accepted.', 'azuractl: Unsupported service reload operation.', 'azuractl: Unsupported service signal.', 'azuractl: Service configuration validation failed for nginx.']

def sha(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def root_path(path, maximum=16777216):
    for parent in reversed(path.parents):
        value=parent.lstat()
        if not stat.S_ISDIR(value.st_mode) or value.st_uid!=0 or value.st_mode & 0o022:
            raise RuntimeError('Unsafe immutable target ancestor')
    value=path.lstat()
    if not stat.S_ISREG(value.st_mode) or value.st_uid!=0 or value.st_nlink!=1 or value.st_mode & 0o022 or value.st_size>maximum:
        raise RuntimeError('Unsafe immutable target')

def handoff(work,name,data):
    if not re.fullmatch(r'm11-initialized-[A-Za-z0-9._-]+',name):raise RuntimeError('Invalid evidence name')
    script='set -eu; umask 077; [ "$(id -u)" -ne 0 ] || exit 77; set -C; cat > "/repos/$M11_NAME"; chmod 0400 "/repos/$M11_NAME"'
    subprocess.run(['/usr/sbin/jexec','build-bsd','/usr/bin/env','-i','PATH=/sbin:/bin:/usr/sbin:/usr/bin:/usr/local/sbin:/usr/local/bin',
        'M11_NAME='+name,'M11_SCRIPT='+script,'/usr/bin/su','-m','anne','-c','exec /bin/sh -c "$M11_SCRIPT"'],input=data,check=True)

def run(args,log,maximum=67108864):
    def limits():resource.setrlimit(resource.RLIMIT_FSIZE,(maximum,maximum));resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    started=time.monotonic()
    with log.open('xb') as f:
        value=subprocess.run(args,stdout=f,stderr=subprocess.STDOUT,env={'PATH':'/sbin:/bin:/usr/sbin:/usr/bin:/usr/local/sbin:/usr/local/bin','LC_ALL':'C'},preexec_fn=limits)
    return {'exit':value.returncode,'seconds':time.monotonic()-started}

def main():
    if os.getuid()!=0 or os.geteuid()!=0 or os.uname().nodename!='gatekeeper.skydancerfamily.net' or len(sys.argv)!=1:
        raise SystemExit('Fixed administrator initialized-state continuation on Gatekeeper only')
    work=Path(__file__).absolute().parent
    if not re.fullmatch(r'/root/m11-initialized-launch\.[A-Za-z0-9]+',str(work)):raise RuntimeError('Private root launch copy required')
    root_path(Path(__file__))
    for name,digest in PINS.items():
        path=work/name;root_path(path)
        if sha(path)!=digest:raise RuntimeError('Frozen continuation input differs')
    if subprocess.check_output(['/sbin/sysctl','-n','security.jail.jailed'],text=True).strip()!='0':raise RuntimeError('Host required')
    for jail,path in [('azuracast-test','/jails/azuracast-test'),('build-bsd','/jails/build-bsd')]:
        if subprocess.check_output(['/usr/sbin/jls','-j',jail,'-n','path'],text=True).strip()!='path='+path:raise RuntimeError('Wrong jail root')
    uid=int(subprocess.check_output(['/usr/sbin/jexec','azuracast-test','/usr/bin/id','-u','azuracast'],text=True))
    if uid!=1002:raise RuntimeError('Initialized service identity differs')
    for rel in ['var/db/azuracast','var/db/azuracast/config','var/db/azuracast/service-state',ORIGINAL.removeprefix('/')+'/application']:
        value=(BASE/rel).lstat()
        if not stat.S_ISDIR(value.st_mode) or value.st_uid!=uid:raise RuntimeError('Existing initialized application state is unavailable')
    config=BASE/'var/db/azuracast/config/application.env';value=config.lstat()
    if not stat.S_ISREG(value.st_mode) or value.st_uid!=uid or value.st_mode & 0o077:raise RuntimeError('Existing configuration is unsafe')
    # Validate both deltas completely BEFORE modifying either immutable installed file.
    for name,record in PATCHES.items():
        target=BASE/record['target'];root_path(target)
        if sha(target)!=record['old']:raise RuntimeError('Installed repair base differs; preserve and stop')
    marker=Path('/root/m11-initialized-station-repair.once')
    marker_fd=os.open(marker,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    os.write(marker_fd,(str(work)+'\n').encode());os.close(marker_fd)
    status={'mode':'initialized-state-only','revision':REVISION,'root_evidence':str(work),'phases':{},
        'no_package_or_bootstrap_replay':True,'preserved_original_evidence':ORIGINAL,'status':'running'}
    prefix='m11-initialized-'+work.name.removeprefix('m11-initialized-launch.')
    handoff(work,prefix+'-started.json',(json.dumps(status)+'\n').encode())
    evidence=None
    try:
        before=subprocess.check_output(['/sbin/sha256','/etc/rc.conf','/etc/jail.conf.d/azuracast-test.conf'])
        (work/'host-config-before.sha256').write_bytes(before)
        (work/'jail-before.txt').write_bytes(subprocess.check_output(['/usr/sbin/jls','-j','azuracast-test','-n','jid','name','path']))
        backup=work/'original-code';backup.mkdir(mode=0o700)
        for name,record in PATCHES.items():
            target=BASE/record['target'];shutil.copyfile(target,backup/name);(backup/name).chmod(0o400)
            fd,tmp=tempfile.mkstemp(prefix='.m11-qualified-',dir=target.parent)
            try:
                with os.fdopen(fd,'wb') as f:f.write((work/name).read_bytes());f.flush();os.fsync(f.fileno())
                os.chmod(tmp,0o555);os.chown(tmp,0,0);os.replace(tmp,target)
            finally:
                if os.path.exists(tmp):os.unlink(tmp)
            if sha(target)!=PINS[name]:raise RuntimeError('Installed exact source delta differs')
        status['installed_delta']={name:{'path':r['target'],'old_sha256':r['old'],'new_sha256':PINS[name]} for name,r in PATCHES.items()}
        inputs=subprocess.check_output(['/usr/sbin/jexec','azuracast-test','/usr/bin/mktemp','-d','/var/tmp/m11-initialized-inputs.XXXXXXXX'],text=True).strip()
        evidence=subprocess.check_output(['/usr/sbin/jexec','azuracast-test','/usr/bin/mktemp','-d','/var/tmp/m11-initialized-evidence.XXXXXXXX'],text=True).strip()
        if not re.fullmatch(r'/var/tmp/m11-initialized-inputs\.[A-Za-z0-9]+',inputs) or not re.fullmatch(r'/var/tmp/m11-initialized-evidence\.[A-Za-z0-9]+',evidence):raise RuntimeError('Invalid private qualification paths')
        target=BASE/inputs.removeprefix('/');target.chmod(0o755)
        (BASE/evidence.removeprefix('/')).chmod(0o711)
        for name in ['initialized_continuation.py','installed_slice.php','repair-proxy.php']:
            shutil.copyfile(work/name,target/name);(target/name).chmod(0o444)
        status['inputs']=inputs;status['evidence']=evidence
        env='/usr/bin/env';app_script='exec /usr/local/bin/php '+inputs+'/repair-proxy.php'
        repair=run(['/usr/sbin/jexec','azuracast-test',env,'-i','PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin',
            'HOME=/var/db/azuracast','AZURACAST_DATA_DIR=/var/db/azuracast','AZURACAST_ENV_FILE=/var/db/azuracast/config/application.env',
            '/usr/bin/su','-m','azuracast','-c',app_script],work/'proxy-repair.PRIVATE.log')
        status['phases']['proxy-template']=repair
        if repair['exit']!=0:raise RuntimeError('Exact existing proxy-template repair failed')
        def phase(name):
            value=run(['/usr/sbin/jexec','azuracast-test','/usr/local/bin/python3.12','-I',inputs+'/initialized_continuation.py',name,'--inputs',inputs,'--evidence',evidence],work/(name+'.PRIVATE.log'))
            status['phases'][name]=value
            handoff(work,prefix+'-'+name+'.json',(json.dumps(status)+'\n').encode())
            if value['exit']!=0:raise RuntimeError('Initialized '+name+' checks failed; preserve exact private evidence')
        phase('resume')
        status['phase']='jail-shutdown';handoff(work,prefix+'-jail-shutdown.json',(json.dumps(status)+'\n').encode())
        stop=run(['/usr/sbin/service','jail','stop','azuracast-test'],work/'jail-shutdown.PRIVATE.log');status['phases']['jail-shutdown']=stop
        if stop['exit']!=0:raise RuntimeError('Named qualification jail shutdown failed; no force/retry')
        if subprocess.run(['/usr/sbin/jls','-j','azuracast-test','jid'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL).returncode==0:raise RuntimeError('Qualification jail remains present')
        start=run(['/usr/sbin/service','jail','start','azuracast-test'],work/'jail-startup.PRIVATE.log');status['phases']['jail-startup']=start
        if start['exit']!=0:raise RuntimeError('Named qualification jail startup failed; no force/retry')
        (work/'jail-after.txt').write_bytes(subprocess.check_output(['/usr/sbin/jls','-j','azuracast-test','-n','jid','name','path']))
        phase('after-boot')
        after=subprocess.check_output(['/sbin/sha256','/etc/rc.conf','/etc/jail.conf.d/azuracast-test.conf'])
        (work/'host-config-after.sha256').write_bytes(after)
        if before!=after:raise RuntimeError('Host configuration changed')
        status['status']='passed';status['exit_status']=0
        status['not_replayed_per_user_directive']=['fresh installation','bootstrap/reinstall/recovery replay','SFTP setup/workflows','package replacement/rollback']
    except BaseException as error:
        status['status']='failed';status['exit_status']=1
        # Fixed messages only; never export arbitrary dependency exceptions or command bodies.
        status['failure_class']=type(error).__name__
        status['failure_fingerprint']=hashlib.sha256(str(error).encode()).hexdigest()
        (work/'failure.PRIVATE.log').write_text(repr(error)+'\n')
        status['action']='Preserve initialized system, delta, all evidence; no automatic reset/retry'
    finally:
        curated=work/'curated';curated.mkdir(mode=0o700)
        (curated/'result.json').write_text(json.dumps(status,indent=2)+'\n')
        for name in ['jail-before.txt','jail-after.txt','host-config-before.sha256','host-config-after.sha256']:
            if (work/name).is_file():shutil.copyfile(work/name,curated/name)
        if evidence:
            location=BASE/evidence.removeprefix('/')
            for path in location.iterdir():
                allowed=path.name in ['commands.jsonl','resume-result.json','after-boot-result.json','before-jail-preservation.json','pre-jail-database.json'] or path.name.endswith(('-decoded.json','-database.json','.pcm')) or '-nowplaying-' in path.name
                if not allowed:continue
                info=path.lstat()
                if not stat.S_ISREG(info.st_mode) or info.st_uid!=0 or info.st_nlink!=1 or info.st_size>8388608:continue
                shutil.copyfile(path,curated/path.name)
            errors=[]
            for path in location.glob('*.log'):
                info=path.lstat()
                if not stat.S_ISREG(info.st_mode) or info.st_uid!=0 or info.st_nlink!=1 or info.st_size>65536:continue
                data=path.read_bytes();lines=data.decode('utf-8',errors='replace').splitlines()
                errors.append({'label':path.stem,'sha256':hashlib.sha256(data).hexdigest(),'bytes':len(data),
                    'recognized_errors':[line for line in lines if line in SAFE_ERRORS]})
            (curated/'bounded-error-fingerprints.json').write_text(json.dumps(errors,indent=2)+'\n')
        archive=work/'curated.tar.gz'
        with tarfile.open(archive,'w:gz') as tar:
            for path in sorted(curated.iterdir()):tar.add(path,arcname=path.name,recursive=False)
        handoff(work,prefix+'-evidence.tar.gz',archive.read_bytes())
        handoff(work,prefix+'-finished.json',(json.dumps(status,indent=2)+'\n').encode())
    return status['exit_status']

if __name__=='__main__':
    try: result=main()
    except Exception as error:
        # A failed prerequisite is observable without a second private-log collection.
        if os.geteuid()==0 and os.uname().nodename=='gatekeeper.skydancerfamily.net':
            work=Path(__file__).absolute().parent
            if re.fullmatch(r'/root/m11-initialized-launch\.[A-Za-z0-9]+',str(work)):
                try:
                    handoff(work,'m11-initialized-'+work.name.removeprefix('m11-initialized-launch.')+'-preflight-failed.json',
                        (json.dumps({'status':'preflight_failed','root_evidence':str(work),'failure_class':type(error).__name__,
                            'failure_fingerprint':hashlib.sha256(str(error).encode()).hexdigest(),'application_state':'preserve initialized system; inspect private evidence'})+'\n').encode())
                except Exception:pass
        raise
    sys.exit(result)
