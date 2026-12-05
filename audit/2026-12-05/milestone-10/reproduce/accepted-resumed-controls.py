from pathlib import Path
import subprocess,os,json,time
r=Path('/repos/azuracast-bsd');c=Path.home()/'.cache/azuracast-qualification/application';d=c/'milestone10';out=d/'accepted-regressions';out.mkdir(exist_ok=True,mode=0o700);commands=[];env=dict(os.environ,SERVICE_LIFECYCLE_DRIVER='supervisor-comparison',APPLICATION_ENV='development');engine=c/'milestone9/engine-target/release/azuracast-engine';vendor=c/'milestone5e/vendor/autoload.php';profile=c/'milestone6/profile';ice=c/'milestone5d/icecast-source/icecast-2.5.0/src/icecast'
for case,args in [('5c',['--timeline-contract','--order','sequential']),('readiness',[])]:commands.append((case,['python3.12','tests/NativeLifecycle/comparison.py',case,*args]))
for name in ['local_atomic','staging']:commands.append((name,[profile/'bin/php',r/'tests/NativeStorage'/f'{name}.php',vendor,out/name]))
for name,script,checks in [('catalogue','NativeStorage','catalogue'),('feedback-protocol','DurableFeedback','protocol')]:commands.append((name,['python3.12',f'tests/{script}/run.py',profile,'--engine',engine,'--icecast',ice,'--vendor',vendor,'--checks',checks]))
commands.append(('nested',[profile/'bin/php',r/'tests/NativeStorage/nested.php',c/'milestone5e/storage-deps/autoload.json',r]))
commands.append(('storage',[profile/'bin/php',r/'tests/Storage/run.php',c/'milestone5e/storage-deps/autoload.json',r]))
report=[]
for name,args in commands:
 (out/name).mkdir(exist_ok=True,mode=0o700);command=list(map(str,args));began=time.monotonic()
 with(out/(name+'.log')).open('w')as log:p=subprocess.run(command,cwd=r,env=env,stdout=log,stderr=subprocess.STDOUT,timeout=420)
 row={'name':name,'command':command,'exit':p.returncode,'seconds':time.monotonic()-began};report.append(row);(out/'commands-final-resumed.json').write_text(json.dumps(report,indent=2)+'\n');print(name,p.returncode,flush=True)
 if p.returncode:print((out/(name+'.log')).read_text()[-4000:],flush=True);raise SystemExit(p.returncode)
