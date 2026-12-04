"""Private nginx/FPM/Valkey under temporary Supervisor; no audio processes."""
import json,os,signal,socket,subprocess,time,urllib.request,urllib.error
from pathlib import Path

def qualify(root, cache, run, env, vendor):
 runtime=cache/'runtime/usr/local'
 def port():
  with socket.socket() as s:s.bind(('127.0.0.1',0));return s.getsockname()[1]
 http,redis=port(),port()
 env=dict(env,ENABLE_REDIS='true',REDIS_HOST='127.0.0.1',REDIS_PORT=str(redis),APP_ENV='development',SUPERVISOR_SOCKET=str(run/'supervisor.sock'),TEMP_DIR=str(run/'temp'),UPLOADS_DIR=str(run/'uploads'),PYTHONPATH=str(runtime/'lib/python3.12/site-packages'))
 (run/'index.php').write_text("<?php require "+repr(str(vendor))+"; Gettext\\TranslatorFunctions::register(new Gettext\\Translator()); App\\AppFactory::createApp()->run();\n")
 (run/'fpm.conf').write_text(f'''[global]
error_log={run}/fpm.log
pid={run}/fpm.pid
daemonize=no
[qualification]
listen={run}/fpm.sock
pm=static
pm.max_children=2
clear_env=no
catch_workers_output=yes
''')
 (run/'nginx.conf').write_text(f'''worker_processes 1;
pid {run}/nginx.pid;
error_log {run}/nginx-error.log;
events {{ worker_connections 128; }}
http {{ access_log {run}/nginx-access.log;
client_body_temp_path {run}/client_body;
fastcgi_temp_path {run}/fastcgi;
proxy_temp_path {run}/proxy;
uwsgi_temp_path {run}/uwsgi;
scgi_temp_path {run}/scgi;
server {{ listen 127.0.0.1:{http};
location / {{ fastcgi_pass unix:{run}/fpm.sock;
fastcgi_param SCRIPT_FILENAME {run}/index.php;
fastcgi_param SCRIPT_NAME /index.php;
fastcgi_param REQUEST_METHOD $request_method;
fastcgi_param REQUEST_URI $request_uri;
fastcgi_param QUERY_STRING $query_string;
fastcgi_param CONTENT_TYPE $content_type;
fastcgi_param CONTENT_LENGTH $content_length;
fastcgi_param SERVER_NAME localhost;
fastcgi_param SERVER_PORT {http};
fastcgi_param SERVER_PROTOCOL $server_protocol;
fastcgi_param REMOTE_ADDR $remote_addr;
fastcgi_param IS_INTERNAL 1;
fastcgi_param HTTP_X_ENGINE_API_KEY $http_x_engine_api_key;
}} }} }}
''')
 commands={'php-fpm':f'{runtime}/sbin/php-fpm -F -c {cache}/php.ini -y {run}/fpm.conf','nginx':f'{runtime}/sbin/nginx -e {run}/nginx-error.log -p {run}/ -c {run}/nginx.conf -g "daemon off;"','valkey':f'{runtime}/bin/valkey-server --bind 127.0.0.1 --port {redis} --save "" --appendonly no --dir {run}'}
 conf=f'''[unix_http_server]
file={run}/supervisor.sock
chmod=0700
[supervisord]
nodaemon=true
logfile={run}/supervisor.log
pidfile={run}/supervisor.pid
childlogdir={run}
[rpcinterface:supervisor]
supervisor.rpcinterface_factory=supervisor.rpcinterface:make_main_rpcinterface
'''
 for name,cmd in commands.items():conf+=f'\n[program:{name}]\ncommand={cmd}\nautostart=true\nautorestart=false\nstartsecs=1\nstopasgroup=true\nkillasgroup=true\nstdout_logfile={run}/{name}-stdout.log\nstderr_logfile={run}/{name}-stderr.log\n'
 (run/'supervisor.conf').write_text(conf)
 for cmd in [[runtime/'sbin/nginx','-e',str(run/'nginx-error.log'),'-t','-p',str(run)+'/', '-c',run/'nginx.conf'],[runtime/'sbin/php-fpm','-t','-c',cache/'php.ini','-y',run/'fpm.conf']]:subprocess.run(cmd,env=env,check=True)
 log=(run/'supervisor-console.log').open('w');supervisor=subprocess.Popen(['/usr/local/bin/python3.12','-m','supervisor.supervisord','-n','-c',run/'supervisor.conf'],env=env,stdout=log,stderr=subprocess.STDOUT)
 results=[]
 def request(path,key=None,body=None):
  headers={'Content-Type':'application/json'}
  if key:headers['X-Engine-Api-Key']=key
  req=urllib.request.Request(f'http://127.0.0.1:{http}'+path,headers=headers,data=json.dumps(body).encode() if body is not None else None)
  try:
   with urllib.request.urlopen(req,timeout=10) as res:return res.status,res.read().decode()
  except urllib.error.HTTPError as res:return res.code,res.read().decode()
 try:
  for _ in range(100):
   if supervisor.poll() is not None:raise RuntimeError('Supervisor exited')
   try:
    status,body=request('/api/status')
    if status==200:break
   except OSError:pass
   time.sleep(.1)
  else:raise RuntimeError('Application HTTP readiness failed; inspect private logs')
  results.append({'check':'real PHP API status','status':status,'body':body})
  fixture=json.loads((run/'web-fixture.json').read_text());sid=fixture['station_id'];key=fixture['key']
  for label,k,expected in [('missing key',None,400),('invalid key','invalid',400),('valid key',key,200)]:
   status,body=request(f'/api/internal/{sid}/engine/auth',k,{'user':'nonexistent','password':'invalid'})
   results.append({'check':label,'status':status,'body':body});assert status==expected,(label,status,body)
  assert 'false' in body.lower(),body
  pong=subprocess.check_output([runtime/'bin/valkey-cli','-h','127.0.0.1','-p',str(redis),'PING'],env=env,text=True).strip();assert pong=='PONG'
  results.append({'check':'private Valkey','response':pong})
  time.sleep(1.1) # Supervisor startsecs, not a production readiness assumption
  health_run=subprocess.run([cache/'bin/php',root/'tests/Application/health.php',vendor],env=env,text=True,capture_output=True)
  (run/'application-health.log').write_text(health_run.stdout+health_run.stderr)
  health_run.check_returncode()
  health=health_run.stdout
  results.append({'check':'actual application Supervisor and cache DI','result':json.loads(health)})
  (run/'http-results.json').write_text(json.dumps(results,indent=2)+'\n')
  print('PASS native nginx/PHP-FPM application HTTP, adapter authorization, private Valkey and temporary Supervisor',flush=True)
 finally:
  supervisor.send_signal(signal.SIGTERM)
  try:supervisor.wait(timeout=20)
  except subprocess.TimeoutExpired:supervisor.kill();supervisor.wait()
  log.close()
