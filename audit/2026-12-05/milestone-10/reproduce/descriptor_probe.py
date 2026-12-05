from pathlib import Path
import subprocess,os,json,tempfile,fcntl,time,signal
base=Path.home()/'.cache/azuracast-qualification/application/milestone10';run=Path(tempfile.mkdtemp(prefix='descriptor-probe-',dir=base));result={}
for label,helper in [('native_direct',[]),('closed_boundary',[str(base/'bin/daemon-launch')])]:
 sentinel=run/(label+'.sentinel');f=sentinel.open('w+');fcntl.flock(f,fcntl.LOCK_EX);os.set_inheritable(f.fileno(),True);owner=run/(label+'.owner');child=run/(label+'.child')
 args=helper+['/usr/sbin/daemon','-f','-P',str(owner),'-p',str(child),'-o',str(run/(label+'.log')),'/bin/sleep','30']
 p=subprocess.run(args,pass_fds=(f.fileno(),),capture_output=True,text=True);assert p.returncode==0;end=time.monotonic()+3
 while (not owner.exists() or not child.exists()) and time.monotonic()<end:time.sleep(.02)
 parent=int(owner.read_text());f.close()
 try:
  with sentinel.open('r+') as probe:
   try:fcntl.flock(probe,fcntl.LOCK_EX|fcntl.LOCK_NB);inherited=False
   except BlockingIOError:inherited=True
  result[label]={'command':args,'unrelated_descriptor_inherited':inherited};assert inherited==(label=='native_direct')
 finally:
  os.kill(parent,signal.SIGTERM);end=time.monotonic()+3
  while owner.exists() and time.monotonic()<end:time.sleep(.02)
  assert not owner.exists()
(base/'descriptor-boundary.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
