"""One real PHP/PostgreSQL/engine/Icecast slice. No substituted HTTP responses."""
import array,http.server,threading,shlex,re,struct,statistics,concurrent.futures,hashlib,json,math,os,signal,socket,subprocess,time,urllib.request,urllib.error
from pathlib import Path

def qualify(root,cache,run,env,vendor):
 runtime=cache/'runtime/usr/local';broadcast=Path.home()/'.cache/azuracast-qualification/application/milestone6/broadcast-profile'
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
http {{ log_format hls_json '$remote_addr $request_uri'; access_log {run}/nginx-access.log;
client_body_temp_path {run}/client_body;
fastcgi_temp_path {run}/fastcgi;
proxy_temp_path {run}/proxy;
uwsgi_temp_path {run}/uwsgi;
scgi_temp_path {run}/scgi;
server {{ listen 127.0.0.1:{http};
include {run}/stations/*/config/nginx.conf;
location /listen/ {{ return 404; }}
location /radio/ {{ return 404; }}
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
 (run/'proxy_params').write_text('proxy_set_header Host $host;\nproxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;\n')
 env.update(NATIVE_NGINX_BINARY=str(runtime/'sbin/nginx'),NATIVE_NGINX_PREFIX=str(run)+'/',NATIVE_NGINX_CONFIG=str(run/'nginx.conf'),NATIVE_FPM_BINARY=str(runtime/'sbin/php-fpm'),NATIVE_FPM_CONFIG=str(run/'fpm.conf'),PHPRC=str(cache/'php.ini'),PHP_INI_SCAN_DIR=str(cache/'php-conf'))
 def native(action,*args):
  command=[env['PHP_CLI_BINARY'],root/'backend/bin/azuractl',action,*args,'--json']
  began=time.monotonic();wall=time.time()
  process=subprocess.run(command,env=env,cwd=root,capture_output=True,text=True,timeout=90)
  with (run/'native-cli.jsonl').open('a')as log:log.write(json.dumps({'time':wall,'seconds':time.monotonic()-began,'operation':action,'component':args,'exit':process.returncode,'stdout':process.stdout,'stderr':process.stderr})+'\n')
  if process.returncode:raise RuntimeError('Native '+action+' failed: '+process.stderr)
  return json.loads(process.stdout)
 from checks import execute
 try:
  execute(root,cache,run,env,vendor,fixture,native,request,rows,sql)
 finally:
  try:
   stopped=native('stop');(run/'final-native-state.json').write_text(json.dumps(stopped,indent=2)+'\n')
  except Exception as error:
   (run/'cleanup-error.txt').write_text(repr(error)+'\n')
   raise
  from cleanup import audit
  audit(run)
