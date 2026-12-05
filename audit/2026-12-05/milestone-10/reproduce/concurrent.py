from pathlib import Path
import subprocess,tempfile,json,time
r=Path('/repos/azuracast-bsd');c=Path.home()/'.cache/azuracast-qualification/application';d=c/'milestone10';run=Path(tempfile.mkdtemp(prefix='concurrent-',dir=d));run.chmod(0o700)
args=[str(c/'milestone6/profile/bin/php'),str(r/'tests/NativeServices/manager_request.php'),str(c/'milestone5e/vendor/autoload.php'),str(run),str(c/'milestone6/profile/bin/php'),str(d/'bin/daemon-launch')];children=[subprocess.Popen(args,cwd=r,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)for _ in range(8)]
results=[]
try:
 for p in children:
  output=p.communicate(timeout=20)[0];results.append({'exit':p.returncode,'output':output})
 print(json.dumps(results,indent=2));assert all(x['exit']==0 for x in results)
 until=time.monotonic()+3
 while time.monotonic()<until:
  p=subprocess.run(args+['status'],cwd=r,capture_output=True,text=True);state=json.loads(p.stdout)
  if state['attempts']==1 and len(state['processes'])==2:break
  time.sleep(.05)
 assert state['attempts']==1 and len(state['processes'])==2,state
 (d/'concurrent-results.json').write_text(json.dumps({'requests':results,'single_native_owner_and_child':state},indent=2)+'\n');print('PASS eight concurrent starts yield one owner and one child')
finally:
 p=subprocess.run(args+['stop'],cwd=r,capture_output=True,text=True);(run/'cleanup.json').write_text(p.stdout+p.stderr);assert p.returncode==0
