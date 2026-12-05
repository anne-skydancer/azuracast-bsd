from pathlib import Path
import subprocess,os,json,tempfile,time
c=Path.home()/'.cache/azuracast-qualification/application';d=c/'milestone10';run=Path(tempfile.mkdtemp(prefix='restart-atomic-',dir=d));run.chmod(0o700);cmd=[str(c/'milestone6/profile/bin/php'),'/repos/azuracast-bsd/tests/NativeServices/restart_request.php',str(c/'milestone5e/vendor/autoload.php'),str(run),str(c/'milestone6/profile/bin/php'),str(d/'bin/daemon-launch')];subprocess.run([*cmd,'initialize-slow'],check=True,capture_output=True)
try:
 until=time.monotonic()+3
 while not(run/'slow.ready').exists()and time.monotonic()<until:time.sleep(.01)
 assert(run/'slow.ready').exists();restart=subprocess.Popen([*cmd,'restart'],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
 until=time.monotonic()+3
 while not(run/'slow.term').exists()and time.monotonic()<until:time.sleep(.01)
 assert(run/'slow.term').exists();stop=subprocess.run([*cmd,'stop'],check=True,capture_output=True,text=True,timeout=8);out,err=restart.communicate(timeout=8);assert restart.returncode==0,(out,err);status=json.loads(subprocess.check_output([*cmd,'status'],text=True));result={'restart_exit':restart.returncode,'stop_response':json.loads(stop.stdout),'state_after_both_requests':status,'intentional_stop_not_overtaken':status['desired']=='stopped'and status['phase']=='stopped'and not status['processes']};assert result['intentional_stop_not_overtaken'];(run/'results.json').write_text(json.dumps(result,indent=2)+'\n');print('PASS serialized restart and concurrent intentional stop',run)
finally:subprocess.run([*cmd,'stop'],check=True,capture_output=True)
# Observe invalid restart validation without asserting the pre-repair outcome.
other=Path(tempfile.mkdtemp(prefix='restart-invalid-',dir=d));other.chmod(0o700);cmd[3]=str(other);before=json.loads(subprocess.check_output([*cmd,'initialize'],text=True));after=json.loads(subprocess.check_output([*cmd,'invalid-restart'],text=True));result={'before':before,'after':after,'functioning_generation_preserved':after['desired']=='running'and before['generation']==after['generation']};assert result['functioning_generation_preserved'];(other/'results.json').write_text(json.dumps(result,indent=2)+'\n');assert result['functioning_generation_preserved'];print('invalid restart preserved',result['functioning_generation_preserved'],other);subprocess.run([*cmd,'stop'],check=True,capture_output=True)
