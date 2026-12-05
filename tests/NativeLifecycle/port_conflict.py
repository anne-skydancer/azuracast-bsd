"""Attempt an isolated native application startup on the already owned real application port."""
from pathlib import Path
import json,os,subprocess,tempfile,time

def exercise(root,cache,run,env,native,check,wait,heard):
 aux=run/'port-conflict';aux.mkdir(mode=0o700);sock=Path(tempfile.mkdtemp(prefix='az-m10-aux-'));sock.chmod(0o700);socket=sock/'fpm.sock'
 before=native('status');started_at=time.time()
 (aux/'fpm.conf').write_text(f'[global]\nerror_log={aux}/fpm.log\npid={aux}/fpm.pid\ndaemonize=no\n[qualification]\nlisten={socket}\npm=static\npm.max_children=1\nclear_env=no\n')
 (aux/'nginx.conf').write_text(f'''worker_processes 1;
pid {aux}/nginx.pid;
error_log {aux}/nginx-error.log;
events {{ worker_connections 32; }}
http {{
access_log off;
client_body_temp_path {aux}/client_body;
fastcgi_temp_path {aux}/fastcgi;
proxy_temp_path {aux}/proxy;
uwsgi_temp_path {aux}/uwsgi;
scgi_temp_path {aux}/scgi;
server {{ listen 127.0.0.1:{env['SLICE_HTTP_PORT']};
location / {{ fastcgi_pass unix:{socket}; fastcgi_param SCRIPT_FILENAME {run}/index.php; }}
}} }}
''')
 alternate=dict(env,SERVICE_STATE_DIR=str(aux/'state'),NATIVE_FPM_CONFIG=str(aux/'fpm.conf'),NATIVE_NGINX_PREFIX=str(aux)+'/',NATIVE_NGINX_CONFIG=str(aux/'nginx.conf'),NATIVE_READINESS_URL='http://127.0.0.1:'+env['SLICE_HTTP_PORT'])
 command=[env['PHP_CLI_BINARY'],root/'backend/bin/azuractl'];results={}
 try:
  began=time.monotonic();p=subprocess.run([*command,'start','--json'],env=alternate,cwd=root,capture_output=True,text=True,timeout=40);elapsed=time.monotonic()-began
  results['start']={'exit':p.returncode,'seconds':elapsed,'stderr':p.stderr};check('occupied_real_http_port_rejects_auxiliary_startup',p.returncode!=0 and 'readiness failed'in p.stderr,results['start'])
  p=subprocess.run([*command,'status','--json'],env=alternate,cwd=root,capture_output=True,text=True,timeout=10);status=json.loads(p.stdout);results['status']=status
  check('partial_startup_rolls_back_only_new_generations',p.returncode==3 and all(s['phase']=='stopped'and not s['processes']for s in status['components'].values()),status)
  after=native('status');check('failed_auxiliary_startup_preserves_original_owners',{k:v.get('generation')for k,v in before['components'].items()}=={k:v.get('generation')for k,v in after['components'].items()})
  check('both_stations_audible_through_port_conflict',wait(lambda:all(heard(s+'-'+c,started_at+1)for s in ['a','b']for c in['mp3','ogg','aac','hls']),15))
 finally:
  p=subprocess.run([*command,'stop','--json'],env=alternate,cwd=root,capture_output=True,text=True,timeout=40);results['final_stop_exit']=p.returncode
  (aux/'results.json').write_text(json.dumps(results,indent=2)+'\n')
  if p.returncode:raise RuntimeError('Auxiliary port-conflict cleanup failed')
  if socket.exists():socket.unlink()
  sock.rmdir()
