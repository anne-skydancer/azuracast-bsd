"""Nonprivileged reuse guards; no real candidate archive access/construction/installation."""
import copy,hashlib,importlib.util,json,os
from pathlib import Path
import subprocess,sys,tempfile
if os.geteuid()==0:raise SystemExit('Existing unprivileged account only')
sys.dont_write_bytecode=True
repo=Path(__file__).resolve().parents[2];base=repo/'build/qualification/m11-installed'
spec=importlib.util.spec_from_file_location('reuse_fixture',base/'reuse-candidates.py')
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
contract=json.loads((base/'candidate-reuse.json').read_text())
cache=Path.home()/'.cache/azuracast-qualification/application/milestone11'
inputs=json.loads((cache/'installed-acceptance.3b2qsuay/payload/inputs.json').read_text())
out=Path(tempfile.mkdtemp(prefix='candidate-reuse-regression.',dir=cache));report={'scope':'inert files + frozen reviewed provenance only; no actual private archive read or root operation','cases':{}}
module.verify_contract(contract,inputs)
report['cases']['original_two_variant_provenance']=True
for label in ['foreign_source','wrong_hash','wrong_basename','missing_upgrade','wrong_source_revision','wrong_packaging_revision','wrong_tool_hash','wrong_file_count']:
    c=copy.deepcopy(contract);i=copy.deepcopy(inputs)
    if label=='foreign_source':c['source_build_directory']='/root/foreign'
    elif label=='wrong_hash':c['candidates']['base']['sha256']='0'*64
    elif label=='wrong_basename':c['candidates']['base']['filename']='../foreign'
    elif label=='missing_upgrade':del c['candidates']['upgrade']
    elif label=='wrong_source_revision':i['source_revision']='different'
    elif label=='wrong_packaging_revision':i['packaging_tools']['revision']='different'
    elif label=='wrong_tool_hash':i['packaging_tools']['files']['build-package.py']='0'*64
    elif label=='wrong_file_count':c['candidates']['base']['normalization']['files']=1
    try:module.verify_contract(c,i)
    except ValueError:report['cases']['reject_'+label]=True
    else:raise AssertionError(label)
p=out/'inert.pkg';p.write_bytes(b'INERT fixture only NEVER INSTALL');p.chmod(0o400);digest=module.sha(p)
module.verify_artifact(p,digest,os.geteuid());report['cases']['exact_inert_bytes']=True
for label in ['wrong_hash','wrong_owner','symlink','hardlink','writable','empty']:
    target=p;expected=digest;uid=os.geteuid()
    if label=='wrong_hash':expected='0'*64
    elif label=='wrong_owner':uid=0
    elif label=='symlink':target=out/'link';target.symlink_to(p)
    elif label=='hardlink':os.link(p,out/'hardlink')
    elif label=='writable':p.chmod(0o666)
    elif label=='empty':target=out/'empty';target.write_bytes(b'');target.chmod(0o400)
    try:module.verify_artifact(target,expected,uid)
    except ValueError:report['cases']['reject_'+label]=True
    else:raise AssertionError(label)
    if label=='hardlink':(out/'hardlink').unlink()
    if label=='writable':p.chmod(0o400)
result=subprocess.run([sys.executable,'-I',str(base/'reuse-candidates.py'),str(out)],capture_output=True,text=True)
assert result.returncode!=0 and 'Root administrator batch' in result.stderr
report['cases']['production_entry_refuses_unprivileged_execution']=True
host=(base/'host-batch.sh').read_text()
assert 'python3.12 -I "$build/construct.py"' not in host and 'python3.12 -I "$build/reuse-candidates.py"' in host
for name,digest in module.PINS.values():assert name in host and digest in host
for name in ['host-batch.sh','install.sh','scoped-access/rearm-review-only.sh.in']:
    subprocess.run(['/bin/sh','-n',str(base/name)],check=True)
report['cases']['fixed_root_copy_pins_no_reconstruction_and_shell_syntax']=True
(out/'validation.json').write_text(json.dumps(report,indent=2)+'\n');print(out)
