"""Exercise the actual caller's failed-output handling without jail privileges."""
import ast,importlib.util,json,subprocess,sys,tempfile
from pathlib import Path
from types import SimpleNamespace
here=Path(__file__).parent
spec=importlib.util.spec_from_file_location('safe',here/'snapshot_failure.py')
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
capsule=json.loads(Path(sys.argv[1]).read_text())
assert module.failure_capsule(json.dumps(capsule))==capsule
for wire in ['PRIVATE_MARKER',json.dumps({**capsule,'message':'PRIVATE_MARKER'}),json.dumps({**capsule,'sqlstate':'PRIVATE_MARKER'}),json.dumps({**capsule,'exception_class':'PRIVATE_MARKER'}),'{"status":"failed","status":"failed"}', 'x'*2049]:
    assert module.failure_capsule(wire) is None
tree=ast.parse((here/'transaction_slice.py').read_text())
function=next(x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name=='snapshot')
with tempfile.TemporaryDirectory(prefix='m11-safe-snapshot-') as name:
    work=Path(name)
    context={'json':json,'work':work,'a':SimpleNamespace(inputs=work),
        'failure_capsule':module.failure_capsule,'command':lambda *args,**kw:SimpleNamespace(returncode=1,stdout=json.dumps(capsule))}
    exec(compile(ast.Module(body=[function],type_ignores=[]),'actual_snapshot_caller','exec'),context)
    try:context['snapshot']('failed-query')
    except RuntimeError:pass
    else:raise AssertionError('Failure accepted')
    assert json.loads((work/'failed-query-snapshot.json').read_text())==capsule
    context['command']=lambda *args,**kw:SimpleNamespace(returncode=255,stdout='PRIVATE_MARKER')
    try:context['snapshot']('unknown-output')
    except RuntimeError:pass
    else:raise AssertionError('Unknown output accepted')
    assert not (work/'unknown-output-snapshot.json').exists()
print(json.dumps({'status':'passed','actual_caller_exports_only_validated_capsule':True,
    'unknown_output_not_exported':True,'strict_fields_size_duplicates_and_sensitive_markers_denied':True}))
