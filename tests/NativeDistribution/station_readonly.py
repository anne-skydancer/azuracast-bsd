"""Pure sanitizer/no-follow/bounds tests. Never runs the privileged collector."""
import importlib.util,json,os
from pathlib import Path
import subprocess,sys,tempfile
if os.geteuid()==0:raise SystemExit('Existing unprivileged account only')
sys.dont_write_bytecode=True
repo=Path(__file__).resolve().parents[2]
source=repo/'build/qualification/m11-installed/diagnostics/station-start-readonly.py'
spec=importlib.util.spec_from_file_location('diagnostic_fixture',source)
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
canary='SECRET_CANARY_MUST_NOT_LEAVE_PRIVATE_LOG'
safe='azuractl: Dependency or application operation failed (verify private configuration and logs).'
value=module.project_log((safe+'\npassword='+canary+'\n').encode())
assert value['recognized_error_lines']==[safe] and value['unrecognized_nonempty_lines']==1 and canary not in json.dumps(value)
value=module.project_log(json.dumps({'frontend':{'phase':'alive','pid':42,'uid':1002,'password':canary,'argv':[canary]},'backend':{'phase':canary,'pid':canary},'secret':canary}).encode())
assert value['status_projection']=={'frontend':{'phase':'alive','pid':42,'uid':1002},'backend':{}} and canary not in json.dumps(value)
out=Path(tempfile.mkdtemp(prefix='station-readonly-fixtures.',dir=Path.home()/'.cache/azuracast-qualification/application/milestone11'))
path=out/'fixed';path.write_bytes(b'fixture');path.chmod(0o600)
assert module.read_fixed(str(path),os.geteuid())==b'fixture'
cases=['changed_owner','symlink','parent_symlink','hardlink','over_bound']
for label in cases:
    target=path;owner=os.geteuid();maximum=65536
    if label=='changed_owner':owner=0
    elif label=='symlink':target=out/'symlink';target.symlink_to(path)
    elif label=='parent_symlink':
        parent=out/'parent';parent.symlink_to(out,target_is_directory=True);target=parent/'fixed'
    elif label=='hardlink':os.link(path,out/'hardlink')
    elif label=='over_bound':maximum=2
    try:module.read_fixed(str(target),owner,maximum)
    except (ValueError,OSError):pass
    else:raise AssertionError(label)
    if label=='hardlink':(out/'hardlink').unlink()
before=list(out.iterdir())
result=subprocess.run([sys.executable,'-I',str(source)],capture_output=True,text=True)
assert result.returncode!=0 and 'future approved root collector' in result.stderr
assert list(out.iterdir())==before
report={'scope':'pure native sanitizer/no-follow/bounds/entry-refusal fixtures; privileged collector NOT executed',
    'source_safe_error_allowlist_count':len(module.SAFE_ERRORS),'canary_redaction':True,'structured_status_projection':True,
    'regular_file_read':True,'rejected':cases,'unprivileged_entry_refused':True}
(out/'validation.json').write_text(json.dumps(report,indent=2)+'\n')
print(out)
