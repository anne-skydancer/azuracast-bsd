from pathlib import Path
import json,shutil,gzip,re,subprocess,hashlib,datetime,os
r=Path('/repos/azuracast-bsd');c=Path.home()/'.cache/azuracast-qualification/application';d=c/'milestone6';out=r/'audit/2026-12-05/milestone-6';out.mkdir(parents=True,exist_ok=True)
def cp(src,dest):
 if not src.is_file():return
 dest.parent.mkdir(parents=True,exist_ok=True)
 if src.stat().st_size>1000000 and src.suffix in ['.json','.jsonl','.txt','.log']:
  with gzip.GzipFile(filename=str(dest)+'.gz',mode='wb',mtime=0) as f:f.write(src.read_bytes())
 else:shutil.copyfile(src,dest)
def runpath(log):
 m=re.search(r'(?:EVIDENCE|Evidence:)\s+([^\n]+)',(d/log).read_text());assert m,log;return Path(m[1].strip())
results=json.loads((d/'control-results.json').read_text());assert len(results)==8 and all(x['exit']==0 for x in results[:-1]);assert results[-1]['name']=='readiness' and results[-1]['exit']==1
summary={'final_implementation_revision':subprocess.check_output(['git','rev-parse','HEAD'],cwd=r,text=True).strip(),'consolidated_controls':results,'readiness_initial_failure':'Private profile prefix exceeded AF_UNIX limit; retained failure, short-private-socket wrapper re-runs unchanged assertions.','controls':{},'extended_endurance_started':False,'backend_rewrite_started':False}
secret_values=set()
def secrets(run):
 file=run/'fixture-private.json'
 if file.exists():
  x=json.loads(file.read_text())
  for key in ['admin']:
   if isinstance(x.get(key),str):secret_values.add(x[key])
  for key in ['a','b','c']:
   if isinstance(x.get(key),dict) and isinstance(x[key].get('key'),str):secret_values.add(x[key]['key'])
  for val in x.get('security',{}).values():
   if isinstance(val,str) and (':' in val or len(val)>32):secret_values.add(val)
for name in ['m4','5b','5c-sequential','5c-shuffle','5c-random','5d']:
 run=runpath(name+'-native.txt');secrets(run);dest=out/'controls'/name;dest.mkdir(parents=True,exist_ok=True)
 for file in ['environment.json','source-hashes.json','binary.json','results.json','resources.json','listener-results.json','matrix-results.json','workflow-results.json','targeted-results.json','late-replay-results.json','correlation.json','lifecycle-results.json','lifecycle-snapshots.json','gateway-events.jsonl','http-events.jsonl','schema-diff.json']:
  cp(run/file,dest/file)
 for glob in ['*-arrival.json','*-decoder-restarts.json']:
  for file in run.glob(glob):cp(file,dest/file.name)
 integrity=[];ff=d/'broadcast-profile/bin/ffmpeg'
 for pcm in sorted(run.glob('*.pcm')):
  raw=pcm.read_bytes()
  if name=='m4':
   target=dest/(pcm.name+'.gz')
   with gzip.GzipFile(filename=str(target),mode='wb',mtime=0) as f:f.write(raw)
   assert gzip.decompress(target.read_bytes())==raw;fmt='f32le';bytes_sample=4
  else:
   target=dest/(pcm.stem+'-decoded.flac');subprocess.run([ff,'-v','error','-y','-f','s16le','-ar','8000','-ac','1','-i',pcm,'-c:a','flac',target],check=True);decoded=subprocess.check_output([ff,'-v','error','-i',target,'-f','s16le','-ar','8000','-ac','1','pipe:1']);assert decoded==raw;fmt='s16le';bytes_sample=2
  integrity.append({'file':target.name,'sample_rate':8000,'channels':1,'original_format':fmt,'samples':len(raw)//bytes_sample,'pcm_sha256':hashlib.sha256(raw).hexdigest(),'archive_sha256':hashlib.sha256(target.read_bytes()).hexdigest(),'lossless_round_trip_verified':True})
 (dest/'audio-integrity.json').write_text(json.dumps(integrity,indent=2)+'\n')
 checks={}
 if name=='m4':
  x=json.loads((run/'results.json').read_text());assert len(x)==16 and all(z['status']=='passed' for z in x);checks['assertions']=len(x)
 if name.startswith('5c-'):
  m=json.loads((run/'matrix-results.json').read_text());w=json.loads((run/'workflow-results.json').read_text());assert all(v['passed'] for v in m['checks']) and all(v['passed'] for v in w.values());checks.update(matrix=len(m['checks']),workflow=len(w))
 if name=='5d':
  x=json.loads((run/'lifecycle-results.json').read_text());assert len(x)==67 and all(v['passed'] for v in x.values());checks['assertions']=len(x)
 cp(d/(name+'-native.txt'),dest/'native.txt');summary['controls'][name]={'private_run':run.name,'passed':True,'counts':checks,'decoded_audio_archives':len(integrity)}
for label,log in [('security-before','extended-before-native.txt'),('security-after','security-final-native.txt'),('api-key-regression','api-key-regression-native.txt'),('unit','unit-native.txt'),('readiness-initial-path-failure','readiness-native.txt'),('readiness-final','readiness-short-sockets-native.txt')]:
 run=runpath(log);secrets(run);dest=out/label
 for file in ['environment.json','schema-diff.json','baseline-schema.json','http-results.json','security-results.json','direct-security-results.json','codeception-results.json','application-health.log']:
  cp(run/file,dest/file)
 for file in run.glob('codeception-*.txt'):cp(file,dest/file.name)
 cp(d/log,dest/'native.txt')
 if label=='security-after':
  checks=json.loads((run/'security-results.json').read_text());assert len(checks)==61 and all(x['passed'] for x in checks.values());summary['focused_security_checks']=len(checks)
 if label=='readiness-initial-path-failure':cp(run/'supervisor-console.log',dest/'supervisor-console.log')
for file in ['advisory-snapshot.json','control-results.json','controls-native.txt','external-results.json','external-native.txt','external-witness.json','private-control-adaptation.json','dependency-profile-hashes.json','profile-replay.txt','lint-native.txt','phpcs-native.txt','phpstan-native.txt','storage-native.txt']:
 cp(d/file,out/file)
for file in ['zstd-build.txt','zstd-tests-build.txt','zstd-native-tests.txt','python-backport-results.json','poplib.py.patch','imaplib.py.patch','poplib-fix.diff','imaplib-fix.diff','pkg-audit-native.txt','pkg-audit-record.json','vuln.xml.xz','ffmpeg-linkage.txt']:
 cp(d/'dependencies'/file,out/'dependencies'/file)
# Retain the exact source/provision/adaptation commands without distributing a runtime/cache tree.
for file in ['control_profile.py','controls.py','static.py','audit_deps.py','ledger.py','operations_ledger.py']:
 cp(d/file,out/'reproduce'/file)
for file in ['summary.json']:
 (out/file).write_text(json.dumps(summary,indent=2)+'\n')
# Guard against publishing fixture credentials. Audit plaintext and gzip diagnostics; never write the secrets themselves.
violations=[]
for p in out.rglob('*'):
 if not p.is_file():continue
 data=p.read_bytes()
 if p.suffix=='.gz':data=gzip.decompress(data)
 for value in secret_values:
  if value.encode() in data:violations.append(str(p.relative_to(out)))
assert not violations,violations
(out/'credential-scan.json').write_text(json.dumps({'fixture_secrets_checked':len(secret_values),'matching_artifacts':violations,'private_fixtures_published':False},indent=2)+'\n')
print('COLLECTED',len(list(out.rglob('*'))),'entries,',summary['focused_security_checks'],'security checks')
