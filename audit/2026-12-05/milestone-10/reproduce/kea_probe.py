"""Probe pinned keactrl shell behavior using only deliberately created disposable signal targets.
This is source-pattern evaluation, not qualification of real Kea DHCP services.
"""
from pathlib import Path
import hashlib,json,os,signal,subprocess,tempfile,time
base=Path.home()/'.cache/azuracast-qualification/application/milestone10/kea-reference';manifest=json.loads((base/'manifest.json').read_text());run=Path(tempfile.mkdtemp(prefix='patterns-',dir=base));run.chmod(0o700);results={}
fixture=run/'signal_target.py';fixture.write_text('''import signal,sys,time
from pathlib import Path
log=Path(sys.argv[1]);deadline=None
def record(sig,frame):
 global deadline
 with log.open('a')as f:f.write(str(sig)+'\\n')
 if sig==signal.SIGTERM:deadline=time.monotonic()+1
signal.signal(signal.SIGHUP,record);signal.signal(signal.SIGTERM,record)
log.write_text('ready\\n')
while deadline is None or time.monotonic()<deadline:time.sleep(.01)
''')
for label in ['kea-release','kea']:
 source=base/label/'src/bin/keactrl/keactrl.in';assert hashlib.sha256(source.read_bytes()).hexdigest()==manifest[label]['files']['src/bin/keactrl/keactrl.in']['sha256']
 directory=run/label;directory.mkdir(mode=0o700);pid=directory/'pids';pid.mkdir();config=directory/'keactrl.conf';script=directory/'keactrl';s=source.read_text();replacements={'HAVE_NETCONF':'no','EXTENDED_VERSION':'reference-probe','PACKAGE_VERSION':manifest[label]['revision'],'prefix':str(directory),'localstatedir':str(directory),'runstatedir':str(directory),'sysconfdir':str(directory),'PACKAGE':'kea'}
 for name,value in replacements.items():s=s.replace('@'+name+'@',value)
 script.write_text(s);os.chmod(script,0o700)
 confs={name:directory/(name+'.json')for name in ['dhcp4','dhcp6','dhcp_ddns','netconf']}
 for path in confs.values():path.write_text('{}\n')
 def configuration(enabled=False):
  config.write_text(''.join(f'kea_{name}_config_file="{path}"\n'for name,path in confs.items())+''.join(f'{name}_srv="{directory}/missing/kea-'+({'dhcp_ddns':'dhcp-ddns'}.get(name,name))+'"\n'for name in confs)+f'dhcp4={"yes"if enabled else "no"}\ndhcp6=no\ndhcp_ddns=no\nnetconf=no\nkea_verbose=no\n')
 env=dict(os.environ,KEA_PIDFILE_DIR=str(pid),KEA_LOGGER_DESTINATION=str(directory/'kea.log'));observations={}
 def command(action,*options):
  at=time.monotonic();p=subprocess.run(['/bin/sh',str(script),action,'-c',str(config),*options],env=env,capture_output=True,text=True,timeout=5);return{'exit':p.returncode,'seconds':time.monotonic()-at,'stdout':p.stdout,'stderr':p.stderr}
 configuration();observations['invalid_selector']=command('start','-s','unknown');assert observations['invalid_selector']['exit']==1
 observations['disabled_start']=command('start','-s','dhcp4');assert observations['disabled_start']['exit']==0 and 'Starting 'not in observations['disabled_start']['stdout']
 log=directory/'signals.txt';victim=subprocess.Popen(['/usr/local/bin/python3.12',str(fixture),str(log)])
 try:
  until=time.monotonic()+3
  while not log.exists()and time.monotonic()<until:time.sleep(.01)
  assert log.exists();(pid/'dhcp4.kea-dhcp4.pid').write_text(str(victim.pid)+'\n')
  observations['foreign_live_pid_status']=command('status','-s','dhcp4');assert'DHCPv4 server: active'in observations['foreign_live_pid_status']['stdout']
  configuration(True);observations['foreign_live_pid_start_skips']=command('start','-s','dhcp4');assert 'appears to be running'in observations['foreign_live_pid_start_skips']['stdout']
  configuration(False);observations['disabled_target_reload']=command('reload','-s','dhcp4');time.sleep(.05);assert str(signal.SIGHUP)in log.read_text().splitlines()
  observations['disabled_target_stop']=command('stop','-s','dhcp4');observations['still_alive_when_stop_returns']=victim.poll()is None;assert observations['still_alive_when_stop_returns'];victim.wait(timeout=3);assert str(signal.SIGTERM)in log.read_text().splitlines()
 finally:
  if victim.poll()is None:victim.kill();victim.wait()
 (pid/'dhcp4.kea-dhcp4.pid').unlink();configuration(True);observations['nonexistent_binary_start']=command('start','-s','dhcp4');assert observations['nonexistent_binary_start']['exit']==0 and 'not found'in observations['nonexistent_binary_start']['stderr']
 observations['scope']='Configured actual pinned keactrl shell; disposable non-Kea signal target only. No Kea server, privileged operation or system installation.';results[label]=observations
(base/'pattern-results.json').write_text(json.dumps({'run':str(run),'results':results},indent=2)+'\n');print(json.dumps({label:{'invalid_selector_denied':x['invalid_selector']['exit']==1,'foreign_pid_misclassified_active':True,'HUP_TERM_reached_only_disposable_probe':True,'stop_returned_before_exit':x['still_alive_when_stop_returns'],'missing_binary_start_returned_zero':x['nonexistent_binary_start']['exit']==0}for label,x in results.items()},indent=2))
