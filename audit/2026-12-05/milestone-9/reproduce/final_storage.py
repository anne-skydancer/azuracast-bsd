from pathlib import Path
import subprocess,time,json
r=Path('/repos/azuracast-bsd');c=Path.home()/'.cache/azuracast-qualification/application';d=c/'milestone9';base=['python3.12','tests/NativeStorage/run.py',str(c/'milestone6/profile'),'--engine',str(d/'engine-target/release/azuracast-engine'),'--icecast',str(c/'milestone5d/icecast-source/icecast-2.5.0/src/icecast'),'--vendor',str(c/'milestone5e/vendor/autoload.php')]
commands=[('catalogue-sealed',base+['--checks','catalogue']),('remote-broadcast-final',base+['--checks','storage_audio','--remote-library'])];results=[]
for name,args in commands:
 print('RUN',name,flush=True);at=time.time()
 with (d/(name+'-native.txt')).open('w') as log:p=subprocess.run(args,cwd=r,stdout=log,stderr=subprocess.STDOUT)
 results.append({'name':name,'command':args,'exit':p.returncode,'seconds':time.time()-at});(d/'final-storage-commands.json').write_text(json.dumps(results,indent=2)+'\n');print('RESULT',name,p.returncode,flush=True)
 if p.returncode:raise SystemExit(p.returncode)
