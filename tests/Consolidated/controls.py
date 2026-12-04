"""Consolidated native controls. Preserve accepted assertions and record every exit."""
import argparse,hashlib,json,os,subprocess,time
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('cache',type=Path);p.add_argument('--engine',type=Path,required=True);p.add_argument('--icecast',type=Path,required=True);p.add_argument('--vendor',type=Path);a=p.parse_args();root=Path(__file__).resolve().parents[2];out=a.cache.resolve()/'milestone5e';out.mkdir(exist_ok=True);engine=a.engine.resolve();ice=a.icecast.resolve();commands=[('m4',['python3.12','tests/ApplicationLifecycle/run_m4_control.py',str(Path.home()/'.cache/azuracast-qualification/broadcast'),'--engine',str(engine),'--icecast',str(ice)]),('5b',['python3.12','tests/ApplicationLifecycle/run_application_control.py','5b',str(a.cache),'--engine',str(engine)])]
for mode in ['sequential','shuffle','random']:commands.append(('5c-'+mode,['python3.12','tests/ApplicationLifecycle/run_application_control.py','5c',str(a.cache),'--engine',str(engine),'--order',mode]))
commands.append(('5d-faults',['python3.12','tests/ApplicationLifecycle/run.py',str(a.cache),'--scenario','faults','--engine',str(engine),'--icecast',str(ice)]))
results=[]
for name,cmd in commands:
 if a.vendor and name!='m4':cmd+=['--vendor',str(a.vendor)]
 start=time.time();print('BEGIN',name,flush=True)
 with (out/(name+'-native.txt')).open('w') as log:result=subprocess.run(cmd,cwd=root,stdout=log,stderr=subprocess.STDOUT)
 results.append({'name':name,'command':cmd,'started':start,'ended':time.time(),'exit':result.returncode,'source_revision':subprocess.check_output(['git','rev-parse','HEAD'],cwd=root,text=True).strip(),'engine_sha256':hashlib.sha256(engine.read_bytes()).hexdigest()});(out/'regression-results.json').write_text(json.dumps(results,indent=2)+'\n');print('END',name,result.returncode,flush=True)
 if result.returncode:raise SystemExit(result.returncode)
