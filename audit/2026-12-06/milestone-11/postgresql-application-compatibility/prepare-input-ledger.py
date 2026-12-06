from pathlib import Path
import subprocess,json,hashlib,datetime
r=Path('/repos/azuracast-bsd');c=Path.home()/'.cache/azuracast-qualification/application/milestone11'
a=r/'audit/2026-12-06/milestone-11/postgresql-application-compatibility';a.mkdir(exist_ok=False)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=r,text=True).strip()
verified=c/'runtime2-verified.wzfz4vc1';manifests=json.loads((verified/'package-manifests.json').read_text());hashes=json.loads((verified/'package-sha256.json').read_text())
base_repo=Path('/usr/local/poudriere/data/packages/freebsd151-amd64-default-m11runtime2')
assert base_repo.resolve()==base_repo
all_dir=(base_repo/'All').resolve();assert all_dir.parent.name=='.real_1796595005',all_dir
pg=manifests['postgresql18-server'];assert pg['version']=='18.7' and pg['options']['LLVM']=='off'
inputs=json.loads((r/'build/ports/m11-runtime-overlay/runtime-inputs.json').read_text())
roots=[]
for origin in inputs['origins']:
 name=origin.partition('@')[0]
 if name.startswith('databases/postgresql18-') or 'php' in name:
  found=[n for n,m in manifests.items() if m['origin']==name]
  assert len(found)==1,(name,found)
  roots+=found
selected={}
def add(name):
 if name in selected:return
 m=manifests[name];selected[name]=m
 for dep,identity in m.get('deps',{}).items():
  assert manifests[dep]['version']==identity['version'] and manifests[dep]['origin']==identity['origin']
  add(dep)
for name in roots:add(name)
archives=[]
for name,m in sorted(selected.items()):
 filename=name+'-'+m['version']+'.pkg';path=all_dir/filename
 assert sha(path)==hashes[filename],filename
 archives.append({'filename':filename,'name':name,'version':m['version'],'origin':m['origin'],'sha256':hashes[filename],'bytes':path.stat().st_size,'options':m.get('options',{}),'deps':m.get('deps',{})})
comparison=c/'pg-comparison.mmq7h8ve';result=comparison/'performance-run5/final-result.json';assert result.is_file()
references=['backend/src/Entity/PostgresMigration','backend/src/Console/Command/MigrateDbCommand.php','backend/src/Console/Command/SetupCommand.php','backend/src/Doctrine/PostgresIngest.php','backend/src/Entity/Repository/StationQueueRepository.php','backend/src/Radio/Backend/Command/FeedbackCommand.php','backend/src/Radio/Backend/Command/NativePlaybackFeedback.php','backend/src/Radio/PlaybackReporting.php','backend/src/Bootstrap/Operations.php','backend/src/Bootstrap/Bootstrap.php','backend/config/cli.php','backend/config/services.php','tests/ApplicationBroadcast/setup.php','tests/ApplicationBroadcast/broadcast.py','tests/DurableFeedback/checks.py','tests/NativeDistribution/bootstrap_core.php']
files={}
for name in references:
 path=r/name
 for p in (sorted(path.rglob('*')) if path.is_dir() else [path]):
  if p.is_file():files[str(p.relative_to(r))]={'sha256':sha(p),'lines':len(p.read_text().splitlines())}
manifest={'prepared_at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'source_revision':head,'target_jail':'azuracast-test','candidate_repository':str(base_repo),'frozen_candidate_snapshot':str(all_dir.parent),'roots':roots,'package_count':len(archives),'packages':archives,'server_manifest':pg,'comparison_evidence':{'path':str(result),'sha256':sha(result),'used_as':'Prior synthetic comparison only, not application compatibility evidence.'},'source_references':files,'installed':False,'target_tests_executed':False,'compatibility_qualified':False,'production_performance_qualified':False}
(a/'prepared-inputs.json').write_text(json.dumps(manifest,indent=2)+'\n')
(r/'build/qualification/m11-pg-application/candidate-packages.sha256').write_text(''.join(f"{p['sha256']}  {p['filename']}\n" for p in archives))
script=r/'build/qualification/m11-pg-application/preflight.sh'
checks={}
for label,args,exit_status in [('shell_syntax',['/bin/sh','-n',str(script)],0),('help',['/bin/sh',str(script),'--help'],0),('wrong_jail_denied',['/bin/sh',str(script)],1)]:
 p=subprocess.run(args,capture_output=True,text=True);assert p.returncode==exit_status
 if label=='wrong_jail_denied':assert 'Wrong target; no work performed.' in p.stderr
 checks[label]={'command':args,'exit_status':p.returncode,'stdout':p.stdout,'stderr':p.stderr}
checks['preflight_sha256']=sha(script);checks['target_tests_executed']=False
(a/'preparation-checks.json').write_text(json.dumps(checks,indent=2)+'\n')
print(json.dumps({'source_revision':head,'candidate_packages':len(archives),'roots':len(roots),'preflight_sha256':sha(script),'postgres_options':pg['options'],'candidate_snapshot':str(all_dir.parent),'target_tests_executed':False},indent=2))
