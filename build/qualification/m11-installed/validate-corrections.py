"""Targeted control-flow checks only; pkg is replaced by a private recording stub."""
import ast
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile

repo = Path(__file__).resolve().parents[3]
base = repo / 'build/qualification/m11-installed'
cache = Path.home() / '.cache/azuracast-qualification/application/milestone11'
out = Path(tempfile.mkdtemp(prefix='acceptance-corrections-checks.', dir=cache))
installer = (base / 'install.sh').read_text()
result = subprocess.run(['/bin/sh', '-n', str(base / 'install.sh')], capture_output=True, text=True)
assert result.returncode == 0
driver = repo / 'tests/NativeDistribution/installed_acceptance.py'
tree = ast.parse(driver.read_text())
version_calls = [node for node in ast.walk(tree) if isinstance(node, ast.List)
                 and len(node.elts) == 2 and isinstance(node.elts[0], ast.Constant)
                 and node.elts[0].value == '/bin/freebsd-version']
assert len(version_calls) == 1 and ast.literal_eval(version_calls[0]) == ['/bin/freebsd-version', '-u']
compile(driver.read_text(), str(driver), 'exec')

previous = cache / 'installed-acceptance.210or8_v/payload'
selected = [line.split('\t')[:3] for line in (previous / 'install-order.tsv').read_text().splitlines()]
manifest = json.loads((previous / 'inputs.json').read_text())['manifest']
selected.append([manifest['name'], manifest['version'], manifest['name'] + '-' + manifest['version'] + '.pkg'])
assert len(selected) == 111
stub = out / 'recording-pkg'
stub.write_text('''#!/usr/local/bin/python3.12
import json, os, sys
from pathlib import Path
args = sys.argv[1:]
assert args[:1] == ['-C']
args = args[2:]
with open(os.environ['M11_MOCK_LOG'], 'a') as log:
    log.write(json.dumps(args) + '\\n')
rows = json.loads(Path(os.environ['M11_MOCK_ROWS']).read_text())
mode = os.environ['M11_MOCK_MODE']
if args[0] == 'query':
    assert args == ['query', '%n|%v']
    print('\\n'.join(name + '|' + version for name, version, filename in rows
        if not (mode == 'missing_selected' and name == 'postgresql18-server')))
elif args[0] == 'add':
    assert args[:2] == ['add', '-f'] and len(args) == 3
elif args[0] == 'check':
    assert args == ['check', '-s', *[row[0] for row in rows]]
    if mode == 'checksum_failure': sys.exit(37)
else:
    raise RuntimeError('Unexpected mocked operation')
''')
stub.chmod(0o700)
# This private copy changes only the pkg executable location; the installed
# script and all real package/service operations remain unexecuted.
fragment = installer[installer.index("tab=$(printf '\\t')"):]
fragment = fragment.replace('/usr/local/sbin/pkg', str(stub))
script = out / 'exact-install-loop-with-recording-stub.sh'
script.write_text('set -eu\ninputs=$1\n' + fragment)
rows = out / 'selected.json'; rows.write_text(json.dumps(selected))
results = {}
for mode in ['matching_versions', 'checksum_failure', 'missing_selected', 'bad_archive']:
    fixture = out / mode; (fixture / 'packages').mkdir(parents=True)
    ledger = []
    for name, version, filename in selected:
        data = ('Inert fixture bytes: ' + name + '\n').encode()
        (fixture / 'packages' / filename).write_bytes(data)
        ledger.append('\t'.join([name, version, filename, hashlib.sha256(data).hexdigest()]))
    (fixture / 'install-order.tsv').write_text('\n'.join(ledger) + '\n')
    if mode == 'bad_archive': (fixture / 'packages' / selected[0][2]).write_bytes(b'changed\n')
    log = fixture / 'calls.jsonl'
    environment = dict(os.environ, M11_MOCK_LOG=str(log), M11_MOCK_ROWS=str(rows), M11_MOCK_MODE=mode)
    process = subprocess.run(['/bin/sh', str(script), str(fixture)], env=environment, capture_output=True, text=True)
    calls = [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []
    adds = [call for call in calls if call[0] == 'add']
    checks = [call for call in calls if call[0] == 'check']
    if mode == 'matching_versions':
        assert process.returncode == 0 and len(adds) == 111 and len(checks) == 1
        assert [Path(call[2]).name for call in adds] == [row[2] for row in selected]
        assert checks[0][2:] == [row[0] for row in selected]
    else:
        assert process.returncode != 0 and 'PASS:' not in process.stdout
        if mode == 'bad_archive': assert not adds and not checks
        if mode == 'missing_selected': assert not checks
        if mode == 'checksum_failure': assert len(checks) == 1
    results[mode] = dict(exit=process.returncode, exact_archive_adds=len(adds), full_set_checksum_checks=len(checks))
report = dict(scope='Targeted syntax/argv and mocked package-control-flow checks; no package construction, installation or service operation',
              userland_probe=['/bin/freebsd-version', '-u'], selected_packages=111, cases=results,
              application_revision='dae587a367e56479aba2202de0fb7312b9dd08ab', privileged_execution=False)
(out / 'validation.json').write_text(json.dumps(report, indent=2) + '\n')
print(out)
