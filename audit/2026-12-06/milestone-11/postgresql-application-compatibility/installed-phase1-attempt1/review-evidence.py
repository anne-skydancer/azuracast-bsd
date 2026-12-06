from pathlib import Path,PurePosixPath
import json,tarfile,hashlib,subprocess,tempfile,shutil
r=Path('/repos/azuracast-bsd');c=Path.home()/'.cache/azuracast-qualification/application/milestone11';a=r/'audit/2026-12-06/milestone-11/postgresql-application-compatibility';out=a/'installed-phase1-attempt1';out.mkdir(exist_ok=False)
archive=Path('/repos/m11-pg-app-phase1-evidence.tar.gz');expected='a995887ff83c37c19c142ee64713e9a92cce07d40833b6a757fb8bd622e76e98';assert hashlib.sha256(archive.read_bytes()).hexdigest()==expected
prefix='m11-pg-app-batch.cgyGIP6C';run='home/run.ZcqSZNkz';texts={};names=set()
wanted=['result.txt','application-driver.log','installed-before.txt','installed-after.txt','installed-options.txt','installation.log','precheck.log','php-version.txt','php-modules.txt','php-ini.txt','postgres-version.txt','postgres-libraries.txt','processes-before.txt','processes-after.txt','processes-final.txt',*[run+'/'+n for n in ['result.txt','initdb.log','startup.log','server.log','shutdown.log','create-role.log','fresh/application.log','cluster/postmaster.opts','cluster/postgresql.conf','cluster/pg_hba.conf']]]
with tarfile.open(archive) as t:
 for m in t:
  p=PurePosixPath(m.name);assert not p.is_absolute() and '..' not in p.parts and p.parts[0]==prefix
  assert m.isfile() or m.isdir(),m.name;assert m.name not in names;names.add(m.name)
  name=m.name.partition('/')[2]
  if name in wanted:
   assert m.isfile() and m.size<10*1024*1024
   text=t.extractfile(m).read().decode();texts[name]=text;target=out/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_text(text)
assert 'initial_application_phase_exit_status=255' in texts['result.txt']
assert 'test_exit_status=255' in texts[run+'/result.txt'] and 'shutdown_exit_status=0' in texts[run+'/result.txt'] and 'post_shutdown_status=3' in texts[run+'/result.txt']
assert prefix+'/'+run+'/cluster/postmaster.pid' not in names
assert 'application/plugins' in texts[run+'/fresh/application.log'] and 'DirectoryNotFoundException' in texts[run+'/fresh/application.log']
bundle=json.loads((a/'installed-batch-v1.json').read_text());stage=Path(bundle['archive']).parent/'m11-pg-app-batch-v1';before=(stage/'expected-before.identity').read_text();after=(stage/'expected-after.identity').read_text();assert texts['installed-before.txt']==before and texts['installed-after.txt']==after
fixture=Path(tempfile.mkdtemp(prefix='pg-startup-layout.',dir=c));application=fixture/'application';shutil.copytree(stage/'application',application)
tool=c.parent/'milestone6/profile/bin/php';precheck=c/'pg-startup-precheck.php';results={}
for name in ['before','after']:
 if name=='after':
  (application/'plugins').mkdir();keep=subprocess.check_output(['git','show','2e531489a26d:plugins/.gitkeep'],cwd=r);assert keep==b'';(application/'plugins/.gitkeep').write_bytes(keep)
 work=fixture/name;work.mkdir()
 p=subprocess.run([tool,precheck,application,work],capture_output=True,text=True);results[name]={'exit':p.returncode,'stdout':p.stdout,'stderr':p.stderr}
 if name=='before':assert p.returncode!=0 and 'DirectoryNotFoundException' in p.stdout+p.stderr
 else:assert p.returncode==0,(p.stdout,p.stderr)
result={'archive_sha256':expected,'archive_bytes':archive.stat().st_size,'installation_inventory_matches_expected_union':True,'installed_package_count':len(after.splitlines()),'php':'8.5.13_1','postgresql':'18.7, LLVM-disabled candidate','private_cluster_initialized':True,'normal_installed_paths':True,'root_result':texts['result.txt'],'fixture_result':texts[run+'/result.txt'],'clean_shutdown':True,'postmaster_pid_absent':True,'application_database_assertions_executed':False,'cause':'Qualification source export omitted plugins/.gitkeep, so the required empty plugins directory was absent. Application container startup failed before database assertions.','source_export_omission_not_postgresql_defect':True,'layout_reproduction':results,'local_precheck_fixture':str(fixture),'existing_packages_reinstall_required':False,'production_or_infrastructure_changes':False}
(out/'review.json').write_text(json.dumps(result,indent=2)+'\n');shutil.copyfile(precheck,out/'startup-precheck.php')
print(json.dumps(result,indent=2))
