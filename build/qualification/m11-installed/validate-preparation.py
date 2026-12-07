"""Artifact-only native controls. Never invokes a privileged launcher or batch operation."""
import ast
import hashlib
import io
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import tarfile
import tempfile

repo = Path(__file__).resolve().parents[3]
out = Path(tempfile.mkdtemp(prefix='acceptance-review-checks.', dir=Path.home() / '.cache/azuracast-qualification/application/milestone11'))
base = repo / 'build/qualification/m11-installed'
report = {}
for path in list(base.rglob('*.sh')) + [base / 'scoped-access/runner', base / 'scoped-access/m11-installed-acceptance']:
    result = subprocess.run(['/bin/sh', '-n', str(path)], capture_output=True, text=True)
    assert result.returncode == 0, (path, result.stderr)
    report[str(path.relative_to(repo))] = dict(shell_syntax='passed')
for path in list(base.rglob('*.py')) + [repo / 'tests/NativeDistribution/installed_acceptance.py']:
    compile(path.read_text(), str(path), 'exec')
php = Path.home() / '.cache/azuracast-qualification/application/milestone6/profile/bin/php'
result = subprocess.run([str(php), '-l', str(repo / 'tests/NativeDistribution/installed_slice.php')], capture_output=True, text=True)
assert result.returncode == 0
for name, args in {
    'host_batch_denied': ['/bin/sh', str(base / 'host-batch.sh')],
    'installer_denied': ['/bin/sh', str(base / 'install.sh')],
    'constructor_denied': ['python3.12', str(base / 'construct.py'), str(out)],
    'scoped_runner_denied': ['/bin/sh', str(base / 'scoped-access/runner'), 'start'],
    'installed_runner_denied': ['python3.12', str(repo / 'tests/NativeDistribution/installed_acceptance.py'),
                                'before-boot', '--inputs', str(out), '--evidence', str(out / 'must-not-exist')],
}.items():
    result = subprocess.run(args, capture_output=True, text=True)
    assert result.returncode != 0, name
    report[name] = dict(exit=result.returncode, refused=True)
assert not (out / 'must-not-exist').exists()

# Execute the exact member/type/checksum sections, in user-owned scratch storage.
# No privileged guard is bypassed: the extracted fragment contains data inspection
# and extraction only, and is forbidden from containing any lifecycle/build command.
host = (base / 'host-batch.sh').read_text()
inspection = host[host.index('member_name()'):host.index('jls -j azuracast-test -n jid')]
extraction = host[host.index('tar -xf "$work/acceptance.tar.gz"'):host.index('tool_count=0')]
extraction = extraction.replace('/jails/build-bsd$build', '$stage')
snippet = 'set -eu\nPATH=/sbin:/bin:/usr/sbin:/usr/bin:/usr/local/sbin:/usr/local/bin\nexport PATH\nwork=$1\nstage=$2\n' + inspection + extraction
assert not re.search(r'(?m)^\s*(?:/[^ ]*/)?(jexec|service|su|doas|daemon|pkg)(?:\s|$)', snippet)
script = out / 'inspect-exact-fragment.sh'; script.write_text(snippet)

def archive_case(name, mutation=None):
    work = out / name; work.mkdir(); stage = work / 'stage'; stage.mkdir()
    entries = [('construct.py', b'# This member must never execute.\n'), ('bundle-files.json', b'{}\n')]
    ledger = ''.join(hashlib.sha256(data).hexdigest() + '\t' + member + '\n' for member, data in entries).encode()
    entries.append(('bundle-files.tsv', ledger))
    if mutation == 'unlisted': entries.append(('install.sh', b'unlisted\n'))
    if mutation == 'tampered': entries[0] = ('construct.py', b'changed\n')
    if mutation == 'duplicate': entries.append(entries[0])
    if mutation in ['../escape', '/absolute', 'packages/../escape.pkg']: entries.append((mutation, b'bad\n'))
    with tarfile.open(work / 'acceptance.tar.gz', 'w:gz') as archive:
        for member, data in entries:
            info = tarfile.TarInfo(member); info.mode = 0o644; info.size = len(data)
            archive.addfile(info, io.BytesIO(data))
        if mutation in ['symlink', 'hardlink']:
            info = tarfile.TarInfo('install.sh'); info.type = tarfile.SYMTYPE if mutation == 'symlink' else tarfile.LNKTYPE
            info.linkname = 'construct.py'; archive.addfile(info)
    result = subprocess.run(['/bin/sh', str(script), str(work), str(stage)], capture_output=True, text=True)
    assert (result.returncode == 0) == (mutation is None), (name, result.stdout, result.stderr)
    return dict(exit=result.returncode, expected='accept' if mutation is None else 'reject')

report['archive_controls'] = {name: archive_case(name, mutation) for name, mutation in [
    ('valid', None), ('unlisted', 'unlisted'), ('tampered', 'tampered'), ('duplicate', 'duplicate'),
    ('traversal', '../escape'), ('absolute', '/absolute'), ('nested_traversal', 'packages/../escape.pkg'),
    ('symlink', 'symlink'), ('hardlink', 'hardlink')]}

tree = ast.parse((repo / 'tests/NativeDistribution/installed_acceptance.py').read_text())
functions = [node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == 'read_regular']
namespace = dict(os=os, stat=stat)
exec(compile(ast.Module(body=functions, type_ignores=[]), '<exact read_regular function>', 'exec'), namespace)
read = namespace['read_regular']
regular = out / 'regular'; regular.write_bytes(b'fixed data')
assert read(regular, 100, os.getuid()) == b'fixed data'
link = out / 'link'; link.symlink_to(regular)
hardlink = out / 'evidence-hardlink'; os.link(regular, hardlink)
fifo = out / 'fifo'; os.mkfifo(fifo)
single = out / 'single'; single.write_bytes(b'fixed data')
checks = {}
for label, path, maximum, owner in [('symlink', link, 100, os.getuid()), ('hardlink', hardlink, 100, os.getuid()),
    ('fifo', fifo, 100, os.getuid()), ('oversize', single, 1, os.getuid()), ('wrong_owner', single, 100, 0)]:
    try: read(path, maximum, owner)
    except (OSError, RuntimeError): checks[label] = 'rejected'
    else: raise RuntimeError('Evidence safety control failed: ' + label)
report['evidence_reads'] = checks
report['privileged_execution'] = False
report['installed_execution'] = False
report['live_policy_changed'] = False
(out / 'validation.json').write_text(json.dumps(report, indent=2) + '\n')
print(out)
