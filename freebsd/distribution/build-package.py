"""Prepare immutable native application payloads; package construction is administrator-controlled.

--stage-only performs no package construction, installation, service changes or account changes.
The build operation requires the administrator's root identity and creates a package in a new
private output directory. It never writes the authoritative checkout or installed system paths.
"""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import subprocess
import tarfile

p = argparse.ArgumentParser()
p.add_argument('--inputs', type=Path, required=True)
p.add_argument('--output', type=Path, required=True)
p.add_argument('--stage-only', action='store_true')
a = p.parse_args()
if not a.stage_only and os.geteuid() != 0:
    p.error('Package construction requires the administrator-controlled build operation.')
inputs = json.loads(a.inputs.read_text())
out = a.output.resolve()
out.mkdir(mode=0o700, parents=True, exist_ok=False)
stage = out / 'stage'
code = stage / 'usr/local/share/azuracast'
code.mkdir(parents=True)


def archive(name, destination, required_prefix=None):
    artifact = inputs['artifacts'][name]
    data = Path(artifact['path']).read_bytes()
    if hashlib.sha256(data).hexdigest() != artifact['sha256']:
        raise RuntimeError('Input checksum mismatch: ' + name)
    with tarfile.open(fileobj=io.BytesIO(data)) as tar:
        for member in tar:
            path = PurePosixPath(member.name)
            if path.is_absolute() or '..' in path.parts or not member.isfile():
                raise RuntimeError('Unsupported archive member: ' + member.name)
            if required_prefix and not member.name.startswith(required_prefix):
                raise RuntimeError('Unexpected artifact namespace: ' + member.name)
            target = destination / str(path)
            target.parent.mkdir(parents=True, exist_ok=True)
            if target.exists():
                raise RuntimeError('Artifact would replace another input: ' + member.name)
            target.write_bytes(tar.extractfile(member).read())
            target.chmod(0o555 if member.mode & 0o111 else 0o444)


archive('source', code)
archive('vendor', code, 'vendor/')
archive('frontend', code, 'web/static/vite_dist/')
licenses = stage / 'usr/local/share/licenses/azuracast-bsd'
licenses.mkdir(parents=True)
archive('frontend_notices', licenses, 'frontend-licenses/')
shutil.copyfile(code / 'LICENSE.md', licenses / 'LICENSE.md')
composer = json.loads((code / 'composer.lock').read_text())
installed = json.loads((code / 'vendor/composer/installed.json').read_text())
identity = lambda package: (package['version'], package.get('source', {}).get('reference'),
                            package.get('dist', {}).get('reference'))
if installed.get('dev') is not False or {p['name']: identity(p) for p in installed['packages']} != {
        p['name']: identity(p) for p in composer['packages']}:
    raise RuntimeError('Vendor contents do not match the production Composer lock identities')

(licenses / 'composer-packages.json').write_text(json.dumps([
    {key: package.get(key) for key in ['name', 'version', 'source', 'license']}
    for package in composer['packages']], indent=2) + '\n')
if not (code / 'plugins/.gitkeep').is_file():
    raise RuntimeError('The source payload must retain the plugin directory placeholder.')
assets = code / 'web/static/vite_dist'
manifest = json.loads((assets / '.vite/manifest.json').read_text())
for key, item in manifest.items():
    for name in [item['file'], *item.get('css', []), *item.get('assets', [])]:
        rel = PurePosixPath(name)
        if rel.is_absolute() or '..' in rel.parts or not (assets / name).is_file():
            raise RuntimeError('Missing or unsafe frontend asset: ' + key)
    if any(name not in manifest for name in item.get('imports', []) + item.get('dynamicImports', [])):
        raise RuntimeError('Missing frontend import: ' + key)

wrappers = {
    'bin/azuractl': 'azuractl.sh',
    'sbin/azuracast-bootstrap': 'azuracast-bootstrap.sh',
    'etc/rc.d/azuracast': 'azuracast.rc',
    'etc/cron.d/azuracast': 'azuracast.cron',
    'libexec/azuracast/reopen-logs': 'reopen-logs.sh',
    'libexec/azuracast/rotate-logs': 'rotate-logs.sh',
    'etc/azuracast/newsyslog.conf.sample': 'azuracast.newsyslog',
}
for target, source in wrappers.items():
    destination = stage / 'usr/local' / target
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(code / 'freebsd/distribution' / source, destination)
    destination.chmod(0o444 if target.startswith(('etc/cron.d/', 'etc/azuracast/')) else 0o555)

metadata = out / 'metadata'
metadata.mkdir()
package = inputs['manifest']
account_hook = (code / 'freebsd/distribution/post-install.sh').read_text()
stop_hook = '#!/bin/sh\nset -eu\n[ -d /var/db/azuracast/service-state ] || exit 0\n/usr/sbin/service azuracast onestop\n'
package['scripts'] = {'post-install': account_hook, 'post-upgrade': account_hook,
                      'pre-upgrade': stop_hook, 'pre-deinstall': stop_hook}
(metadata / '+MANIFEST').write_text(json.dumps(package, indent=2) + '\n')
files = sorted(path for path in stage.rglob('*') if path.is_file())
ledger = {}
plist = ['@owner root', '@group wheel']
for path in files:
    relative = path.relative_to(stage).as_posix()
    if '\n' in relative or not relative.startswith('usr/local/'):
        raise RuntimeError('Unexpected package path')
    ledger['/' + relative] = hashlib.sha256(path.read_bytes()).hexdigest()
    plist.extend(['@mode ' + format(path.stat().st_mode & 0o777, '04o'), relative.removeprefix('usr/local/')])
for path in sorted(stage.rglob('*'), reverse=True):
    if path.is_dir():
        path.chmod(0o555)
(metadata / 'plist').write_text('\n'.join(plist) + '\n')
(out / 'payload-sha256.json').write_text(json.dumps(ledger, indent=2) + '\n')
(out / 'inputs.json').write_text(json.dumps(inputs, indent=2) + '\n')
if a.stage_only:
    print('Payload staged and asset/namespace checks passed. No package was constructed.')
else:
    packages = out / 'packages'
    packages.mkdir()
    command = ['/usr/local/sbin/pkg', 'create', '-n', '-m', str(metadata), '-p', str(metadata / 'plist'),
               '-r', str(stage), '-o', str(packages), '-t', str(inputs['source_epoch']), '-T', '2']
    subprocess.run(command, check=True)
    result = packages / (package['name'] + '-' + package['version'] + '.pkg')
    actual = json.loads(subprocess.check_output(['/usr/local/sbin/pkg', 'info', '-R', '--raw-format', 'json',
                                                '-F', str(result)]))
    if set(actual['files']) != set(ledger):
        raise RuntimeError('Constructed package file inventory differs from the staged payload')
    # Verify both numeric ownership and every payload byte, rather than trusting owner labels.
    process = subprocess.Popen(['/usr/local/bin/zstd', '-dc', str(result)], stdout=subprocess.PIPE)
    seen = set()
    try:
        with tarfile.open(fileobj=process.stdout, mode='r|') as tar:
            for member in tar:
                if member.uid != 0 or member.gid != 0 or member.mode & 0o6022:
                    raise RuntimeError('Unsafe numeric ownership or archive mode: ' + member.name)
                if member.name in ['+MANIFEST', '+COMPACT_MANIFEST']:
                    continue
                if not member.isfile() or '..' in PurePosixPath(member.name).parts:
                    raise RuntimeError('Unexpected constructed package member')
                name = '/' + member.name.lstrip('/')
                if name not in ledger or hashlib.sha256(tar.extractfile(member).read()).hexdigest() != ledger[name]:
                    raise RuntimeError('Constructed package payload differs: ' + name)
                seen.add(name)
        if process.wait(timeout=30) != 0 or seen != set(ledger):
            raise RuntimeError('Incomplete constructed package payload')
    finally:
        process.stdout.close()
        if process.poll() is None:
            process.terminate()
            process.wait(timeout=10)
    listing = subprocess.check_output(['tar', '-tvf', str(result), '--numeric-owner'], text=True)
    (out / 'archive-inventory.txt').write_text(listing)
    receipt = {'package': str(result), 'sha256': hashlib.sha256(result.read_bytes()).hexdigest(),
               'source_revision': inputs['source_revision'], 'files': len(ledger), 'installed': False}
    (out / 'package-result.json').write_text(json.dumps(receipt, indent=2) + '\n')
    print(json.dumps(receipt, indent=2))
