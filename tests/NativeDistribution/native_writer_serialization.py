"""Unprivileged native-writer regression: two dummy files, real hook metadata, never install.

This explicitly exercises pkg create for an INERT fixture only. It never invokes the
application candidate builder, package installation, scripts, services or privileged tools.
"""
import ctypes as c
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import resource
import subprocess
import sys
import tempfile

if os.geteuid() == 0:
    raise SystemExit('Existing unprivileged build account only')
resource.setrlimit(resource.RLIMIT_CORE, (0, 0)); sys.dont_write_bytecode = True
repo = Path(__file__).resolve().parents[2]
helper = repo / 'freebsd/distribution/package_archive.py'
spec = importlib.util.spec_from_file_location('archive_contract', helper)
module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
account = subprocess.check_output(['git', 'show', 'dae587a367e56479aba2202de0fb7312b9dd08ab:freebsd/distribution/post-install.sh'], cwd=repo).decode('utf-8')
assert account == (repo / 'freebsd/distribution/post-install.sh').read_text()
out = Path(tempfile.mkdtemp(prefix='INERT-writer-regression.', dir=Path.home() / '.cache/azuracast-qualification/application/milestone11'))
stage = out / 'stage'; metadata = out / 'metadata'; packages = out / 'packages'
for path in [stage, metadata, packages]: path.mkdir()
epoch = 1700000000; files = {}; plist = ['@owner root', '@group wheel']
for name, mode in [('one%41', 0o444), ('two', 0o555)]:
    relative = 'usr/local/share/INERT-writer-regression/' + name
    path = stage / relative; path.parent.mkdir(parents=True, exist_ok=True)
    data = b'INERT fixture bytes NEVER INSTALL\n'; path.write_bytes(data); path.chmod(mode)
    files['/' + relative] = {'sha256': hashlib.sha256(data).hexdigest(), 'size': len(data), 'mode': mode}
    plist.extend(['@mode ' + format(mode, '04o'), relative.removeprefix('usr/local/')])
package = {'name': 'INERT-writer-regression', 'version': '0', 'origin': 'local/INERT-test-only',
    'prefix': '/usr/local', 'abi': 'FreeBSD:15:amd64', 'arch': 'freebsd:15:x86:64',
    'comment': 'INERT NEVER INSTALL', 'maintainer': 'local', 'desc': 'Literal %41 %25 café metadata',
    'deps': {}, 'annotations': {'scope': 'INERT_FIXTURE_NEVER_INSTALL'}, 'scripts': module.lifecycle_scripts(account)}
(metadata / '+MANIFEST').write_text(json.dumps(module.wire_manifest(package)))
(metadata / 'plist').write_text('\n'.join(plist) + '\n')
command = ['/usr/local/sbin/pkg', 'create', '-n', '-m', str(metadata), '-p', str(metadata / 'plist'),
    '-r', str(stage), '-o', str(packages), '-t', str(epoch), '-T', '2']
creation = subprocess.run(command, capture_output=True, text=True)
(out / 'native-create.log').write_text(creation.stdout + creation.stderr)
creation.check_returncode()
assert 'Skipping unknown script type' not in creation.stdout + creation.stderr
archive = packages / 'INERT-writer-regression-0.pkg'
def reader(path):
    actual = json.loads(subprocess.check_output(['/usr/local/sbin/pkg', 'info', '-R', '--raw-format', 'json', '-F', str(path)]))
    module.validate_full_manifest(actual, package, files)
normalization = module.normalize_package(archive, files, package, epoch, validator=reader)
pkg = c.CDLL('/usr/local/lib/libpkg.so')
pkg.pkg_open.argtypes = [c.POINTER(c.c_void_p), c.c_char_p, c.c_int]
pkg.pkg_script_get.argtypes = [c.c_void_p, c.c_int]; pkg.pkg_script_get.restype = c.c_char_p
pkg.pkg_free.argtypes = [c.c_void_p]
obj = c.c_void_p(); assert pkg.pkg_open(c.byref(obj), os.fsencode(archive), 1) == 0
try:
    for name, index in [('pre-install', 0), ('post-install', 1), ('pre-deinstall', 2)]:
        assert pkg.pkg_script_get(obj, index) == package['scripts'][name].encode('utf-8')
finally: pkg.pkg_free(obj)
archive.chmod(0o400)
report = {'scope': 'unprivileged native writer, TWO dummy files only; NO candidate construction/install/hook execution/service/jail/privilege',
    'uid': os.geteuid(), 'command': command, 'helper_sha256': hashlib.sha256(helper.read_bytes()).hexdigest(),
    'source_account_hook_sha256': hashlib.sha256(account.encode()).hexdigest(), 'canonical_hooks': module.hook_bindings(package['scripts']),
    'native_writer_passed': True, 'normalization': normalization, 'native_reader_and_semantic_getters_passed': True,
    'percent_filename_and_description_passed': True, 'evidence': str(out), 'fixture_archive_sha256': hashlib.sha256(archive.read_bytes()).hexdigest()}
(out / 'validation.json').write_text(json.dumps(report, indent=2) + '\n')
print(out)
