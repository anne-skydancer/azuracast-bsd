from pathlib import Path
import subprocess,json,time
r=Path('/repos/azuracast-bsd');c=Path.home()/'.cache/azuracast-qualification/application';d=c/'milestone9'
base=['python3.12','tests/DurableFeedback/run.py',str(c/'milestone6/profile'),'--engine',str(d/'engine-target/release/azuracast-engine'),'--icecast',str(c/'milestone5d/icecast-source/icecast-2.5.0/src/icecast'),'--vendor',str(c/'milestone5e/vendor/autoload.php')]
commands=[('final-protocol',base+['--checks','protocol']),('final-recovery',base+['--checks','recovery']),('final-outage',base)]
timing=[*base];timing[1]='tests/DurableFeedback/timing.py'
commands += [('final-timing-'+name,timing+args) for name,args in [('normal',['--mode','normal','--fade','.5']),('short',['--mode','normal','--fade','.1','--variant','short'])]]
results=[]
for name,args in commands:
 at=time.time();print('RUN',name,flush=True)
 with (d/(name+'-native.txt')).open('w') as log:p=subprocess.run(args,cwd=r,stdout=log,stderr=subprocess.STDOUT)
 results.append({'name':name,'command':list(map(str,args)),'exit':p.returncode,'seconds':time.time()-at});(d/'final-short-commands.json').write_text(json.dumps(results,indent=2)+'\n');print('RESULT',name,p.returncode,flush=True)
 if p.returncode:raise SystemExit(p.returncode)

