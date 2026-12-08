"""One fixed initialized azuracast-test correction/continuation, never fresh installation."""
import hashlib,json,os,re,resource,shutil,stat,subprocess,sys,tarfile,tempfile,time
from pathlib import Path
PINS = {'finish_configuration.py': '52b91a854e741af2d5185f4b2ab1f73aba2de99146f96a61e4f4ff5db1621166', 'storage_snapshot.php': 'cf218acf16b76fc8862cd46375f80037c8b1011127f9f062cf55d5ea1a6d3d27', 'storage_configuration.php': '111e6477e362a440cfbddd773ed204dc333938d41cabea6f56febbef00503973', 'expected-storage.json': '46898064c8e20193c90bb272b1dc31bb1516e1c009ae9f664ab6b15fdceaeccb', 'installed_slice.php': '32eb114ace8a0ab699b24415d37a902313ed6aa79ec8f4010629dd7548d98284'}
INSTALLED = {'usr/local/share/azuracast/backend/bin/azuractl': '100caac2fe12a1f0cbc31c6128fbc53bc39a44c041a42b91578f9a29760434fd', 'usr/local/share/azuracast/backend/src/Bootstrap/NativeConfiguration.php': '6c1d733ebc2ff11972b2a27c8d4c949efae94cbac33d8debfcf59ac2596a76e6'}
REVISION = '13780520028ffc63ddad367ffa3b62177ffa2782'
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
    if not re.fullmatch(r'm11-installed-boot-[A-Za-z0-9._-]+',name):raise RuntimeError('Invalid evidence name')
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
        raise SystemExit('Fixed remaining initialized-system checks on Gatekeeper only')
    work=Path(__file__).absolute().parent
    if not re.fullmatch(r'/root/m11-installed-boot-launch\.[A-Za-z0-9]+',str(work)):raise RuntimeError('Private fixed launch copy required')
    root_path(Path(__file__))
    for name,digest in PINS.items():
        path=work/name;root_path(path)
        if sha(path)!=digest:raise RuntimeError('Frozen final-check input differs')
    if subprocess.check_output(['/sbin/sysctl','-n','security.jail.jailed'],text=True).strip()!='0':raise RuntimeError('Host required')
    for jail,path in [('azuracast-test','/jails/azuracast-test'),('build-bsd','/jails/build-bsd')]:
        if subprocess.check_output(['/usr/sbin/jls','-j',jail,'-n','path'],text=True).strip()!='path='+path:raise RuntimeError('Wrong jail root')
    prior=Path('/root/m11-initialized-station-repair.once');root_path(prior)
    if prior.read_text().strip()!='/root/m11-initialized-launch.hOiS1Zg1':raise RuntimeError('Wrong original initialized repair attempt')
    failed=Path('/root/m11-initialized-final-checks.once');root_path(failed)
    if failed.read_text().strip()!='/root/m11-final-checks-launch.G5wSlrcy':raise RuntimeError('Prior preserved attempt differs')
    limited=Path('/root/m11-preservation-boot-finish.once');root_path(limited)
    if limited.read_text().strip()!='/root/m11-proven-boot-launch.hbGKdMF7':raise RuntimeError('Preserved proof attempt differs')
    corrected=Path('/root/m11-preservation-boot-corrected.once');root_path(corrected)
    if corrected.read_text().strip()!='/root/m11-proven-finish-launch.cjSm9uoz':raise RuntimeError('Preserved corrected attempt differs')
    for relative,digest in INSTALLED.items():
        path=BASE/relative;root_path(path)
        if sha(path)!=digest:raise RuntimeError('Applied station repair differs; preserve and stop')
    uid=int(subprocess.check_output(['/usr/sbin/jexec','azuracast-test','/usr/bin/id','-u','azuracast'],text=True))
    if uid!=1002:raise RuntimeError('Initialized service identity differs')
    marker=Path('/root/m11-installed-boot-completion.once')
    fd=os.open(marker,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600);os.write(fd,(str(work)+'\n').encode());os.close(fd)
    status={'mode':'remaining-initialized-checks-only','revision':REVISION,'root_evidence':str(work),'phases':{},'status':'running',
        'preserved_successes':['installed111','bootstrap','SFTP','station-starts','scheduler','MP3-40s','HLS-40s'],
        'not_replayed':['package installation','bootstrap','fixture setup','station starts','preboot40-second audio']}
    prefix='m11-installed-boot-'+work.name.removeprefix('m11-installed-boot-launch.')
    handoff(work,prefix+'-started.json',(json.dumps(status)+'\n').encode())
    evidence=None
    try:
        before=subprocess.check_output(['/sbin/sha256','/etc/rc.conf','/etc/jail.conf.d/azuracast-test.conf'])
        (work/'host-config-before.sha256').write_bytes(before)
        (work/'jail-before.txt').write_bytes(subprocess.check_output(['/usr/sbin/jls','-j','azuracast-test','-n','jid','name','path']))
        inputs=subprocess.check_output(['/usr/sbin/jexec','azuracast-test','/usr/bin/mktemp','-d','/var/tmp/m11-final-inputs.XXXXXXXX'],text=True).strip()
        evidence=subprocess.check_output(['/usr/sbin/jexec','azuracast-test','/usr/bin/mktemp','-d','/var/tmp/m11-final-evidence.XXXXXXXX'],text=True).strip()
        if not re.fullmatch(r'/var/tmp/m11-final-inputs\.[A-Za-z0-9]+',inputs) or not re.fullmatch(r'/var/tmp/m11-final-evidence\.[A-Za-z0-9]+',evidence):raise RuntimeError('Invalid private qualification paths')
        target=BASE/inputs.removeprefix('/');target.chmod(0o755);(BASE/evidence.removeprefix('/')).chmod(0o711)
        for name in list(PINS):
            shutil.copyfile(work/name,target/name);(target/name).chmod(0o444)
        status['inputs']=inputs;status['evidence']=evidence
        def phase(name):
            value=run(['/usr/sbin/jexec','azuracast-test','/usr/local/bin/python3.12','-I',inputs+'/finish_configuration.py',name,'--inputs',inputs,'--evidence',evidence],work/(name+'.PRIVATE.log'))
            status['phases'][name]=value;handoff(work,prefix+'-'+name+'.json',(json.dumps(status)+'\n').encode())
            if value['exit']!=0:raise RuntimeError('Remaining initialized '+name+' checks failed')
        phase('prove-existing')
        handoff(work,prefix+'-jail-shutdown.json',(json.dumps(status)+'\n').encode())
        stop=run(['/usr/sbin/service','jail','stop','azuracast-test'],work/'jail-shutdown.PRIVATE.log');status['phases']['jail-shutdown']=stop
        if stop['exit']!=0:raise RuntimeError('Named jail shutdown failed; no force/retry')
        if subprocess.run(['/usr/sbin/jls','-j','azuracast-test','jid'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL).returncode==0:raise RuntimeError('Qualification jail remains present')
        start=run(['/usr/sbin/service','jail','start','azuracast-test'],work/'jail-startup.PRIVATE.log');status['phases']['jail-startup']=start
        if start['exit']!=0:raise RuntimeError('Named jail startup failed; no force/retry')
        (work/'jail-after.txt').write_bytes(subprocess.check_output(['/usr/sbin/jls','-j','azuracast-test','-n','jid','name','path']))
        phase('after-boot')
        after=subprocess.check_output(['/sbin/sha256','/etc/rc.conf','/etc/jail.conf.d/azuracast-test.conf']);(work/'host-config-after.sha256').write_bytes(after)
        if before!=after:raise RuntimeError('Host configuration changed')
        status['status']='passed';status['exit_status']=0
    except BaseException as error:
        status['status']='failed';status['exit_status']=1;status['failure_class']=type(error).__name__
        status['failure_fingerprint']=hashlib.sha256(str(error).encode()).hexdigest()
        (work/'failure.PRIVATE.log').write_text(repr(error)+'\n')
        status['action']='Preserve initialized system and all evidence; no reset/retry'
    finally:
        curated=work/'curated';curated.mkdir(mode=0o700);(curated/'result.json').write_text(json.dumps(status,indent=2)+'\n')
        for name in ['jail-before.txt','jail-after.txt','host-config-before.sha256','host-config-after.sha256']:
            if (work/name).is_file():shutil.copyfile(work/name,curated/name)
        if evidence:
            location=BASE/evidence.removeprefix('/')
            for path in location.iterdir():
                allowed=path.name in ['commands.jsonl','prove-existing-result.json','after-boot-result.json','before-jail-preservation.json','pre-jail-database.json','reconciliation-proof.json'] or path.name.endswith(('-decoded.json','-database.json','-hls-readiness.json','-snapshot.json','.pcm')) or '-nowplaying-' in path.name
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
        handoff(work,prefix+'-evidence.tar.gz',archive.read_bytes());handoff(work,prefix+'-finished.json',(json.dumps(status,indent=2)+'\n').encode())
    return status['exit_status']

if __name__=='__main__':
    try: result=main()
    except Exception as error:
        if os.geteuid()==0 and os.uname().nodename=='gatekeeper.skydancerfamily.net':
            work=Path(__file__).absolute().parent
            if re.fullmatch(r'/root/m11-installed-boot-launch\.[A-Za-z0-9]+',str(work)):
                try:handoff(work,'m11-installed-boot-'+work.name.removeprefix('m11-installed-boot-launch.')+'-preflight-failed.json',
                    (json.dumps({'status':'preflight_failed','root_evidence':str(work),'failure_class':type(error).__name__,
                        'failure_fingerprint':hashlib.sha256(str(error).encode()).hexdigest(),'action':'Preserve initialized state/evidence'})+'\n').encode())
                except Exception:pass
        raise
    sys.exit(result)
