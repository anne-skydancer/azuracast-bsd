"""One real PHP/PostgreSQL/engine/Icecast slice. No substituted HTTP responses."""
import array,concurrent.futures,hashlib,json,math,os,signal,socket,subprocess,time,urllib.request,urllib.error
from pathlib import Path

def qualify(root,cache,run,env,vendor,diagnostics_only=False):
 runtime=cache/'runtime/usr/local';broadcast=Path.home()/'.cache/azuracast-qualification/broadcast'
 env=dict(env,PYTHONPATH=str(runtime/'lib/python3.12/site-packages'))
 sock=Path(env['SLICE_SOCKET_DIR'])
 http,ice=int(env['SLICE_HTTP_PORT']),int(env['SLICE_ICECAST_PORT'])
 fixture=json.loads((run/'fixture-private.json').read_text());main=fixture['slice'];probe=fixture['probe'];foreign=fixture['foreign']
 def php(action):
  p=subprocess.run([cache/'bin/php',root/'tests/ApplicationWorkflows/tick.php',vendor,run,str(main['station_id']),action],env=env,cwd=root,capture_output=True,text=True)
  if p.returncode:raise RuntimeError(p.stdout+p.stderr)
  return json.loads(p.stdout)
 def sql(query):
  text=subprocess.check_output([runtime/'bin/psql','-X','-A','-t','--set=ON_ERROR_STOP=1','-d','app_qualification','--username=app_qualification','-c',query],env=env,text=True).strip()
  return json.loads(text) if text else None
 def rows(query):return sql('SELECT COALESCE(json_agg(t),\'[]\'::json) FROM ('+query+') t')
 def request(path,body=None,key=None,event=None,bearer=None,method=None):
  headers={'Content-Type':'application/json','User-Agent':'Mozilla/5.0 (native qualification)'}
  if key:headers['X-Engine-Api-Key']=key
  if event:headers['X-Engine-Event-Id']=event
  if bearer:headers['Authorization']='Bearer '+bearer
  req=urllib.request.Request(f'http://127.0.0.1:{http}'+path,data=json.dumps(body).encode() if body is not None else None,headers=headers,method=method)
  try:
   with urllib.request.urlopen(req,timeout=12) as res:return res.status,json.loads(res.read())
  except urllib.error.HTTPError as res:return res.code,json.loads(res.read())
 # Transparent observation only: the original app handles and emits every response.
 front="""<?php
require COMMON;
$factory=new App\\Http\\HttpFactory();
$request=$factory->createServerRequestFromGlobals();$start=microtime(true);
$response=$app->handle($request);
$record=['start'=>$start,'end'=>microtime(true),'method'=>$request->getMethod(),'path'=>$request->getUri()->getPath(),'event_id'=>$request->getHeaderLine('X-Engine-Event-Id'),'has_key'=>$request->getHeaderLine('X-Engine-Api-Key')!=='','request'=>json_decode((string)$request->getBody(),true),'status'=>$response->getStatusCode(),'response'=>json_decode((string)$response->getBody(),true)];
if (is_array($record['request']) && array_key_exists('password',$record['request'])) $record['request']['password']='[redacted]';
file_put_contents(LOG,json_encode($record).PHP_EOL,FILE_APPEND|LOCK_EX);
(new Slim\\ResponseEmitter())->emit($response);
""".replace('COMMON',repr(str(root/'tests/ApplicationWorkflows/common.php'))).replace('LOG',repr(str(run/'http-events.jsonl')))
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
server {{ listen 127.0.0.1:{http}; location / {{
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
fastcgi_param HTTP_AUTHORIZATION $http_authorization;
fastcgi_param HTTP_USER_AGENT $http_user_agent;
}} }} }}
''')
 (run/'icecast').mkdir()
 from xml.sax.saxutils import escape
 (run/'icecast.xml').write_text(f'''<icecast><location>Private M5B</location><admin>qualification@example.invalid</admin>
<limits><clients>10</clients><sources>4</sources><queue-size>1048576</queue-size><burst-size>8192</burst-size><source-timeout>10</source-timeout></limits>
<authentication><source-password>{env['SLICE_SOURCE_PASSWORD']}</source-password><relay-password>{env['SLICE_SOURCE_PASSWORD']}</relay-password><admin-user>admin</admin-user><admin-password>{env['SLICE_SOURCE_PASSWORD']}</admin-password></authentication>
<hostname>127.0.0.1</hostname><listen-socket><port>{ice}</port><bind-address>127.0.0.1</bind-address></listen-socket>
<paths><basedir>{run}/icecast</basedir><logdir>{run}/icecast</logdir><webroot>{broadcast}/runtime/usr/local/share/icecast/web</webroot><adminroot>{broadcast}/runtime/usr/local/share/icecast/admin</adminroot><pidfile>{run}/icecast.pid</pidfile></paths>
<logging><accesslog>access.log</accesslog><errorlog>error.log</errorlog><loglevel>3</loglevel></logging><security><chroot>0</chroot></security></icecast>''')
 commands={'php-fpm':f'{runtime}/sbin/php-fpm -F -c {cache}/php.ini -y {run}/fpm.conf','nginx':f'{runtime}/sbin/nginx -e {run}/nginx-error.log -p {run}/ -c {run}/nginx.conf -g "daemon off;"','icecast':f'{broadcast}/bin/icecast -c {run}/icecast.xml'}
 conf=f'[unix_http_server]\nfile={sock}/supervisor.sock\nchmod=0700\n[supervisord]\nnodaemon=true\nlogfile={run}/supervisor.log\npidfile={run}/supervisor.pid\nchildlogdir={run}\n[rpcinterface:supervisor]\nsupervisor.rpcinterface_factory=supervisor.rpcinterface:make_main_rpcinterface\n[include]\nfiles={run}/engine-supervisor.conf\n'
 for name,cmd in commands.items():conf+=f'\n[program:{name}]\ncommand={cmd}\nautostart=true\nautorestart=false\nstartsecs=1\nstopasgroup=true\nkillasgroup=true\nstdout_logfile={run}/{name}-stdout.log\nstderr_logfile={run}/{name}-stderr.log\n'
 conf=conf.replace('[program:icecast]','[program:icecast]\nstopsignal=INT')
 (run/'supervisor.conf').write_text(conf)
 supervisor_log=(run/'supervisor-console.log').open('w')
 supervisor=subprocess.Popen(['/usr/local/bin/python3.12','-m','supervisor.supervisord','-n','-c',run/'supervisor.conf'],env=env,stdout=supervisor_log,stderr=subprocess.STDOUT)
 listener=None
 try:
  for _ in range(100):
   if supervisor.poll() is not None:raise RuntimeError('Private Supervisor exited')
   try:
    if request('/api/status')[0]==200:break
   except OSError:pass
   time.sleep(.1)
  else:raise RuntimeError('Real PHP HTTP readiness timeout')
  sid=probe['station_id'];path=f'/api/internal/{sid}/engine/'
  initial=rows(f'SELECT id,media_id,playlist_id FROM station_queue WHERE station_id={sid} ORDER BY id')
  # Gate using a real PostgreSQL row lock. Both legacy readers can select the same
  # row and then block at UPDATE; repaired readers wait at SELECT FOR UPDATE.
  gate=subprocess.Popen([runtime/'bin/psql','-X','-A','-t','-d','app_qualification','--username=app_qualification'],env=env,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,bufsize=1)
  gate.stdin.write(f"BEGIN; SELECT id FROM station_queue WHERE id={initial[0]['id']} FOR UPDATE; SELECT 'GATE_READY';\n");gate.stdin.flush()
  while 'GATE_READY' not in gate.stdout.readline():
   if gate.poll() is not None:raise RuntimeError('PostgreSQL gate failed')
  with concurrent.futures.ThreadPoolExecutor(2) as pool:
   futures=[pool.submit(request,path+'nextsong',{},probe['key']) for _ in range(2)]
   blocked=[]
   for _ in range(50):
    blocked=rows("SELECT wait_event_type,query FROM pg_stat_activity WHERE usename='app_qualification' AND wait_event_type='Lock'")
    if len(blocked)>=2:break
    time.sleep(.05)
   gate.stdin.write('COMMIT;\n\\q\n');gate.stdin.flush();gate.communicate(timeout=10)
   responses=[f.result() for f in futures]
  import re
  claimed=[int(re.search(r'sq_id="?(\d+)',r[1]['uri']).group(1)) for r in responses]
  own=initial[0]
  body={'media_id':str(own['media_id']),'sq_id':str(own['id']),'playlist_id':str(own['playlist_id'])}
  first=request(path+'feedback',body,probe['key'],'probe-feedback-1')
  repeat=request(path+'feedback',body,probe['key'],'probe-feedback-1')
  conflict=request(path+'feedback',dict(body,title='changed'),probe['key'],'probe-feedback-1')
  other=rows(f"SELECT id,media_id,playlist_id FROM station_queue WHERE station_id={foreign['station_id']} ORDER BY id")[1]
  bad=request(path+'feedback',{'media_id':str(other['media_id']),'sq_id':str(other['id']),'playlist_id':str(other['playlist_id'])},probe['key'],'foreign-feedback-1')
  report={'overlapping_workers':len(blocked),'blocked_queries':blocked,'claimed_queue_ids':claimed,'claim_responses':responses,'first_feedback':first,'repeat_feedback':repeat,'conflicting_event':conflict,'foreign_feedback':bad,'history':rows(f'SELECT id,station_id,media_id,playlist_id FROM song_history WHERE station_id IN ({sid},{foreign["station_id"]}) ORDER BY id')}
  (run/'targeted-results.json').write_text(json.dumps(report,indent=2)+'\n')
  assert len(blocked)>=2 and len(set(claimed))==2,report
  assert first==(200,True) and repeat==(200,True) and conflict[0]==400 and bad[0]==400,report
  negatives={
   'missing_adapter_key':request(path+'nextsong',{}),
   'missing_feedback_event':request(path+'feedback',body,probe['key']),
   'foreign_media_storage':request(path+'feedback',{'media_id':str(other['media_id'])},probe['key'],'foreign-media'),
   'foreign_queue':request(path+'feedback',{'media_id':str(own['media_id']),'sq_id':str(other['id'])},probe['key'],'foreign-queue'),
   'foreign_playlist':request(path+'feedback',dict(body,playlist_id=str(other['playlist_id'])),probe['key'],'foreign-playlist'),
   'queue_media_mismatch':request(path+'feedback',dict(body,media_id=str(initial[1]['media_id'])),probe['key'],'wrong-media'),
  }
  assert all(value[0]==400 for value in negatives.values()),negatives
  assert len(rows(f'SELECT id FROM song_history WHERE station_id={sid}'))==1
  assert len(rows(f'SELECT event_key FROM engine_feedback_receipt WHERE station_id={sid}'))==1
  shared=fixture['shared']
  shared_result=request(f'/api/internal/{shared["station_id"]}/engine/feedback',{'media_id':str(other['media_id'])},shared['key'],'legitimate-shared-media')
  assert shared_result==(200,True),shared_result
  report.update(independent_negatives=negatives,legitimate_shared_storage=shared_result)
  (run/'targeted-results.json').write_text(json.dumps(report,indent=2)+'\n')
  print('PASS targeted concurrent HTTP claims, feedback replay/conflict and station ownership',flush=True)
  from workflows import exercise
  exercise(root,cache,run,env,vendor,fixture,request,rows,sql)
  if diagnostics_only:return
  # Starting the actual station adapter uses the generated command under Supervisor.
  start=time.time();start_pool=concurrent.futures.ThreadPoolExecutor(1);start_future=start_pool.submit(php,'start')
  capture_log=(run/'listener-ffmpeg.log').open('w')
  for _ in range(100):
   try:
    with urllib.request.urlopen(f'http://127.0.0.1:{ice}/slice.mp3',timeout=1) as stream:stream.read(1)
    break
   except OSError:time.sleep(.1)
  else:raise RuntimeError('Icecast source did not become available')
  listener_started=time.time()
  listener=subprocess.Popen([broadcast/'bin/ffmpeg','-hide_banner','-loglevel','warning','-i',f'http://127.0.0.1:{ice}/slice.mp3','-t','74','-ac','1','-ar','8000','-f','s16le',run/'listener.pcm'],env=env,stdout=capture_log,stderr=subprocess.STDOUT)
  snapshots=[]
  while listener.poll() is None:
   database=php('sync');public_api=request(f'/api/nowplaying/{main["station_id"]}')
   snapshots.append({'time':time.time(),'database':database,'public_api':public_api})
   if time.time()-start>100:raise RuntimeError('Listener timeout')
   time.sleep(.7)
  capture_log.close();assert listener.returncode==0
  start_future.result(timeout=15);start_pool.shutdown()
  php('stop')
  (run/'state-transitions.json').write_text(json.dumps(snapshots,indent=2)+'\n')
  history=rows(f'SELECT id,station_id,media_id,playlist_id,request_id,duration,timestamp_start,timestamp_end FROM song_history WHERE station_id={main["station_id"]} ORDER BY id')
  receipts=rows(f'SELECT * FROM engine_feedback_receipt WHERE station_id={main["station_id"]} ORDER BY history_id')
  events=[json.loads(line) for line in (run/'http-events.jsonl').read_text().splitlines()]
  feedback=[event for event in events if event['path']==f'/api/internal/{main["station_id"]}/engine/feedback']
  assert len(feedback)==len(history)==len(receipts)>=5
  assert all(event['status']==200 and event['response'] is True for event in feedback)
  current_before=rows(f'SELECT current_song_id FROM station WHERE id={main["station_id"]}')
  api_before=request(f'/api/nowplaying/{main["station_id"]}')
  event=feedback[0]
  gate=subprocess.Popen([runtime/'bin/psql','-X','-A','-t','-d','app_qualification','--username=app_qualification'],env=env,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,bufsize=1)
  gate.stdin.write(f"BEGIN; SELECT id FROM station WHERE id={main['station_id']} FOR UPDATE; SELECT 'GATE_READY';\n");gate.stdin.flush()
  while 'GATE_READY' not in gate.stdout.readline():
   if gate.poll() is not None:raise RuntimeError('Feedback transaction gate failed')
  with concurrent.futures.ThreadPoolExecutor(2) as pool:
   futures=[pool.submit(request,event['path'],event['request'],main['key'],event['event_id']) for _ in range(2)]
   for _ in range(50):
    waiting=rows("SELECT wait_event_type,query FROM pg_stat_activity WHERE usename='app_qualification' AND wait_event_type='Lock'")
    if len(waiting)>=2:break
    time.sleep(.05)
   gate.stdin.write('COMMIT;\n\\q\n');gate.stdin.flush();gate.communicate(timeout=10)
   replays=[future.result() for future in futures]
  assert len(waiting)>=2 and replays==[(200,True),(200,True)],replays
  assert rows(f'SELECT current_song_id FROM station WHERE id={main["station_id"]}')==current_before
  assert len(rows(f'SELECT id FROM song_history WHERE station_id={main["station_id"]}'))==len(history)
  assert len(rows(f'SELECT event_key FROM engine_feedback_receipt WHERE station_id={main["station_id"]}'))==len(receipts)
  api_after=request(f'/api/nowplaying/{main["station_id"]}')
  assert api_after[1]['now_playing']['sh_id']==api_before[1]['now_playing']['sh_id']
  (run/'late-replay-results.json').write_text(json.dumps({'event_id':event['event_id'],'requests':replays,'blocked_queries':waiting,'current_song_before':current_before,'current_song_after':rows(f'SELECT current_song_id FROM station WHERE id={main["station_id"]}'),'history_count':len(history),'receipt_count':len(receipts),'public_history_id':api_after[1]['now_playing']['sh_id']},indent=2)+'\n')
  # Identify every half-second of genuinely decoded listener audio by its tone.
  samples=array.array('h');samples.frombytes((run/'listener.pcm').read_bytes())
  classifications=[];observed=[]
  for offset in range(0,len(samples)-4000,4000):
   block=samples[offset:offset+4000];powers=[]
   for hz in [330,440,550,660,770,880,990]:
    coefficient=2*math.cos(2*math.pi*hz/8000);a=b=0.
    for value in block:q=value+coefficient*a-b;b=a;a=q
    powers.append(a*a+b*b-coefficient*a*b)
   peak=max(powers);index=powers.index(peak);ratio=peak/max(sum(powers),1)
   frequency=[330,440,550,660,770,880,990][index] if ratio>.95 else None
   if frequency and (not observed or observed[-1]!=frequency):observed.append(frequency)
   classifications.append({'audio_seconds':offset/8000,'frequency':frequency,'spectral_ratio':ratio,'playback_index':len(observed)-1 if frequency else None,'rms':math.sqrt(sum(x*x for x in block)/len(block)),'tone_power_fractions':{str(hz):power/max(sum(powers),1) for hz,power in zip([330,440,550,660,770,880,990],powers)}})
  frequency_ids={m['frequency']:m['media_id'] for m in main['media']}
  (run/'audio-classification.json').write_text(json.dumps(classifications,indent=2))
  assert len(observed)>=5 and 880 in observed and 990 in observed,observed
  normal=[hz for hz in observed if hz not in [880,990]]
  if env['WORKFLOW_ORDER']=='sequential':assert normal==[[330,440,550,660,770][i%5] for i in range(len(normal))],normal
  assert [h['media_id'] for h in history[:5]]==[frequency_ids[f] for f in observed[:5]],history
  published={p['public_api'][1].get('now_playing',{}).get('sh_id') for p in snapshots if p['public_api'][0]==200}
  assert {h['id'] for h in history[:5]}<=published,(published,history)
  assert any(h['request_id'] is not None for h in history),history
  queue=rows(f'SELECT id,station_id,media_id,playlist_id,request_id,sent_to_autodj,is_played,timestamp_cued,timestamp_played FROM station_queue WHERE station_id={main["station_id"]} ORDER BY id')
  queue_by_id={q['id']:q for q in queue};correlation=[]
  selections=[{'observed_at':None,'queue':json.loads((run/'queue-selected.json').read_text())}]+[json.loads(line) for line in (run/'selection-queue.jsonl').read_text().splitlines()]
  for playback_index,receipt in enumerate(receipts):
   event=next(e for e in feedback if e['event_id']==receipt['event_key'])
   payload=event['request'];qid=int(payload['sq_id']);mid=int(payload['media_id'])
   history_row=next(h for h in history if h['id']==receipt['history_id'])
   assert queue_by_id[qid]['media_id']==mid==history_row['media_id']
   claim=next(e for e in events if e['path']==f'/api/internal/{main["station_id"]}/engine/nextsong' and f'sq_id="{qid}"' in e['response'].get('uri',''))
   media=next(m for m in main['media'] if m['media_id']==mid)
   windows=[c['audio_seconds'] for c in classifications if c['playback_index']==playback_index and c['frequency'] is not None]
   assert all(c['frequency']==media['frequency'] for c in classifications if c['playback_index']==playback_index and c['frequency'] is not None)
   selected=next(((batch['observed_at'],q) for batch in selections for q in batch['queue'] if q['id']==qid and not q['sent_to_autodj']),None)
   publication=next((x for x in snapshots if x['public_api'][0]==200 and x['public_api'][1].get('now_playing',{}).get('sh_id')==history_row['id']),None)
   correlation.append({'media_id':mid,'frequency':media['frequency'],'playlist_id':history_row['playlist_id'],'request_id':history_row['request_id'],'queue_id':qid,'history_id':history_row['id'],'event_id':receipt['event_key'],'selection_first_observed_at':selected[0] if selected else None,'selected_expected_cue_time':selected[1]['timestamp_cued'] if selected else None,'selected_expected_play_time':selected[1]['timestamp_played'] if selected else None,'claim_response_time':claim['end'],'queue_cue_time':queue_by_id[qid]['timestamp_cued'],'queue_actual_feedback_time':queue_by_id[qid]['timestamp_played'],'feedback_request_time':event['start'],'feedback_ack_time':event['end'],'history_started':history_row['timestamp_start'],'first_observed_publication':publication['time'] if publication else None,'classified_audio_windows':windows})
  (run/'correlation.json').write_text(json.dumps(correlation,indent=2)+'\n')
  submitted=json.loads((run/'request-submitted.json').read_text());request_ids={q['id'] for q in submitted}
  audible_requests=[c for c in correlation if c['request_id'] in request_ids and c['classified_audio_windows']]
  assert len(audible_requests)==1 and audible_requests[0]['frequency']==880,audible_requests
  scheduled=[c for c in correlation if c['playlist_id']==fixture['live_schedule']['playlist_id'] and c['classified_audio_windows']]
  assert scheduled and all(c['frequency']==990 for c in scheduled),scheduled
  (run/'request-and-schedule-audio.json').write_text(json.dumps({'submitted':submitted,'audible_requests':audible_requests,'schedule':fixture['live_schedule'],'audible_scheduled':scheduled,'state_after':rows(f'SELECT id,station_id,track_id,timestamp,played_at FROM station_requests WHERE station_id={main["station_id"]}')},indent=2)+'\n')
  (run/'queue-final.json').write_text(json.dumps(queue,indent=2)+'\n')
  result={'engine_started':start,'listener_started':listener_started,'decoded_samples':len(samples),'sample_rate':8000,'observed_frequencies':observed,'order':env['WORKFLOW_ORDER'],'media_mapping':[{k:v for k,v in m.items() if k!='path'} for m in main['media']],'history':history,'receipts':receipts,'published_history_ids':sorted(x for x in published if x is not None),'audio_classification':classifications}
  (run/'listener-results.json').write_text(json.dumps(result,indent=2)+'\n')
  print('PASS complete application broadcasting slice; decoded tones '+str(observed),flush=True)
 finally:
  if listener is not None and listener.poll() is None:listener.terminate();listener.wait(timeout=10)
  supervisor.send_signal(signal.SIGTERM)
  try:supervisor.wait(timeout=25)
  except subprocess.TimeoutExpired:supervisor.kill();supervisor.wait()
  supervisor_log.close()
