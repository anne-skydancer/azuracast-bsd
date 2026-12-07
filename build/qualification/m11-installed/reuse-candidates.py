"""Verify already-qualified exact application archives; never constructs a package."""
import copy
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

PACKAGING_REVISION = '23cb9b08d25b979279d1b47776ad3a8818676c89'
SOURCE_REVISION = 'dae587a367e56479aba2202de0fb7312b9dd08ab'
BASE_VERSION = '0.11.0.1796614699.gdae587a367e5'
PINS = {'base': ('azuracast-bsd-' + BASE_VERSION + '.pkg', '9e4d371033f2b8c934f9f57b78d9a6d45dbf6a526002eeae1f5c06ec20e30fa9'),
        'upgrade': ('azuracast-bsd-' + BASE_VERSION + '_1.pkg', '65a18937eaf0a547699ea3ad63db918215d5e2ca7fb259160c83be14ab445b79')}

def sha(path):
    with path.open('rb') as handle: return hashlib.file_digest(handle, 'sha256').hexdigest()

def verify_artifact(path, expected, uid):
    if path.is_symlink() or not path.is_file(): raise ValueError('Reuse requires a regular nonsymlink archive')
    stat = path.stat()
    if stat.st_uid != uid or stat.st_nlink != 1 or stat.st_mode & 0o022 or not 0 < stat.st_size <= 1073741824:
        raise ValueError('Unsafe reused archive identity/mode/link count/size')
    if sha(path) != expected: raise ValueError('Reused application archive hash mismatch')

def verify_contract(contract, inputs):
    if contract['source_build_directory'] != '/var/tmp/m11-installed-build.QrVYxRYC': raise ValueError('Unexpected prior source')
    if inputs['source_revision'] != SOURCE_REVISION or inputs['packaging_tools']['revision'] != PACKAGING_REVISION:
        raise ValueError('Original application/packaging provenance changed')
    if set(contract['candidates']) != set(PINS): raise ValueError('Both reviewed variants are required')
    for variant, (filename, digest) in PINS.items():
        record = contract['candidates'][variant]
        if (record['filename'], record['sha256']) != (filename, digest): raise ValueError('Unreviewed candidate pin')
        if record['source_revision'] != SOURCE_REVISION or record['packaging_tools'] != inputs['packaging_tools']:
            raise ValueError('Candidate packaging provenance differs')
        if record['normalization']['files'] != 14459: raise ValueError('Wrong qualified file count')

def main(root):
    if os.geteuid() != 0 or os.uname().nodename != 'bsdbuild.skydancerfamily.net':
        raise SystemExit('Root administrator batch in build-bsd only; no construction performed')
    if root.is_symlink() or root.parent != Path('/var/tmp') or not root.name.startswith('m11-installed-build.'):
        raise ValueError('Expected new private qualification staging directory')
    inputs = json.loads((root / 'inputs.json').read_text())
    contract = json.loads((root / 'candidate-reuse.json').read_text())
    verify_contract(contract, inputs)
    ledger = json.loads((root / 'bundle-files.json').read_text())
    for name, digest in ledger.items():
        path = root / name
        if path.is_symlink() or not path.is_file() or sha(path) != digest: raise ValueError('Frozen reuse input differs: ' + name)
    for variant, (filename, digest) in PINS.items():
        path = root / 'packages' / filename; verify_artifact(path, digest, 0)
        actual = json.loads(subprocess.check_output(['/usr/local/sbin/pkg', 'info', '-R', '--raw-format', 'json', '-F', str(path)]))
        wanted = copy.deepcopy(inputs['manifest'])
        if variant == 'upgrade': wanted['version'] += '_1'
        for key in ['name', 'version', 'origin', 'prefix', 'abi', 'arch', 'deps', 'annotations']:
            if actual.get(key) != wanted.get(key): raise ValueError('Reused candidate metadata differs: ' + key)
        if len(actual['files']) != 14459: raise ValueError('Reused candidate inventory differs')
        for name, expected in contract['candidates'][variant]['normalization']['metadata_sha256'].items():
            blob = subprocess.check_output(['/usr/bin/tar', '-xOf', str(path), name])
            if len(blob) > 16 * 1024 * 1024 or hashlib.sha256(blob).hexdigest() != expected:
                raise ValueError('Original qualified manifest bytes changed')
    (root / 'candidate-packages.json').write_text(json.dumps(contract['candidates'], indent=2) + '\n')
    order = (root / 'install-order.tsv').read_text()
    if any(line.startswith('azuracast-bsd\t') for line in order.splitlines()): raise ValueError('Duplicate application order entry')
    filename, digest = PINS['base']
    order += '\t'.join(['azuracast-bsd', BASE_VERSION, filename, digest]) + '\n'
    (root / 'install-order.tsv').write_text(order)
    receipt = {'mode': 'reuse_exact_previously_qualified_archives', 'prior_build': contract['source_build_directory'],
        'packaging_tools': inputs['packaging_tools'], 'qualification_revision': json.loads((root / 'bundle-source.json').read_text())['qualification_revision'],
        'candidate_hashes': {variant: digest for variant, (_, digest) in PINS.items()}, 'constructed': False}
    (root / 'package-reuse.json').write_text(json.dumps(receipt, indent=2) + '\n')
    print('PASS: both exact previously qualified application archives reused; no package construction.')

if __name__ == '__main__': main(Path(sys.argv[1]))
