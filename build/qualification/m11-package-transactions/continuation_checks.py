"""Focused nonprivileged checks of changed continuation guards; no job execution."""
import ast,copy,hashlib,json,tempfile
from pathlib import Path
src=Path(__file__).parent
tree=ast.parse((src/'continuation-host-template.py.in').read_text())
keep=[]
for node in tree.body:
    if isinstance(node,(ast.Import,ast.ImportFrom)):keep.append(node)
    elif isinstance(node,ast.Assign) and all(isinstance(t,ast.Name) and t.id in ['BASE','THIRD_ROOT','REFERENCE_SHA','THIRD_RESULT_SHA'] for t in node.targets):keep.append(node)
    elif isinstance(node,ast.FunctionDef) and node.name in ['immutable','sha','copy_pinned','verify_third_failure']:keep.append(node)
ns={};exec(compile(ast.Module(body=keep,type_ignores=[]),'actual_continuation_guards','exec'),ns)
third=json.loads((src/'third-result.json').read_text());assert ns['verify_third_failure'](third)==third['package_hashes']
for key,val in [('application_stop_requested',True),('completed_variants',['base']),('inputs','/var/tmp/elsewhere'),('phase','later')]:
    bad=copy.deepcopy(third);bad[key]=val
    try:ns['verify_third_failure'](bad)
    except RuntimeError:pass
    else:raise AssertionError('Changed third state accepted')
for action in ['phase','hash','pair']:
    bad=copy.deepcopy(third)
    if action=='phase':bad['phases']['current-state-preflight']['exit']=0
    elif action=='hash':bad['package_hashes']['base']['sha256']='0'*64
    else:bad['actual_pair_comparison']['status']='failed'
    try:ns['verify_third_failure'](bad)
    except RuntimeError:pass
    else:raise AssertionError('Changed third proof accepted')
# Use only an already readable root-owned base binary; this is a byte copy, not execution.
source=Path('/usr/bin/bsdtar');digest=hashlib.sha256(source.read_bytes()).hexdigest()
with tempfile.TemporaryDirectory(prefix='m11-copy-guard-') as name:
    dest=Path(name)/'copy';ns['copy_pinned'](source,dest,digest)
    assert hashlib.sha256(dest.read_bytes()).hexdigest()==digest
    try:ns['copy_pinned'](source,Path(name)/'wrong','0'*64)
    except RuntimeError:pass
    else:raise AssertionError('Wrong bytes accepted')
text=(src/'continuation-host-template.py.in').read_text()
assert "construct-corrected-packages',['" not in text and 'copy_reference(' not in text and 'build-package.py' not in text
assert text.index("run('database-backup-endpoint-preflight'")<text.index("jail('quiesce-for-private-backup'")
assert "for label,variant in [('base','base'),('upgrade','upgrade'),('rollback','base')]" in text
print(json.dumps({'status':'passed','exact_third_state_accepted_mutations_denied':True,
    'actual_root_owned_regular_byte_copy_hash_contract':True,'constructor_old_reference_walk_absent':True,
    'backup_preflight_before_quiesce':True,'same_corrected_base_final':True,
    'limits':'No private113 archives read as ordinary account; root reuse remains a pre-disruption execution gate'}))
