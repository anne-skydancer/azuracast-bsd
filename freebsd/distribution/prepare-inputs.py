"""Freeze native distribution inputs from a Git revision; never construct/install packages."""
import argparse
import gzip
import hashlib
import io
import json
from pathlib import Path
import subprocess
import tarfile

p = argparse.ArgumentParser()
p.add_argument('--revision', default='HEAD')
p.add_argument('--output', type=Path, required=True)
p.add_argument('--manifest-template', type=Path, required=True)
p.add_argument('--vendor', type=Path, required=True)
p.add_argument('--vendor-sha256', required=True)
p.add_argument('--frontend-record', type=Path, required=True)
p.add_argument('--frontend-notices-record', type=Path, required=True)
a = p.parse_args()
root = Path(__file__).resolve().parents[2]
revision = subprocess.check_output(['git', 'rev-parse', a.revision + '^{commit}'], cwd=root, text=True).strip()
epoch = int(subprocess.check_output(['git', 'show', '-s', '--format=%ct', revision], cwd=root, text=True))
date = subprocess.check_output(['git', 'show', '-s', '--format=%cI', revision], cwd=root, text=True).strip()
out = a.output.resolve()
out.mkdir(mode=0o700, parents=True, exist_ok=False)
raw = subprocess.check_output(['git', 'archive', '--format=tar', revision], cwd=root)
allowed_roots = {'backend', 'freebsd', 'resources', 'translations', 'util', 'web', 'plugins', 'frontend', 'engine'}
allowed_files = {'composer.json', 'composer.lock', '.node-version', 'package.json', 'package-lock.json',
                 'biome.json', 'vite.config.js', 'tsconfig.json', 'jsconfig.json', 'gettext.config.cjs'}
members = {}
with tarfile.open(fileobj=io.BytesIO(raw)) as archive:
    for member in archive:
        parts = Path(member.name).parts
        if member.isdir() or not (parts[0] in allowed_roots or member.name in allowed_files):
            continue
        if not member.isfile() or Path(member.name).is_absolute() or '..' in parts:
            raise RuntimeError('Unsupported source member: ' + member.name)
        members[member.name] = (archive.extractfile(member).read(), 0o555 if member.mode & 0o111 else 0o444)
# Git's release export-ignore excludes Markdown; include the license explicitly from the same commit.
members['LICENSE.md'] = (subprocess.check_output(['git', 'show', revision + ':LICENSE.md'], cwd=root), 0o444)
# A detached export or historical SHA has no unambiguous branch. Never label it as a milestone.
gitinfo = f'COMMIT_LONG={revision}\nCOMMIT_DATE="{date}"\n'
head = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=root, text=True).strip()
if revision == head:
    branch = subprocess.check_output(['git', 'branch', '--show-current'], cwd=root, text=True).strip()
    if branch and all(c.isascii() and (c.isalnum() or c in '._/-') for c in branch):
        gitinfo += f'BRANCH={branch}\n'
members['.gitinfo'] = (gitinfo.encode(), 0o444)
if 'plugins/.gitkeep' not in members:
    raise RuntimeError('Source archive omitted the required empty plugins directory placeholder')
source = out / ('azuracast-source-' + revision[:12] + '.tar.gz')
with source.open('xb') as handle, gzip.GzipFile(fileobj=handle, mode='wb', mtime=epoch) as compressed:
    with tarfile.open(fileobj=compressed, mode='w') as archive:
        for name, (data, mode) in sorted(members.items()):
            member = tarfile.TarInfo(name)
            member.uid = member.gid = 0
            member.uname = 'root'
            member.gname = 'wheel'
            member.mode, member.mtime, member.size = mode, epoch, len(data)
            archive.addfile(member, io.BytesIO(data))


def artifact(path):
    return {'path': str(path.resolve()), 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}


if artifact(a.vendor)['sha256'] != a.vendor_sha256:
    raise RuntimeError('Production vendor checksum differs from the approved artifact')
frontend = json.loads(a.frontend_record.read_text())
notices = json.loads(a.frontend_notices_record.read_text())
for record in [frontend, notices]:
    if hashlib.sha256(Path(record['archive']).read_bytes()).hexdigest() != record['sha256']:
        raise RuntimeError('Prepared frontend artifact checksum mismatch')
variant = root / 'audit/2026-12-07/milestone-11/frontend-source-integration/frontend-source-variant-final.json'
for item in json.loads(variant.read_text())['changes']:
    if hashlib.sha256(members[item['path']][0]).hexdigest() != item['candidate_sha256']:
        raise RuntimeError('Source revision does not match the prebuilt frontend inputs: ' + item['path'])
manifest = json.loads(a.manifest_template.read_text())
manifest['version'] = '0.11.0.' + str(epoch) + '.g' + revision[:12]
manifest['desc'] = 'Native FreeBSD application candidate; installed consolidated M11 acceptance pending.'
manifest['annotations'] = {'source_commit': revision, 'frontend_manifest_sha256':
    frontend['files']['.vite/manifest.json']['sha256'], 'frontend_notice_archive_sha256': notices['sha256'],
    'qualification': 'Candidate; shared native source integration qualified, installed acceptance pending.',
    'runtime_dependency_pins': 'runtime2 immutable candidate .real_1796595005; no production promotion.'}
inputs = {'source_revision': revision, 'source_epoch': epoch, 'manifest': manifest,
          'artifacts': {'source': artifact(source), 'vendor': artifact(a.vendor),
                        'frontend': artifact(Path(frontend['archive'])),
                        'frontend_notices': artifact(Path(notices['archive']))}}
tool_revision = head
tool_hashes = {}
for name in ['build-package.py', 'package_archive.py']:
    path = root / 'freebsd/distribution' / name
    committed = subprocess.check_output(['git', 'show', tool_revision + ':freebsd/distribution/' + name], cwd=root)
    if path.read_bytes() != committed:
        raise RuntimeError('Commit packaging tools before freezing their provenance: ' + name)
    tool_hashes[name] = hashlib.sha256(committed).hexdigest()
inputs['packaging_tools'] = {'revision': tool_revision, 'source_directory': 'freebsd/distribution', 'files': tool_hashes}
manifest['annotations']['packaging_revision'] = tool_revision
for name, digest in tool_hashes.items():
    manifest['annotations']['packaging_' + name + '_sha256'] = digest
(out / 'inputs.json').write_text(json.dumps(inputs, indent=2) + '\n')
(out / 'source-members.json').write_text(json.dumps({name: hashlib.sha256(data).hexdigest()
    for name, (data, _) in sorted(members.items())}, indent=2) + '\n')
print('Pinned source, vendor and frontend inputs prepared. No package was constructed: ' + str(out / 'inputs.json'))
