from pathlib import Path
import subprocess,time,json
r=Path('/repos/azuracast-bsd');d=Path.home()/'.cache/azuracast-qualification/application/milestone7';results=[]
for name,args in [('5b',['5b']),('5c-sequential',['5c','--order','sequential']),('5c-shuffle',['5c','--order','shuffle']),('5c-random',['5c','--order','random']),('5d',['5d']),('readiness',['readiness']),('m4',['m4']),('baseline-m4',['baseline-m4'])]:
 cmd=['python3.12','tests/AudioTiming/regressions.py',*args];t=time.time();print('BEGIN',name,flush=True)
 with (d/(name+'-native.txt')).open('w') as log:p=subprocess.run(cmd,cwd=r,stdout=log,stderr=subprocess.STDOUT)
 results.append({'name':name,'command':cmd,'exit':p.returncode,'seconds':time.time()-t});(d/'control-results.json').write_text(json.dumps(results,indent=2)+'\n');print('END',name,p.returncode,flush=True)
