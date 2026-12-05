from pathlib import Path
import subprocess,json,time
r=Path('/repos/azuracast-bsd');c=Path.home()/'.cache/azuracast-qualification/application';d=c/'milestone7';results=[]
for mode in ['smart','normal']:
 cmd=['python3.12','tests/AudioTiming/run.py',str(c/'milestone6/profile'),'--engine',str(d/'engine-target/release/azuracast-engine'),'--icecast',str(c/'milestone5d/icecast-source/icecast-2.5.0/src/icecast'),'--vendor',str(c/'milestone5e/vendor/autoload.php'),'--mode',mode,'--fade','0.5'];t=time.time()
 with (d/('application-'+mode+'-final-native.txt')).open('w') as log:p=subprocess.run(cmd,cwd=r,stdout=log,stderr=subprocess.STDOUT)
 results.append({'mode':mode,'command':cmd,'exit':p.returncode,'seconds':time.time()-t});(d/'final-mode-results.json').write_text(json.dumps(results,indent=2)+'\n');print(mode,p.returncode,flush=True)
