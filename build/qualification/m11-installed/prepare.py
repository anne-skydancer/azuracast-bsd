"""Freeze a single administrator handoff. No package construction or installed operation."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tarfile
import tempfile

repo = Path(__file__).resolve().parents[3]
cache = Path.home() / '.cache/azuracast-qualification/application/milestone11'
out = Path(tempfile.mkdtemp(prefix='installed-acceptance.', dir=cache))
payload = out / 'payload'
payload.mkdir(mode=0o700)
(payload / 'packages').mkdir()
(payload / 'artifacts').mkdir()
frozen = cache / 'installed-bindings-development/qualified-source-inputs-dae587a36/inputs.json'
inputs = json.loads(frozen.read_text())
assert inputs['source_revision'] == 'dae587a367e56479aba2202de0fb7312b9dd08ab'
for key, item in inputs['artifacts'].items():
    source = Path(item['path'])
    assert hashlib.sha256(source.read_bytes()).hexdigest() == item['sha256']
    target = payload / 'artifacts' / (key + '.tar.gz')
    shutil.copyfile(source, target)
    item['path'] = target.relative_to(payload).as_posix()
(payload / 'inputs.json').write_text(json.dumps(inputs, indent=2) + '\n')
tool_revision = '23cb9b08d25b979279d1b47776ad3a8818676c89' # Preserve qualified artifact provenance; qualification is independent.
tool_hashes = {}
for name in ['build-package.py', 'package_archive.py']:
    source_name = 'freebsd/distribution/' + name
    data = subprocess.check_output(['git', 'show', tool_revision + ':' + source_name], cwd=repo)
    if (repo / source_name).read_bytes() != data:
        raise RuntimeError('Commit corrected packaging tools before freezing: ' + name)
    (payload / name).write_bytes(data)
    tool_hashes[name] = hashlib.sha256(data).hexdigest()
inputs['packaging_tools'] = {'revision': tool_revision, 'source_directory': 'freebsd/distribution', 'files': tool_hashes}
inputs['manifest']['annotations']['packaging_revision'] = tool_revision
for name, digest in tool_hashes.items():
    inputs['manifest']['annotations']['packaging_' + name + '_sha256'] = digest
(payload / 'inputs.json').write_text(json.dumps(inputs, indent=2) + '\n')
for name in ['construct.py', 'reuse-candidates.py', 'candidate-reuse.json', 'license-snapshot.awk', 'install.sh', 'host-batch.sh']:
    shutil.copyfile(repo / 'build/qualification/m11-installed' / name, payload / name)
for name in ['installed_acceptance.py', 'installed_slice.php', 'sftp_slice.php']:
    shutil.copyfile(repo / 'tests/NativeDistribution' / name, payload / name)
review = cache / 'runtime2-verified.wzfz4vc1'
manifests = json.loads((review / 'package-manifests.json').read_text())
hashes = json.loads((review / 'package-sha256.json').read_text())
directory = Path(json.loads((review / 'summary.json').read_text())['package_directory'])
paths = {}
for name, record in manifests.items():
    paths[name] = directory / (record['name'] + '-' + record['version'] + '.pkg')
helper = cache / 'distribution-next.aqfnicjN/packages-final'
for path in helper.glob('*.pkg'):
    record = json.loads(subprocess.check_output(['/usr/local/sbin/pkg', 'info', '-R', '--raw-format', 'json', '-F', str(path)]))
    manifests[record['name']] = record; paths[record['name']] = path
    hashes[path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
expected_native = {'azuracast-engine': '4f2f18d3f6c0679059ab975cdd5a4a545b00151eaf4522ade63b48bc7dabb7cf',
                   'azuracast-native-helper': 'c732ec14d57ca46fc9296866dacdd0059de054e1a8bc6cf2f100049411db8fe6'}
for name, digest in expected_native.items():
    assert hashlib.sha256(paths[name].read_bytes()).hexdigest() == digest
manifests['azuracast-bsd'] = inputs['manifest']
order, visiting = [], set()
def visit(name):
    if name in order:
        return
    if name in visiting:
        raise RuntimeError('Dependency cycle: ' + name)
    visiting.add(name)
    for dependency, wanted in manifests[name].get('deps', {}).items():
        actual = manifests[dependency]
        if actual['version'] != wanted['version'] or actual['origin'] != wanted['origin']:
            raise RuntimeError('Dependency version/origin mismatch: ' + dependency)
        visit(dependency)
    visiting.remove(name); order.append(name)
visit('azuracast-bsd')
assert len(order) == 111, len(order)
lines = []
for name in order:
    if name == 'azuracast-bsd':
        continue
    path = paths[name]; expected = hashes[path.name]
    assert hashlib.sha256(path.read_bytes()).hexdigest() == expected, name
    shutil.copyfile(path, payload / 'packages' / path.name)
    lines.append('\t'.join([name, manifests[name]['version'], path.name, expected]))
(payload / 'install-order.tsv').write_text('\n'.join(lines) + '\n')
(payload / 'dependency-manifests.json').write_text(json.dumps({name: manifests[name] for name in order}, indent=2) + '\n')
tools = ['/usr/local/bin/python3.12', '/usr/local/sbin/pkg', '/usr/local/bin/zstd', '/usr/bin/tar']
(payload / 'construction-tools.tsv').write_text(''.join(hashlib.sha256(Path(name).read_bytes()).hexdigest()
    + '\t' + name + '\n' for name in tools))
qualification_revision = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=repo, text=True).strip()
source_files = ['build/qualification/m11-installed/' + name for name in ['construct.py', 'reuse-candidates.py', 'candidate-reuse.json', 'license-snapshot.awk', 'install.sh', 'host-batch.sh']]
source_files += ['tests/NativeDistribution/' + name for name in ['installed_acceptance.py', 'installed_slice.php', 'sftp_slice.php']]
for name in source_files:
    if (repo / name).read_bytes() != subprocess.check_output(['git', 'show', qualification_revision + ':' + name], cwd=repo):
        raise RuntimeError('Commit the final qualification source before freezing: ' + name)
(payload / 'bundle-source.json').write_text(json.dumps(dict(application_revision=inputs['source_revision'],
    qualification_revision=qualification_revision, source_sha256={name: hashlib.sha256((repo / name).read_bytes()).hexdigest()
    for name in source_files}), indent=2) + '\n')
ledger = {path.relative_to(payload).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
          for path in sorted(payload.rglob('*')) if path.is_file()}
(payload / 'bundle-files.json').write_text(json.dumps(ledger, indent=2) + '\n')
ledger['bundle-files.json'] = hashlib.sha256((payload / 'bundle-files.json').read_bytes()).hexdigest()
(payload / 'bundle-files.tsv').write_text(''.join(digest + '\t' + name + '\n' for name, digest in sorted(ledger.items())))
bundle = out / 'acceptance.tar.gz'
with tarfile.open(bundle, 'w:gz', compresslevel=1) as archive:
    for path in sorted(payload.rglob('*')):
        if path.is_file():
            archive.add(path, arcname=path.relative_to(payload).as_posix(), recursive=False)
bundle.chmod(0o400)
digest = hashlib.sha256(bundle.read_bytes()).hexdigest()
record = dict(bundle=str(bundle), sha256=digest, production_source_revision=inputs['source_revision'], qualification_revision=qualification_revision,
              packaging_tools=inputs['packaging_tools'],
              package_closure=111, packages_constructed=False, installed_execution=False, candidate_reuse=json.loads((payload / "candidate-reuse.json").read_text()),
              administrator_scope='Reuse two exact previously qualified root-private application archives; install/test and jail cycle only azuracast-test',
              bounds='No infrastructure database, system installation in build-bsd, host auto-start change or push')
(out / 'receipt.json').write_text(json.dumps(record, indent=2) + '\n')
print(json.dumps(record, indent=2))
