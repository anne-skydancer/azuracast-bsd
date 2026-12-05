from pathlib import Path
import concurrent.futures,subprocess,time,json
r=Path('/repos/azuracast-bsd');d=Path.home()/'.cache/azuracast-qualification/application/milestone7'
def one(mode):
 cmd=['python3.12','tests/AudioTiming/regressions.py','5c','--order',mode,'--timeline-contract'];t=time.time();print('BEGIN',mode,flush=True)
 with (d/('timeline-5c-'+mode+'-native.txt')).open('w') as log:p=subprocess.run(cmd,cwd=r,stdout=log,stderr=subprocess.STDOUT)
 value={'name':'timeline-5c-'+mode,'command':cmd,'exit':p.returncode,'seconds':time.time()-t};print('END',mode,p.returncode,flush=True);return value
with concurrent.futures.ThreadPoolExecutor(2) as pool:results=list(pool.map(one,['sequential','shuffle','random']))
(d/'timeline-control-results.json').write_text(json.dumps(results,indent=2)+'\n')
