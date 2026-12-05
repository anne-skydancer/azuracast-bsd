"""Preserve sanitized M11 bootstrap regressions without touching accepted M10 evidence."""
from pathlib import Path
import json,hashlib,gzip,re,subprocess
r=Path('/repos/azuracast-bsd');c=Path.home()/'.cache/azuracast-qualification/application';d=c/'milestone11';a=r/'audit/2026-12-05/milestone-11';run=Path((d/'native-bootstrap-regression-path').read_text().strip());out=a/'bootstrap-regression';out.mkdir(exist_ok=True);fixture=json.loads((run/'fixture-private.json').read_text());environment=json.loads((run/'private-environment.json').read_text());secrets=set()
def discover(v,key=''):
 if isinstance(v,dict):
  for k,x in v.items():discover(x,k)
 elif isinstance(v,list):
  for x in v:discover(x,key)
 elif isinstance(v,str)and len(v)>=4 and(re.search('password|secret|token|api_key|_pw$',key,re.I)or key in ['key','admin','station_admin','viewer','operator']):secrets.add(v)
discover(fixture);discover(environment)
def redact(s):
 for value in sorted(secrets,key=len,reverse=True):s=s.replace(value,'[REDACTED]')
 return s
names=['native-results.json','exact-source.json','native-cli.jsonl','http-events.jsonl','resource-observations.jsonl','independent-cleanup-audit.json','final-native-state.json','feedback-at-dependency-shutdown.json','binary.json','environment.json','schema-diff.json']
for name in names:(out/name).write_text(redact((run/name).read_text()))
(out/'fixture-mapping-redacted.json').write_text(redact(json.dumps(fixture,indent=2))+'\n');(out/'native.txt').write_text(redact((d/'native-bootstrap-regression.log').read_text()));audio={}
for path in sorted(run.glob('*.pcm')):
 raw=path.read_bytes();target=out/(path.name+'.gz');target.write_bytes(gzip.compress(raw,compresslevel=9,mtime=0));assert hashlib.sha256(gzip.decompress(target.read_bytes())).digest()==hashlib.sha256(raw).digest();audio[path.name]={'raw_sha256':hashlib.sha256(raw).hexdigest(),'raw_bytes':len(raw),'gzip_sha256':hashlib.sha256(target.read_bytes()).hexdigest()}
for path in sorted(run.glob('*-arrival.json'))+sorted(run.glob('*-decoder-restarts.json')):(out/path.name).write_text(redact(path.read_text()))
source=json.loads((run/'exact-source.json').read_text());results=json.loads((run/'native-results.json').read_text());cleanup=json.loads((run/'independent-cleanup-audit.json').read_text());assert source['revision']=='4c6cfd1f764b15be3dd4f7eed5f0b3a6d35b21e1'and source['unchanged'];assert len(results)==57 and all(x['passed']for x in results.values());assert all(not cleanup[k]for k in ['surviving_known_native_members','surviving_native_launch_markers','supervisor_processes']);(out/'decoded-audio-sha256.json').write_text(json.dumps(audio,indent=2)+'\n')
focused=d/'configuration-qualified-4c6cfd1f';target=a/'configuration-contract/frozen-4c6cfd1f';target.mkdir(exist_ok=True)
for name in ['environment-results.json','native.txt','command.json']:(target/name).write_bytes((focused/name).read_bytes())
(target/'phpstan.txt').write_bytes((d/'phpstan-configuration-frozen.txt').read_bytes());unit=json.loads((focused/'environment-results.json').read_text());assert len(unit)==21 and all(x['passed']for x in unit.values())
summary={'source_revision':source['revision'],'source_unchanged_during_native_run':True,'environment':'FreeBSD 15.1-RELEASE-p8; unchanged accepted private dependency/binary hashes recorded at resume','focused_configuration_contracts':len(unit),'accepted_native_lifecycle_controls':len(results),'all_passed':True,'decoded_listener_artifacts':len(audio),'owned_residue':cleanup,'installed_package_qualification':False,'poudriere_package_build_invoked_by_agent':False,'administrator_batch_1':'Awaiting administrator execution/result','limitations':'Source regression evidence only. No package installation, boot/privilege-drop, SFTP functional qualification, production deployment, Lua or endurance claim.'};(a/'bootstrap-qualification-summary.json').write_text(json.dumps(summary,indent=2)+'\n')
for path in out.rglob('*'):
 if path.is_file()and path.suffix not in ['.gz']:
  text=path.read_text();assert not any(s in text for s in secrets),str(path)
print('Preserved exact-source 21 configuration and 57 native controls; nine lossless listener artifacts; no residue')
