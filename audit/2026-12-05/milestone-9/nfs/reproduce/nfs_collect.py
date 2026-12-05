"""Append scoped NFS evidence without overwriting earlier native controls."""
from pathlib import Path
import json,hashlib,lzma,re,subprocess,difflib
r=Path('/repos/azuracast-bsd');d=Path.home()/'.cache/azuracast-qualification/application/milestone9';o=r/'audit/2026-12-05/milestone-9/nfs';secrets=set()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(v,indent=2)+'\n')
def learn(v,k=''):
 if isinstance(v,dict):
  for key,value in v.items():learn(value,key)
 elif isinstance(v,list):
  for x in v:learn(x,k)
 elif isinstance(v,str) and len(v)>=12 and any(x in k.lower() for x in ['password','token','key','admin','secret']):secrets.add(v)
runs={}
for label,filename in [('preflight','nfs-native.txt'),('recovery','nfs-recovery-native.txt')]:
 log=d/filename;source=Path(next(x.split(' ',1)[1] for x in log.read_text().splitlines() if x.startswith('EVIDENCE ')));runs[label]=(log,source);learn(json.loads((source/'fixture-private.json').read_text()))
def redact(text):
 for value in secrets:text=text.replace(value,'[private qualification credential redacted]')
 return re.sub(r'("(?:password|source_pw|admin_pw|adapter_api_key)"\s*:\s*")[^"\n]*(")',r'\1[redacted]\2',text,flags=re.I)
def copy(src,dest):dest.parent.mkdir(parents=True,exist_ok=True);dest.write_text(redact(src.read_text()))
summary={};audio=[]
for label,(log,source) in runs.items():
 target=o/label;target.mkdir(exist_ok=True);copy(log,target/'native.txt')
 if label=='recovery':
  assert 'Traceback' not in log.read_text() and not re.search(r'^FAIL ',log.read_text(),re.M)
  results=json.loads((source/'nfs-results.json').read_text());assert all(x['passed'] for x in results.values()) and len(results)==18
  assert json.loads((d/'nfs-phase.json').read_text())['mounted'] is True
 else:results=json.loads((source/'nfs-results.json').read_text())
 for p in source.iterdir():
  if not p.is_file():continue
  if p.suffix in ['.json','.jsonl'] and p.name not in ['fixture-private.json','application-classmap.json','environment-private.json','autoload.json']:copy(p,target/p.name)
  elif p.name=='fixture-private.json':copy(p,target/'fixture-redacted.json')
  elif p.name in ['executed-nfs.py','nfs-killed-copy.txt','nfs-complete-copy.txt']:copy(p,target/p.name)
  elif p.suffix=='.pcm':
   raw=p.read_bytes();dest=target/(p.name+'.xz');dest.write_bytes(lzma.compress(raw,preset=2));assert lzma.decompress(dest.read_bytes())==raw
   audio.append({'file':str(dest.relative_to(o)),'format':'s16le mono 8000 Hz','raw_bytes':len(raw),'raw_sha256':hashlib.sha256(raw).hexdigest(),'compressed_sha256':sha(dest)})
 summary[label]={'private_run':str(source),'passed_checks':sum(x['passed'] for x in results.values()),'disposition':'complete recovery qualification' if label=='recovery' else 'preflight/copy/catalogue checks passed; startup attempt stopped by test-only PermissionError on inaccessible underlay; not a complete broadcasting pass','binary':json.loads((source/'binary.json').read_text())}
 if label=='recovery':
  hashes=json.loads((source/'source-hashes.json').read_text());core={p:h for p,h in hashes.items() if p.startswith(('backend/','engine/src/','frontend/'))};mismatch={p:{'run':h,'current':sha(r/p)} for p,h in core.items() if (r/p).exists() and sha(r/p)!=h};assert not mismatch,mismatch
  assert sha(source/'executed-nfs.py')==hashes['tests/NativeStorage/nfs.py']
  current=r/'tests/NativeStorage/nfs.py';diff=''.join(difflib.unified_diff((source/'executed-nfs.py').read_text().splitlines(True),current.read_text().splitlines(True),fromfile='executed-nfs.py',tofile='committed-nfs.py'));(target/'harness-advisory-correction.diff').write_text(diff)
  summary[label]['core_files_verified_unchanged']=len(core);summary[label]['harness_difference']='Only advisory remount string drops rejected nfsv4acls option; executed snapshot retained; assertions unchanged.'
  f=json.loads((source/'fixture-private.json').read_text());history=json.loads((source/'nfs-history.json').read_text());allowed={f[x]['station_id']:{m['media_id'] for m in f[x]['media']} for x in ['a','b']}
  assert all(h['media_id'] in allowed[h['station_id']] for h in history)
  completed=[h for h in history if h['engine_playback']['kind']=='completed'];assert completed and all(h['engine_playback']['position_frames']==352800 for h in completed)
  write(target/'history-ownership-frame-check.json',{'all_history_media_owned_by_correct_station':True,'history_rows':len(history),'completed_rows':len(completed),'completed_position_frames':352800,'sample_rate':44100,'seconds':8,'source':'actual PostgreSQL history, qualified emitted-frame contract; no acoustic duration inferred from HLS'})
write(o/'results.json',summary);write(o/'audio-artifacts.json',audio);copy(d/'nfs-recognition.json',o/'recognition.json');copy(d/'nfs-phase.json',o/'final-phase.json')
assert summary['recovery']['binary']['sha256']==json.loads((r/'audit/2026-12-05/milestone-9/binary-hashes.json').read_text())['m9_engine']['sha256']
write(o/'qualified-harness-hashes.json',{str(p.relative_to(r)):sha(p) for p in (r/'tests/NativeStorage').iterdir() if p.is_file()})
write(o/'credential-scan.json',{'known_private_credential_count':len(secrets),'matches':[str(p.relative_to(o)) for p in o.rglob('*') if p.is_file() and p.suffix!='.xz' and any(v in p.read_text(errors='replace') for v in secrets)]});assert json.loads((o/'credential-scan.json').read_text())['matches']==[]
write(o/'artifact-sha256.json',{str(p.relative_to(o)):sha(p) for p in o.rglob('*') if p.is_file() and p.name!='artifact-sha256.json'})
print('NFS evidence:',summary['recovery']['passed_checks'],'checks,',len(audio),'decoded captures')
