"""Freeze sanitized native qualification evidence, preserving decoded PCM losslessly."""
from pathlib import Path
import gzip,hashlib,json,re,shutil,subprocess,sys
r=Path('/repos/azuracast-bsd');c=Path.home()/'.cache/azuracast-qualification/application';d=c/'milestone10';out=r/'audit/2026-12-05/milestone-10';run=Path((d/'final-run-path').read_text().strip());target=out/'native-final';target.mkdir(parents=True,exist_ok=True);secrets=set()
def discover(value,key=''):
 if isinstance(value,dict):
  for k,v in value.items():discover(v,k)
 elif isinstance(value,list):
  for item in value:discover(item,key)
 elif isinstance(value,str)and len(value)>=8 and (re.search('password|secret|token|api_key|_pw$',key,re.I)or key in ['key','admin','station_admin','viewer','operator']):secrets.add(value)
for path in [run/'fixture-private.json',run/'private-environment.json',run/'valid-frontend.json',run/'valid-backend.json']:
 if path.exists():discover(json.loads(path.read_text()))
def redact(text):
 for value in sorted(secrets,key=len,reverse=True):text=text.replace(value,'[REDACTED]')
 return text
saved={}
def archive(path,destination):
 if not path.is_file():return
 destination.parent.mkdir(parents=True,exist_ok=True)
 if path.suffix=='.pcm':
  raw=path.read_bytes();destination=destination.with_suffix('.pcm.gz');destination.write_bytes(gzip.compress(raw,compresslevel=9,mtime=0));saved[str(destination.relative_to(out))]={'raw_sha256':hashlib.sha256(raw).hexdigest(),'raw_bytes':len(raw),'compressed_sha256':hashlib.sha256(destination.read_bytes()).hexdigest()}
 else:destination.write_text(redact(path.read_text(errors='replace')))
for path in sorted(run.iterdir()):
 if path.is_file()and(path.suffix in ['.json','.jsonl','.pcm']):
  if path.name in ['private-environment.json','application-classmap.json']:continue
  archive(path,target/('fixture-redacted.json'if path.name=='fixture-private.json'else path.name))
for path in [run/'port-conflict/results.json',d/'native-final.log',d/'dependency-versions-hashes.json',d/'accepted-preservation.json',d/'phpcs-integration.txt',d/'phpstan-integration.txt',d/'frontend-native.txt',d/'frontend-command.json',d/'rc-definition-results.json']:
 archive(path,target/path.name)
for path in(d/'focused-qualified-6fd').rglob('*'):
 if path.is_file()and path.suffix in ['.json','.log']:archive(path,out/'focused-final'/path.relative_to(d/'focused-qualified-6fd'))
for path in(d/'accepted-regressions').glob('*'):
 if path.is_file()and path.suffix in ['.json','.log']:archive(path,out/'accepted-regressions'/path.name)
# Preserve regression source logs and their credential context only through redaction.
for log in(d/'accepted-regressions').glob('*.log'):
 text=log.read_text(errors='replace');match=re.search(r'^EVIDENCE (.+)$',text,re.M)
 if match:
  old=Path(match.group(1));fixture=old/'fixture-private.json'
  if fixture.exists():discover(json.loads(fixture.read_text()))
  archive(log,out/'accepted-regressions'/log.name)
  for name in ['report.json','workflow-results.json','matrix-results.json','protocol-results.json','schema-diff.json','binary.json']:
   archive(old/name,out/'accepted-regressions'/log.stem/name)
m4log=(d/'accepted-regressions/m4.log').read_text();match=re.search(r'^Evidence: (.+)$',m4log,re.M)
if match:
 old=Path(match.group(1));environment=old/'environment.json'
 if environment.exists():discover(json.loads(environment.read_text()))
 for name in ['results.json','resources.json','environment.json','events.json']:archive(old/name,out/'accepted-regressions/m4'/name)
for name in ['frontend-before.log','retired-role-before.log','initial-station-before-qualified.log','deleted-route-before.log']:
 path=d/name
 if path.exists():
  match=re.search(r'^EVIDENCE (.+)$',path.read_text(errors='replace'),re.M)
  if match:
   fixture=Path(match.group(1))/'fixture-private.json'
   if fixture.exists():discover(json.loads(fixture.read_text()))
  archive(path,out/'demonstrated-defects'/name)
archive(d/'focused-final/gates.log',out/'demonstrated-defects/reused-private-state-gates.log')
for folder,file in [('orphan-before','orphan-results.json'),('runner-before','runner-probes.json'),('worker-exit-before','worker-exit-results.json'),('runner-after','runner-probes.json'),('worker-exit-after','worker-exit-results.json')]:archive(d/folder/file,out/'demonstrated-defects'/folder/file)
for path in d.glob('restart-race-before-*/results.json'):archive(path,out/'demonstrated-defects'/path.parent.name/path.name)
for path in d.glob('restart-atomic-*/results.json'):archive(path,out/'focused-final'/path.parent.name/path.name)
for path in d.glob('restart-invalid-*/results.json'):archive(path,out/'focused-final'/path.parent.name/path.name)
results=json.loads((run/'native-results.json').read_text());source=json.loads((run/'exact-source.json').read_text());assert source['unchanged'];assert len(results)==57 and all(x['passed']for x in results.values());cleanup=json.loads((run/'independent-cleanup-audit.json').read_text());assert not any(cleanup[k]for k in ['surviving_known_native_members','surviving_native_launch_markers','supervisor_processes'])
cli=[json.loads(line)for line in(run/'native-cli.jsonl').read_text().splitlines()];resources=[json.loads(line)for line in(run/'resource-observations.jsonl').read_text().splitlines()];metrics={'source_revision':source['revision'],'source_unchanged_during_run':True,'native_checks':len(results),'all_passed':True,'run':str(run),'operations':[{'operation':x['operation'],'components':x['component'],'exit':x['exit'],'seconds':x['seconds'],'time':x['time']}for x in cli if x['operation']!='status'],'resource_snapshots':[{'label':x['label'],'managed_processes':x['native_process_count'],'observed_processes':x['observed_count'],'rss_kib_sum':sum(int(p['process']['rss'])for p in x['processes']),'numeric_fd_sum':sum(p['numeric_open_descriptors']or 0 for p in x['processes'])}for x in resources],'cleanup':cleanup,'claims':'Focused lifecycle observations only; no endurance, acoustic continuity through deliberate engine termination, physical NFS outage or kernel-stall recovery claim.'}
(out/'qualification-summary.json').write_text(json.dumps(metrics,indent=2)+'\n');(out/'decoded-audio-sha256.json').write_text(json.dumps(saved,indent=2)+'\n')
# No known private credential value may occur in the textual archive.
for path in out.rglob('*'):
 if path.is_file()and path.suffix in ['.json','.jsonl','.log','.txt','.md','.py','.php','.sh']:
  text=path.read_text(errors='replace')
  if any(value in text for value in secrets):raise RuntimeError('Private credential found in archive: '+str(path))
print('Archived',len(results),'native checks and',len(saved),'lossless decoded listener artifacts; revision',source['revision'])
