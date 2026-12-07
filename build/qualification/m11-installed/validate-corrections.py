"""Targeted native shell control tests; all pkg calls use a recording function."""
import ast
import hashlib
import json
import os
from pathlib import Path
import shlex
import subprocess
import tempfile

repo = Path(__file__).resolve().parents[3]
base = repo / 'build/qualification/m11-installed'
cache = Path.home() / '.cache/azuracast-qualification/application/milestone11'
out = Path(tempfile.mkdtemp(prefix='verified-reuse-checks.', dir=cache))
installer = (base / 'install.sh').read_text()
assert subprocess.run(['/bin/sh', '-n', str(base / 'install.sh')]).returncode == 0
driver = repo / 'tests/NativeDistribution/installed_acceptance.py'
tree = ast.parse(driver.read_text())
calls = [n for n in ast.walk(tree) if isinstance(n, ast.List) and len(n.elts) == 2
         and isinstance(n.elts[0], ast.Constant) and n.elts[0].value == '/bin/freebsd-version']
assert len(calls) == 1 and ast.literal_eval(calls[0]) == ['/bin/freebsd-version', '-u']
previous = cache / 'installed-acceptance.ypm7cl_x/payload'
rows = [line.split('\t')[:3] for line in (previous / 'install-order.tsv').read_text().splitlines()]
manifest = json.loads((previous / 'inputs.json').read_text())['manifest']
rows.append([manifest['name'], manifest['version'], manifest['name'] + '-' + manifest['version'] + '.pkg'])
assert len(rows) == 111
cases = '\n'.join('        ' + shlex.quote(name) + '|' + shlex.quote(filename)
    + ') qname=' + shlex.quote(name) + '; qversion=' + shlex.quote(version) + ';;' for name, version, filename in rows)
mock = r'''
MOCK_FIXED=''
mock_pkg()
{
    local qcmd qkind qselector qformat qname qversion qfilename qdrift
    [ "$1" = -C ] || return 90
    shift 2
    printf '%s' "$1" >> "$MOCK_LOG"
    for qarg in "${@}"; do printf '\t%s' "$qarg" >> "$MOCK_LOG"; done
    printf '\n' >> "$MOCK_LOG"
    qcmd=$1
    shift
    case "$qcmd" in
    query)
        if [ "$1" = '%n|%v' ]; then cat "$MOCK_INVENTORY"; return 0; fi
        qkind=installed
        if [ "$1" = -F ]; then qkind=archive; qfilename=${2##*/}; qselector=$qfilename; qformat=$3
        else qformat=$1; qselector=$2; fi
        case "$qselector" in
__CASES__
            *) return 91;;
        esac
        qdrift=no
        if [ "$qkind" = installed ] && [ "$qname" = postgresql18-server ]; then
            case "$MOCK_FIXED" in *'|postgresql18-server|'*) ;; *) qdrift=yes;; esac
            [ "$MOCK_MODE" != unrepaired_metadata ] || qdrift=yes
        fi
        case "$qformat" in
            identity*) printf 'identity|%s|%s|databases/frozen|FreeBSD:15:amd64|/usr/local\n' "$qname" "$qversion";;
            option*)
                if [ "$qdrift" = yes ] && { [ "$MOCK_MODE" = llvm_mismatch ] || [ "$MOCK_MODE" = unrepaired_metadata ]; }; then
                    printf 'option|LLVM|on\n'
                else printf 'option|LLVM|off\n'; fi;;
            file*)
                if [ "$qdrift" = yes ] && [ "$MOCK_MODE" = manifest_mismatch ]; then
                    printf 'file|/usr/local/frozen/%s|different-registered-checksum\n' "$qname"
                else printf 'file|/usr/local/frozen/%s|frozen-registered-checksum\n' "$qname"; fi;;
            *) printf '%s|frozen-%s\n' "${qformat%%|*}" "$qname";;
        esac;;
    add)
        [ "$1" = -f ] || return 92
        qfilename=${2##*/}
        case "$qfilename" in
__CASES__
            *) return 93;;
        esac
        MOCK_FIXED="$MOCK_FIXED|$qname|";;
    check)
        [ "$1" = -s ] || return 94
        shift
        if [ "$#" -eq 111 ]; then [ "$MOCK_MODE" != final_payload_failure ] || return 37
        elif [ "$1" = postgresql18-server ] && [ "$MOCK_MODE" = payload_mismatch ]; then
            case "$MOCK_FIXED" in *'|postgresql18-server|'*) ;; *) return 38;; esac
        fi;;
    *) return 95;;
    esac
}
'''.replace('__CASES__', cases)
# The real installer is not invoked or bypassed. Only its metadata/decision/final
# verification fragment runs in private scratch with every pkg call substituted.
fragment = installer[installer.index('package_snapshot()'):]
fragment = fragment.replace('/usr/local/sbin/pkg', 'mock_pkg')
script = out / 'exact-fragment-with-recording-function.sh'
script.write_text('set -eu\ninputs=$1\n' + mock + fragment)
results = {}
for mode in ['reuse_exact', 'llvm_mismatch', 'manifest_mismatch', 'payload_mismatch', 'unrepaired_metadata', 'final_payload_failure']:
    fixture = out / mode; (fixture / 'packages').mkdir(parents=True)
    ledger = []
    for name, version, filename in rows:
        data = ('Inert fixture archive bytes for ' + name).encode()
        (fixture / 'packages' / filename).write_bytes(data)
        ledger.append('\t'.join([name, version, filename, hashlib.sha256(data).hexdigest()]))
    (fixture / 'install-order.tsv').write_text('\n'.join(ledger) + '\n')
    inventory = fixture / 'inventory'; inventory.write_text(''.join(name + '|' + version + '\n' for name, version, filename in rows))
    log = fixture / 'calls.tsv'
    environment = dict(os.environ, MOCK_LOG=str(log), MOCK_MODE=mode, MOCK_INVENTORY=str(inventory))
    process = subprocess.run(['/bin/sh', str(script), str(fixture)], env=environment, capture_output=True, text=True)
    trace = [line.split('\t') for line in log.read_text().splitlines()]
    adds = [row for row in trace if row[0] == 'add']
    full_checks = [row for row in trace if row[:3] == ['check', 'check', '-s'] and len(row[3:]) == 111]
    if mode in ['unrepaired_metadata', 'final_payload_failure']:
        assert process.returncode != 0 and 'PASS:' not in process.stdout, (mode, process.stdout, process.stderr)
    else:
        assert process.returncode == 0, (mode, process.stdout, process.stderr)
        assert len(full_checks) == 1 and full_checks[0][3:] == [row[0] for row in rows]
    assert len(adds) == (1 if mode in ['llvm_mismatch', 'manifest_mismatch', 'payload_mismatch', 'unrepaired_metadata'] else 0), (mode, adds)
    if adds: assert Path(adds[0][-1]).name == 'postgresql18-server-18.7.pkg'
    results[mode] = dict(exit=process.returncode, exact_archive_replacements=len(adds), full_selected_payload_checks=len(full_checks))
(out / 'validation.json').write_text(json.dumps(dict(scope='Targeted metadata/reuse and payload decision controls; recording pkg function only',
    probe=['/bin/freebsd-version', '-u'], selected_packages=111, cases=results,
    privileged_execution=False, packages_installed=False, application_checks_repeated=False), indent=2) + '\n')
print(out)
