"""Archive closed native runs, retain listener bytes, redact qualification credentials."""
from pathlib import Path
import subprocess,json,re,hashlib,lzma,os
r=Path('/repos/azuracast-bsd');c=Path.home()/'.cache/azuracast-qualification/application';d=c/'milestone9';out=r/'audit/2026-12-05/milestone-9';out.mkdir(exist_ok=True)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(v,indent=2)+'\n')
secrets=set()
def learn(v,k=''):
 if isinstance(v,dict):
  for key,value in v.items():learn(value,key)
 elif isinstance(v,list):
  for x in v:learn(x,k)
 elif isinstance(v,str) and len(v)>=12 and any(x in k.lower() for x in ['password','token','key','admin','secret']):secrets.add(v)
for path in (c/'milestone6/profile').glob('*-runs/*/fixture-private.json'):learn(json.loads(path.read_text()))
def redact(s):
 for value in secrets:s=s.replace(value,'[private qualification credential redacted]')
 return re.sub(r'("(?:password|source_pw|admin_pw|adapter_api_key)"\s*:\s*")[^"\n]*(")',r'\1[redacted]\2',s,flags=re.I)
def copy(src,dest):dest.parent.mkdir(parents=True,exist_ok=True);dest.write_text(redact(src.read_text()))
controls={};audio=[]
logs=['protocol-qualified','5b','5c-sequential','5c-shuffle','5c-random','m4','readiness','5d','final-protocol','final-recovery','final-outage','final-timing-normal','final-timing-short','catalogue-sealed','remote-broadcast-final','mount-recovery','legacy-unit-final']
for name in logs:
 log=d/(name+'-native.txt');text=log.read_text();assert 'Traceback' not in text and not re.search(r'^FAIL ',text,re.M),name
 target=out/'controls'/name;target.mkdir(parents=True,exist_ok=True);copy(log,target/'native.txt')
 line=next((x for x in text.splitlines() if x.startswith(('EVIDENCE ','Evidence: '))),None)
 result={'passed':True,'pass_lines':sum(x.startswith('PASS ') for x in text.splitlines()),'qualification_log':str(log)}
 if line:
  source=Path(line.split(' ',1)[1]);assert source.is_relative_to(c),source;result['private_run']=str(source)
  for p in source.iterdir():
   if not p.is_file():continue
   if p.suffix in ['.json','.jsonl'] and p.name not in ['fixture-private.json','environment-private.json','application-classmap.json','autoload.json']:copy(p,target/p.name)
   elif p.name=='fixture-private.json':copy(p,target/'fixture-redacted.json')
   elif p.name.startswith('codeception-') and p.suffix=='.txt':copy(p,target/p.name)
   elif p.suffix in ['.pcm','.f32']:
    dest=target/(p.name+'.xz');raw=p.read_bytes();dest.write_bytes(lzma.compress(raw,preset=2));assert lzma.decompress(dest.read_bytes())==raw
    audio.append({'control':name,'file':str(dest.relative_to(out)),'raw_bytes':len(raw),'raw_sha256':hashlib.sha256(raw).hexdigest(),'compressed_sha256':sha(dest),'format':'f32le mono 8000 Hz' if name=='m4' else 's16le mono 8000 Hz' if p.suffix=='.pcm' else 'f32le stereo 44100 Hz','private_source':str(p)})
  if (source/'source-hashes.json').exists():
   old=json.loads((source/'source-hashes.json').read_text());result['source_differences_from_current']={p:{'run':h,'current':sha(r/p)} for p,h in old.items() if (r/p).exists() and p.startswith(('backend/','engine/')) and sha(r/p)!=h}
  if (source/'binary.json').exists():result['binary']=json.loads((source/'binary.json').read_text())
 controls[name]=result
for p in d.iterdir():
 if p.is_file() and p.suffix in ['.txt','.json']:
  copy(p,out/'native'/p.name)
for p in (d/'offline').glob('*.json'):copy(p,out/'native/offline'/p.name)
for p in (d/'baseline').glob('*.json'):copy(p,out/'native/baseline'/p.name)
for p in d.glob('*.py'):
 if p.name in ['collect.py','batch.py','final_short.py','final_storage.py','focused.py','static.py','frontend.py','versions.py']:copy(p,out/'reproduce'/p.name)
# Preserve the original partial/timed-out mount run as investigation, never as a final pass.
partial=d/'mount-broadcast-native.txt'
if partial.exists():
 line=next(x for x in partial.read_text().splitlines() if x.startswith('EVIDENCE '));source=Path(line.split(' ',1)[1]);target=out/'investigation/initial-mount-cycle'
 for p in source.glob('*.json'):
  if p.name not in ['fixture-private.json','environment-private.json','application-classmap.json','autoload.json']:copy(p,target/p.name)
 copy(partial,target/'native.txt')
 for p in source.glob('*.pcm'):
  raw=p.read_bytes();dest=target/(p.name+'.xz');dest.write_bytes(lzma.compress(raw,preset=2));assert lzma.decompress(dest.read_bytes())==raw
  audio.append({'control':'initial-mount-cycle-partial','scope':'startup/remount phases passed; final recovery wait timed out; superseded by focused complete cycle','file':str(dest.relative_to(out)),'raw_bytes':len(raw),'raw_sha256':hashlib.sha256(raw).hexdigest(),'compressed_sha256':sha(dest),'format':'s16le mono 8000 Hz','private_source':str(p)})

write(out/'control-results.json',controls);write(out/'audio-artifacts.json',audio)
binaries=json.loads((r/'audit/2026-12-05/milestone-8/binary-hashes.json').read_text())
for name,entry in binaries.items():assert sha(Path(entry['path']))==entry['sha256'],('accepted binary changed',name)
p=d/'engine-target/release/azuracast-engine';binaries['m9_engine']={'path':str(p),'sha256':sha(p)};write(out/'binary-hashes.json',binaries)
protected=['audit/2026-12-03','audit/2026-12-04','audit/2026-12-05/milestone-6','audit/2026-12-05/milestone-7','audit/2026-12-05/milestone-8','tests/AudioTiming','tests/DurableFeedback','tests/Application','tests/ApplicationBroadcast','tests/ApplicationWorkflows','tests/ApplicationLifecycle','tests/Functional','tests/Unit','tests/Storage','composer.json','composer.lock','engine/Cargo.toml','engine/Cargo.lock','package.json','package-lock.json']
base=subprocess.check_output(['git','rev-parse','be0dbeb03'],cwd=r,text=True).strip();assert not subprocess.check_output(['git','diff',base,'--',*protected],cwd=r)
write(out/'source-preservation.json',{'base':base,'protected_trees_unchanged':protected,'preexisting_native_change':'tests/Broadcast/.gitignore, line-ending-only, excluded from commits and synchronization','source_authority':'FreeBSD /repos/azuracast-bsd','production_accessed':False,'pushed':False,'lua_started':False})
paths=subprocess.check_output(['git','diff',base,'--name-only','--','backend','engine/src','frontend','tests/NativeStorage'],cwd=r,text=True).splitlines()+subprocess.check_output(['git','ls-files','--others','--exclude-standard','--','backend','tests/NativeStorage'],cwd=r,text=True).splitlines()
write(out/'qualified-source-hashes.json',{p:sha(r/p) for p in sorted(set(paths))})
write(out/'lock-hashes.json',{p:sha(r/p) for p in ['composer.lock','engine/Cargo.lock','package-lock.json']})
scan=[]
for p in out.rglob('*'):
 if p.is_file() and p.suffix not in ['.xz','.gz']:
  value=p.read_text(errors='replace');found=[hashlib.sha256(x.encode()).hexdigest() for x in secrets if x in value]
  if found:scan.append({'path':str(p.relative_to(out)),'credential_fingerprints':found})
assert not scan,scan;write(out/'credential-scan.json',{'known_private_credential_count':len(secrets),'matches':scan,'scope':'selected text artifacts; private raw configs/manifests excluded; decoded audio archived separately'})
write(out/'artifact-sha256.json',{str(p.relative_to(out)):sha(p) for p in out.rglob('*') if p.is_file() and p.name!='artifact-sha256.json'})
print('Collected',len(controls),'controls and',len(audio),'decoded listener files; engine',binaries['m9_engine']['sha256'])
