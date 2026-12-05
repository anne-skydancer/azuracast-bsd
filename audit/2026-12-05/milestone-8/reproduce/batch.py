from pathlib import Path
import subprocess,sys,json,hashlib,time
r=Path('/repos/azuracast-bsd');c=Path.home()/'.cache/azuracast-qualification/application';d=c/'milestone8'
which=sys.argv[1];commands=[]
base=['python3.12','tests/DurableFeedback/run.py',str(c/'milestone6/profile'),'--engine',str(d/'engine-target/release/azuracast-engine'),'--icecast',str(c/'milestone5d/icecast-source/icecast-2.5.0/src/icecast'),'--vendor',str(c/'milestone5e/vendor/autoload.php')]
if which=='integration':
 commands=[('protocol-qualified',base+['--checks','protocol']),('5b',['python3.12','tests/DurableFeedback/regressions.py','5b','--timeline-contract'])]
 commands += [('5c-'+order,['python3.12','tests/DurableFeedback/regressions.py','5c','--timeline-contract','--order',order]) for order in ['sequential','shuffle','random']]
 commands += [(name,['python3.12','tests/DurableFeedback/regressions.py',name]) for name in ['baseline-m4','m4','readiness']]
elif which=='timing':
 commands=[('m7-'+variant+'-'+mode,['python3.12','tests/AudioTiming/run.py',str(c/'milestone6/profile'),'--engine',str(d/'engine-target/release/azuracast-engine'),'--icecast',str(c/'milestone5d/icecast-source/icecast-2.5.0/src/icecast'),'--vendor',str(c/'milestone5e/vendor/autoload.php'),'--variant',variant,'--mode',mode,'--fade',fade]) for variant,mode,fade in [('ordinary','none','0'),('ordinary','normal','.5'),('ordinary','smart','.5'),('cue','normal','.5'),('repeat','none','0'),('skip','none','0'),('short','normal','.1')]]
else:raise ValueError(which)
results=[]
for name,args in commands:
 at=time.time();print('RUN',name,flush=True)
 with (d/(name+'-native.txt')).open('w') as log:p=subprocess.run(args,cwd=r,stdout=log,stderr=subprocess.STDOUT)
 results.append({'name':name,'command':list(map(str,args)),'exit':p.returncode,'seconds':time.time()-at});(d/(which+'-commands.json')).write_text(json.dumps(results,indent=2)+'\n');print('RESULT',name,p.returncode,flush=True)
 if p.returncode:raise SystemExit(p.returncode)

