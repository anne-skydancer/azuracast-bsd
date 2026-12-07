"""Read-only libpkg parse/emit and inert archive checks using the frozen application hook.

No package creation/installation, hook execution, privileged operation or service access.
Run python3.12 tests/NativeDistribution/manifest_serialization.py FROZEN_PAYLOAD_DIRECTORY.
"""
import copy
import ctypes as c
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

if os.geteuid() == 0:
    raise SystemExit('Existing unprivileged build account only')
resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
sys.dont_write_bytecode = True
repo = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('archive_contract', repo / 'freebsd/distribution/package_archive.py')
module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
payload = Path(sys.argv[1])
inputs = json.loads((payload / 'inputs.json').read_text())
assert inputs['source_revision'] == 'dae587a367e56479aba2202de0fb7312b9dd08ab'
source = payload / inputs['artifacts']['source']['path']
assert hashlib.sha256(source.read_bytes()).hexdigest() == inputs['artifacts']['source']['sha256']
with tarfile.open(source) as archive:
    account_bytes = archive.extractfile('freebsd/distribution/post-install.sh').read()
assert account_bytes == subprocess.check_output(['git', 'show', inputs['source_revision'] + ':freebsd/distribution/post-install.sh'], cwd=repo)
assert account_bytes.count(b'%') == 3
account = account_bytes.decode('utf-8')
out = Path(tempfile.mkdtemp(prefix='manifest-serialization.', dir=Path.home() / '.cache/azuracast-qualification/application/milestone11'))
pkg = c.CDLL('/usr/local/lib/libpkg.so'); libc = c.CDLL(None)
pkg.pkg_new.argtypes = [c.POINTER(c.c_void_p), c.c_int]
pkg.pkg_parse_manifest.argtypes = [c.c_void_p, c.c_char_p, c.c_size_t]
pkg.pkg_emit_manifest_file.argtypes = [c.c_void_p, c.c_void_p, c.c_short]
pkg.pkg_script_get.argtypes = [c.c_void_p, c.c_int]; pkg.pkg_script_get.restype = c.c_char_p
pkg.pkg_free.argtypes = [c.c_void_p]
libc.tmpfile.restype = c.c_void_p
libc.fseek.argtypes = [c.c_void_p, c.c_long, c.c_int]
libc.ftell.argtypes = [c.c_void_p]; libc.ftell.restype = c.c_long
libc.fread.argtypes = [c.c_void_p, c.c_size_t, c.c_size_t, c.c_void_p]; libc.fread.restype = c.c_size_t
libc.fclose.argtypes = [c.c_void_p]
indices = {'pre-install': 0, 'post-install': 1, 'pre-deinstall': 2}

def native(manifest):
    obj = c.c_void_p(); assert pkg.pkg_new(c.byref(obj), 1) == 0
    stream = None
    try:
        data = json.dumps(manifest, ensure_ascii=False).encode('utf-8')
        assert pkg.pkg_parse_manifest(obj, data, len(data)) == 0
        semantic = {name: pkg.pkg_script_get(obj, index) for name, index in indices.items()}
        stream = libc.tmpfile(); assert stream
        assert pkg.pkg_emit_manifest_file(obj, stream, 8) == 0
        assert libc.fseek(stream, 0, 2) == 0
        length = libc.ftell(stream); assert 0 < length < 16 * 1024 * 1024
        assert libc.fseek(stream, 0, 0) == 0
        buffer = c.create_string_buffer(length)
        assert libc.fread(buffer, 1, length, stream) == length
        return semantic, json.loads(buffer.raw)
    finally:
        if stream: libc.fclose(stream)
        pkg.pkg_free(obj)

expected = copy.deepcopy(inputs['manifest'])
expected['scripts'] = module.lifecycle_scripts(account)
expected['desc'] = 'Description %41 %2541 %s café + space'
# Non-encoded fields must not be recursively transformed.
expected['annotations']['fixture_wire_control'] = 'literal %41 café + space'
files = {'/usr/local/share/fixture/%41-%2541-%s-café + space': {'sha256': hashlib.sha256(b'inert').hexdigest(), 'size': 5, 'mode': 0o444}}
expected['files'] = {name: record['sha256'] for name, record in files.items()}
wire = module.wire_manifest(expected)
semantic, emitted = native(wire)
for name, body in expected['scripts'].items(): assert semantic[name] == body.encode('utf-8')
module.validate_full_manifest(emitted, expected, files)
assert emitted['scripts'] == wire['scripts'] and set(emitted['files']) == set(wire['files'])
assert emitted['desc'] == wire['desc'] and emitted['annotations'] == expected['annotations']
again_semantic, again = native(emitted)
assert again == emitted and again_semantic == semantic

report = {'scope': 'unprivileged in-memory native libpkg + inert archive only; no pkg create/add or hook execution',
    'application_revision': inputs['source_revision'], 'source_archive_sha256': inputs['artifacts']['source']['sha256'],
    'actual_account_hook': {'bytes': len(account_bytes), 'sha256': hashlib.sha256(account_bytes).hexdigest(), 'percent_count': 3},
    'actual_hooks': module.hook_bindings(expected['scripts']), 'cases': {}}
# Concrete old comparison failure with actual hook, independently of any candidate construction.
old = copy.deepcopy(expected)
_, old_emitted = native(old)
assert old_emitted['scripts']['post-install'] != old['scripts']['post-install']
report['cases']['actual_old_comparison_reproduced'] = True
report['cases']['actual_fixed_semantics_and_wire'] = True
report['cases']['native_repeat_parse_emit_stable'] = True

controls = ["#!/bin/sh\nprintf '%s %41 %2541 %00 %zz % café 東京 + space'\n",
    ' \t\r\n#!/bin/sh\necho trailing\n \t\r\n', '\v\f#!/bin/sh\necho trim\v\f',
    '#!/bin/sh\necho \u00a0nonascii-space\u00a0\n']
for index, body in enumerate(controls):
    case = copy.deepcopy(expected); case['scripts'] = module.lifecycle_scripts(body)
    semantic, raw = native(module.wire_manifest(case))
    module.validate_full_manifest(raw, case, files)
    assert semantic['post-install'] == body.strip(' \t\r\n\v\f').encode('utf-8')
    assert module.wire_decode(raw['scripts']['post-install']) == case['scripts']['post-install']
    # Also demonstrate UCL trim on input with edge whitespace, not just Python canonicalization.
    untrimmed = copy.deepcopy(module.wire_manifest(case))
    untrimmed['scripts']['post-install'] = module.wire_encode(body)
    _, trimmed = native(untrimmed)
    assert trimmed['scripts'] == raw['scripts']
    report['cases']['percent_utf8_trim_control_' + str(index)] = True

for mutation in ['unencoded', 'double_encoded', 'missing', 'changed', 'extra', 'wrong_file_wire', 'wrong_description']:
    bad = copy.deepcopy(emitted)
    if mutation == 'unencoded': bad['scripts'] = expected['scripts']
    elif mutation == 'double_encoded': bad['scripts'] = {name: module.wire_encode(body) for name, body in wire['scripts'].items()}
    elif mutation == 'missing': del bad['scripts']['pre-deinstall']
    elif mutation == 'extra': bad['scripts']['post-upgrade'] = 'ignored-not-allowed'
    elif mutation == 'changed': bad['scripts']['post-install'] += 'x'
    elif mutation == 'wrong_file_wire': bad['files'] = {next(iter(files)): 'abc'}
    elif mutation == 'wrong_description': bad['desc'] = expected['desc']
    try: module.validate_full_manifest(bad, expected, files)
    except ValueError as error:
        message = str(error)
        assert account not in message and len(message) < 4000
        report['cases']['reject_' + mutation] = message
    else: raise AssertionError(mutation)

# UTF-8 filenames were tested in memory above. The existing frozen build runs in C locale:
# libarchive's native pathname conversion rejects a UTF-8 tar path there. Current real
# artifact paths are ASCII. Use a percent-sensitive ASCII path for the inert archive reader.
expected = copy.deepcopy(expected)
files = {'/usr/local/share/fixture/%41-%2541-%s + space': next(iter(files.values()))}
expected['files'] = {name: record['sha256'] for name, record in files.items()}
_, emitted = native(module.wire_manifest(expected))
# Exercise raw archive validator + actual pkg info -R emission with actual hooks and wire filenames.
compact = {k: v for k, v in emitted.items() if k not in ['scripts', 'files', 'directories', 'config']}
raw = out / 'inert.tar'
with tarfile.open(raw, 'w', format=tarfile.PAX_FORMAT) as archive:
    for name, value in [('+COMPACT_MANIFEST', compact), ('+MANIFEST', emitted)]:
        data = json.dumps(value).encode(); info = tarfile.TarInfo(name); info.uname, info.gname = 'root', 'wheel'; info.mode = 0o644; info.size = len(data)
        archive.addfile(info, io.BytesIO(data))
    for name in files:
        info = tarfile.TarInfo(name); info.uname, info.gname = 'root', 'wheel'; info.mode = 0o444; info.mtime = 1700000000; info.size = 5
        archive.addfile(info, io.BytesIO(b'inert'))
module.inspect_tar(raw, files, expected, 1700000000, strict=True)
reader = json.loads(subprocess.check_output(['/usr/local/sbin/pkg', 'info', '-R', '--raw-format', 'json', '-F', str(raw)]))
module.validate_full_manifest(reader, expected, files)
assert reader['scripts'] == emitted['scripts']
report['cases']['inert_archive_native_reader'] = True
report['field_review'] = {'scripts': 'canonical wire plus exactly-one-decoded semantic checks',
    'files': 'canonical wire keys and decoded unique exact inventory; tar checks staged bytes/modes separately',
    'desc': 'native percent/UTF-8 encoding plus explicit ASCII edge trimming',
    'identity_deps_annotations': 'plain values, not URL-decoded; tested literal percent/UTF-8 annotation',
    'directories_config': 'not generated in application input or staged plist; native output compact/full agreement retained'}
report['native'] = {'pkg_version': subprocess.check_output(['/usr/local/sbin/pkg', '-v'], text=True).strip(),
    'libpkg_sha256': hashlib.sha256(Path('/usr/local/lib/libpkg.so.4').read_bytes()).hexdigest()}
(out / 'validation.json').write_text(json.dumps(report, indent=2) + '\n')
print(out)
