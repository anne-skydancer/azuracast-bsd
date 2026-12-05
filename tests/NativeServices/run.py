"""Reproducible focused native lifecycle controls; all state stays under a private output root."""
import argparse,json,os,subprocess
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('output',type=Path);p.add_argument('--php',type=Path,required=True);p.add_argument('--vendor',type=Path,required=True);p.add_argument('--launcher',type=Path,required=True);a=p.parse_args();a.output.mkdir(mode=0o700,parents=True,exist_ok=True);root=Path(__file__).resolve().parents[2];report={}
for name in ['identity','manager','manager_edges','gates','orphan_grace','session','runner_probes','worker_exit']:
 state=a.output/name;state.mkdir(mode=0o700,exist_ok=True)
 args=[a.php,root/'tests/NativeServices'/f'{name}.php',a.vendor,state,a.php,a.launcher]
 if name=='identity':args=[a.php,root/'tests/NativeServices/identity.php',a.vendor,state/'identity-results.json']
 if name in ['runner_probes','worker_exit']:args=[a.php,root/'tests/NativeServices'/f'{name}.php',a.vendor,state,'fixed']
 if name=='orphan_grace':args+=['fixed']
 command=list(map(str,args));env=dict(os.environ,COMPOSER_VENDOR_DIR=str(a.vendor.parent))
 with(a.output/(name+'.log')).open('w')as log:result=subprocess.run(command,cwd=root,env=env,stdout=log,stderr=subprocess.STDOUT,timeout=140)
 report[name]={'command':command,'exit':result.returncode};(a.output/'commands.json').write_text(json.dumps(report,indent=2)+'\n');print(name,result.returncode,flush=True)
 if result.returncode:raise SystemExit(result.returncode)
