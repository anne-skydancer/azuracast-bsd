from pathlib import Path
import subprocess,time,json,hashlib
c=Path.home()/'.cache/azuracast-qualification/application';d=c/'milestone6';r=d/'qualification-source';cache=d/'profile';engine=c/'milestone5e/engine-target/release/azuracast-engine';ice=c/'milestone5d/icecast-source/icecast-2.5.0/src/icecast';vendor=c/'milestone5e/vendor/autoload.php';b=d/'broadcast-profile';commands=[('m4',['python3.12','tests/ApplicationLifecycle/run_m4_control.py',str(b),'--engine','/repos/azuracast-bsd/engine/target/release/azuracast-engine','--icecast',str(ice)])]
for kind,modes in [('5b',[None]),('5c',['sequential','shuffle','random'])]:
 for mode in modes:
  cmd=['python3.12','tests/ApplicationLifecycle/run_application_control.py',kind,str(cache),'--engine',str(engine),'--vendor',str(vendor)]
  if mode:cmd+=['--order',mode]
  commands.append((kind+('-'+mode if mode else ''),cmd))
commands.extend([('5d',['python3.12','tests/ApplicationLifecycle/run.py',str(cache),'--scenario','faults','--engine',str(engine),'--icecast',str(ice),'--vendor',str(vendor)]),('unit',['python3.12','tests/Consolidated/run_codeception.py',str(cache),'--engine',str(engine),'--vendor',str(vendor),'--suite','unit']),('readiness',['python3.12','tests/Consolidated/run_readiness.py',str(cache),'--engine',str(engine),'--vendor',str(vendor)])])
results=[]
for name,cmd in commands:
 start=time.time();print('BEGIN',name,flush=True)
 with (d/(name+'-native.txt')).open('w') as log:p=subprocess.run(cmd,cwd=r,stdout=log,stderr=subprocess.STDOUT)
 results.append({'name':name,'command':cmd,'started':start,'duration_seconds':time.time()-start,'exit':p.returncode,'source_revision':subprocess.check_output(['git','rev-parse','HEAD'],cwd=r,text=True).strip(),'private_path_adaptation':'private-control-adaptation.json'});(d/'control-results.json').write_text(json.dumps(results,indent=2)+'\n');print('END',name,p.returncode,flush=True)
 if p.returncode:raise SystemExit(p.returncode)
