"""One real PHP/PostgreSQL/engine/Icecast slice. No substituted HTTP responses."""
import array,http.server,threading,shlex,re,struct,statistics,concurrent.futures,hashlib,json,math,os,signal,socket,subprocess,time,urllib.request,urllib.error
from pathlib import Path

def qualify(root,cache,run,env,vendor):
 runtime=cache/'runtime/usr/local';broadcast=Path.home()/'.cache/azuracast-qualification/broadcast'
 env=dict(env,PYTHONPATH=str(runtime/'lib/python3.12/site-packages'))
 sock=Path(env['SLICE_SOCKET_DIR'])
 http,ice=int(env['SLICE_HTTP_PORT']),int(env['SLICE_ICECAST_PORT'])
 fixture=json.loads((run/'fixture-private.json').read_text());main=fixture['a'];others=fixture['b']
 def php(action,station='a',*args):
  p=subprocess.run([cache/'bin/php',root/'tests/ApplicationLifecycle/ops.php',vendor,run,str(fixture[station]['station_id']),action,*map(str,args)],env=env,cwd=root,capture_output=True,text=True)
  if p.returncode:raise RuntimeError(p.stdout+p.stderr)
  return json.loads(p.stdout)
 def sql(query):
  text=subprocess.check_output([runtime/'bin/psql','-X','-A','-t','--set=ON_ERROR_STOP=1','-d','app_qualification','--username=app_qualification','-c',query],env=env,text=True).strip()
  return json.loads(text) if text else None
 def rows(query):return sql('SELECT COALESCE(json_agg(t),\'[]\'::json) FROM ('+query+') t')
 def request(path,body=None,key=None,event=None,bearer=None,method=None,instance=None,claim=None):
  headers={'Content-Type':'application/json','User-Agent':'Mozilla/5.0 (native qualification)'}
  if key:headers['X-Engine-Api-Key']=key
  if event:headers['X-Engine-Event-Id']=event
  if bearer:headers['Authorization']='Bearer '+bearer
  if instance:headers['X-Engine-Instance']=instance
  if claim:headers['X-Engine-Claim-Id']=str(claim)
  req=urllib.request.Request(f'http://127.0.0.1:{http}'+path,data=json.dumps(body).encode() if body is not None else None,headers=headers,method=method)
  try:
   with urllib.request.urlopen(req,timeout=45) as res:return res.status,json.loads(res.read())
  except urllib.error.HTTPError as res:
   raw=res.read()
   try:return res.code,json.loads(raw)
   except ValueError:return res.code,{'non_json':raw.decode(errors='replace')[:100]}
 # Transparent observation only: the original app handles and emits every response.
 front="""<?php
require COMMON;
$factory=new App\\Http\\HttpFactory();
$request=$factory->createServerRequestFromGlobals();$start=microtime(true);
$response=$app->handle($request);
$record=['start'=>$start,'end'=>microtime(true),'method'=>$request->getMethod(),'path'=>$request->getUri()->getPath(),'event_id'=>$request->getHeaderLine('X-Engine-Event-Id'),'instance'=>$request->getHeaderLine('X-Engine-Instance'),'claim_id'=>$request->getHeaderLine('X-Engine-Claim-Id'),'has_key'=>$request->getHeaderLine('X-Engine-Api-Key')!=='','request'=>json_decode((string)$request->getBody(),true),'status'=>$response->getStatusCode(),'response'=>json_decode((string)$response->getBody(),true)];
if (is_array($record['request']) && array_key_exists('password',$record['request'])) $record['request']['password']='[redacted]';
file_put_contents(LOG,json_encode($record).PHP_EOL,FILE_APPEND|LOCK_EX);
(new Slim\\ResponseEmitter())->emit($response);
""".replace('COMMON',repr(str(root/'tests/ApplicationLifecycle/common.php'))).replace('LOG',repr(str(run/'http-events.jsonl')))
 (run/'index.php').write_text(front)
 (run/'fpm.conf').write_text(f'[global]\nerror_log={run}/fpm.log\npid={run}/fpm.pid\ndaemonize=no\n[qualification]\nlisten={sock}/fpm.sock\npm=static\npm.max_children=4\nclear_env=no\ncatch_workers_output=yes\n')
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
location /hls/a/ {{ alias {fixture['a']['hls_dir']}/; }}
location /hls/b/ {{ alias {fixture['b']['hls_dir']}/; }}
location / {{
fastcgi_pass unix:{sock}/fpm.sock;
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
fastcgi_param HTTP_X_ENGINE_EVENT_ID $http_x_engine_event_id;
fastcgi_param HTTP_X_ENGINE_INSTANCE $http_x_engine_instance;
fastcgi_param HTTP_X_ENGINE_CLAIM_ID $http_x_engine_claim_id;
fastcgi_param HTTP_AUTHORIZATION $http_authorization;
fastcgi_param HTTP_USER_AGENT $http_user_agent;
}} }} }}
''')
 commands={'php-fpm':f'{runtime}/sbin/php-fpm -F -c {cache}/php.ini -y {run}/fpm.conf','nginx':f'{runtime}/sbin/nginx -e {run}/nginx-error.log -p {run}/ -c {run}/nginx.conf -g "daemon off;"'}
 conf=f'[unix_http_server]\nfile={sock}/supervisor.sock\nchmod=0700\n[supervisord]\nnodaemon=true\nlogfile={run}/supervisor.log\npidfile={run}/supervisor.pid\nchildlogdir={run}\n[rpcinterface:supervisor]\nsupervisor.rpcinterface_factory=supervisor.rpcinterface:make_main_rpcinterface\n[include]\nfiles={run}/stations/*/config/supervisord.*.conf\n'
 for name,cmd in commands.items():conf+=f'\n[program:{name}]\ncommand={cmd}\nautostart=true\nautorestart=false\nstartsecs=1\nstopasgroup=true\nkillasgroup=true\nstdout_logfile={run}/{name}-stdout.log\nstderr_logfile={run}/{name}-stderr.log\n'
 (run/'supervisor.conf').write_text(conf)
 supervisor_log=(run/'supervisor-console.log').open('w')
 supervisor=subprocess.Popen(['/usr/local/bin/python3.12','-m','supervisor.supervisord','-n','-c',run/'supervisor.conf'],env=env,stdout=supervisor_log,stderr=subprocess.STDOUT)
 listeners=[];restarted=[];pool=concurrent.futures.ThreadPoolExecutor(4)
 from faults import Gateway,Listener,execute
 gateway=Gateway(http,int(env['LIFECYCLE_PROXY']),run);gateway.start()
 try:
  for _ in range(100):
   if supervisor.poll() is not None:raise RuntimeError('Private Supervisor exited')
   try:
    if request('/api/status')[0]==200:break
   except OSError:pass
   time.sleep(.1)
  else:raise RuntimeError('Real PHP HTTP readiness timeout')
  execute(root,cache,run,env,vendor,fixture,php,request,rows,sql,listeners,restarted,pool,gateway)
 finally:
  for listener in listeners:listener.close()
  gateway.close();pool.shutdown(wait=True)
  supervisor.send_signal(signal.SIGTERM)
  try:supervisor.wait(timeout=35)
  except subprocess.TimeoutExpired:supervisor.kill();supervisor.wait()
  supervisor_log.close()
  for child in restarted:
   if child.poll() is None:
    child.send_signal(signal.SIGINT)
    try:child.wait(timeout=15)
    except subprocess.TimeoutExpired:child.kill();child.wait()
