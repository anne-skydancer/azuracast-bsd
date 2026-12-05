"""Disposable native daemon(8) semantics, using only the unprivileged qualification account."""
from pathlib import Path
import subprocess,os,json,tempfile,time,signal,fcntl,hashlib
base=Path.home()/'.cache/azuracast-qualification/application/milestone10';run=Path(tempfile.mkdtemp(prefix='daemon-probe-',dir=base));run.chmod(0o700)
child=run/'child.py';child.write_text('''import os,sys,json,time,signal\nfrom pathlib import Path\np=Path(sys.argv[1])\nwith p.open('a') as f:f.write(json.dumps({'pid':os.getpid(),'ppid':os.getppid(),'uid':os.getuid(),'at':time.time()})+'\\n')\nif sys.argv[2]=='fail':raise SystemExit(13)\nsignal.signal(signal.SIGTERM,lambda *_:sys.exit(0))\nwhile True:time.sleep(.1)\n''')
result={'run':str(run),'uid':os.getuid(),'daemon_sha256':hashlib.sha256(Path('/usr/sbin/daemon').read_bytes()).hexdigest(),'uname':subprocess.check_output(['uname','-a'],text=True).strip()}
def invoke(name,mode='wait',cap='2'):
 return ['/usr/sbin/daemon','-f','-r','-R','1','-C',cap,'-P',str(run/(name+'.parent')),'-p',str(run/(name+'.child')),'-o',str(run/(name+'.log')),'-t','ac-m10-'+run.name+'-'+name,'/usr/local/bin/python3.12',str(child),str(run/(name+'.events')),mode]
def until(fn,seconds=8):
 end=time.monotonic()+seconds
 while time.monotonic()<end:
  if fn():return True
  time.sleep(.05)
 return False
def records(name):
 p=run/(name+'.events');return [json.loads(x) for x in p.read_text().splitlines()] if p.exists() else []
# Observe finite restart semantics, not an assumption derived from a Linux supervisor.
p=subprocess.run(invoke('cap','fail'),capture_output=True,text=True);assert p.returncode==0
assert until(lambda:len(records('cap'))>=2 and not (run/'cap.parent').exists(),10)
result['finite_restart']={'command':invoke('cap','fail'),'events':records('cap'),'parent_pidfile_removed':not(run/'cap.parent').exists()};assert 1<len(records('cap'))<=3
# A stale PID file containing the probe's own live PID must not identify that PID as the service.
(run/'live.parent').write_text(str(os.getpid())+'\n');p=subprocess.run(invoke('live'),capture_output=True,text=True);assert p.returncode==0;assert until(lambda:bool(records('live')))
parent=int((run/'live.parent').read_text());pid=int((run/'live.child').read_text());assert parent!=os.getpid() and records('live')[0]['uid']==os.getuid();assert os.kill(os.getpid(),0) is None
try:
 state=subprocess.check_output(['ps','-p',str(parent)+','+str(pid),'-o','pid,ppid,uid,jid,lstart,args'],text=True)
 locked=[]
 for name in ['live.parent','live.child']:
  with (run/name).open('r+') as f:
   try:fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB);locked.append(False)
   except BlockingIOError:locked.append(True)
 assert all(locked)
 duplicate=subprocess.run(invoke('live'),capture_output=True,text=True);assert duplicate.returncode==3 and int((run/'live.parent').read_text())==parent and len(records('live'))==1
 result['duplicate_stale_and_ownership']={'command':invoke('live'),'parent_pid':parent,'child_pid':pid,'pidfiles_locked':locked,'duplicate_exit':duplicate.returncode,'processes':state,'stale_pidfile_did_not_target_live_unrelated_probe':True}
 began=time.monotonic();os.kill(parent,signal.SIGTERM);assert until(lambda:not(run/'live.parent').exists() and not(run/'live.child').exists());time.sleep(1.3)
 result['intentional_parent_stop']={'latency_seconds':time.monotonic()-began,'starts_after_stop':len(records('live')),'pidfiles_removed':not(run/'live.parent').exists()};assert len(records('live'))==1
finally:
 # Only known, newly-created probe processes with this exact unique marker may be signalled.
 for owned in [parent,pid]:
  p=subprocess.run(['ps','-p',str(owned),'-o','command='],capture_output=True,text=True)
  if p.returncode==0 and (run.name in p.stdout or str(child) in p.stdout):
   try:os.kill(owned,signal.SIGKILL)
   except ProcessLookupError:pass
(base/'daemon-capabilities.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
