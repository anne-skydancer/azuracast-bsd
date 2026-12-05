from pathlib import Path
import subprocess,time,json,concurrent.futures
r=Path('/repos/azuracast-bsd');d=Path.home()/'.cache/azuracast-qualification/application/milestone7'
def one(item):
 name,args=item;cmd=['python3.12','tests/AudioTiming/regressions.py',*args,'--legacy-engine'];t=time.time();print('BEGIN',name,flush=True)
 with (d/(name+'-native.txt')).open('w') as log:p=subprocess.run(cmd,cwd=r,stdout=log,stderr=subprocess.STDOUT)
 value={'name':name,'command':cmd,'exit':p.returncode,'seconds':time.time()-t};print('END',name,p.returncode,flush=True);return value
items=[('legacy-5b',['5b']),('legacy-5c-sequential',['5c','--order','sequential']),('legacy-5c-shuffle',['5c','--order','shuffle']),('legacy-5c-random',['5c','--order','random'])]
with concurrent.futures.ThreadPoolExecutor(2) as pool:
 results=list(pool.map(one,items))
(d/'legacy-control-results.json').write_text(json.dumps(results,indent=2)+'\n')
