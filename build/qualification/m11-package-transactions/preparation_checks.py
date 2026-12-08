"""Pure contract and refusal checks only; no package or service tool invocation."""
import ast,json,subprocess,sys
from pathlib import Path
r=Path(__file__).resolve().parent
file=r/'verify_app_payload.py';tree=ast.parse(file.read_text())
selected=[x for x in tree.body if (isinstance(x,ast.Assign) and any(isinstance(v,ast.Name) and v.id=='QUALIFIED_DELTAS' for v in x.targets)) or (isinstance(x,ast.FunctionDef) and x.name=='expected_file')]
ns={};exec(compile(ast.Module(body=selected,type_ignores=[]),str(file),'exec'),ns)
f=ns['expected_file'];php='/usr/local/share/azuracast/backend/src/Bootstrap/NativeConfiguration.php';cli='/usr/local/share/azuracast/backend/bin/azuractl'
assert f(php,'registered-with-deltas','old',0o444)==('6c1d733ebc2ff11972b2a27c8d4c949efae94cbac33d8debfcf59ac2596a76e6',0o555)
assert f(cli,'registered-with-deltas','old',0o555)==('100caac2fe12a1f0cbc31c6128fbc53bc39a44c041a42b91578f9a29760434fd',0o555)
assert f('/usr/local/share/azuracast/other.php','registered-with-deltas','unchanged',0o444)==('unchanged',0o444)
assert f(php,'exact','new-archive-hash',0o444)==('new-archive-hash',0o444)
assert f(cli,'exact','new-cli-hash',0o555)==('new-cli-hash',0o555)
checks={'exact_two_qualified_delta_hashes_and_0555_modes':True,'all_other_preflight_modes_and_hashes_unchanged':True,'new_archives_have_no_delta_exceptions':True}
pair = ast.parse((r/'construct_pair.py').read_text())
module = ast.Module(body=[x for x in pair.body if isinstance(x,ast.FunctionDef) and x.name=='compare_records'],type_ignores=[])
import copy,hashlib
scope={'copy':copy,'hashlib':hashlib,'json':json};exec(compile(module,'construct_pair.py','exec'),scope)
left={'payload':{'/usr/local/example':['hash',4,0o444,0,0,'root','wheel',123]},'manifest':{'version':'1.0','scripts':{'pre-install':'stop','pre-deinstall':'stop','post-install':'accounts'}}}
right=copy.deepcopy(left);right['manifest']['version']='1.0_1'
assert scope['compare_records'](left,right)['status']=='passed'
for mutate in ['payload','mode','hook','identity']:
 bad=copy.deepcopy(right)
 if mutate=='payload':bad['payload']['/usr/local/example'][0]='changed'
 elif mutate=='mode':bad['payload']['/usr/local/example'][2]=0o555
 elif mutate=='hook':bad['manifest']['scripts']['pre-install']='changed'
 else:bad['manifest']['version']='unrelated'
 try:scope['compare_records'](left,bad);denied=False
 except RuntimeError:denied=True
 assert denied
checks['actual_pair_comparator_rejects_payload_mode_hook_or_identity_changes']=True
# Exact recorded failed-state contract; no root file is accessed by this fixture.
host=ast.parse((r/'host-template.py.in').read_text())
module=ast.Module(body=[x for x in host.body if isinstance(x,ast.FunctionDef) and x.name=='verify_failed_attempt'],type_ignores=[])
ns={'PREVIOUS_ROOT':Path('/root/m11-package-transactions.3xmpYK7G')};exec(compile(module,'host-template.py.in','exec'),ns)
failed={'status':'failed','root_evidence':str(ns['PREVIOUS_ROOT']),'qualification_revision':'3c4bcd1a3875ef392a8dee0770f3f07a7edf1915','phase':'freeze-validation','phases':{},'completed_variants':[],'package_hashes':None,'application_stop_requested':False,'exit_status':1,'failure_reason':'Unsafe root-private file'}
ns['verify_failed_attempt'](failed)
for key,value in [('phases',{'construct':{'exit':0}}),('package_hashes',{}),('application_stop_requested',True),('completed_variants',['base']),('phase','install'),('root_evidence','/root/other'),('status','passed')]:
 bad=copy.deepcopy(failed);bad[key]=value
 try:ns['verify_failed_attempt'](bad);denied=False
 except RuntimeError:denied=True
 assert denied
checks['second_attempt_refuses_prior_build_stop_install_or_wrong_evidence_state']=True
import stat
assert stat.S_ISLNK(Path('/usr/bin/tar').lstat().st_mode)
assert stat.S_ISREG(Path('/usr/bin/bsdtar').lstat().st_mode)
assert hashlib.sha256(Path('/usr/bin/bsdtar').read_bytes()).hexdigest()=='a36ea9dd8ef47029b8116c43b82b2c76f75b7b5c1134fe2f218cc0743ef2cc90'
checks['actual_bsdtar_regular_file_and_exact_native_alias_distinguished']=True
for script,args in [('verify_app_payload.py',['/var/db/m11-transactions-inputs.INERT','exact']),('transaction_slice.py',['preflight','--variant','initial','--inputs','/var/db/m11-transactions-inputs.INERT','--evidence','/var/db/m11-transactions-evidence.INERT'])]:
 result=subprocess.run([sys.executable,'-I',str(r/script),*args],capture_output=True,text=True)
 assert result.returncode!=0 and ('qualification jail root only' in result.stderr or 'Administrator execution only' in result.stderr),result.stderr
checks['unprivileged_execution_refused_before_any_operation']=True
print(json.dumps(checks,indent=2))
