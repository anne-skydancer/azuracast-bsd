"""Freeze verified reuse inputs ONLY after the real bounded diagnostic arrives."""
import hashlib
import io
import json
from pathlib import Path
import shutil
import tarfile

base = Path('/home/anne/.cache/azuracast-qualification/application/milestone11')
old = base / 'stereo-package-upgrade-20261208'
diagnostic = Path('/repos/radio-package-diagnostic-hVB5nlWr.json')
report = json.loads(diagnostic.read_text())
assert report['nonce'] == 'hVB5nlWr'
lines = [line for log in report['logs'] for line in log.get('diagnostics', [])]
assert 'ValueError: Unexpected device or sparse archive metadata' in lines, 'Actual error differs; do not assume the sparse-input cause'
archives = {}
for name in ('azuracast-bsd','azuracast-engine'):
    matches = [item for item in report['constructed_archives'] if item.get('present') and item['metadata']['name'] == name]
    assert len(matches) == 1
    item = matches[0]
    assert item['uid'] == item['gid'] == 0
    archives[name] = {key:item[key] for key in ('path','sha256','bytes')}
    archives[name]['version'] = item['metadata']['version']
assert next(item for item in report['constructed_archives'] if item.get('present') and item['metadata']['name']=='azuracast-engine')['scripts_field_present'] is False
original = old / 'package-inputs-v2.tar.gz'
assert hashlib.sha256(original.read_bytes()).hexdigest() == '4bd5678b11e39c68e97c6eb0e43efc81b962f63376ef70017257c7174f7cfa49'
root = base / 'radio-reuse-component-hVB5nlWr'
root.mkdir(mode=0o700, exist_ok=False)
frozen = root / 'inputs'
frozen.mkdir()
with tarfile.open(original) as tar:
    for member in tar:
        assert member.isfile() and not Path(member.name).is_absolute() and '..' not in Path(member.name).parts
        dest = frozen / member.name
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(tar.extractfile(member).read())
fixed = base / 'package-hook-diagnosis-hVB5nlWr/package_archive.py'
assert hashlib.sha256(fixed.read_bytes()).hexdigest() == '33bc339506bce747b853369b5c393299c7e91a723386d2f2f6497acfe40407f0'
shutil.copyfile(fixed, frozen / 'engine_archive_normalizer.py')
input_helper = Path('/home/anne/engine_archive_input.py')
assert hashlib.sha256(input_helper.read_bytes()).hexdigest() == '97e313b609c481dcaf4e43946b9ec18a4a436f2c807890972f71e73ff869dec3'
shutil.copyfile(input_helper, frozen / 'engine_archive_input.py')
reuse = {'failed_nonce':'hVB5nlWr','build_root':'/jails/build-bsd/root/radio-package-3u77ac37',
         'diagnostic_sha256':hashlib.sha256(diagnostic.read_bytes()).hexdigest(),
         'original_input_sha256':'4bd5678b11e39c68e97c6eb0e43efc81b962f63376ef70017257c7174f7cfa49',
         'archives':archives, 'runtime_source_revision':'4cd2747ed2b002a29a17d2b6f25d31023a134a7d',
         'normalizer_sha256':'33bc339506bce747b853369b5c393299c7e91a723386d2f2f6497acfe40407f0',
         'engine_input_helper_sha256':'97e313b609c481dcaf4e43946b9ec18a4a436f2c807890972f71e73ff869dec3',
         'engine_direct_shlibs_required':['libc.so.7','libgcc_s.so.1','libm.so.5','libthr.so.3'],
         'engine_transitive_shlibs':['libsys.so.7 via target libc.so.7'],
         'payload_rebuild_authorized':False}
(frozen / 'reuse.json').write_text(json.dumps(reuse,indent=2)+'\n')
ledger = {p.relative_to(frozen).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in frozen.rglob('*') if p.is_file() and p.name != 'ledger.json'}
(frozen / 'ledger.json').write_text(json.dumps(ledger,indent=2)+'\n')
archive = root / 'package-inputs-reuse.tar.gz'
with tarfile.open(archive, 'w:gz') as tar:
    for path in sorted(frozen.rglob('*')):
        if path.is_file():
            data = path.read_bytes()
            member = tarfile.TarInfo(path.relative_to(frozen).as_posix())
            member.mode = 0o600
            member.size = len(data)
            member.uid = member.gid = 0
            member.mtime = 1796748429
            tar.addfile(member,io.BytesIO(data))
module = root / 'package-update.py'
shutil.copyfile('/home/anne/package-update-reuse.py',module)
component = {'module':str(module),'module_sha256':hashlib.sha256(module.read_bytes()).hexdigest(),
             'package_inputs':str(archive),'package_inputs_sha256':hashlib.sha256(archive.read_bytes()).hexdigest(),
             'source_revision':'4cd2747ed2b002a29a17d2b6f25d31023a134a7d','count':2,'reuse':reuse,
             'installed':False, 'payloads_rebuilt':False, 'actual_error_confirmed':True}
(root / 'component.json').write_text(json.dumps(component,indent=2)+'\n')
coord = Path('/home/anne/azuracast-stereo-upgrade-coordination.json')
state = json.loads(coord.read_text())
state['package_reuse_component'] = component
coord.write_text(json.dumps(state,indent=2)+'\n')
print(json.dumps(component,indent=2))
