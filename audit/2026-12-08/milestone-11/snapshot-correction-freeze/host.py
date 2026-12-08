"""REVIEW ONLY: fixed future same-source package transactions; no initial installation."""
import hashlib,json,os,re,resource,shutil,stat,subprocess,sys,tarfile,tempfile,time
from pathlib import Path
BUNDLE='/jails/build-bsd/home/anne/.cache/azuracast-qualification/application/milestone11/package-transactions-continuation-review.7tsfe5mb/continuation.tar.gz'
BUNDLE_SHA='46b2e3eae717221ac59fe2aced4c5a05bbe144d73049d2ea1255c3144d961a0e'
QUALIFICATION='542dd3835b020b1cd9c7adb784b9eead2d851a2c'
PRIOR_ATTEMPTS=[
 {'marker':'/root/m11-corrected-package-transactions.once','root':'/root/m11-package-transactions.3xmpYK7G','host_sha256':'b2605c7a132dcbf72bca7b612c2e0fedf29a8928d3219e83d64d9f249306a808','result_sha256':'1fdc7a1cef6b2f076cb823d53a408726efe5fd854d3b80387ed513a2c8deb985','qualification':'3c4bcd1a3875ef392a8dee0770f3f07a7edf1915','reason':'Unsafe root-private file'},
 {'marker':'/root/m11-corrected-package-transactions-second.once','root':'/root/m11-package-transactions.TXp0hJoU','host_sha256':'012b448907b07d07090116ad19c1c34c11333d33c241604163335f9b3792de87','result_sha256':'be45e2d59d92aeb45298f552e1baee16b940887a48a4d0baf249b92f3822a845','qualification':'6ad3e2d62daaca9b4a578ea6fc591b26476221ed','reason':'Observed fixed reference container mode differs'},
]
BASE=Path('/jails/azuracast-test')
REUSE_INPUTS=BASE/'var/db/m11-transactions-inputs.VRh8kKAC'
THIRD_RESULT_SHA='a76454a4b02740f349c91782b0993ec139a1bb3ff86001d515371101b2b78a84'
THIRD_ROOT=Path('/root/m11-package-transactions.pH8eiWbw')
REFERENCE_SHA='9e4d371033f2b8c934f9f57b78d9a6d45dbf6a526002eeae1f5c06ec20e30fa9'

def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def immutable(p,maximum=2**31):
 for x in p.parents:
  v=x.lstat()
  if not stat.S_ISDIR(v.st_mode) or v.st_uid!=0:raise RuntimeError('Unsafe root-private ancestor')
  if v.st_mode&0o022:raise RuntimeError('Writable root-private ancestor')
 v=p.lstat()
 if not stat.S_ISREG(v.st_mode) or v.st_uid!=0 or v.st_nlink!=1 or v.st_mode&0o022 or v.st_size>maximum:raise RuntimeError('Unsafe root-private file')
def verify_failed_attempt(value, prior):
 expected={'status':'failed','root_evidence':prior['root'],'qualification_revision':prior['qualification'],'phase':'freeze-validation','phases':{},'completed_variants':[],'package_hashes':None,'application_stop_requested':False,'exit_status':1,'failure_reason':prior['reason'],'automatic_retry':False,'automatic_restore':False}
 if any(value.get(k)!=v for k,v in expected.items()):raise RuntimeError('Prior attempt is not the exact no-build/no-stop failure')

def protected_directory(p):
 for x in [p,*p.parents]:
  v=x.lstat()
  if not stat.S_ISDIR(v.st_mode) or v.st_uid!=0 or v.st_mode&0o022:raise RuntimeError('Protected execution parent is unsafe')

def copy_pinned(source,destination,expected):
 immutable(source,2**30)
 descriptor=os.open(source,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
 try:
  value=os.fstat(descriptor)
  if not stat.S_ISREG(value.st_mode) or value.st_uid!=0 or value.st_gid!=0 or value.st_nlink!=1 or value.st_mode&0o022 or not 0<value.st_size<=2**30:raise RuntimeError('Reused archive identity differs')
  digest=hashlib.sha256();copied=0
  with os.fdopen(descriptor,'rb',closefd=False) as incoming,destination.open('xb') as target:
   for data in iter(lambda:incoming.read(1048576),b''):
    copied+=len(data)
    if copied>value.st_size:raise RuntimeError('Reused archive grew during copy')
    digest.update(data);target.write(data)
  if copied!=value.st_size or digest.hexdigest()!=expected:raise RuntimeError('Reused archive checksum differs')
  destination.chmod(0o400)
 finally:os.close(descriptor)

def verify_third_failure(value):
 expected={'status':'failed','root_evidence':str(THIRD_ROOT),'qualification_revision':'4c3157e1514aeb7af468501e2b9153b8601a30f3','phase':'current-state-preflight','completed_variants':[],'application_stop_requested':False,'exit_status':1,'failure_reason':'Fixed phase failed: current-state-preflight','automatic_retry':False,'automatic_restore':False,'inputs':'/var/db/m11-transactions-inputs.VRh8kKAC','evidence':'/var/db/m11-transactions-evidence.ldoSNPc1'}
 if any(value.get(k)!=v for k,v in expected.items()):raise RuntimeError('Third attempt not the exact constructed/no-stop failure')
 phases={'construct-corrected-packages':0,'current-runtime-and-registered-metadata':0,'current-entire-payload-with-two-qualified-deltas':0,'current-state-preflight':1}
 if set(value.get('phases',{}))!=set(phases) or any(value['phases'][k].get('exit')!=v for k,v in phases.items()):raise RuntimeError('Third attempt phase state differs')
 packages=value.get('package_hashes',{})
 expected_hashes={'base':'1a12e7f1e51f4041e52b10ed642a708793de0c70dbaeae53537b97776945aa90','upgrade':'90a158a2567be01609068aa2d1c71fd5a4717c0aaf39df58ad1b81ffea2459cc'}
 if set(packages)!=set(expected_hashes) or any(packages[k].get('sha256')!=v for k,v in expected_hashes.items()):raise RuntimeError('Third package hashes differ')
 if value.get('actual_pair_comparison',{}).get('status')!='passed' or value['actual_pair_comparison'].get('files')!=14460:raise RuntimeError('Third actual pair proof differs')
 return packages

def export(work,name,data):
 if not re.fullmatch('m11-package-transactions-[A-Za-z0-9._-]+',name):raise RuntimeError('Invalid export name')
 script='set -eu; umask 077; [ "$(id -u)" -ne 0 ] || exit 77; set -C; cat > "/repos/$M11_NAME"; chmod 0400 "/repos/$M11_NAME"'
 subprocess.run(['/usr/sbin/jexec','build-bsd','/usr/bin/env','-i','PATH=/sbin:/bin:/usr/sbin:/usr/bin','M11_NAME='+name,'M11_SCRIPT='+script,'/usr/bin/su','-m','anne','-c','exec /bin/sh -c "$M11_SCRIPT"'],input=data,check=True)
def main():
 if os.getuid()!=0 or os.geteuid()!=0 or os.uname().nodename!='gatekeeper.skydancerfamily.net' or len(sys.argv)!=1:raise SystemExit('Reviewed Gatekeeper root job only')
 work=Path(__file__).absolute().parent
 if not re.fullmatch(r'/root/m11-package-transactions\.[A-Za-z0-9]+',str(work)):raise RuntimeError('Fixed private launch directory required')
 immutable(Path(__file__))
 if subprocess.check_output(['/sbin/sysctl','-n','security.jail.jailed'],text=True).strip()!='0':raise RuntimeError('Host required')
 for jail,root in [('azuracast-test','/jails/azuracast-test'),('build-bsd','/jails/build-bsd')]:
  if subprocess.check_output(['/usr/sbin/jls','-j',jail,'-n','path'],text=True).strip()!='path='+root:raise RuntimeError('Wrong qualification jail root')
 protected_directory(BASE/'var/db');protected_directory(REUSE_INPUTS)
 prior=Path('/root/m11-installed-boot-completion.once');immutable(prior)
 if prior.read_text().strip()!='/root/m11-installed-boot-launch.2HFVxLIt':raise RuntimeError('Accepted prior boot marker differs')
 if shutil.disk_usage(BASE/'var/db').free<4*2**30:raise RuntimeError('Insufficient private backup space')
 for attempt in PRIOR_ATTEMPTS:
  consumed=Path(attempt['marker']);immutable(consumed)
  if consumed.read_bytes()!=(attempt['root']+'\n').encode():raise RuntimeError('Prior consumed marker differs')
  old_host=Path(attempt['root'])/'host.py';immutable(old_host)
  if sha(old_host)!=attempt['host_sha256']:raise RuntimeError('Prior failed host program differs')
  old_result=Path(attempt['root'])/'curated/result.json';immutable(old_result,65536)
  if sha(old_result)!=attempt['result_sha256']:raise RuntimeError('Prior root-private failure evidence differs')
  verify_failed_attempt(json.loads(old_result.read_text()),attempt)
 third_marker=Path('/root/m11-corrected-package-transactions-third.once');immutable(third_marker)
 if third_marker.read_bytes()!=(str(THIRD_ROOT)+'\n').encode():raise RuntimeError('Third consumed marker differs')
 third_host=THIRD_ROOT/'host.py';immutable(third_host)
 if sha(third_host)!='e3152bc0a9e549ab30f9122c1b818331884090ff61e2910515fde37fbc36d5c7':raise RuntimeError('Third host differs')
 third_result=THIRD_ROOT/'curated/result.json';immutable(third_result,65536)
 if sha(third_result)!=THIRD_RESULT_SHA:raise RuntimeError('Third root-private result differs')
 third=json.loads(third_result.read_text());packages=verify_third_failure(third)
 marker=Path('/root/m11-corrected-package-transactions-continuation.once')
 fd=os.open(marker,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600);os.write(fd,(str(work)+'\n').encode());os.close(fd)
 prefix='m11-package-transactions-'+work.name.split('.')[-1]
 status={'status':'running','qualification_revision':QUALIFICATION,'root_evidence':str(work),'phase':'freeze-validation','phases':{},'completed_variants':[],'package_hashes':None,'application_stop_requested':False,'automatic_retry':False,'automatic_restore':False}
 export(work,prefix+'-started.json',(json.dumps(status)+'\n').encode())
 evidence=None
 def run(label,args):
  status['phase']=label;export(work,prefix+'-status.json.'+str(len(status['phases'])),(json.dumps(status)+'\n').encode())
  started=time.monotonic()
  def bounds():resource.setrlimit(resource.RLIMIT_FSIZE,(2**32,2**32));resource.setrlimit(resource.RLIMIT_CORE,(0,0))
  with (work/(label+'.PRIVATE.log')).open('xb') as f, (work/(label+'.PRIVATE.stderr.log')).open('xb') as errors:
   result=subprocess.run(list(map(str,args)),stdout=f,stderr=errors,env={'PATH':'/sbin:/bin:/usr/sbin:/usr/bin:/usr/local/sbin:/usr/local/bin','LC_ALL':'C'},preexec_fn=bounds)
  status['phases'][label]={'exit':result.returncode,'seconds':time.monotonic()-started}
  if result.returncode:raise RuntimeError('Fixed phase failed: '+label)
 def jail(label,*args):run(label,['/usr/sbin/jexec','azuracast-test',*args])
 try:
  # Copy an unprivileged fixed-path input into root-private storage before validation.
  source=Path(BUNDLE)
  fd=os.open(source,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
  try:
   v=os.fstat(fd)
   if not stat.S_ISREG(v.st_mode) or v.st_size!=32251 or v.st_size>2**30 or v.st_nlink!=1:raise RuntimeError('Frozen bundle size/type differs')
   with os.fdopen(fd,'rb',closefd=False) as incoming,(work/'bundle.tar.gz').open('xb') as target:
    copied=0
    for chunk in iter(lambda:incoming.read(1048576),b''):
     copied+=len(chunk)
     if copied>32251:raise RuntimeError('Frozen bundle read bound exceeded')
     target.write(chunk)
  finally:os.close(fd)
  if shutil.disk_usage(work).free<4*2**30:raise RuntimeError('Insufficient root backup space')
  if sha(work/'bundle.tar.gz')!=BUNDLE_SHA:raise RuntimeError('Frozen bundle checksum differs')
  build=work/'inputs';build.mkdir(mode=0o700)
  with tarfile.open(work/'bundle.tar.gz') as t:
   members=t.getmembers();names=[m.name for m in members]
   if len(names)!=len(set(names)) or len(names)>180:raise RuntimeError('Invalid bundle inventory')
   for m in members:
    if not m.isfile() or Path(m.name).is_absolute() or '..' in Path(m.name).parts or m.size>2**30:raise RuntimeError('Unsafe bundle member')
   ledger=json.load(t.extractfile('bundle-files.json'))
   if set(names)!=set(ledger)|{'bundle-files.json'}:raise RuntimeError('Bundle ledger inventory differs')
   allowed=set(['accepted-protected-state.json', 'bundle-files.json', 'bundle-source.json', 'candidate-packages.json', 'corrected-pair-comparison.json', 'expected-storage.json', 'install-order.tsv', 'installed_slice.php', 'license-snapshot.awk', 'protected_files.php', 'reuse-archives.json', 'runtime-order.tsv', 'snapshot_failure.php', 'snapshot_failure.py', 'snapshot_reader.php', 'storage_configuration.php', 'transaction_slice.py', 'transaction_snapshot.php', 'verify-runtime.sh', 'verify_app_payload.py'])
   if set(names)!=allowed:raise RuntimeError('Unexpected frozen bundle paths')
   t.extractall(build,filter='data')
  for p in build.rglob('*'):
   v=p.lstat()
   if not (stat.S_ISDIR(v.st_mode) or stat.S_ISREG(v.st_mode)):raise RuntimeError('Unexpected extracted member type')
   os.chown(p,0,0,follow_symlinks=False);p.chmod(0o700 if stat.S_ISDIR(v.st_mode) else 0o400)
  for n,h in ledger.items():
   p=build/n
   if sha(p)!=h:raise RuntimeError('Frozen member checksum differs')
   p.chmod(0o400)
  # Exact completed packages are reused; no constructor/build tool is included or invoked.
  if json.loads((build/'candidate-packages.json').read_text())!=packages:raise RuntimeError('Frozen package metadata differs from third evidence')
  comparison=json.loads((build/'corrected-pair-comparison.json').read_text())
  if comparison!=third['actual_pair_comparison']:raise RuntimeError('Frozen actual-pair evidence differs')
  status['package_hashes']=packages;status['actual_pair_comparison']=comparison
  status['construction_performed']=False
  inputs=subprocess.check_output(['/usr/sbin/jexec','azuracast-test','/usr/bin/mktemp','-d','/var/db/m11-transactions-inputs.XXXXXXXX'],text=True).strip()
  evidence=subprocess.check_output(['/usr/sbin/jexec','azuracast-test','/usr/bin/mktemp','-d','/var/db/m11-transactions-evidence.XXXXXXXX'],text=True).strip()
  for value,kind in [(inputs,'inputs'),(evidence,'evidence')]:
   if not re.fullmatch('/var/db/m11-transactions-'+kind+r'\.[A-Za-z0-9]+',value):raise RuntimeError('Invalid fixed jail staging')
  target=BASE/inputs.lstrip('/');target.chmod(0o755);(BASE/evidence.lstrip('/')).chmod(0o711)
  for n in ['accepted-protected-state.json', 'expected-storage.json', 'install-order.tsv', 'installed_slice.php', 'license-snapshot.awk', 'protected_files.php', 'runtime-order.tsv', 'snapshot_failure.php', 'snapshot_failure.py', 'snapshot_reader.php', 'storage_configuration.php', 'transaction_slice.py', 'transaction_snapshot.php', 'verify-runtime.sh', 'verify_app_payload.py']:
   shutil.copyfile(build/n,target/n);(target/n).chmod(0o444)
  (target/'packages').mkdir(mode=0o700)
  archives=json.loads((build/'reuse-archives.json').read_text())
  expected_names={line.split('\t')[2]:line.split('\t')[3] for line in (build/'runtime-order.tsv').read_text().splitlines()}
  if len(expected_names)!=110:raise RuntimeError('Frozen runtime inventory differs')
  for item in packages.values():expected_names[item['filename']]=item['sha256']
  expected_names['app-reference.pkg']=REFERENCE_SHA
  if set(archives)!=set(expected_names) or len(archives)!=113:raise RuntimeError('Exact113 archive inventory differs')
  for name,record in archives.items():
   relative='app-reference.pkg' if name=='app-reference.pkg' else 'packages/'+name
   if Path(name).name!=name or record!={'relative':relative,'sha256':expected_names[name]}:raise RuntimeError('Unsafe archive reuse binding')
   destination=target/'app-reference.pkg' if name=='app-reference.pkg' else target/'packages'/name
   copy_pinned(REUSE_INPUTS/relative,destination,record['sha256'])
  (target/'empty-repositories').mkdir();(target/'cache').mkdir()
  (target/'pkg.conf').write_text('REPOS_DIR: [ "'+inputs+'/empty-repositories" ]\nPKG_CACHEDIR: "'+inputs+'/cache"\nASSUME_ALWAYS_YES: true\n')
  status['reused_archives']=113
  status['inputs']=inputs;status['evidence']=evidence
  config_before=subprocess.check_output(['/sbin/sha256','/etc/rc.conf','/etc/jail.conf.d/azuracast-test.conf']);(work/'host-before.sha256').write_bytes(config_before)
  jail('current-runtime-and-registered-metadata','/bin/sh',inputs+'/verify-runtime.sh',inputs)
  jail('current-entire-payload-with-two-qualified-deltas','/usr/local/bin/python3.12','-I',inputs+'/verify_app_payload.py',inputs,'registered-with-deltas')
  def slice(label,phase,variant):jail(label,'/usr/local/bin/python3.12','-I',inputs+'/transaction_slice.py',phase,'--variant',variant,'--inputs',inputs,'--evidence',evidence)
  slice('current-state-preflight','preflight','initial')
  baseline_snapshot=json.loads((BASE/evidence.lstrip('/')/'initial-preservation-snapshot.json').read_text())
  data_bytes=sum(p.lstat().st_size for p in (BASE/'var/db/azuracast').rglob('*') if p.is_file() and not p.is_symlink())
  backup_needed=2*(data_bytes+int(baseline_snapshot['database_size_bytes']))+2**30
  if shutil.disk_usage(work).free<max(4*2**30,backup_needed):raise RuntimeError('Insufficient private backup destination space')
  run('database-backup-endpoint-preflight',['/usr/sbin/jexec','azuracast-test','/usr/bin/su','-m','postgres','-c','exec /usr/local/bin/pg_dump -h /var/db/postgres/azuracast-socket -U postgres -d azuracast --schema-only -Fc --no-password'])
  status['application_stop_requested']=True
  jail('quiesce-for-private-backup','/usr/sbin/service','azuracast','onestop')
  backup=work/'backup';backup.mkdir(mode=0o700)
  # PostgreSQL/Valkey remain owned/running as established. No provisioning or credentials change.
  run('consistent-application-db-backup',['/usr/sbin/jexec','azuracast-test','/usr/bin/su','-m','postgres','-c','exec /usr/local/bin/pg_dump -h /var/db/postgres/azuracast-socket -U postgres -d azuracast -Fc --no-password'])
  shutil.copyfile(work/'consistent-application-db-backup.PRIVATE.log',backup/'azuracast.pgdump')
  # pg_restore list is executed on a root-private jail copy, without restoring anything.
  shutil.copyfile(backup/'azuracast.pgdump',target/'database-backup.pgdump')
  jail('database-backup-inventory','/usr/local/bin/pg_restore','-l',inputs+'/database-backup.pgdump')
  run('private-application-data-backup',['/usr/sbin/jexec','azuracast-test','/usr/bin/bsdtar','-cpf','-', '-C','/var/db','azuracast'])
  shutil.copyfile(work/'private-application-data-backup.PRIVATE.log',backup/'application-data.tar')
  run('private-package-registry-backup',['/usr/sbin/jexec','azuracast-test','/usr/bin/bsdtar','-cpf','-','-C','/var/db','pkg'])
  shutil.copyfile(work/'private-package-registry-backup.PRIVATE.log',backup/'package-registry.tar')
  # Snapshot the registered code and wrappers exactly, including qualified manual deltas.
  files=subprocess.check_output(['/usr/sbin/jexec','azuracast-test','/usr/local/sbin/pkg','query','%Fp','azuracast-bsd'],text=True).splitlines()
  with tarfile.open(backup/'installed-code.tar','w') as t:
   for name in files:
    if not name.startswith('/usr/local/') or '..' in Path(name).parts:raise RuntimeError('Invalid registered payload path')
    p=BASE/name.lstrip('/');immutable(p);t.add(p,arcname=name.lstrip('/'),recursive=False)
  (backup/'SHA256.json').write_text(json.dumps({p.name:sha(p) for p in backup.iterdir() if p.is_file()},indent=2)+'\n')
  for label,variant in [('base','base'),('upgrade','upgrade'),('rollback','base')]:
   r=packages[variant];archive=target/'packages'/r['filename']
   if sha(archive)!=r['sha256']:raise RuntimeError('Transaction archive differs')
   shutil.copyfile(archive,target/'app-reference.pkg')
   status.update(attempted_variant=label,registration_state='transaction-in-progress',application_stop_requested=True)
   jail(label+'-package-transaction','/usr/local/sbin/pkg','-C',inputs+'/pkg.conf','add','-f',inputs+'/packages/'+r['filename'])
   status.update(registration_state='exact-archive-applied',last_completed_package_transaction=label)
   jail(label+'-registered-metadata','/bin/sh',inputs+'/verify-runtime.sh',inputs,'application')
   jail(label+'-exact-installed-payload','/usr/local/bin/python3.12','-I',inputs+'/verify_app_payload.py',inputs,'exact')
   jail(label+'-native-payload-check','/usr/local/sbin/pkg','-C',inputs+'/pkg.conf','check','-s','azuracast-bsd')
   status['verified_installed_variant']=label
   jail(label+'-service-start','/usr/sbin/service','azuracast','onestart')
   status.update(last_service_start=label,application_stop_requested=False)
   slice(label+'-readiness-audio-history-preservation','exercise',label)
   status['completed_variants'].append(label)
  jail('final-entire-runtime-and-application-metadata','/bin/sh',inputs+'/verify-runtime.sh',inputs,'all')
  after=subprocess.check_output(['/sbin/sha256','/etc/rc.conf','/etc/jail.conf.d/azuracast-test.conf']);(work/'host-after.sha256').write_bytes(after)
  if after!=config_before:raise RuntimeError('Host configuration changed')
  status.update(status='passed',exit_status=0,final_installed_variant='corrected-base',application_stop_requested=False)
 except BaseException as e:
  status.update(status='failed',exit_status=1,failure_class=type(e).__name__,failure_fingerprint=hashlib.sha256(str(e).encode()).hexdigest(),failure_reason=str(e) if type(e) is RuntimeError else 'Private diagnostic retained',action='Retain all packages/backups/initialized state; do not retry, restore data or rearm automatically')
  (work/'failure.PRIVATE.log').write_text(repr(e)+'\n')
 finally:
  curated=work/'curated';curated.mkdir(mode=0o700);(curated/'result.json').write_text(json.dumps(status,indent=2)+'\n')
  for name in ['host-before.sha256','host-after.sha256']:
   if (work/name).is_file():shutil.copyfile(work/name,curated/name)
  if evidence:
   location=BASE/evidence.lstrip('/')
   for p in location.iterdir():
    allowed=p.name.endswith(('-result.json','-snapshot.json','-decoded.json','-database.json','-hls-readiness.json','.pcm')) or '-nowplaying-' in p.name or p.name in ['commands.jsonl','before-transactions.json','initial-database.json']
    v=p.lstat()
    if allowed and stat.S_ISREG(v.st_mode) and v.st_uid==0 and v.st_nlink==1 and v.st_size<=8388608:shutil.copyfile(p,curated/p.name)
  with tarfile.open(work/'evidence.tar.gz','w:gz') as t:
   for p in sorted(curated.iterdir()):t.add(p,arcname=p.name,recursive=False)
  export(work,prefix+'-evidence.tar.gz',(work/'evidence.tar.gz').read_bytes())
  export(work,prefix+'-finished.json',(json.dumps(status,indent=2)+'\n').encode())
 return status['exit_status']
if __name__=='__main__':
 try:sys.exit(main())
 except Exception as e:
  w=Path(__file__).absolute().parent
  if os.geteuid()==0 and os.uname().nodename=='gatekeeper.skydancerfamily.net' and re.fullmatch(r'/root/m11-package-transactions\.[A-Za-z0-9]+',str(w)):
   data={'status':'preflight_failed','root_evidence':str(w),'failure_class':type(e).__name__,'failure_reason':str(e) if type(e) is RuntimeError else 'Private diagnostic retained','failure_fingerprint':hashlib.sha256(str(e).encode()).hexdigest(),'action':'Preserve state; do not retry/rearm'}
   try:export(w,'m11-package-transactions-'+w.name.split('.')[-1]+'-preflight-failed.json',(json.dumps(data)+'\n').encode())
   except Exception:pass
  raise
