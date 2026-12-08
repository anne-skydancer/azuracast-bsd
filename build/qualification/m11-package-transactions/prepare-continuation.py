"""Freeze a small review-only continuation; no builds, packages, services or root actions."""
import hashlib,json,subprocess,tarfile,tempfile
from pathlib import Path
repo=Path(__file__).resolve().parents[3];src=Path(__file__).parent
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def git(*args):return subprocess.check_output(['git',*args],cwd=repo)
qual=git('rev-parse','HEAD').decode().strip()
cache=Path.home()/'.cache/azuracast-qualification/application/milestone11'
out=Path(tempfile.mkdtemp(prefix='package-transactions-continuation-review.',dir=cache));payload=out/'payload';payload.mkdir()
copy={name:src/name for name in ['transaction_slice.py','transaction_snapshot.php','snapshot_reader.php','snapshot_failure.php','snapshot_failure.py','verify-runtime.sh','verify_app_payload.py','runtime-order.tsv','protected_files.php','accepted-protected-state.json']}
copy.update({'license-snapshot.awk':repo/'build/qualification/m11-installed/license-snapshot.awk',
 'installed_slice.php':repo/'tests/NativeDistribution/installed_slice.php',
 'storage_configuration.php':repo/'build/qualification/m11-installed/diagnostics/storage_configuration.php',
 'expected-storage.json':repo/'build/qualification/m11-installed/diagnostics/expected-storage.json'})
bindings={}
for name,path in copy.items():
 data=path.read_bytes();relative=path.relative_to(repo).as_posix()
 if data!=git('show',qual+':'+relative):raise RuntimeError('Uncommitted qualifier: '+relative)
 (payload/name).write_bytes(data);bindings[relative]=hashlib.sha256(data).hexdigest()
(payload/'install-order.tsv').write_bytes((payload/'runtime-order.tsv').read_bytes())
third_path=src/'third-result.json';third=json.loads(third_path.read_text())
if sha(third_path)!='a76454a4b02740f349c91782b0993ec139a1bb3ff86001d515371101b2b78a84':raise RuntimeError('Third result bytes differ')
(payload/'candidate-packages.json').write_text(json.dumps(third['package_hashes'],indent=2)+'\n')
(payload/'corrected-pair-comparison.json').write_text(json.dumps(third['actual_pair_comparison'],indent=2)+'\n')
archives={}
for line in (src/'runtime-order.tsv').read_text().splitlines():
 name,version,filename,h=line.split('\t');archives[filename]={'relative':'packages/'+filename,'sha256':h}
for item in third['package_hashes'].values():archives[item['filename']]={'relative':'packages/'+item['filename'],'sha256':item['sha256']}
archives['app-reference.pkg']={'relative':'app-reference.pkg','sha256':'9e4d371033f2b8c934f9f57b78d9a6d45dbf6a526002eeae1f5c06ec20e30fa9'}
assert len(archives)==113
(payload/'reuse-archives.json').write_text(json.dumps(archives,indent=2)+'\n')
provenance={'runtime_source_revision':'31616223bdb5602f47707e071496674cac176d2e','packaging_revision':'23cb9b08d25b979279d1b47776ad3a8818676c89','qualification_revision':qual,'source_files':bindings,'exact_existing_packages':third['package_hashes'],'actual_pair_comparison':third['actual_pair_comparison'],'construction_required':False,'reuse_source':'/var/db/m11-transactions-inputs.VRh8kKAC'}
(payload/'bundle-source.json').write_text(json.dumps(provenance,indent=2)+'\n')
ledger={p.name:sha(p) for p in sorted(payload.iterdir())}
(payload/'bundle-files.json').write_text(json.dumps(ledger,indent=2)+'\n')
bundle=out/'continuation.tar.gz'
with tarfile.open(bundle,'w:gz') as archive:
 for p in sorted(payload.iterdir()):archive.add(p,arcname=p.name,recursive=False)
bundle.chmod(0o400)
host=(src/'continuation-host-template.py.in').read_text()
for token,value in {'__BUNDLE__':repr('/jails/build-bsd'+str(bundle)),'__BUNDLE_SHA__':repr(sha(bundle)),'__QUALIFICATION__':repr(qual),'__BUNDLE_BYTES__':str(bundle.stat().st_size),'__ALLOWED__':repr(sorted([*ledger,'bundle-files.json'])),'__JAIL_FILES__':repr(sorted([*copy,'install-order.tsv']))}.items():host=host.replace(token,value)
compile(host,'host.py','exec');(out/'host.py').write_text(host)
manifest='/jails/build-bsd'+str(bundle)+'\n'+sha(bundle)+'\n'+sha(out/'host.py')+'\n'
(out/'release.manifest').write_text(manifest)
(out/'approval.NOT_ENABLED').write_text(hashlib.sha256(manifest.encode()).hexdigest()+'\n')
record={'native_review_directory':str(out),'bundle':str(bundle),'host_bundle':'/jails/build-bsd'+str(bundle),'bundle_sha256':sha(bundle),'bundle_bytes':bundle.stat().st_size,'host_sha256':sha(out/'host.py'),'manifest_sha256':sha(out/'release.manifest'),'qualification_revision':qual,'runtime_revision':provenance['runtime_source_revision'],'packaging_revision':provenance['packaging_revision'],'executable_and_data_sha256':ledger,'reused_archives':archives,'package_hashes':third['package_hashes'],'activation':False,'execution_authorized':False,'construction':False,'installation':False,'restart':False,'preserves_three_consumed_markers':True,'new_one_attempt_marker':'/root/m11-corrected-package-transactions-continuation.once','third_result_sha256':sha(third_path),'final_future_variant':'corrected-base','requires_new_explicit_approval':True}
(out/'RELEASE-HASHES.json').write_text(json.dumps(record,indent=2)+'\n')
print(json.dumps({k:v for k,v in record.items() if k not in ['executable_and_data_sha256','reused_archives','package_hashes']},indent=2))
