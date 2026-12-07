"""Administrator package construction in a new private build-bsd directory only."""
import copy
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

root = Path(sys.argv[1]).resolve()
if os.geteuid() != 0 or os.uname().nodename != 'bsdbuild.skydancerfamily.net':
    raise SystemExit('Administrator-controlled construction requires build-bsd.')
ledger = json.loads((root / 'bundle-files.json').read_text())
for name, digest in ledger.items():
    path = root / name
    if path.is_symlink() or not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != digest:
        raise RuntimeError('Frozen bundle checksum mismatch: ' + name)
inputs = json.loads((root / 'inputs.json').read_text())
tools = inputs['packaging_tools']
if set(tools['files']) != {'build-package.py', 'package_archive.py'}:
    raise RuntimeError('Frozen corrected packaging-tool declaration is required')
for name, digest in tools['files'].items():
    if hashlib.sha256((root / name).read_bytes()).hexdigest() != digest:
        raise RuntimeError('Corrected packaging-tool hash mismatch: ' + name)
for item in inputs['artifacts'].values():
    item['path'] = str(root / item['path'])
results = {}
for variant in ['base', 'upgrade']:
    data = copy.deepcopy(inputs)
    if variant == 'upgrade':
        data['manifest']['version'] += '_1'
    frozen = root / (variant + '-inputs.json')
    frozen.write_text(json.dumps(data))
    subprocess.run(['/usr/local/bin/python3.12', '-I', str(root / 'build-package.py'), '--inputs', str(frozen),
                    '--output', str(root / ('constructed-' + variant))], check=True)
    result = json.loads((root / ('constructed-' + variant) / 'package-result.json').read_text())
    package = Path(result['package'])
    target = root / 'packages' / package.name
    import shutil
    shutil.copyfile(package, target)
    results[variant] = {'filename': target.name, 'sha256': result['sha256'], 'source_revision': result['source_revision'],
                        'packaging_tools': result['packaging_tools'],
                        'normalization': json.loads((root / ('constructed-' + variant) / 'archive-normalization.json').read_text())}
(root / 'candidate-packages.json').write_text(json.dumps(results, indent=2) + '\n')
order = (root / 'install-order.tsv').read_text()
order += '\t'.join([inputs['manifest']['name'], inputs['manifest']['version'], results['base']['filename'], results['base']['sha256']]) + '\n'
(root / 'install-order.tsv').write_text(order)
print('PASS: administrator constructed and byte-verified both same-source package candidates.')
