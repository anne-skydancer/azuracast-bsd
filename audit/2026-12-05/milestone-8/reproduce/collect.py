"""Collect only closed disposable qualification runs; redact private credentials before archiving."""
from pathlib import Path
import json,subprocess,re,hashlib,lzma,os,time
r=Path('/repos/azuracast-bsd');c=Path.home()/'.cache/azuracast-qualification/application';d=c/'milestone8';out=r/'audit/2026-12-05/milestone-8';out.mkdir(exist_ok=True)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(v,indent=2)+'\n')
required=['final-protocol','final-recovery','final-outage','final-timing-normal','final-timing-short','final-5d','5b','5c-sequential','5c-shuffle','5c-random','baseline-m4','m4','readiness']
summary={};audio=[];secrets=set()
def learn(v,k=''):
 if isinstance(v,dict):
  for key,value in v.items():learn(value,key)
 elif isinstance(v,list):
  for x in v:learn(x,k)
 elif isinstance(v,str) and len(v)>=12 and any(x in k.lower() for x in ['password','token','key','admin','secret']):secrets.add(v)
for path in list((c/'milestone6/profile').glob('*-runs/*/fixture-private.json')):learn(json.loads(path.read_text()))
def redact(text):
 for value in secrets:text=text.replace(value,'[private qualification credential redacted]')
 # Password fields in request logs are not always included in the fixture manifest.
 return re.sub(r'("(?:password|source_pw|admin_pw|adapter_api_key)"\s*:\s*")[^"\n]*(")',r'\1[redacted]\2',text,flags=re.I)
def copytext(src,dest):dest.parent.mkdir(parents=True,exist_ok=True);dest.write_text(redact(src.read_text()))
for name in required:
 log=d/(name+'-native.txt');text=log.read_text();assert 'Traceback' not in text and not re.search(r'^FAIL ',text,re.M),name
 runline=next((x for x in text.splitlines() if x.startswith(('EVIDENCE ','Evidence: '))),None)
 target=out/'controls'/name;target.mkdir(parents=True,exist_ok=True);copytext(log,target/'native.txt')
 result={'log':str(log),'passed':True,'pass_lines':sum(x.startswith('PASS ') for x in text.splitlines()),'scope':'final M8 feedback tests' if name.startswith('final-') else 'accepted relevant regression control'}
 if runline:
  source=Path(runline.split(' ',1)[1]);assert source.is_relative_to(c)
  result['private_run']=str(source)
  for path in source.iterdir():
   if not path.is_file():continue
   if path.suffix in ['.json','.jsonl'] and path.name not in ['fixture-private.json','application-classmap.json','environment-private.json','autoload.json']:
    copytext(path,target/path.name)
   elif path.suffix in ['.pcm','.f32']:
    dest=target/(path.name+'.xz');raw=path.read_bytes();dest.write_bytes(lzma.compress(raw,preset=2));assert lzma.decompress(dest.read_bytes())==raw
    audio.append({'control':name,'file':str(dest.relative_to(out)),'raw_sha256':hashlib.sha256(raw).hexdigest(),'compressed_sha256':sha(dest),'raw_bytes':len(raw),'format':('f32le mono 8000 Hz' if name in ['m4','baseline-m4'] else 's16le mono 8000 Hz') if path.suffix=='.pcm' else 'f32le stereo 44100 Hz','private_source':str(path)})
  if (source/'binary.json').exists():result['binary']=json.loads((source/'binary.json').read_text())
  if (source/'environment.json').exists():result['environment']=json.loads((source/'environment.json').read_text())
 summary[name]=result
for name in ['m7-ordinary-none','m7-ordinary-normal','m7-ordinary-smart','m7-cue-normal','m7-repeat-none','m7-skip-none','m7-short-normal']:
 log=d/(name+'-native.txt');text=log.read_text();assert 'Traceback' not in text and not re.search(r'^FAIL ',text,re.M),name
 run=Path(next(x.split(' ',1)[1] for x in text.splitlines() if x.startswith(('EVIDENCE ','Evidence: '))));target=out/'timing-sweep'/name;target.mkdir(parents=True,exist_ok=True);copytext(log,target/'native.txt')
 for filename in ['audio-correlation.json','timing-results.json','history.json','binary.json','environment.json','source-hashes.json','schema-diff.json']:
  path=run/filename
  if path.exists():copytext(path,target/filename)
 for path in run.glob('*.f32'):
  raw=path.read_bytes();dest=target/(path.name+'.xz');dest.write_bytes(lzma.compress(raw,preset=2));assert lzma.decompress(dest.read_bytes())==raw
  audio.append({'control':name,'file':str(dest.relative_to(out)),'raw_sha256':hashlib.sha256(raw).hexdigest(),'compressed_sha256':sha(dest),'raw_bytes':len(raw),'format':'f32le stereo 44100 Hz','private_source':str(path)})
 summary[name]={'passed':True,'private_run':str(run),'binary':json.loads((run/'binary.json').read_text()),'scope':'M8 timing sweep; actual binary hash and working-source hashes retained; representative final-candidate timing repeats are separately named final-timing-*'}
for filename in ['unit-native.txt','codec-native.txt','offline-native.txt','storage-native.txt','legacy-unit-native.txt','phpstan-native.txt','phpcs-native.txt','lint-native.txt','frontend-native.txt','ps-format-probe-native.txt','integration-commands.json','timing-commands.json','final-short-commands.json']:
 src=d/filename
 if src.exists():copytext(src,out/'native'/filename)
for filename in ['before-native.txt','legacy-order-after-native.txt','v2-completion-first-native.txt','outage-native.txt','outage-after-native.txt','protocol-before-native.txt','protocol-after-native.txt','protocol-extended-before-native.txt','legacy-import-before-native.txt','checkpoint-bound-before-native.txt','5d-final-native.txt']:
 src=d/filename
 if src.exists():copytext(src,out/'investigation'/filename)
unitlog=d/'legacy-unit-native.txt';unitrun=Path(next(x.split(' ',1)[1] for x in unitlog.read_text().splitlines() if x.startswith('EVIDENCE ')))
for path in unitrun.glob('codeception-*'):
 if path.is_file() and path.suffix in ['.json','.txt']:copytext(path,out/'native'/path.name)
scripts=['batch.py','final_short.py','static.py','frontend.py','collect.py']
for filename in scripts:
 if (d/filename).exists():copytext(d/filename,out/'reproduce'/filename)
write(out/'control-results.json',summary);write(out/'audio-artifacts.json',audio)
old=json.loads((r/'audit/2026-12-05/milestone-7/binary-hashes.json').read_text());binaries={}
for name,entry in old.items():
 path=Path(entry['path']);assert path.is_file(),path;assert sha(path)==entry['sha256'],('accepted binary changed',name)
 binaries[name]=entry
path=d/'engine-target/release/azuracast-engine';binaries['m8_engine']={'path':str(path),'sha256':sha(path)}
for name,path in [('corrected_encoder',c/'milestone6/broadcast-profile/runtime/usr/local/bin/ffmpeg'),('corrected_zstd',c/'milestone6/profile/runtime/usr/local/bin/zstd')]:binaries[name]={'path':str(path),'sha256':sha(path)}
write(out/'binary-hashes.json',binaries)
base='2db822bea9019675ea01cee9218706773750d9df';protected=['audit/2026-12-03','audit/2026-12-04','audit/2026-12-05/milestone-6','audit/2026-12-05/milestone-7','tests/AudioTiming','tests/Application','tests/ApplicationBroadcast','tests/ApplicationWorkflows','tests/ApplicationLifecycle','tests/Functional','tests/Unit','tests/Storage','composer.json','composer.lock','engine/Cargo.toml','engine/Cargo.lock','package.json','package-lock.json']
assert not subprocess.check_output(['git','diff',base,'--',*protected],cwd=r)
# The pre-existing CRLF-only .gitignore difference is deliberately excluded from commits and synchronization.
write(out/'source-preservation.json',{'base':base,'protected_trees_unchanged':protected,'preexisting_native_change':'tests/Broadcast/.gitignore (line-ending-only; excluded)','source_authority':'FreeBSD /repos/azuracast-bsd','production_accessed':False,'pushed':False,'lua_started':False})
env=dict(os.environ,LD_LIBRARY_PATH=str(c/'milestone6/profile/runtime/usr/local/lib'),LD_PRELOAD=str(c/'milestone6/profile/icu-data-path.so'),AZURACAST_TEST_ICU_DATA=str(next((c/'milestone6/profile/runtime/usr/local/share/icu').iterdir())),PYTHONPATH=str(c/'milestone6/profile/runtime/usr/local/lib/python3.12/site-packages'))
commands=[['uname','-r'],['uname','-m'],[str(c/'milestone6/profile/bin/php'),'-v'],[str(c/'milestone6/profile/runtime/usr/local/bin/postgres'),'--version'],[str(c/'milestone6/profile/runtime/usr/local/bin/valkey-server'),'--version'],[str(c/'milestone6/profile/runtime/usr/local/sbin/nginx'),'-v'],[str(c/'milestone6/profile/runtime/usr/local/bin/python3.12'),'--version'],['/usr/local/bin/python3.12','--version'],['/usr/local/bin/python3.12','-m','supervisor.supervisord','--version'],[str(c/'milestone6/broadcast-profile/bin/ffmpeg'),'-version'],[str(c/'milestone5d/icecast-source/icecast-2.5.0/src/icecast'),'-v'],[str(c/'milestone6/profile/runtime/usr/local/bin/zstd'),'--version'],['/usr/local/bin/rustc','-Vv'],['/usr/local/bin/cargo','-V']]
with (out/'dependency-versions.txt').open('w') as log:
 for command in commands:
  p=subprocess.run(command,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True);log.write('COMMAND '+' '.join(command)+'\n'+p.stdout+'EXIT '+str(p.returncode)+'\n\n');assert p.returncode==0,command
write(out/'lock-hashes.json',{p:sha(r/p) for p in ['composer.lock','engine/Cargo.lock','package-lock.json']})
scan=[]
for path in out.rglob('*'):
 if path.is_file() and path.suffix not in ['.xz','.gz']:
  text=path.read_text(errors='replace');found=[hashlib.sha256(x.encode()).hexdigest() for x in secrets if x in text]
  if found:scan.append({'path':str(path.relative_to(out)),'credential_fingerprints':found})
assert not scan,scan;write(out/'credential-scan.json',{'known_private_credential_count':len(secrets),'matches':scan,'scope':'selected text artifacts and source; original private manifests/configurations excluded; audio archived separately'})
write(out/'artifact-sha256.json',{str(p.relative_to(out)):sha(p) for p in out.rglob('*') if p.is_file() and p.name!='artifact-sha256.json'})
print('Collected',len(summary),'controls and',len(audio),'decoded audio files; final binary',binaries['m8_engine']['sha256'])
