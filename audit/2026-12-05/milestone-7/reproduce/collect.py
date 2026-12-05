from pathlib import Path
import json,shutil,gzip,re,subprocess,hashlib,datetime,os,lzma,tomllib
r=Path('/repos/azuracast-bsd');c=Path.home()/'.cache/azuracast-qualification/application';d=c/'milestone7';out=r/'audit/2026-12-05/milestone-7';out.mkdir(parents=True,exist_ok=True)
implementation=(d/'implementation-revision.txt').read_text().strip();subprocess.run(['git','merge-base','--is-ancestor',implementation,'HEAD'],cwd=r,check=True)
secrets=set();summary={'implementation_revision':implementation,'base_revision':'a46da64c1839a2d7bdaacfeffc47aeb6b89cd48c','qualified_engine_sha256':hashlib.sha256((d/'engine-target/release/azuracast-engine').read_bytes()).hexdigest(),'qualification_at':'FreeBSD authoritative unprivileged private profile','runs':{},'extended_endurance_performed':False,'m8_started':False,'production_changes':False,'git_push':False}
def cp(src,dest):
 if not src.is_file():return
 dest.parent.mkdir(parents=True,exist_ok=True);data=src.read_bytes()
 if len(data)>1000000 and src.suffix in ['.json','.jsonl','.log','.txt','.patch']:
  with gzip.GzipFile(filename=str(dest)+'.gz',mode='wb',mtime=0) as f:f.write(data)
 else:dest.write_bytes(data)
def runpath(log):
 match=re.search(r'(?:EVIDENCE|Evidence:)\s+([^\n]+)',(d/log).read_text());assert match,log;return Path(match[1].strip())
def secret_values(run):
 p=run/'fixture-private.json'
 if p.exists():
  f=json.loads(p.read_text())
  def walk(obj):
   if isinstance(obj,dict):
    for key,value in obj.items():
     if key in ['key','admin','password','source_password','admin_password'] and isinstance(value,str) and len(value)>12:secrets.add(value)
     else:walk(value)
   elif isinstance(obj,list):
    for value in obj:walk(value)
  walk(f)
focus={'gapless':'application-none-native.txt','normal':'application-normal-final-native.txt','smart':'application-smart-final-native.txt','cue':'application-cue-after-native.txt','repeat':'application-repeat-final-native.txt','skip':'application-skip-final-native.txt','short':'application-short-bracket-native.txt'}
# Re-analyse retained PCM with the final occurrence-aware analyzer, without another broadcast.
for name,log in focus.items():
 run=runpath(log);secret_values(run);subprocess.run(['python3.12',str(r/'tests/AudioTiming/analyze.py'),str(run)],cwd=r,check=True,stdout=subprocess.DEVNULL)
 dest=out/'audio'/name
 for filename in ['audio-correlation.json','timing-results.json','timeline-snapshots.json','history.json','shutdown-history.json','schema-diff.json','binary.json','environment.json','source-hashes.json','working-source.patch','http-events.jsonl','gateway-events.jsonl']:
  cp(run/filename,dest/filename)
 cp(d/log,dest/'native.txt');audio=[]
 # Preserve actual decoded listener PCM for distinct cue, skip and short-track cases.
 if name in ['cue','skip','short']:
  for filename in ['pipeline.f32','icecast.f32','hls.f32']:
   data=(run/filename).read_bytes();archive=lzma.compress(data,preset=3);assert lzma.decompress(archive)==data;(dest/(filename+'.xz')).write_bytes(archive);audio.append({'file':filename+'.xz','format':'f32le','sample_rate':44100,'channels':2,'frames':len(data)//8,'pcm_sha256':hashlib.sha256(data).hexdigest(),'archive_sha256':hashlib.sha256(archive).hexdigest(),'lossless_round_trip_verified':True})
  (dest/'audio-integrity.json').write_text(json.dumps(audio,indent=2)+'\n')
 summary['runs'][name]={'native_log':log,'private_run':run.name,'source_and_binary_records':'audio/'+name,'audio_analysis_passed':True,'listener_archives':len(audio)}
controls={'m4-final':'m4-final-native.txt','m4-independent-baseline':'baseline-m4-native.txt','timeline-5b':'timeline-5b-qualified-native.txt','timeline-5c-sequential':'timeline-5c-sequential-qualified-native.txt','timeline-5c-shuffle':'timeline-5c-shuffle-native.txt','timeline-5c-random':'timeline-5c-random-native.txt','legacy-5b':'legacy-5b-native.txt','legacy-5c-sequential':'legacy-5c-sequential-native.txt','legacy-5c-shuffle':'legacy-5c-shuffle-native.txt','legacy-5c-random':'legacy-5c-random-native.txt','5d':'5d-repeat-native.txt','readiness':'readiness-final-native.txt','unit':'php-unit-native.txt'}
for name,log in controls.items():
 run=runpath(log);secret_values(run);dest=out/'controls'/name
 for filename in ['environment.json','source-hashes.json','binary.json','results.json','listener-results.json','matrix-results.json','workflow-results.json','targeted-results.json','late-replay-results.json','correlation.json','request-and-schedule-audio.json','lifecycle-results.json','lifecycle-snapshots.json','gateway-events.jsonl','http-events.jsonl','schema-diff.json','http-results.json','codeception-results.json']:
  cp(run/filename,dest/filename)
 for file in run.glob('codeception-*.txt'):cp(file,dest/file.name)
 cp(d/log,dest/'native.txt')
 if name in ['m4-final','m4-independent-baseline']:
  checks=json.loads((run/'results.json').read_text());assert len(checks)==16 and all(x['status']=='passed' for x in checks)
 if name=='5d':
  checks=json.loads((run/'lifecycle-results.json').read_text());assert len(checks)==67 and all(x['passed'] for x in checks.values())
 if name.startswith('timeline-5c') or name.startswith('legacy-5c'):
  checks=json.loads((run/'matrix-results.json').read_text());assert len(checks['checks'])==58 and all(x['passed'] for x in checks['checks'])
  checks=json.loads((run/'workflow-results.json').read_text());assert len(checks)==38 and all(x['passed'] for x in checks.values())
 summary['runs'][name]={'private_run':run.name,'record_directory':'controls/'+name,'passed':True}
for filename in ['unit-native.txt','codec-native.txt','offline-native.txt','build-native.txt','frontend-native.txt','frontend-driver.txt','frontend-package-hashes.json','storage-native.txt','lint-native.txt','phpcs-native.txt','phpstan-native.txt','qualified-source-hashes.json','control-results.json','legacy-control-results.json','timeline-control-results.json','final-mode-results.json','non-json-responses.jsonl']:
 cp(d/filename,out/'native'/filename)
cp(d/'offline/results.json',out/'offline-results.json')
# Preserve demonstrated failures and distinguish them from protocol-oracle and fixture failures.
for filename in ['before-native.txt','live-fade-before.txt','application-cue-native.txt','application-short-before-native.txt','5b-native.txt','5c-sequential-native.txt','5c-shuffle-native.txt','5c-random-native.txt','5d-native.txt','application-repeat-native.txt','application-short-passed-native.txt','application-short-ready-native.txt','timeline-5b-final-native.txt']:
 cp(d/filename,out/'investigation'/filename)
# Existing corrected native dependencies are reused unchanged; only test-only frontend tooling is new.
rt=c/'milestone6/profile/runtime/usr/local';env=dict(os.environ,PYTHONPATH=str(rt/'lib/python3.12/site-packages'),LD_LIBRARY_PATH=str(rt/'lib')+':'+str(rt/'lib/compat'))
cmds=[['uname','-r'],['uname','-m'],[c/'milestone6/profile/bin/php','-v'],[rt/'bin/postgres','--version'],[rt/'sbin/nginx','-v'],[rt/'bin/valkey-server','--version'],[rt/'bin/python3.12','--version'],[rt/'bin/python3.12','-m','supervisor.supervisord','--version'],[c/'milestone6/broadcast-profile/bin/ffmpeg','-version'],[c/'milestone5d/icecast-source/icecast-2.5.0/src/icecast','-v'],[rt/'bin/zstd','--version'],['/usr/local/bin/rustc','-Vv'],['/usr/local/bin/cargo','-V']]
with (out/'dependency-versions.txt').open('w') as log:
 for cmd in cmds:
  x=subprocess.run(cmd,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True);log.write('COMMAND '+' '.join(map(str,cmd))+'\n'+x.stdout+'EXIT '+str(x.returncode)+'\n\n');assert x.returncode==0,cmd
versions={}
for name,p in {'m7_engine':d/'engine-target/release/azuracast-engine','m4_engine':r/'engine/target/release/azuracast-engine','m5d_engine':c/'milestone5d/engine-target/release/azuracast-engine','m5e_legacy_control_engine':c/'milestone5e/engine-target/release/azuracast-engine','icecast':c/'milestone5d/icecast-source/icecast-2.5.0/src/icecast','php':rt/'bin/php','postgres':rt/'bin/postgres','python':rt/'bin/python3.12','valkey':rt/'bin/valkey-server','nginx':rt/'sbin/nginx','ffmpeg':c/'milestone6/broadcast-profile/runtime/usr/local/bin/ffmpeg'}.items():versions[name]={'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
old=json.loads((r/'audit/2026-12-05/milestone-6/binary-hashes.json').read_text())
for key,item in old.items():assert hashlib.sha256(Path(item['path']).read_bytes()).hexdigest()==item['sha256'],key
(out/'binary-hashes.json').write_text(json.dumps(versions,indent=2)+'\n')
lock=tomllib.loads((r/'engine/Cargo.lock').read_text());(out/'audio-library-versions.json').write_text(json.dumps({x['name']:x['version'] for x in lock['package'] if x['name'] in ['symphonia','rubato','ebur128','tokio','reqwest','serde','serde_json','hound']},indent=2)+'\n')
protected=['audit/2026-12-03','audit/2026-12-04','audit/2026-12-05/milestone-6','tests/Application','tests/ApplicationBroadcast','tests/ApplicationWorkflows','tests/ApplicationLifecycle','tests/Functional','tests/Unit','tests/Storage','composer.json','composer.lock','engine/Cargo.toml','engine/Cargo.lock','package.json','package-lock.json']
assert not subprocess.check_output(['git','diff','a46da64c1',implementation,'--',*protected],cwd=r,text=True)
assert not subprocess.check_output(['git','diff','--ignore-space-at-eol','a46da64c1','--','tests/Broadcast'],cwd=r,text=True)
accepted=['2024cbdb7','21f0b5d9b','7fa44c479','7f10194d4','da81d7d89','b9761c231','e1b0db8bf','86eeb884a','ba70559c4','1d481dbaf','3ca4577cd','782dccee0','7489eaa63','a46da64c1']
for sha in accepted:subprocess.run(['git','merge-base','--is-ancestor',sha,implementation],cwd=r,check=True)
(out/'source-preservation.json').write_text(json.dumps({'implementation_revision':implementation,'accepted_ancestors':accepted,'unchanged_protected_paths':protected,'preexisting_dirty_path':'tests/Broadcast/.gitignore','accepted_native_binaries_match_m6_manifest':True,'git_push':False},indent=2)+'\n')
(out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
for filename in ['controls.py','legacy.py','workflow_controls.py','static.py','frontend.py','final_modes.py','collect.py']:
 cp(d/filename,out/'reproduce'/filename)
# Scan published text and lossless text archives for private fixture credentials.
violations=[]
for p in out.rglob('*'):
 if not p.is_file():continue
 data=p.read_bytes()
 if p.suffix=='.gz':data=gzip.decompress(data)
 for secret in secrets:
  if secret.encode() in data:violations.append(str(p.relative_to(out)))
assert not violations,violations
(out/'credential-scan.json').write_text(json.dumps({'fixture_secrets_checked':len(secrets),'matching_artifacts':violations,'private_fixtures_published':False},indent=2)+'\n')
print('COLLECTED',len(list(out.rglob('*'))),'entries, original baseline binaries preserved')
