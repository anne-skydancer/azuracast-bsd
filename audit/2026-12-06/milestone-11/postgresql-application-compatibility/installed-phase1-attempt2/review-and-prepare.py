from pathlib import Path,PurePosixPath
import json,tarfile,hashlib,subprocess,shutil
r=Path('/repos/azuracast-bsd');c=Path.home()/'.cache/azuracast-qualification/application/milestone11';a=r/'audit/2026-12-06/milestone-11/postgresql-application-compatibility';b=r/'build/qualification/m11-pg-application';out=a/'installed-phase1-attempt2';out.mkdir(exist_ok=False)
archive=Path('/repos/m11-pg-app-resume.mSgdPkgj.tar.gz');expected='726799f9efb748e29a777b8893983df4da0faa90a1791b7cd23b9b1e03f795ab';assert hashlib.sha256(archive.read_bytes()).hexdigest()==expected
prefix='m11-pg-app-resume.mSgdPkgj';run='m11-pg-app-batch.cgyGIP6C/home/run.Jr2fQsjj';texts={};names=set()
with tarfile.open(archive) as t:
 for m in t:
  p=PurePosixPath(m.name);assert not p.is_absolute() and '..' not in p.parts and p.parts[0] in [prefix,'m11-pg-app-batch.cgyGIP6C'];assert m.isfile() or m.isdir();assert m.name not in names;names.add(m.name)
  relative=m.name[len(prefix)+1:] if m.name.startswith(prefix+'/') else ('fixture/'+m.name[len(run)+1:] if m.name.startswith(run+'/') else None)
  if relative is None or not m.isfile():continue
  if relative.startswith(('fixture/cluster/','fixture/data/','fixture/socket/')):continue
  if '/temp/' in relative and not relative.endswith(('php_errors.log','app-2026-12-06.log')):continue
  if relative.endswith(('database.sql','invalid-restore.sql')):continue
  assert m.size<10*1024*1024
  text=t.extractfile(m).read().decode();texts[relative]=text;p=out/relative;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(text)
fresh=json.loads(texts['fixture/fresh/checks.json']);upgrade=json.loads(texts['fixture/upgrade/checks.json']);catalog=json.loads(texts['fixture/fresh/catalog.json'])
assert len(fresh)==20 and all(fresh.values()),fresh
assert [k for k,v in upgrade.items() if not v]==['command azuracast:setup:migrate []']
assert 'cwd "/var/azuracast/backups" does not exist' in texts['fixture/upgrade/application.log']
assert 'shutdown_exit_status=0' in texts['fixture/result.txt'] and 'post_shutdown_status=3' in texts['fixture/result.txt']
assert run+'/cluster/postmaster.pid' not in names
assert texts['installed-before.txt']==texts['installed-after.txt']
review={'archive_sha256':expected,'archive_bytes':archive.stat().st_size,'installed_inventory_unchanged':True,'fresh_distinct_assertion_labels':len(fresh),'fresh_all_passed':True,'fresh_catalog':{k:len(v) if isinstance(v,list) else v for k,v in catalog.items()},'upgrade_failed_assertions':[k for k,v in upgrade.items() if not v],'upgrade_cause':'Existing AbstractDatabaseCommand::saveOrRestoreDatabase uses StorageLocation::DEFAULT_BACKUPS_PATH /var/azuracast/backups as cwd. Disposable fixture did not prepare that directory.','installer_preparation_source':'freebsd/integrated/05-local-storage.sh already prepares backups for an installation.','jit_available':False,'native_bootstrap_path_relocation_not_qualified':True,'clean_shutdown':True,'postmaster_pid_absent':True,'postgresql_incompatibility_demonstrated':False,'next_scope':'Prepare only the existing standard backup directory for the disposable fixture, then rerun the unchanged upgrade assertions with the same installed packages. Do not rerun the passing fresh branch.'}
(out/'review.json').write_text(json.dumps(review,indent=2)+'\n')
# A versioned runner narrows selection only; every PHP assertion remains unchanged.
old=(b/'run-installed.sh').read_text();assert old.count('for mode in fresh upgrade; do')==1
driver=old.replace('for mode in fresh upgrade; do','for mode in upgrade; do');(b/'run-upgrade-installed.sh').write_text(driver)
helper=(b/'resume-layout.sh').read_text();assert 'backup_owned' not in helper
helper=helper.replace("Administrator-only reviewed plugins layout repair and installed test resume.","Administrator-only standard backup prerequisite and installed upgrade-only resume.")
helper=helper.replace('umask 077','backup_owned=no\numask 077',1)
helper=helper.replace('if tar -czf "$work.tar.gz" -C /var/tmp "${work##*/}" m11-pg-app-batch.cgyGIP6C/home; then', '''if [ "$backup_owned" = yes ]; then
  set -- -C /var/tmp "${work##*/}" m11-pg-app-batch.cgyGIP6C/home -C /var/azuracast backups
 else
  set -- -C /var/tmp "${work##*/}" m11-pg-app-batch.cgyGIP6C/home
 fi
 if tar -czf "$work.tar.gz" "$@"; then''')
needle='ps -axo pid,uid,comm >"$work/processes-before.txt"'
addition=(c/'pg-backup-prerequisite.txt').read_text()+'''\n# Keep original runner and assertions intact; use a fixed upgrade-only selection.
if [ -e "$inputs/run-upgrade-installed.sh" ] || [ -L "$inputs/run-upgrade-installed.sh" ]; then
 [ -f "$inputs/run-upgrade-installed.sh" ] && [ ! -L "$inputs/run-upgrade-installed.sh" ] && [ "$(sha256 -q "$inputs/run-upgrade-installed.sh")" = DRIVER_SHA ] || die 'Unexpected existing upgrade runner.'
else
 install -o root -g wheel -m 0644 /dev/null "$inputs/run-upgrade-installed.sh"
 cat >"$inputs/run-upgrade-installed.sh" <<'UPGRADE_DRIVER'
'''+driver+'''UPGRADE_DRIVER
fi
[ "$(sha256 -q "$inputs/run-upgrade-installed.sh")" = DRIVER_SHA ] || die 'Upgrade runner hash mismatch.'
'''
addition=addition.replace('DRIVER_SHA',hashlib.sha256(driver.encode()).hexdigest());assert helper.count(needle)==1;helper=helper.replace(needle,addition+'\n'+needle)
# Change only the selected invocation in the root wrapper, not its original-runner hash check.
helper=helper.replace('"$M11_INPUTS/run-installed.sh" "$M11_INPUTS" "$M11_HOME"','"$M11_INPUTS/run-upgrade-installed.sh" "$M11_INPUTS" "$M11_HOME"')
helper=helper.replace('initial_application_phase_exit_status=%s','upgrade_application_phase_exit_status=%s')
target=b/'resume-backup-directory.sh';target.write_text(helper)
checks={}
for path in [target,b/'run-upgrade-installed.sh']:
 p=subprocess.run(['/bin/sh','-n',str(path)],capture_output=True,text=True);assert p.returncode==0;checks[path.name]={'syntax_exit':0}
p=subprocess.run(['/bin/sh',str(target),'run'],capture_output=True,text=True);assert p.returncode==1 and 'Administrator execution is required.' in p.stderr;checks['unprivileged_denied']=True
result={'resume_script':str(target),'sha256':hashlib.sha256(target.read_bytes()).hexdigest(),'upgrade_runner_sha256':hashlib.sha256(driver.encode()).hexdigest(),'checks':checks,'original_php_assertions_unchanged':True,'original_runner_unchanged':True,'fresh_branch_not_repeated':True,'packages_not_reinstalled':True,'administrator_changes':'Create /var/azuracast only if absent, root-owned0755; create empty /var/azuracast/backups only if absent, m11pgqual-owned0700. Existing unexpected state aborts without recursive chown, deletion or restore. Run upgrade-only with a new private cluster.','standard_backup_path_relocation':'Current application uses a fixed migration backup path despite test AZURACAST_DATA_DIR; native installed path/configuration/recovery integration remains a separate M11 gate.'}
(out/'resume-preparation.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({'review':review,'resume':result},indent=2))
