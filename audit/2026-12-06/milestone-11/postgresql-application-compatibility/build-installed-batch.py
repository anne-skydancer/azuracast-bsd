from pathlib import Path,PurePosixPath
import json,tarfile,hashlib,subprocess,tempfile,gzip,io,datetime,shutil
r=Path('/repos/azuracast-bsd');c=Path.home()/'.cache/azuracast-qualification/application/milestone11';a=r/'audit/2026-12-06/milestone-11/postgresql-application-compatibility';b=r/'build/qualification/m11-pg-application'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
archive=Path('/repos/m11-pg-app-preflight-evidence.tar.gz');expected='285900aa8f5b2ba075361ec5d7507a96e3ad45edb3b9e7c58319eb599e0b5d3d';assert sha(archive)==expected
review=a/'preflight-reviewed';review.mkdir(exist_ok=True);texts={};metadata={}
with tarfile.open(archive) as t:
 for m in t:
  parts=PurePosixPath(m.name).parts;assert parts[0]=='m11-pg-app-preflight.fuC2Fomn' and '..' not in parts and not m.name.startswith('/')
  assert m.isfile() or m.isdir();assert m.uid==m.gid==0
  metadata[m.name]={'uid':m.uid,'gid':m.gid,'mode':oct(m.mode),'bytes':m.size}
  if m.isfile():
   assert len(parts)==2 and m.size<1024*1024
   text=t.extractfile(m).read().decode();texts[parts[-1]]=text;(review/parts[-1]).write_text(text)
assert 'preflight_completed=true' in texts['result.txt'] and 'missing_tools=10' in texts['result.txt']
assert texts['hostname.txt'].strip()=='azuracast-test.skydancerfamily.net'
assert all(line.rsplit('\t',1)[1]=='0' for line in texts['command-statuses.tsv'].splitlines())
assert '15.1-RELEASE-p8' in texts['system.txt'] and 'inet 10.8.0.101 ' in texts['interfaces.txt']
before=sorted('|'.join(line.split('\t')) for line in texts['installed-identities.txt'].splitlines())
assert len(before)==26
assert all(s in texts['known-path-metadata.txt'] for s in ['/var/db/postgres|absent','/var/db/azuracast|absent','/usr/local/share/azuracast|absent','/packages/m11runtime2|absent'])
preflight={'archive':str(archive),'sha256':expected,'bytes':archive.stat().st_size,'expected_26_packages_present':True,'normal_php_postgresql_tools_missing':10,'known_database_application_paths_absent':True,'interface_10_8_0_101_observed':True,'all_inventory_commands_exit_zero':True,'mount_observation_limit':'mount -p emits fstab warnings and shows only root from this jail; it does not prove host mount layout. No new mount is required by the self-contained batch.','root_original_modes_preserved':True,'archive_member_metadata':metadata,'compatibility_tests_run':False}
(a/'preflight-review.json').write_text(json.dumps(preflight,indent=2)+'\n')
d=json.loads((a/'prepared-inputs.json').read_text());pkgs={p['name']:p for p in d['packages']};ordered=[];visiting=set()
def add(n):
 if n in ordered:return
 assert n not in visiting;visiting.add(n)
 for dep in sorted(pkgs[n]['deps']):add(dep)
 visiting.remove(n);ordered.append(n)
for n in sorted(pkgs):add(n)
assert len(ordered)==62
subprocess.run(['git','diff','--exit-code','2e531489a26d04d0ecad334f8b2b9f1d07d918e7','HEAD','--','backend','composer.json','composer.lock'],cwd=r,check=True,stdout=subprocess.DEVNULL)
source=c/'azuracast-bsd-source-2e531489a26d.tar.gz';vendor=c/'distribution-payload.zkkrq4qc/distribution-artifacts/azuracast-production-vendor-2e531489a26d.tar.gz'
assert sha(source)=='77c8ea995a58c909453a71ec7abf066dc48b46b9e21b6237260f738c68fe9432'
assert sha(vendor)=='6bab2d1eccd358cb702bc2a2793cf9f19c8f009d08b5b02e7a8b4d338d9acf92'
out=Path(tempfile.mkdtemp(prefix='pg-installed-batch.',dir=c));stage=out/'m11-pg-app-batch-v1';stage.mkdir();(stage/'application').mkdir();(stage/'packages').mkdir()
for arc,kind in [(source,'source'),(vendor,'vendor')]:
 with tarfile.open(arc) as t:
  for m in t:
   if m.isdir():continue
   assert m.isfile(),(arc,m.name,m.type)
   name=m.name.split('/',1)[1] if kind=='source' else m.name
   p=PurePosixPath(name);assert not p.is_absolute() and '..' not in p.parts
   target=stage/'application'/str(p);assert not target.exists();target.parent.mkdir(parents=True,exist_ok=True)
   target.write_bytes(t.extractfile(m).read());target.chmod(0o755 if m.mode&0o111 else 0o644)
for p in d['packages']:
 origin=Path(d['frozen_candidate_snapshot'])/'All'/p['filename'];assert sha(origin)==p['sha256'];shutil.copyfile(origin,stage/'packages'/p['filename'])
for name in ['administrator.sh','run-installed.sh','compatibility.php','candidate-packages.sha256']:shutil.copyfile(b/name,stage/name)
(stage/'expected-before.identity').write_text('\n'.join(before)+'\n')
after={line.partition('|')[0]:line for line in before}
after.update({p['name']:f"{p['name']}|{p['version']}|{p['origin']}" for p in d['packages']})
(stage/'expected-after.identity').write_text('\n'.join(sorted(after.values()))+'\n')
(stage/'candidate.identity').write_text(''.join(f"{pkgs[n]['name']}|{pkgs[n]['version']}|{pkgs[n]['origin']}\n" for n in ordered))
(stage/'install-order.txt').write_text(''.join(pkgs[n]['filename']+'\n' for n in ordered))
checks={}
for n in ['administrator.sh','run-installed.sh']:
 p=subprocess.run(['/bin/sh','-n',str(b/n)],capture_output=True,text=True);assert p.returncode==0;checks[n]={'syntax_exit':p.returncode}
p=subprocess.run(['/bin/sh',str(b/'administrator.sh'),'--help'],capture_output=True,text=True);assert p.returncode==0;checks['help']={'exit':p.returncode,'stdout':p.stdout}
p=subprocess.run(['/bin/sh',str(b/'administrator.sh'),'run'],capture_output=True,text=True);assert p.returncode==1 and 'Administrator execution is required.' in p.stderr;checks['unprivileged_denied']={'exit':p.returncode,'stderr':p.stderr}
p=subprocess.run([c.parent/'milestone6/profile/bin/php','-l',str(b/'compatibility.php')],capture_output=True,text=True);assert p.returncode==0;checks['php_syntax']={'exit':p.returncode,'stdout':p.stdout}
p=subprocess.run([c.parent/'milestone6/profile/bin/php',str(b/'compatibility.php')],capture_output=True,text=True);assert p.returncode!=0 and 'dedicated unprivileged qualification account inside azuracast-test' in (p.stdout+p.stderr);checks['wrong_jail_php_denied']={'exit':p.returncode}
members={str(p.relative_to(stage)):{'sha256':sha(p),'bytes':p.stat().st_size} for p in sorted(stage.rglob('*')) if p.is_file()}
bundle=out/'m11-pg-app-batch-v1.tar.gz'
with bundle.open('wb') as stream:
 with gzip.GzipFile(fileobj=stream,mode='wb',mtime=0,filename='',compresslevel=1) as gz:
  with tarfile.open(fileobj=gz,mode='w') as t:
   for directory in [stage,*sorted(p for p in stage.rglob('*') if p.is_dir())]:
    name='m11-pg-app-batch-v1'+('/'+str(directory.relative_to(stage)) if directory!=stage else '')
    item=tarfile.TarInfo(name);item.type=tarfile.DIRTYPE;item.mode=0o755;item.uid=item.gid=0;item.uname='root';item.gname='wheel';item.mtime=0;t.addfile(item)
   for name in sorted(members):
    p=stage/name;item=tarfile.TarInfo('m11-pg-app-batch-v1/'+name);item.size=p.stat().st_size;item.mode=0o755 if p.stat().st_mode&0o111 else 0o644;item.uid=item.gid=0;item.uname='root';item.gname='wheel';item.mtime=0
    with p.open('rb') as f:t.addfile(item,f)
with tarfile.open(bundle) as t:
 assert sum(m.isfile() for m in t)==len(members)
 for m in t:
  assert (m.isfile() or m.isdir()) and m.uid==m.gid==0 and not m.mode&0o022
  if m.isdir():assert m.mode==0o755;continue
  name=m.name.partition('/')[2];assert hashlib.sha256(t.extractfile(m).read()).hexdigest()==members[name]['sha256']
receipt={'archive':str(bundle),'sha256':sha(bundle),'bytes':bundle.stat().st_size,'members':len(members),'member_ledger':members,'source_commit':'2e531489a26d04d0ecad334f8b2b9f1d07d918e7','source_sha256':sha(source),'fresh_production_vendor_sha256':sha(vendor),'preflight_sha256':expected,'package_count':62,'installation_order':ordered,'packaged':True,'installed':False,'target_tests_executed':False,'checks':checks,'scope':'Initial installed schema/ORM/application-setup phase only. Concurrent queue, feedback/reconciliation, outage/retry and complete native bootstrap remain open.'}
(a/'installed-batch-v1.json').write_text(json.dumps(receipt,indent=2)+'\n')
print(json.dumps({k:v for k,v in receipt.items() if k not in ['member_ledger','installation_order']},indent=2))
