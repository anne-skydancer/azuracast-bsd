from pathlib import Path
import subprocess,os,json,time,signal
base=Path.home()/'.cache/azuracast-qualification/application/milestone10';marker='m10-identity-probe-unique';child=subprocess.Popen(['/bin/sleep','60'],env=dict(os.environ,AZURACAST_LAUNCH_ID=marker));report={}
try:
 for mode in ['-e','-b','-c']:
  p=subprocess.run(['/usr/bin/procstat','--libxo','json',mode,str(child.pid)],capture_output=True,text=True);assert p.returncode==0,p.stderr;v=json.loads(p.stdout)
  if mode=='-e':
   def tree(x):
    if isinstance(x,dict):return {k:tree(z) for k,z in x.items()}
    if isinstance(x,list):return {'list_items':len(x),'item_types':sorted({type(z).__name__ for z in x})}
    return type(x).__name__
   report['environment_shape']=tree(v);report['marker_present']=('AZURACAST_LAUNCH_ID='+marker) in p.stdout;assert report['marker_present']
  else:report[mode]=v
 p=subprocess.run(['/bin/ps','--libxo','json','-p',str(child.pid),'-o','pid,ppid,uid,jid,pgid,sid,lstart,command'],capture_output=True,text=True);assert p.returncode==0;report['ps']=json.loads(p.stdout)
finally:child.terminate();child.wait(timeout=5)
# Check whether normal recycle also consumes the native cap.
run=base/'normal-exit-probe';run.mkdir(exist_ok=True);script=run/'child.py';script.write_text('import os,sys,time,json\nwith open(sys.argv[1],"a") as f:f.write(json.dumps({"pid":os.getpid(),"at":time.time()})+"\\n")\n')
cmd=['/usr/sbin/daemon','-f','-r','-R','1','-C','2','-P',str(run/'owner.pid'),'-o',str(run/'output.log'),'/usr/local/bin/python3.12',str(script),str(run/'events')];p=subprocess.run(cmd,capture_output=True,text=True);assert p.returncode==0
end=time.monotonic()+10
while time.monotonic()<end:
 if (run/'events').exists() and len((run/'events').read_text().splitlines())>=3 and not(run/'owner.pid').exists():break
 time.sleep(.1)
entries=[json.loads(x) for x in (run/'events').read_text().splitlines()];assert len(entries)==3 and not(run/'owner.pid').exists();report['normal_successful_exit_consumes_restart_budget']={'command':cmd,'starts':len(entries),'events':entries,'parent_exited':True}
(base/'process-identity-capabilities.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
