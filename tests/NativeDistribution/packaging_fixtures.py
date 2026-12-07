"""Nonprivileged archive/hook/isolated-loader fixtures. Never runs pkg create/add."""
import copy
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import resource
import subprocess
import sys
import tarfile
import tempfile

repo = Path(__file__).resolve().parents[2]
if os.geteuid() == 0:
    raise SystemExit('Run fixtures as the existing unprivileged build account')
base = repo / 'freebsd/distribution'
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location('fixture_package_archive', base / 'package_archive.py')
module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
out = Path(tempfile.mkdtemp(prefix='packaging-repair-fixtures.', dir=Path.home() / '.cache/azuracast-qualification/application/milestone11'))
epoch = 1700000000
payload = {'/usr/local/share/azuracast-fixture/one': b'fixture executable bytes\n',
           '/usr/local/share/azuracast-fixture/two': b'fixture read-only bytes\n'}
files = {name: dict(sha256=hashlib.sha256(data).hexdigest(), size=len(data), mode=0o555 if name.endswith('one') else 0o444)
         for name, data in payload.items()}
account = subprocess.check_output(['git', 'show',
    'dae587a367e56479aba2202de0fb7312b9dd08ab:freebsd/distribution/post-install.sh'], cwd=repo).decode('utf-8')
assert account == (base / 'post-install.sh').read_text()
package = dict(name='azuracast-archive-fixture', version='0', origin='local/fixture', prefix='/usr/local',
               abi='FreeBSD:15:amd64', arch='freebsd:15:x86:64', deps={}, annotations={'scope': 'inert fixture'},
               scripts=module.lifecycle_scripts(account))
assert set(package['scripts']) == {'pre-install', 'pre-deinstall', 'post-install'}
assert package['scripts']['post-install'] == account.rstrip('\n')

def make_raw(mutation=None, numeric=65534):
    wire = module.wire_manifest(package)
    compact = {key: value for key, value in wire.items() if key != 'scripts'}
    full = dict(wire, files={module.wire_encode(name): data['sha256'] for name, data in files.items()})
    if mutation == 'missing_hook': full['scripts'] = {key: value for key, value in full['scripts'].items() if key != 'pre-deinstall'}
    if mutation == 'unsupported_hook': full['scripts'] = dict(full['scripts'], **{'post-upgrade': account})
    if mutation == 'manifest_inventory': full['files'] = {}
    if mutation == 'manifest_identity': compact['version'] = 'different'
    entries = []
    for name, value in [('+COMPACT_MANIFEST', compact), ('+MANIFEST', full)]:
        data = json.dumps(value, sort_keys=True).encode()
        if mutation == 'duplicate_json' and name == '+MANIFEST': data = b'{"name":"duplicate",' + data[1:]
        info = tarfile.TarInfo(name); info.uid = info.gid = 0; info.uname, info.gname = 'root', 'wheel'; info.mode = 0o644; info.size = len(data)
        entries.append((info, data))
    for name, data in payload.items():
        info = tarfile.TarInfo(name); info.uid = info.gid = numeric; info.uname, info.gname = 'root', 'wheel'
        info.mode, info.size, info.mtime = files[name]['mode'], len(data), epoch
        entries.append((info, data))
    chosen = entries[2][0]
    if mutation == 'mixed_ids': entries[3][0].uid = entries[3][0].gid = 0
    if mutation == 'half_ids': chosen.gid = 0
    if mutation == 'unexpected_ids': chosen.uid = chosen.gid = 1001
    if mutation == 'wrong_label': chosen.gname = 'daemon'
    if mutation == 'unsafe_mode': chosen.mode = 0o4777
    if mutation == 'wrong_safe_mode': chosen.mode = 0o444
    if mutation == 'metadata_ids': entries[0][0].uid = entries[0][0].gid = 65534
    if mutation == 'metadata_mode': entries[0][0].mode = 0o444
    if mutation == 'safe_pax': chosen.pax_headers = {'path': chosen.name, 'mtime': str(epoch)}
    if mutation == 'pax_path_duplicate': entries[3][0].pax_headers = {'path': chosen.name}
    if mutation == 'pax_ids': chosen.pax_headers = {'uid': '0', 'gid': '0'}
    if mutation == 'pax_acl': chosen.pax_headers = {'SCHILY.acl.access': 'user:anne:rwx'}
    if mutation == 'pax_flags': chosen.pax_headers = {'SCHILY.fflags': 'schg'}
    if mutation == 'sparse': chosen.pax_headers = {'GNU.sparse.name': chosen.name}
    if mutation in ['symlink', 'hardlink']:
        chosen.type = tarfile.SYMTYPE if mutation == 'symlink' else tarfile.LNKTYPE; chosen.linkname = entries[3][0].name; chosen.size = 0
    if mutation == 'directory': chosen.type = tarfile.DIRTYPE; chosen.size = 0
    if mutation == 'traversal': chosen.name = '/usr/local/../escape'
    if mutation == 'relative_alias': chosen.name = chosen.name.lstrip('/')
    if mutation == 'duplicate': entries.append(copy.copy(entries[2]))
    if mutation == 'missing_manifest': entries.pop(1)
    if mutation == 'duplicate_manifest': entries.insert(1, entries[0])
    if mutation == 'late_manifest': entries[1], entries[2] = entries[2], entries[1]
    if mutation == 'changed_payload': entries[2] = (chosen, b'X' * chosen.size)
    stream = io.BytesIO()
    with tarfile.open(fileobj=stream, mode='w', format=tarfile.PAX_FORMAT) as archive:
        for info, data in entries:
            archive.addfile(info, io.BytesIO(data) if info.isfile() else None)
    raw = stream.getvalue()
    if mutation == 'trailing_data': raw += b'not tar padding'
    if mutation == 'truncated_tar':
        with tarfile.open(fileobj=io.BytesIO(raw)) as archive: last = archive.getmembers()[-1]
        raw = raw[:last.offset_data + last.size - 1]
    return raw

def compressed(path, raw):
    with path.open('wb') as handle:
        subprocess.run(['/usr/local/bin/zstd', '-q', '-19', '-T1', '-c'], input=raw, stdout=handle, check=True)

report = {'scope': 'inert noncandidate fixture archives only; no pkg construction/installation or privilege', 'cases': {}}
for numeric in [65534, 0]:
    path = out / ('valid-' + str(numeric) + '.tar.zst'); compressed(path, make_raw(numeric=numeric))
    result = module.normalize_package(path, files, package, epoch)
    first = path.read_bytes(); module.normalize_package(path, files, package, epoch)
    assert first == path.read_bytes()
    raw = subprocess.check_output(['/usr/local/bin/zstd', '-q', '-dc', str(path)])
    checked = out / ('valid-' + str(numeric) + '.tar'); checked.write_bytes(raw)
    module.inspect_tar(checked, files, package, epoch, strict=True)
    report['cases']['valid_' + str(numeric)] = dict(passed=True, deterministic=True, normalization=result)
    native = json.loads(subprocess.check_output(['/usr/local/sbin/pkg', 'info', '-R', '--raw-format', 'json', '-F', str(path)]))
    module.validate_full_manifest(native, package, files)
    assert native['scripts'] == module.wire_manifest(package)['scripts'] and set(native['files']) == set(files)
    report['cases']['valid_' + str(numeric)]['native_reader_hooks_and_inventory'] = True
path = out / 'safe-pax.tar.zst'; compressed(path, make_raw('safe_pax'))
module.normalize_package(path, files, package, epoch)
report['cases']['safe_pax'] = dict(passed=True, only_expected_path_timestamp_extensions=True)

negative = ['mixed_ids', 'half_ids', 'unexpected_ids', 'wrong_label', 'unsafe_mode', 'wrong_safe_mode',
    'metadata_ids', 'metadata_mode', 'pax_path_duplicate', 'pax_ids', 'pax_acl', 'pax_flags', 'sparse', 'symlink', 'hardlink',
    'directory', 'traversal', 'relative_alias', 'duplicate', 'missing_manifest', 'duplicate_manifest',
    'late_manifest', 'changed_payload', 'missing_hook', 'unsupported_hook', 'manifest_inventory',
    'manifest_identity', 'duplicate_json', 'trailing_data', 'truncated_tar']
for mutation in negative:
    path = out / (mutation + '.tar.zst'); compressed(path, make_raw(mutation))
    original = path.read_bytes()
    try: module.normalize_package(path, files, package, epoch)
    except (ValueError, tarfile.TarError, EOFError): pass
    else: raise RuntimeError('Malformed archive accepted: ' + mutation)
    assert path.read_bytes() == original
    report['cases'][mutation] = dict(rejected=True, original_preserved=True)
path = out / 'truncated-zstd.tar.zst'; compressed(path, make_raw()); path.write_bytes(path.read_bytes()[:-3]); original = path.read_bytes()
try: module.normalize_package(path, files, package, epoch)
except subprocess.CalledProcessError: pass
else: raise RuntimeError('Truncated zstd frame accepted')
assert path.read_bytes() == original
report['cases']['truncated_zstd'] = dict(rejected=True, original_preserved=True)
for label, body in [('decompressor_failure', '#!/bin/sh\nexit 7\n'),
    ('compressor_failure', '#!/bin/sh\ncase " $* " in *" -d "*) exec /usr/local/bin/zstd "$@";; *) exit 9;; esac\n')]:
    codec = out / label; codec.write_text(body); codec.chmod(0o700)
    path = out / (label + '.tar.zst'); compressed(path, make_raw()); original = path.read_bytes()
    try: module.normalize_package(path, files, package, epoch, zstd=str(codec))
    except subprocess.CalledProcessError: pass
    else: raise RuntimeError(label)
    assert path.read_bytes() == original
    report['cases'][label] = dict(rejected=True, original_preserved=True)
path = out / 'native-reader-failure.tar.zst'; compressed(path, make_raw()); original = path.read_bytes()
def denied_reader(_): raise ValueError('injected read-only validator failure')
try: module.normalize_package(path, files, package, epoch, validator=denied_reader)
except ValueError: pass
else: raise RuntimeError('Reader failure did not prevent publication')
assert path.read_bytes() == original
report['cases']['reader_failure'] = dict(rejected=True, original_preserved=True)
before = resource.getrlimit(resource.RLIMIT_FSIZE)
try: module._codec(['/usr/local/bin/python3.12', '-c', 'import os; os.write(1,b"x"*1024)'], out / 'bounded-output', 64)
except (subprocess.CalledProcessError, ValueError): pass
else: raise RuntimeError('Codec output bound failed')
assert (out / 'bounded-output').stat().st_size <= 64 and resource.getrlimit(resource.RLIMIT_FSIZE) == before
report['cases']['codec_output_bound'] = dict(passed=True, parent_limit_unchanged=True)

# Supported hook shell behavior with a private service recording stub only.
state = out / 'service-state'; state.mkdir(); log = out / 'service-calls'
service = out / 'fixture-service'; service.write_text('#!/bin/sh\nprintf "%s\\n" "$*" >> "$FIXTURE_LOG"\nexit "${FIXTURE_EXIT:-0}"\n'); service.chmod(0o700)
for hook, upgrade, failure, expected_calls in [('pre-install', '', 0, 0), ('pre-install', 'true', 0, 1),
    ('pre-deinstall', '', 0, 1), ('pre-deinstall', 'true', 0, 1), ('pre-install', 'true', 9, 1)]:
    text = package['scripts'][hook].replace('/var/db/azuracast/service-state', str(state)).replace('/usr/sbin/service', str(service))
    script = out / 'hook.sh'; script.write_text(text)
    old = len(log.read_text().splitlines()) if log.exists() else 0
    environment = dict(os.environ, PKG_UPGRADE=upgrade, FIXTURE_LOG=str(log), FIXTURE_EXIT=str(failure))
    result = subprocess.run(['/bin/sh', str(script)], env=environment)
    new = len(log.read_text().splitlines()) if log.exists() else 0
    assert result.returncode == failure and new - old == expected_calls
report['hooks'] = dict(supported=list(package['scripts']), post_install_body_preserved=True,
    upgrade_and_downgrade_stop=True, fresh_preinstall_does_not_stop=True, stop_failure_propagates=True)

# Actual -I loader path, using a minimal inert staging fixture; never pkg create.
fixtures = out / 'loader-inputs'; fixtures.mkdir()
wrapper_names = ['azuractl.sh', 'azuracast-bootstrap.sh', 'azuracast.rc', 'azuracast.cron',
    'reopen-logs.sh', 'rotate-logs.sh', 'azuracast.newsyslog']
source = {'LICENSE.md': b'Fixture license\n', 'plugins/.gitkeep': b'', 'composer.lock': b'{"packages":[]}',
    'freebsd/distribution/post-install.sh': account.encode()}
source.update({'freebsd/distribution/' + name: b'Fixture wrapper data\n' for name in wrapper_names})
artifacts = {}
for name, contents in [('source', source), ('vendor', {'vendor/composer/installed.json': b'{"dev":false,"packages":[]}'}),
    ('frontend', {'web/static/vite_dist/.vite/manifest.json': b'{}'}), ('frontend_notices', {'frontend-licenses/fixture.txt': b'Fixture notice'})]:
    path = fixtures / (name + '.tar.gz')
    with tarfile.open(path, 'w:gz') as archive:
        for member, data in contents.items():
            info = tarfile.TarInfo(member); info.size = len(data); archive.addfile(info, io.BytesIO(data))
    artifacts[name] = dict(path=str(path), sha256=hashlib.sha256(path.read_bytes()).hexdigest())
inputs = dict(source_revision='inert-fixture-not-application', source_epoch=epoch, artifacts=artifacts, manifest=copy.deepcopy(package),
    packaging_tools=dict(revision='fixture-working-tree', files={name: hashlib.sha256((base / name).read_bytes()).hexdigest()
        for name in ['build-package.py', 'package_archive.py']}))
input_file = fixtures / 'inputs.json'; input_file.write_text(json.dumps(inputs))
staged = out / 'isolated-stage'
result = subprocess.run(['/usr/local/bin/python3.12', '-I', str(base / 'build-package.py'), '--stage-only',
    '--inputs', str(input_file), '--output', str(staged)], capture_output=True, text=True)
(out / 'isolated-loader.log').write_text(result.stdout + result.stderr)
assert result.returncode == 0, (result.stdout, result.stderr)
assert not (staged / 'packages').exists()
assert json.loads((staged / 'metadata/+MANIFEST').read_text())['scripts'] == module.wire_manifest(package)['scripts']
inputs['packaging_tools']['files']['package_archive.py'] = '0' * 64; input_file.write_text(json.dumps(inputs))
result = subprocess.run(['/usr/local/bin/python3.12', '-I', str(base / 'build-package.py'), '--stage-only',
    '--inputs', str(input_file), '--output', str(out / 'must-not-exist')], capture_output=True, text=True)
assert result.returncode != 0 and not (out / 'must-not-exist').exists()
report['isolated_loader'] = dict(passed=True, hash_mismatch_refused=True, candidate_constructed=False)
(out / 'validation.json').write_text(json.dumps(report, indent=2) + '\n')
print(out)
