"""Run every unchanged M4 assertion with explicitly selected private candidate binaries."""
import argparse,importlib.util,os,platform
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('cache',type=Path);p.add_argument('--engine',type=Path,required=True);p.add_argument('--icecast',type=Path,required=True);a=p.parse_args()
if platform.system()!='FreeBSD' or os.getuid()==0:raise SystemExit('Use native unprivileged qualification')
root=Path(__file__).resolve().parents[2];spec=importlib.util.spec_from_file_location('accepted_m4',root/'tests/Broadcast/qualify.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
run=module.Run(a.cache);run.binary=a.engine.resolve();spawn=run.spawn
# Select a dependency artifact; do not alter any accepted assertion or callback fixture.
def candidate_spawn(name,args,**kwargs):
 if Path(args[0]).name=='icecast':args=[a.icecast.resolve(),*args[1:]]
 return spawn(name,args,**kwargs)
run.spawn=candidate_spawn
print('Evidence:',run.folder,flush=True);ok=False
try:ok=run.execute()
except Exception as error:run.results.append({'name':'harness_execution','status':'failed','error':repr(error)});print(repr(error),flush=True)
finally:run.close()
ok=ok and not any(x['status']=='failed' for x in run.results);print('RESULT','PASS' if ok else 'FAIL',flush=True);raise SystemExit(0 if ok else 1)
