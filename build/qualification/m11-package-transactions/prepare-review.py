"""Preparation only: archive/hash frozen inputs; never run builders or package/service tools."""
import gzip,hashlib,io,json,os,shutil,stat,subprocess,tarfile,tempfile
from pathlib import Path
r=Path(__file__).resolve().parents[3];src=r/'build/qualification/m11-package-transactions'
cache=Path.home()/'.cache/azuracast-qualification/application/milestone11'
out=Path(tempfile.mkdtemp(prefix='package-transactions-consolidated-review.',dir=cache));payload=out/'payload';payload.mkdir();(payload/'artifacts').mkdir();(payload/'packages').mkdir()
# Mandatory nonmutating guard drill before freezing another approval candidate.
drill=subprocess.check_output(['/usr/local/bin/python3.12','-I',str(src/'nonmutating_drill.py')])
if json.loads(drill)['status']!='passed':raise RuntimeError('Nonmutating guard drill failed')
(out/'NONMUTATING-DRILL.json').write_bytes(drill)
revision='31616223bdb5602f47707e071496674cac176d2e';packaging='23cb9b08d25b979279d1b47776ad3a8818676c89'
qual=subprocess.check_output(['git','rev-parse','HEAD'],cwd=r,text=True).strip()
def git(*args):return subprocess.check_output(['git',*args],cwd=r)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
original=json.loads((cache/'installed-bindings-development/qualified-source-inputs-dae587a36/inputs.json').read_text())
inputs=json.loads(json.dumps(original));epoch=int(git('show','-s','--format=%ct',revision));date=git('show','-s','--format=%cI',revision).decode().strip()
roots={'backend','freebsd','resources','translations','util','web','plugins','frontend','engine'}
files={'composer.json','composer.lock','.node-version','package.json','package-lock.json','biome.json','vite.config.js','tsconfig.json','jsconfig.json','gettext.config.cjs'}
members={}
with tarfile.open(fileobj=io.BytesIO(git('archive','--format=tar',revision))) as t:
 for m in t:
  if m.isdir() or not (Path(m.name).parts[0] in roots or m.name in files):continue
  if not m.isfile() or Path(m.name).is_absolute() or '..' in Path(m.name).parts:raise RuntimeError('Unsafe source export')
  members[m.name]=(t.extractfile(m).read(),0o555 if m.mode&0o111 else 0o444)
members['LICENSE.md']=(git('show',revision+':LICENSE.md'),0o444)
members['.gitinfo']=(('COMMIT_LONG='+revision+'\nCOMMIT_DATE="'+date+'"\nBRANCH=milestone11/native-distribution\n').encode(),0o444)
old={}
with tarfile.open(original['artifacts']['source']['path']) as t:
 for m in t:old[m.name]=t.extractfile(m).read()
changed=[n for n in sorted(set(old)|set(members)) if old.get(n)!=members.get(n,(None,))[0]]
expected={'.gitinfo','backend/bin/azuractl','backend/src/Bootstrap/NativeConfiguration.php','freebsd/distribution/build-package.py','freebsd/distribution/package_archive.py','freebsd/distribution/prepare-inputs.py'}
if set(changed)!=expected or len(members)!=1882:raise RuntimeError('Unexpected source input difference')
source=payload/'artifacts/source.tar.gz'
with source.open('xb') as f,gzip.GzipFile(fileobj=f,mode='wb',mtime=epoch) as z,tarfile.open(fileobj=z,mode='w') as t:
 for n,(data,mode) in sorted(members.items()):
  m=tarfile.TarInfo(n);m.uid=m.gid=0;m.uname='root';m.gname='wheel';m.mode=mode;m.mtime=epoch;m.size=len(data);t.addfile(m,io.BytesIO(data))
inputs['source_revision']=revision;inputs['source_epoch']=epoch;inputs['manifest']['version']='0.11.0.'+str(epoch)+'.g'+revision[:12]
inputs['manifest']['annotations']['source_commit']=revision
inputs['manifest']['annotations']['qualification']='Two qualified runtime fixes; corrected package transaction acceptance pending review/execution.'
for key,item in inputs['artifacts'].items():
 target=payload/'artifacts'/(key+'.tar.gz')
 if key!='source':
  original_path=Path(item['path'])
  if sha(original_path)!=item['sha256']:raise RuntimeError('Frozen reusable artifact differs: '+key)
  shutil.copyfile(original_path,target)
 item['path']=target.relative_to(payload).as_posix();item['sha256']=sha(target)
tools={}
for n in ['build-package.py','package_archive.py']:
 data=git('show',packaging+':freebsd/distribution/'+n);(payload/n).write_bytes(data);tools[n]=hashlib.sha256(data).hexdigest()
inputs['packaging_tools']={'revision':packaging,'source_directory':'freebsd/distribution','files':tools}
inputs['manifest']['annotations']['packaging_revision']=packaging
for n,h in tools.items():inputs['manifest']['annotations']['packaging_'+n+'_sha256']=h
(payload/'inputs.json').write_text(json.dumps(inputs,indent=2)+'\n')
# Pure member comparison; do NOT invoke build-package.py, even --stage-only.
artifact_diff={'old_source':original['source_revision'],'runtime_source':revision,'old_members':len(old),'new_members':len(members),'expected_package_files':14460,'qualified_runtime_members':['backend/bin/azuractl','backend/src/Bootstrap/NativeConfiguration.php'],'changes':[{'path':n,'old_sha256':hashlib.sha256(old[n]).hexdigest() if n in old else None,'new_sha256':hashlib.sha256(members[n][0]).hexdigest()} for n in changed], 'reused_artifacts':{k:v for k,v in inputs['artifacts'].items() if k!='source'},'built':False}
(payload/'SOURCE-PAYLOAD-DIFF.json').write_text(json.dumps(artifact_diff,indent=2)+'\n')
source_map={}
copy={n:src/n for n in ['transaction_slice.py','transaction_snapshot.php','verify-runtime.sh','verify_app_payload.py','runtime-order.tsv','protected_files.php','accepted-protected-state.json','construct_pair.py']}
copy.update({'construct.py':r/'build/qualification/m11-installed/construct.py','license-snapshot.awk':r/'build/qualification/m11-installed/license-snapshot.awk','installed_slice.php':r/'tests/NativeDistribution/installed_slice.php','storage_configuration.php':r/'build/qualification/m11-installed/diagnostics/storage_configuration.php','expected-storage.json':r/'build/qualification/m11-installed/diagnostics/expected-storage.json'})
for n,p in copy.items():
 data=p.read_bytes();rel=p.relative_to(r).as_posix()
 if data!=git('show',qual+':'+rel):raise RuntimeError('Uncommitted qualification input: '+rel)
 (payload/n).write_bytes(data);source_map[rel]=hashlib.sha256(data).hexdigest()
shutil.copyfile(payload/'runtime-order.tsv',payload/'install-order.tsv')
review=cache/'runtime2-verified.wzfz4vc1';directory=Path(json.loads((review/'summary.json').read_text())['package_directory']);helper=cache/'distribution-next.aqfnicjN/packages-final'
rows=(payload/'runtime-order.tsv').read_text().splitlines();assert len(rows)==110
for line in rows:
 name,version,filename,h=line.split('\t');p=directory/filename
 if not p.exists():p=helper/filename
 if sha(p)!=h:raise RuntimeError('Frozen runtime archive differs: '+name)
 shutil.copyfile(p,payload/'packages'/filename)
tool_paths=['/usr/local/bin/python3.12','/usr/local/sbin/pkg','/usr/local/bin/zstd','/usr/bin/bsdtar']
tool_contract={}
for n in tool_paths:
 p=Path(n);v=p.lstat()
 if not stat.S_ISREG(v.st_mode) or v.st_uid!=0 or v.st_gid!=0 or v.st_nlink!=1 or v.st_mode&0o022:raise RuntimeError('Construction tool must be a strict regular root file: '+n)
 for parent in p.parents:
  value=parent.lstat()
  if not stat.S_ISDIR(value.st_mode) or value.st_uid!=0 or value.st_mode&0o022:raise RuntimeError('Construction tool parent differs')
 tool_contract[n]={'sha256':sha(p),'uid':v.st_uid,'gid':v.st_gid,'nlink':v.st_nlink,'mode':oct(stat.S_IMODE(v.st_mode)),'type':'regular'}
alias=Path('/usr/bin/tar');v=alias.lstat()
if not stat.S_ISLNK(v.st_mode) or v.st_uid!=0 or v.st_gid!=0 or v.st_nlink!=1 or os.readlink(alias)!='bsdtar':raise RuntimeError('Exact native tar alias differs')
(payload/'construction-tools.tsv').write_text(''.join(tool_contract[n]['sha256']+'\t'+n+'\n' for n in tool_paths))
(payload/'construction-tool-contracts.json').write_text(json.dumps({'regular_tools':tool_contract,'only_alias':{'path':'/usr/bin/tar','literal_target':'bsdtar','uid':0,'gid':0,'nlink':1}},indent=2)+'\n')
(payload/'bundle-source.json').write_text(json.dumps({'runtime_source_revision':revision,'packaging_revision':packaging,'qualification_revision':qual,'source_files':source_map,'package_hashes':None,'packages_constructed':False},indent=2)+'\n')
ledger={p.relative_to(payload).as_posix():sha(p) for p in sorted(payload.rglob('*')) if p.is_file()};(payload/'bundle-files.json').write_text(json.dumps(ledger,indent=2)+'\n')
bundle=out/'transactions.tar.gz'
with tarfile.open(bundle,'w:gz',compresslevel=1) as t:
 for p in sorted(payload.rglob('*')):
  if p.is_file():t.add(p,arcname=p.relative_to(payload).as_posix(),recursive=False)
bundle.chmod(0o400)
allowed=sorted([*ledger,'bundle-files.json'])
jailfiles=['transaction_slice.py','transaction_snapshot.php','verify-runtime.sh','verify_app_payload.py','runtime-order.tsv','installed_slice.php','storage_configuration.php','expected-storage.json','license-snapshot.awk','protected_files.php','accepted-protected-state.json']
host=(src/'host-template.py.in').read_text().replace('__BUNDLE__',repr('/jails/build-bsd'+str(bundle))).replace('__BUNDLE_SHA__',repr(sha(bundle))).replace('__BUNDLE_BYTES__',str(bundle.stat().st_size)).replace('__QUALIFICATION__',repr(qual)).replace('__ALLOWED__',repr(allowed)).replace('__JAIL_FILES__',repr(jailfiles))
compile(host,'host.py','exec');(out/'host.py').write_text(host)
manifest='/jails/build-bsd'+str(bundle)+'\n'+sha(bundle)+'\n'+sha(out/'host.py')+'\n';(out/'release.manifest').write_text(manifest)
(out/'approval.NOT_ENABLED').write_text(hashlib.sha256(manifest.encode()).hexdigest()+'\n')
record={'native_review_directory':str(out),'bundle':str(bundle),'host_bundle':'/jails/build-bsd'+str(bundle),'bundle_sha256':sha(bundle),'host_sha256':sha(out/'host.py'),'manifest_sha256':hashlib.sha256(manifest.encode()).hexdigest(),'runtime_revision':revision,'packaging_revision':packaging,'qualification_revision':qual,'executable_and_data_sha256':ledger,'future_package_hashes':None,'activation':False,'construction':False,'installation':False,'restart':False,'previous_attempt_chain':[{'root':'/root/m11-package-transactions.3xmpYK7G','result_sha256':'1fdc7a1cef6b2f076cb823d53a408726efe5fd854d3b80387ed513a2c8deb985'},{'root':'/root/m11-package-transactions.TXp0hJoU','result_sha256':'be45e2d59d92aeb45298f552e1baee16b940887a48a4d0baf249b92f3822a845'}],'preserves_both_previous_markers':True,'new_one_attempt_marker':'/root/m11-corrected-package-transactions-third.once','requires_new_explicit_approval':True,'final_future_variant':'corrected-base','reference_only_old_archive_sha256':'9e4d371033f2b8c934f9f57b78d9a6d45dbf6a526002eeae1f5c06ec20e30fa9'}
(out/'RELEASE-HASHES.json').write_text(json.dumps(record,indent=2)+'\n')
print(json.dumps({k:v for k,v in record.items() if k!='executable_and_data_sha256'},indent=2))
