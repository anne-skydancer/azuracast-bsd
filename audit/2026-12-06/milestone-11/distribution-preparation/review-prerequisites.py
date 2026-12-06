from pathlib import Path,PurePosixPath
import hashlib,json,tarfile,datetime,subprocess
r=Path('/repos/azuracast-bsd');archive=Path('/repos/m11-prerequisites-evidence.tar.gz');a=r/'audit/2026-12-06/milestone-11/installed-cli';dest=a/'evidence-review-v2';assert not dest.exists();dest.mkdir()
inventory=json.loads((r/'build/qualification/m11-installed-cli/package-closure.json').read_text());expected={p['filename']:p['sha256'] for p in inventory['packages']}
prefixes=['m11-cli-qualification.TEuPCAjS','m11-cli-qualification.pRf216SX'];host='azuracast-test-m11-host.jfIbSpA4';texts={};packages={};headers={};static_sha=None
digest=hashlib.sha256(archive.read_bytes()).hexdigest()
assert digest=='5c813507b309c0c7cb1abe2f5a19a7ca592f6fd7b7520b0d55724e44369386aa'
with tarfile.open(archive,'r:gz') as tf:
 for member in tf.getmembers():
  name=member.name;path=PurePosixPath(name)
  assert not path.is_absolute() and '..' not in path.parts and (member.isdir() or member.isfile()),name
  assert name not in headers,name
  assert path.parts[0] in prefixes or name==host,name
  headers[name]={'size':member.size,'mode':oct(member.mode),'uid':member.uid,'gid':member.gid,'type':'directory' if member.isdir() else 'file'}
  if member.isdir():continue
  stream=tf.extractfile(member)
  if '/packages/' in name:
   filename=path.name;assert filename in expected and filename not in packages,name
   h=hashlib.sha256()
   while data:=stream.read(1024*1024):h.update(data)
   packages[filename]=h.hexdigest();continue
  if name.endswith('/pkg-static'):
   h=hashlib.sha256()
   while data:=stream.read(1024*1024):h.update(data)
   static_sha=h.hexdigest();continue
  assert member.size<1024*1024,name
  text=stream.read().decode('utf-8');texts[name]=text
  target=dest/'original-text-records'/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_text(text)
assert packages==expected
assert static_sha==inventory['pkg_static_sha256']
p=prefixes[1];pre=prefixes[0];checks={}
checks['both_batches_report_exit_zero']=all(texts[n+'/result.txt'].strip()=='exit_status=0' for n in prefixes)
checks['preflight_scope_is_prerequisites_only']='PREFLIGHT_ONLY' in texts[pre+'/scope.txt']
checks['installation_scope_is_prerequisites_only']='DEPENDENCY_PREREQUISITES_ONLY' in texts[p+'/scope.txt']
checks['before_package_inventory_empty']=texts[p+'/packages-before.txt']==''
rows=[tuple(row.split('|')) for row in texts[p+'/packages-after.txt'].splitlines()]
checks['installed_exact_26_identities']=len(rows)==26 and set(rows)=={(i['name'],i['version'],i['origin']) for i in inventory['packages']}
checks['both_archive_ledgers_match']=all(texts[n+'/verified-archives.sha256']==(r/'build/qualification/m11-installed-cli/packages.sha256').read_text() for n in prefixes)
checks['all_26_staged_archives_hash_match']=packages==expected
checks['package_manager_binary_hash_matches']=static_sha==inventory['pkg_static_sha256']
checks['package_manager_version_matches']=texts[p+'/package-manager-version.txt'].strip()=='2.9.4'
def stable_processes(text):
 return [row.split() for row in text.splitlines()[1:] if row.split() and row.split()[-1]!='ps']
checks['nonmeasurement_processes_unchanged']=stable_processes(texts[p+'/processes-before.txt'])==stable_processes(texts[p+'/processes-after.txt'])
checks['before_after_command_records_identical']=texts[p+'/commands-before.txt']==texts[p+'/commands-after.txt']
checks['config_disables_rc_service_handling']='HANDLE_RC_SCRIPTS: false;' in texts[p+'/pkg.conf']
checks['config_disables_repository_autoupdate']='REPO_AUTOUPDATE: false;' in texts[p+'/pkg.conf']
checks['recorded_file_modes_private']=all(v['uid']==0 and (int(v['mode'],8)&0o077)==0 for k,v in headers.items())
report={'reviewed_at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'archive_path':str(archive),'archive_sha256':digest,'archive_bytes':archive.stat().st_size,'read_method':'Inspected regular members in memory; copied only bounded text records. No privileged extraction, execution of archived code, package installation or change to original evidence permissions.','checks':checks,'initial_comparison_correction':'Review v1 compared raw process records byte-for-byte. The only difference was the expected measuring ps process PID (59241 then67570), not an application process or package-induced daemon. V2 compares every non-ps PID/UID/command exactly and retains the original records. No accepted regression assertion was changed.','archive_member_metadata':headers,'staged_archive_sha256':packages,'scope':'Dependency prerequisite package installation evidence only; not complete application/CLI/native-service qualification.','original_locations':{'preflight':'/root/'+pre,'installation':'/root/'+p,'host':'/root/'+host},'limitations':['pkg check result is represented by the batch final status; individual quiet check exit statuses are not separately logged.','Original root evidence and target-jail state were not accessed directly by the engineer.','Process snapshots do not establish continuous absence of transient processes between snapshots. Three syslogd processes were already present before installation and are unchanged; no unrelated service repair is performed.','The VNET jail jls ip4.addr field is empty; interface address10.8.0.101 remains administrator-reported until a later interface observation.','No complete main application package, actual CLI bootstrap, service startup, TLS, reboot or application SFTP workflow is qualified by this packet.']}
(dest/'review.json').write_text(json.dumps(report,indent=2)+'\n')
assert all(checks.values()),checks
print(json.dumps({'archive_sha256':digest,'checks':checks},indent=2))
for name in [host,p+'/jail-mount-table.txt',p+'/commands-before.txt',p+'/commands-after.txt',p+'/run.log']:
 print('\nRECORD',name);print(texts[name][-8500:])
