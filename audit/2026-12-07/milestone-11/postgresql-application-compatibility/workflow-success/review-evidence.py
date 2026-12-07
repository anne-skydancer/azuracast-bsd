from pathlib import Path,PurePosixPath
import json,tarfile,hashlib,subprocess,re,shutil,datetime
r=Path('/repos/azuracast-bsd');c=Path.home()/'.cache/azuracast-qualification/application/milestone11';old=r/'audit/2026-12-06/milestone-11/postgresql-application-compatibility';a=r/'audit/2026-12-07/milestone-11/postgresql-application-compatibility';out=a/'workflow-success';out.mkdir(parents=True,exist_ok=False)
archive=Path('/repos/m11-pg-app-resume.z998ymht.tar.gz');expected='7a5a5e1a0a9f79c3e98195255eedcff9a3632acddecc469cdb0c1b0ab611afcc';assert hashlib.sha256(archive.read_bytes()).hexdigest()==expected
prefix='m11-pg-app-resume.z998ymht';run='m11-pg-app-batch.cgyGIP6C/home/workflow.UyzYhYXt';texts={};names=set();barriers={}
with tarfile.open(archive) as t:
 for m in t:
  p=PurePosixPath(m.name);assert not p.is_absolute() and '..' not in p.parts and p.parts[0] in [prefix,'m11-pg-app-batch.cgyGIP6C','backups'];assert m.isfile() or m.isdir();assert m.name not in names;names.add(m.name)
  relative=m.name[len(prefix)+1:] if m.name.startswith(prefix+'/') else ('fixture/'+m.name[len(run)+1:] if m.name.startswith(run+'/') else None)
  if relative is None or not m.isfile():continue
  if relative.startswith(('fixture/cluster/','fixture/recovered-cluster/','fixture/data/','fixture/socket/','fixture/recovery-socket/','fixture/stations/','fixture/uploads/')):continue
  if relative.startswith(('fixture/ready-','fixture/go-')):
   barriers[relative]={'mtime':m.mtime,'bytes':m.size};continue
  if not (relative.endswith(('.json','.log','.txt','.sha256')) or relative=='pkg.conf'):continue
  if '/temp' in relative and not relative.endswith('.log'):continue
  assert m.size<10*1024*1024
  text=t.extractfile(m).read().decode();texts[relative]=text;p=out/relative;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(text)
assert 'workflow_application_phase_exit_status=0' in texts['result.txt']
assert 'workflow_exit_status=0' in texts['fixture/result.txt'] and 'shutdown_exit_status=0' in texts['fixture/result.txt'] and 'post_shutdown_status=3' in texts['fixture/result.txt']
assert run+'/cluster/postmaster.pid' not in names and run+'/recovered-cluster/postmaster.pid' not in names
assert texts['installed-before.txt']==texts['installed-after.txt']
workflow=json.loads(texts['fixture/workflow-checks.json']);restart=json.loads(texts['fixture/restart-checks.json']);recovery=json.loads(texts['fixture/recovery-checks.json'])
assert len(workflow)==23 and len(restart)==1 and len(recovery)==6
assert all(workflow.values()) and all(restart.values()) and all(recovery.values())
assert json.loads(texts['fixture/recovery-schema-diff.json'])==[]
assert json.loads(texts['fixture/probe-ready.json'])=={'ready':True} and json.loads(texts['fixture/probe-recovered.json'])=={'ready':True}
assert all('Dependency or application operation failed' in texts['fixture/'+p] for p in ['probe-wrong-role.json','probe-incomplete-schema.json','probe-offline.json'])
before=texts['fixture/checkpoint-before.sha256'];after=texts['fixture/checkpoint-after.sha256'];assert before==after and len(before.splitlines())>100
for line in before.splitlines():assert re.match(r'^[a-f0-9]{64} ',line),line
assert 'PASS original failed checkpoint files preserved byte-for-byte' in texts['fixture/checkpoint-preservation.txt']
assert 'backups/pre_migration_db.sql' not in names
snapshot=json.loads(texts['fixture/before-restart.json']);fixtures=json.loads(texts['fixture/fixtures.json'])
jobs={k:json.loads(v) for k,v in texts.items() if k.startswith('fixture/job-') and k.endswith('.json')}
workers={k:json.loads(v) for k,v in texts.items() if k.startswith('fixture/worker-') and k.endswith('.json')}
assert len(jobs)==len(workers)==17
assert sum(bool(v.get('denied')) for v in workers.values())==3
assert all(v.get('accepted') or v.get('denied') for v in workers.values())
diagnostics={k:[line for line in texts[k].splitlines() if re.search(r'\b(ERROR|FATAL|PANIC):',line)] for k in ['fixture/server.log','fixture/recovery-server.log']}
assert all('m11_nonexistent_role' in line or 'relation "station" does not exist' in line for lines in diagnostics.values() for line in lines),diagnostics
subprocess.run(['git','diff','--exit-code','2e531489a26d','HEAD','--','backend','composer.json','composer.lock','engine'],cwd=r,check=True,stdout=subprocess.DEVNULL)
qualified='c7bec16e28f66343c6db4795e8a70e1d64e60f6a'
source_files=['build/qualification/m11-pg-application/administrator-workflows-v2.sh','build/qualification/m11-pg-application/run-workflows-v2.sh','build/qualification/m11-pg-application/workflows-v2.php']
source_hashes={}
for name in source_files:
 current=(r/name).read_bytes();assert current==subprocess.check_output(['git','show',qualified+':'+name],cwd=r);source_hashes[name]=hashlib.sha256(current).hexdigest()
previous=json.loads((a/'workflow-batch-v2/inputs-and-checks.json').read_text());assert source_hashes[source_files[0]]==previous['sha256']
runtime=json.loads((old/'prepared-inputs.json').read_text());package_versions={p['name']:p['version'] for p in runtime['packages']}
composer=json.loads((r/'composer.lock').read_text());composer_versions={p['name']:p['version'] for p in composer['packages'] if p['name'] in ['doctrine/dbal','doctrine/orm','doctrine/migrations']}
result={'reviewed_at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'archive':str(archive),'sha256':expected,'bytes':archive.stat().st_size,'qualified_revision':qualified,'application_source_revision':'2e531489a26d04d0ecad334f8b2b9f1d07d918e7','source_hashes':source_hashes,'package_versions':package_versions,'composer_versions':composer_versions,'workflow_assertions':workflow,'restart_assertions':restart,'recovery_assertions':recovery,'all_workflow_groups_passed':True,'php_workers':len(workers),'nextsong_workers':sum(j['action']=='next' for j in jobs.values()),'feedback_workers':sum(j['action']=='feedback' for j in jobs.values()),'denied_worker_cases':sum(bool(v.get('denied')) for v in workers.values()),'barrier_files':barriers,'queue_rows':len(snapshot['queue']),'history_rows':len(snapshot['history']),'receipt_rows':len(snapshot['receipts']),'station_ids':{k:v['station'] for k,v in fixtures.items()},'original_checkpoint_files_hash_verified':len(before.splitlines()),'original_checkpoint_preserved':True,'clean_shutdown':True,'main_and_recovery_pid_files_absent':True,'controlled_server_diagnostics':diagnostics,'installed_inventory_unchanged':True,'candidate_compatible_with_tested_profile':True,'runtime2_promoted_to_baseline':False,'complete_native_bootstrap_qualified':False,'production_performance_qualified':False,'security_acceptance_inferred':False}
(out/'review.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({k:v for k,v in result.items() if k not in ['package_versions','workflow_assertions','restart_assertions','recovery_assertions','barrier_files','source_hashes']},indent=2))
