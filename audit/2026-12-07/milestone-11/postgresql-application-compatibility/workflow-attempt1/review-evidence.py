from pathlib import Path,PurePosixPath
import json,tarfile,hashlib,subprocess,shutil
r=Path('/repos/azuracast-bsd');c=Path.home()/'.cache/azuracast-qualification/application/milestone11';old=r/'audit/2026-12-06/milestone-11/postgresql-application-compatibility';a=r/'audit/2026-12-07/milestone-11/postgresql-application-compatibility';out=a/'workflow-attempt1';out.mkdir(parents=True,exist_ok=False)
archive=Path('/repos/m11-pg-app-resume.Jl3pe2Gx.tar.gz');expected='954e3c779d550bbd59369d35d4e3762561d948e098952f0265e2e858dd14d26a';assert hashlib.sha256(archive.read_bytes()).hexdigest()==expected
prefix='m11-pg-app-resume.Jl3pe2Gx';run='m11-pg-app-batch.cgyGIP6C/home/workflow.FlPPRT2W';texts={};names=set()
with tarfile.open(archive) as t:
 for m in t:
  p=PurePosixPath(m.name);assert not p.is_absolute() and '..' not in p.parts and p.parts[0] in [prefix,'m11-pg-app-batch.cgyGIP6C','backups'];assert m.isfile() or m.isdir();assert m.name not in names;names.add(m.name)
  relative=m.name[len(prefix)+1:] if m.name.startswith(prefix+'/') else ('fixture/'+m.name[len(run)+1:] if m.name.startswith(run+'/') else None)
  if relative is None or not m.isfile():continue
  if relative.startswith(('fixture/cluster/','fixture/data/','fixture/socket/','fixture/stations/','fixture/uploads/','fixture/recovery-socket/')):continue
  if '/temp/' in relative and not relative.endswith('.log'):continue
  assert m.size<10*1024*1024
  text=t.extractfile(m).read().decode();texts[relative]=text;p=out/relative;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(text)
assert 'workflow_application_phase_exit_status=255' in texts['result.txt']
assert json.loads(texts['fixture/workflow-checks.json'])=={'workflow schema setup':True}
assert 'Attempt to assign property "order" on false' in texts['fixture/application.log']
assert texts['installed-before.txt']==texts['installed-after.txt']
assert 'shutdown_exit_status=0' in texts['fixture/result.txt'] and 'post_shutdown_status=3' in texts['fixture/result.txt']
assert run+'/cluster/postmaster.pid' not in names
stage=Path(json.loads((old/'installed-phase1-attempt1/review.json').read_text())['local_precheck_fixture'])/'application'
code='''$root=$argv[1];$l=require $root.'/vendor/autoload.php';$l->addPsr4('App\\\\',$root.'/backend/src/',true);$s=new App\\Entity\\Station();$p=new App\\Entity\\StationPlaylist($s);if($p->station!==$s || $s->playlists->count()!==0){throw new RuntimeException('Unexpected association behavior');}echo json_encode(['owning_station_assigned'=>true,'inverse_collection_still_empty'=>true,'database_connected'=>false]).PHP_EOL;'''
p=subprocess.run([c.parent/'milestone6/profile/bin/php','-r',code,str(stage)],capture_output=True,text=True);assert p.returncode==0,(p.stdout,p.stderr)
v1=(r/'build/qualification/m11-pg-application/workflows.php').read_text();v2=(r/'build/qualification/m11-pg-application/workflows-v2.php').read_text();assert '->refresh($station)' in v2 and "findOneBy(['station'=>$station])" in v2
review={'archive_sha256':expected,'archive_bytes':archive.stat().st_size,'installed_inventory_unchanged':True,'workflow_schema_setup_passed':True,'failure':'Fixture reads a freshly created inverse station.playlists collection before refreshing/re-querying persisted associations. StationPlaylist constructor assigns owning station only.','local_constructor_reproduction':{'exit':p.returncode,'stdout':p.stdout,'stderr':p.stderr},'accepted_reference':'tests/ApplicationBroadcast/setup.php refreshes station after initializeConfiguration and clears/refetches station/playlist after media insertion before queue building.','fixture_v2_repair':'Refresh station; query and assert actual persisted default playlist; clear/refetch station/playlist before scheduler, following accepted fixture practice.','v1_preserved':True,'v1_php_sha256':hashlib.sha256(v1.encode()).hexdigest(),'v2_php_sha256':hashlib.sha256(v2.encode()).hexdigest(),'application_source_changed':False,'postgresql_incompatibility_demonstrated':False,'clean_shutdown':True,'postmaster_pid_absent':True,'queue_feedback_restart_recovery_tests_executed':False}
(out/'review.json').write_text(json.dumps(review,indent=2)+'\n')
(out/'REVIEW.md').write_text('''# Installed workflow attempt1 — 7 December2026

Evidence SHA-256:954e3c779d550bbd59369d35d4e3762561d948e098952f0265e2e858dd14d26a. Installation inventory is unchanged. Current-schema application setup passed. The fixture then failed before scheduler/concurrency/feedback checks while assigning order on false from station.playlists->first(). Its private PostgreSQL server shut down successfully, subsequent status is3 and no PID file remains. Earlier fresh/upgrade qualification remains valid.

The new fixture had not refreshed the newly initialized station's inverse playlist collection. Source StationPlaylist::__construct assigns the owning station but does not append to that in-memory inverse collection. A no-database native constructor reproduction confirms this behavior. The accepted ApplicationBroadcast setup refreshes station and later clears/refetches entities before queue building. This is a fixture association-state error, not demonstrated PostgreSQL or application behavior failure.

V2 retains the original fixture/driver files and all assertions, refreshes the station, queries and explicitly asserts the persisted default playlist, then clears/refetches station/playlist before invoking the scheduler. No new playlist is fabricated to bypass initialization. Original application code, package profile, earlier evidence and baseline controls are unchanged. The new installed v2 execution remains pending; syntax/guard/protocol checks pass. No concurrency, feedback, restart or checkpoint recovery result is claimed from attempt1.
'''.replace('attempt1','attempt 1').replace('December2026','December 2026').replace('SHA-256:954','SHA-256: 954').replace('is3','is 3'))
shutil.copyfile(c/'prepare-pg-workflow-v2.py',a/'workflow-batch-v2/prepare-batch.py')
print(json.dumps(review,indent=2))
