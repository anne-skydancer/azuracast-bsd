"""Focused preparation checks; never construct/install packages or invoke services."""
import ast,hashlib,json,os,subprocess,tempfile
from pathlib import Path
r=Path(__file__).resolve().parents[3];src=Path(__file__).parent
for n in ['prepare.py','finish.py','host-template.py.in']:ast.parse((src/n).read_text())
original=(r/'build/qualification/m11-installed/install.sh').read_text();body=original[original.index('mkdir "$inputs/empty-repositories"'):]
header=(src/'install-prefix.sh.in').read_text().replace('__HOSTNAME__','fixture.invalid')
result=subprocess.run(['/bin/sh','-n'],input=header+'\n'+body,text=True,capture_output=True);result.check_returncode()
order=(r/'build/qualification/m11-package-transactions/runtime-order.tsv').read_text().splitlines();assert len(order)==110
names=[line.split('\t')[0] for line in order];assert len(set(names))==110 and 'azuracast-bsd' not in names
for name in ['build-bsd','azuracast-test','../elsewhere']:
 result=subprocess.run(['/usr/local/bin/python3.12','-I',src/'prepare.py','--jail',name,'--hostname','fixture.invalid','--ipv4','192.0.2.1'],capture_output=True,text=True)
 assert result.returncode==2
# Execute ONLY the actual main's first ordinary-user refusal, not its body.
tree=ast.parse((src/'host-template.py.in').read_text());main=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='main')
failure=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='early_failure_capsule')
safe={};exec(compile(ast.Module(body=[failure],type_ignores=[]),'actual_early_failure','exec'),safe)
assert safe['early_failure_capsule'](RuntimeError('Existing application state: clean installation refused'))['failure_code']=='existing_application_data'
assert 'PRIVATE_MARKER' not in json.dumps(safe['early_failure_capsule'](RuntimeError('PRIVATE_MARKER_dsn_password')))
assert safe['early_failure_capsule'](PermissionError('PRIVATE_MARKER'),True,True)['status']=='receipt_export_failed'
import sys
ns={'os':os,'sys':sys};exec(compile(ast.Module(body=[main],type_ignores=[]),'actual_fresh_main','exec'),ns)
try:ns['main']()
except SystemExit:pass
else:raise AssertionError('Ordinary caller admitted')
# Exercise exact previously qualified bootstrap archive decoding read-only.
pkg=Path('/usr/local/poudriere/data/packages/freebsd151-amd64-default-m11deps/All/pkg-2.9.4.pkg')
assert hashlib.sha256(pkg.read_bytes()).hexdigest()=='f90cb66a1a6b6130b37425d351274da53a45944228402238837f770f874fcf6d'
result=subprocess.run(['/usr/bin/bsdtar','-xOf',pkg,'/usr/local/sbin/pkg-static'],capture_output=True);result.check_returncode()
assert hashlib.sha256(result.stdout).hexdigest()=='eb1847c865ec77d43775f571603375d4c6b484781287143b53b11aed03002aa5'
print(json.dumps({'status':'passed','python_syntax':True,'exact_reused_install_body_shell_syntax':True,'runtime_count':110,
 'protected_target_names_and_unprivileged_execution_denied':True,'actual_pkg_bootstrap_archive_and_binary_verified':True,'early_guard_receipt_closed_codes_redact_unknown_error':True,
 'no_package_construction_installation_or_service_operation':True,'limit':'Actual fresh-jail execution requires real target identity and administrator review/approval'}))
