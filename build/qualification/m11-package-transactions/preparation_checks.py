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
for script,args in [('verify_app_payload.py',['/var/tmp/m11-transactions-inputs.INERT','exact']),('transaction_slice.py',['preflight','--variant','initial','--inputs','/var/tmp/m11-transactions-inputs.INERT','--evidence','/var/tmp/m11-transactions-evidence.INERT'])]:
 result=subprocess.run([sys.executable,'-I',str(r/script),*args],capture_output=True,text=True)
 assert result.returncode!=0 and ('qualification jail root only' in result.stderr or 'Administrator execution only' in result.stderr),result.stderr
checks['unprivileged_execution_refused_before_any_operation']=True
print(json.dumps(checks,indent=2))
