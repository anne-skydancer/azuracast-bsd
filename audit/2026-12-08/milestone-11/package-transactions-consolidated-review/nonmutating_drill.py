"""Read-only native guard drill. No root/package/service/network or filesystem mutation."""
import ast,copy,hashlib,json,os,stat,tarfile
from pathlib import Path
from types import SimpleNamespace
if os.geteuid()==0:raise SystemExit('Run the nonmutating drill only as the ordinary build account')
r=Path(__file__).resolve().parent
source=(r/'host-template.py.in').read_text();tree=ast.parse(source)
functions={'immutable','protected_directory','check_reference_directory','verify_failed_attempt'}
ns={'stat':stat,'Path':Path}
exec(compile(ast.Module(body=[x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name in functions],type_ignores=[]),'host-guards','exec'),ns)
priors=next(ast.literal_eval(x.value) for x in tree.body if isinstance(x,ast.Assign) and any(isinstance(v,ast.Name) and v.id=='PRIOR_ATTEMPTS' for v in x.targets))
checks={};observations={}
for path in ['/usr/local/bin/python3.12','/usr/local/sbin/pkg','/usr/local/bin/zstd','/usr/bin/bsdtar']:
 p=Path(path);ns['immutable'](p);v=p.lstat()
 observations[path]={'type':stat.filemode(v.st_mode),'full_mode':oct(stat.S_IMODE(v.st_mode)),'uid':v.st_uid,'gid':v.st_gid,'nlink':v.st_nlink,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
checks['actual_four_regular_build_tools_pass_the_real_immutable_guard']=True
try:ns['immutable'](Path('/usr/bin/tar'));denied=False
except RuntimeError:denied=True
assert denied and os.readlink('/usr/bin/tar')=='bsdtar'
checks['actual_tar_symlink_remains_rejected_by_generic_guard']=True
for path in ['/root','/var/db']:
 ns['protected_directory'](Path(path));v=Path(path).lstat();observations[path]={'type':stat.filemode(v.st_mode),'full_mode':oct(stat.S_IMODE(v.st_mode)),'uid':v.st_uid}
fd=os.open('/var/tmp',os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
try:
 container=os.fstat(fd);ns['check_reference_directory'](3,container)
 leaf=os.stat('m11-installed-build.QrVYxRYC',dir_fd=fd,follow_symlinks=False);ns['check_reference_directory'](4,leaf)
 observations['reference_container']={'type':stat.filemode(container.st_mode),'full_mode':oct(stat.S_IMODE(container.st_mode)),'uid':container.st_uid,'sticky':bool(container.st_mode&stat.S_ISVTX)}
 observations['reference_private_leaf']={'type':stat.filemode(leaf.st_mode),'full_mode':oct(stat.S_IMODE(leaf.st_mode)),'uid':leaf.st_uid,'contents_opened':False}
finally:os.close(fd)
checks['actual_container_and_private_leaf_pass_using_kernel_mode_bits_and_dirfd_stat']=True
for mode in [0o777,0o1777]:ns['check_reference_directory'](3,SimpleNamespace(st_mode=stat.S_IFDIR|mode,st_uid=0))
for index,mode,uid,kind in [(3,0o2777,0,stat.S_IFDIR),(3,0o777,1001,stat.S_IFDIR),(3,0o777,0,stat.S_IFLNK),(4,0o755,0,stat.S_IFDIR),(2,0o777,0,stat.S_IFDIR)]:
 try:ns['check_reference_directory'](index,SimpleNamespace(st_mode=kind|mode,st_uid=uid));denied=False
 except RuntimeError:denied=True
 assert denied
checks['0777_and_01777_allowed_only_fixed_container_unsafe_identity_leaf_or_ancestors_denied']=True
for prior in priors:
 nonce=prior['root'].rsplit('.',1)[1]
 published=Path('/repos')/('m11-package-transactions-'+nonce+'-evidence.tar.gz')
 with tarfile.open(published) as t:
  m=t.getmember('result.json');assert m.isfile() and m.uid==m.gid==0 and m.mode==0o600
  data=t.extractfile(m).read()
 assert hashlib.sha256(data).hexdigest()==prior['result_sha256']
 value=json.loads(data);ns['verify_failed_attempt'](value,prior)
 for key,changed in [('phases',{'construct':{'exit':0}}),('package_hashes',{}),('application_stop_requested',True),('completed_variants',['base']),('phase','install'),('root_evidence','/root/other'),('status','passed')]:
  bad=copy.deepcopy(value);bad[key]=changed
  try:ns['verify_failed_attempt'](bad,prior);denied=False
  except RuntimeError:denied=True
  assert denied
 observations['prior-'+nonce]={'published_root_curated_result_sha256':prior['result_sha256'],'exact_failed_no_build_no_stop_state':'passed','root_private_original_read':False}
checks['both_actual_prior_failure_records_and_all_state_denial_cases_pass']=True
assert len(priors)==2 and "marker=Path('/root/m11-corrected-package-transactions-third.once')" in source
assert 'os.unlink(' not in source and 'os.remove(' not in source
checks['distinct_third_marker_both_old_markers_preserved_no_automatic_reset']=True
assert '--schema-only -Fc --no-password' in source and '-d azuracast -Fc --no-password' in source
assert source.index("run('database-backup-endpoint-preflight'")<source.index("  status['application_stop_requested']=True")
checks['backup_endpoint_preflight_precedes_quiesce_and_both_dumps_noninteractive']=True
snapshot=(r/'transaction_snapshot.php').read_text();transaction=(r/'transaction_slice.py').read_text()
assert "'database_size_bytes'" in snapshot and "'schema_sha256'" in snapshot
assert "snapshot(a.variant + '-preservation')" in transaction and "'initial-preservation-snapshot.json'" in source
assert "(a.variant + '-listener-database.json')" in transaction
checks['snapshot_database_size_schema_and_listener_history_output_interfaces_match']=True
print(json.dumps({'status':'passed','uid':os.geteuid(),'host_template_sha256':hashlib.sha256(source.encode()).hexdigest(),'checks':checks,'actual_readonly_observations':observations,
 'private_not_directly_verified':['old reference packages/archive beneath root0700 leaf','root-private launcher/marker/result contents','current application env/TLS/SFTP key contents and database snapshot'],
 'required_future_root_checks':['both original root-private chain hashes and marker contents','old reference inode/filehash copy','actual current protected application fingerprints','actual backup endpoint before stop','actual construction/backups/transactions/readiness/audio/history'],
 'mutations':False,'root_or_package_or_service_execution':False},indent=2))
