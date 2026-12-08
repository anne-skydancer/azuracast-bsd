"""REVIEW ONLY: fixed future same-source package transactions; no initial installation."""
import hashlib,json,os,re,resource,shutil,stat,subprocess,sys,tarfile,tempfile,time
from pathlib import Path
BUNDLE='/jails/build-bsd/home/anne/.cache/azuracast-qualification/application/milestone11/package-transactions-consolidated-review.evjkus4f/transactions.tar.gz'
BUNDLE_SHA='fa3d34f516f671bc1a2a988bdad19673cbcec7d3efe730f676a64968de60ebfe'
QUALIFICATION='4c3157e1514aeb7af468501e2b9153b8601a30f3'
PRIOR_ATTEMPTS=[
 {'marker':'/root/m11-corrected-package-transactions.once','root':'/root/m11-package-transactions.3xmpYK7G','host_sha256':'b2605c7a132dcbf72bca7b612c2e0fedf29a8928d3219e83d64d9f249306a808','result_sha256':'1fdc7a1cef6b2f076cb823d53a408726efe5fd854d3b80387ed513a2c8deb985','qualification':'3c4bcd1a3875ef392a8dee0770f3f07a7edf1915','reason':'Unsafe root-private file'},
 {'marker':'/root/m11-corrected-package-transactions-second.once','root':'/root/m11-package-transactions.TXp0hJoU','host_sha256':'012b448907b07d07090116ad19c1c34c11333d33c241604163335f9b3792de87','result_sha256':'be45e2d59d92aeb45298f552e1baee16b940887a48a4d0baf249b92f3822a845','qualification':'6ad3e2d62daaca9b4a578ea6fc591b26476221ed','reason':'Observed fixed reference container mode differs'},
]
BASE=Path('/jails/azuracast-test')
REFERENCE=Path('/jails/build-bsd/var/tmp/m11-installed-build.QrVYxRYC/packages/azuracast-bsd-0.11.0.1796614699.gdae587a367e5.pkg')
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

def check_reference_directory(index, value):
 if not stat.S_ISDIR(value.st_mode) or value.st_uid!=0:raise RuntimeError('Reference directory identity differs')
 mode=stat.S_IMODE(value.st_mode)
 if index==3:
  # Sticky adds rename protection but is not required for safe pinned-fd reads
  # beneath a root0700 leaf. Reject all other special flags/mode changes.
  if (mode & ~stat.S_ISVTX) != 0o777:raise RuntimeError('Fixed reference container permissions differ')
 elif mode&0o022:raise RuntimeError('Untrusted reference ancestor')
 if index==4 and mode!=0o700:raise RuntimeError('Reference private leaf differs')

def protected_directory(p):
 for x in [p,*p.parents]:
  v=x.lstat()
  if not stat.S_ISDIR(v.st_mode) or v.st_uid!=0 or v.st_mode&0o022:raise RuntimeError('Protected execution parent is unsafe')

def copy_reference(destination):
 # Pin each directory descriptor; never reopen the old reference through its
 # writable pathname. The ONLY writable traversal component is exact var/tmp.
 flags=os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW
 opened=[]
 try:
  fd=os.open('/',flags);opened.append(fd)
  for index,part in enumerate(['jails','build-bsd','var','tmp','m11-installed-build.QrVYxRYC','packages']):
   fd=os.open(part,flags,dir_fd=fd);opened.append(fd);v=os.fstat(fd)
   check_reference_directory(index,v)
  source=os.open(REFERENCE.name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=fd);opened.append(source)
  v=os.fstat(source)
  if not stat.S_ISREG(v.st_mode) or v.st_uid!=0 or v.st_gid!=0 or v.st_nlink!=1 or v.st_mode&0o022 or not 0<v.st_size<=2**30:raise RuntimeError('Reference archive identity differs')
  digest=hashlib.sha256();copied=0
  with os.fdopen(source,'rb',closefd=False) as incoming,destination.open('xb') as target:
   for data in iter(lambda:incoming.read(1048576),b''):
    copied+=len(data)
    if copied>v.st_size:raise RuntimeError('Reference grew during copy')
    digest.update(data);target.write(data)
  if copied!=v.st_size or digest.hexdigest()!=REFERENCE_SHA:raise RuntimeError('Exact registered reference checksum differs')
  destination.chmod(0o400)
 finally:
  for fd in reversed(opened):os.close(fd)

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
 protected_directory(Path('/jails/build-bsd/root'));protected_directory(BASE/'var/db')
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
 marker=Path('/root/m11-corrected-package-transactions-third.once')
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
   if not stat.S_ISREG(v.st_mode) or v.st_size!=224619391 or v.st_size>2**30 or v.st_nlink!=1:raise RuntimeError('Frozen bundle size/type differs')
   with os.fdopen(fd,'rb',closefd=False) as incoming,(work/'bundle.tar.gz').open('xb') as target:
    copied=0
    for chunk in iter(lambda:incoming.read(1048576),b''):
     copied+=len(chunk)
     if copied>224619391:raise RuntimeError('Frozen bundle read bound exceeded')
     target.write(chunk)
  finally:os.close(fd)
  if shutil.disk_usage(work).free<4*2**30 or shutil.disk_usage('/jails/build-bsd/root').free<max(4*2**30, 224619391*4+2**30):raise RuntimeError('Insufficient root/build backup and construction space')
  if sha(work/'bundle.tar.gz')!=BUNDLE_SHA:raise RuntimeError('Frozen bundle checksum differs')
  private=Path(subprocess.check_output(['/usr/sbin/jexec','build-bsd','/usr/bin/mktemp','-d','/root/m11-transactions-build.XXXXXXXX'],text=True).strip())
  if not re.fullmatch(r'/root/m11-transactions-build\.[A-Za-z0-9]+',str(private)):raise RuntimeError('Invalid private construction path')
  build=Path('/jails/build-bsd')/str(private).lstrip('/')
  with tarfile.open(work/'bundle.tar.gz') as t:
   members=t.getmembers();names=[m.name for m in members]
   if len(names)!=len(set(names)) or len(names)>180:raise RuntimeError('Invalid bundle inventory')
   for m in members:
    if not m.isfile() or Path(m.name).is_absolute() or '..' in Path(m.name).parts or m.size>2**30:raise RuntimeError('Unsafe bundle member')
   ledger=json.load(t.extractfile('bundle-files.json'))
   if set(names)!=set(ledger)|{'bundle-files.json'}:raise RuntimeError('Bundle ledger inventory differs')
   allowed=set(['SOURCE-PAYLOAD-DIFF.json', 'accepted-protected-state.json', 'artifacts/frontend.tar.gz', 'artifacts/frontend_notices.tar.gz', 'artifacts/source.tar.gz', 'artifacts/vendor.tar.gz', 'build-package.py', 'bundle-files.json', 'bundle-source.json', 'construct.py', 'construct_pair.py', 'construction-tool-contracts.json', 'construction-tools.tsv', 'expected-storage.json', 'inputs.json', 'install-order.tsv', 'installed_slice.php', 'license-snapshot.awk', 'package_archive.py', 'packages/aom-3.15.3_1.pkg', 'packages/azuracast-engine-0.1.0.g2e531489a26d.pkg', 'packages/azuracast-native-helper-0.1.0.g2e531489a26d.pkg', 'packages/bash-5.3.20_1.pkg', 'packages/brotli-1.2.1_2,1.pkg', 'packages/centrifugo-6.10.4.pkg', 'packages/curl-8.23.0_1.pkg', 'packages/dav1d-1.5.5_1.pkg', 'packages/expat-2.11.0_1.pkg', 'packages/ffmpeg-nox11-9.0.2_5,1.pkg', 'packages/fontconfig-2.18.4,1.pkg', 'packages/freetype2-2.14.3_1.pkg', 'packages/fribidi-1.0.18_1.pkg', 'packages/gettext-runtime-1.0_2.pkg', 'packages/giflib-6.1.3_1.pkg', 'packages/glib-2.88.3_1,2.pkg', 'packages/gmp-6.3.0_1.pkg', 'packages/gnutls-3.8.14_1.pkg', 'packages/graphite2-1.3.15_2.pkg', 'packages/harfbuzz-15.2.0_1.pkg', 'packages/icecast-azuracast-2.5.0_2,1.pkg', 'packages/icu-76.1_1,1.pkg', 'packages/indexinfo-0.3.1_1.pkg', 'packages/jbigkit-2.1_3.pkg', 'packages/jpeg-turbo-3.2.1_1.pkg', 'packages/lame-4.0_1.pkg', 'packages/lcms2-2.20_1.pkg', 'packages/lerc-4.3.0.pkg', 'packages/libass-0.17.5_1.pkg', 'packages/libbluray-1.5.1_1,1.pkg', 'packages/libdeflate-1.26.pkg', 'packages/libdvdnav-7.0.0.pkg', 'packages/libdvdread-7.1.1.pkg', 'packages/libffi-3.8.2.pkg', 'packages/libgcrypt-1.12.4_1.pkg', 'packages/libgd-2.3.3_14,1.pkg', 'packages/libgpg-error-1.62.pkg', 'packages/libiconv-1.18_1.pkg', 'packages/libidn2-2.3.8.pkg', 'packages/libigloo-0.9.5.pkg', 'packages/liblz4-1.11.1_1,1.pkg', 'packages/libmaxminddb-1.14.1_1.pkg', 'packages/libnghttp2-1.71.0_1.pkg', 'packages/libogg-1.3.6,4.pkg', 'packages/libpsl-0.23.3.pkg', 'packages/libsodium-1.0.22.pkg', 'packages/libssh2-1.11.1_2,3.pkg', 'packages/libtasn1-4.21.0_1.pkg', 'packages/libtheora-1.2.0_1.pkg', 'packages/libudfread-1.2.0_1.pkg', 'packages/libunibreak-7.0,1.pkg', 'packages/libunistring-1.5.pkg', 'packages/libvorbis-1.3.7_3,3.pkg', 'packages/libvpx-1.17.0_1.pkg', 'packages/libx264-0.165.3223_1.pkg', 'packages/libxml2-2.15.4_1.pkg', 'packages/libxslt-1.1.45_1.pkg', 'packages/libzip-1.12.1_1.pkg', 'packages/mpdecimal-4.0.1.pkg', 'packages/mpg123-1.34.0.pkg', 'packages/nettle-3.10.2_1.pkg', 'packages/nginx-1.30.8_5,3.pkg', 'packages/oniguruma-6.9.10_1.pkg', 'packages/opus-1.6.1_1.pkg', 'packages/p11-kit-0.26.6_1.pkg', 'packages/pcre2-10.49_1.pkg', 'packages/php85-8.5.13_1.pkg', 'packages/php85-ctype-8.5.13_1.pkg', 'packages/php85-curl-8.5.13_1.pkg', 'packages/php85-dom-8.5.13_1.pkg', 'packages/php85-ffi-8.5.13_1.pkg', 'packages/php85-fileinfo-8.5.13_1.pkg', 'packages/php85-filter-8.5.13_1.pkg', 'packages/php85-gd-8.5.13_1.pkg', 'packages/php85-gmp-8.5.13_1.pkg', 'packages/php85-iconv-8.5.13_1.pkg', 'packages/php85-intl-8.5.13_1.pkg', 'packages/php85-maxminddb-1.15.0.pkg', 'packages/php85-mbstring-8.5.13_1.pkg', 'packages/php85-pdo-8.5.13_1.pkg', 'packages/php85-pdo_pgsql-8.5.13_1.pkg', 'packages/php85-redis-6.3.0.pkg', 'packages/php85-session-8.5.13_1.pkg', 'packages/php85-simplexml-8.5.13_1.pkg', 'packages/php85-sockets-8.5.13_1.pkg', 'packages/php85-sodium-8.5.13_1.pkg', 'packages/php85-tokenizer-8.5.13_1.pkg', 'packages/php85-xml-8.5.13_1.pkg', 'packages/php85-xmlreader-8.5.13_1.pkg', 'packages/php85-xmlwriter-8.5.13_1.pkg', 'packages/php85-zip-8.5.13_1.pkg', 'packages/php85-zlib-8.5.13_1.pkg', 'packages/png-1.6.59_2.pkg', 'packages/postgresql18-client-18.7.pkg', 'packages/postgresql18-server-18.7.pkg', 'packages/py312-packaging-26.3.pkg', 'packages/python312-3.12.16_2.pkg', 'packages/readline-8.3.6_1.pkg', 'packages/rhash-1.4.6_1.pkg', 'packages/sftpgo-2.7.6_3.pkg', 'packages/speex-1.2.1_2,1.pkg', 'packages/speexdsp-1.2.1.pkg', 'packages/srt-1.5.7_1.pkg', 'packages/svt-av1-4.3.1.pkg', 'packages/tiff-4.7.2_1.pkg', 'packages/valkey-9.2.1.pkg', 'packages/vmaf-3.2.1.pkg', 'packages/webp-1.6.0.pkg', 'packages/x265-4.3_1.pkg', 'packages/zstd-1.6.0.pkg', 'protected_files.php', 'runtime-order.tsv', 'storage_configuration.php', 'transaction_slice.py', 'transaction_snapshot.php', 'verify-runtime.sh', 'verify_app_payload.py'])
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
  # Only this exact native alias is permitted; immutable() remains strict.
  alias=Path('/jails/build-bsd/usr/bin/tar');protected_directory(alias.parent)
  link=alias.lstat()
  if not stat.S_ISLNK(link.st_mode) or link.st_uid!=0 or link.st_gid!=0 or link.st_nlink!=1 or os.readlink(alias)!='bsdtar':raise RuntimeError('Exact native tar alias changed')
  for line in (build/'construction-tools.tsv').read_text().splitlines():
   h,n=line.split('\t');p=Path('/jails/build-bsd')/n.lstrip('/');immutable(p)
   if sha(p)!=h:raise RuntimeError('Construction tool drift')
  # Old archive is REFERENCE ONLY: never a transaction/rollback target.
  copy_reference(build/'registered-reference.pkg')
  if sha(build/'registered-reference.pkg')!=REFERENCE_SHA:raise RuntimeError('Reference copy differs')
  # Construction happens only AFTER separate review/activation of this entire job.
  run('construct-corrected-packages',['/usr/sbin/jexec','build-bsd','/usr/local/bin/python3.12','-I',str(private/'construct_pair.py'),str(private)])
  packages=json.loads((build/'candidate-packages.json').read_text())
  status['package_hashes']=packages
  status['actual_pair_comparison']=json.loads((build/'corrected-pair-comparison.json').read_text())
  for variant in ['base','upgrade']:
   r=packages[variant]
   if Path(r['filename']).name!=r['filename'] or r['source_revision']!='31616223bdb5602f47707e071496674cac176d2e' or sha(build/'packages'/r['filename'])!=r['sha256']:raise RuntimeError('Constructed package binding differs')
  export(work,prefix+'-constructed.json',(json.dumps(status,indent=2)+'\n').encode())
  inputs=subprocess.check_output(['/usr/sbin/jexec','azuracast-test','/usr/bin/mktemp','-d','/var/db/m11-transactions-inputs.XXXXXXXX'],text=True).strip()
  evidence=subprocess.check_output(['/usr/sbin/jexec','azuracast-test','/usr/bin/mktemp','-d','/var/db/m11-transactions-evidence.XXXXXXXX'],text=True).strip()
  for value,kind in [(inputs,'inputs'),(evidence,'evidence')]:
   if not re.fullmatch('/var/db/m11-transactions-'+kind+r'\.[A-Za-z0-9]+',value):raise RuntimeError('Invalid fixed jail staging')
  target=BASE/inputs.lstrip('/');target.chmod(0o755);(BASE/evidence.lstrip('/')).chmod(0o711)
  for n in ['transaction_slice.py', 'transaction_snapshot.php', 'verify-runtime.sh', 'verify_app_payload.py', 'runtime-order.tsv', 'installed_slice.php', 'storage_configuration.php', 'expected-storage.json', 'license-snapshot.awk', 'protected_files.php', 'accepted-protected-state.json']:
   shutil.copyfile(build/n,target/n);(target/n).chmod(0o444)
  (target/'packages').mkdir(mode=0o700)
  for p in (build/'packages').iterdir():
   if p.suffix!='.pkg' or not p.is_file():raise RuntimeError('Unexpected package staging member')
   shutil.copyfile(p,target/'packages'/p.name);(target/'packages'/p.name).chmod(0o400)
  (target/'empty-repositories').mkdir();(target/'cache').mkdir()
  (target/'pkg.conf').write_text('REPOS_DIR: [ "'+inputs+'/empty-repositories" ]\nPKG_CACHEDIR: "'+inputs+'/cache"\nASSUME_ALWAYS_YES: true\n')
  shutil.copyfile(build/'registered-reference.pkg',target/'app-reference.pkg')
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
