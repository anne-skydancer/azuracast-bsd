"""Real HTTP transport fault injection and decoded native listener observations."""
import array,concurrent.futures,hashlib,http.server,json,math,os,signal,socket,subprocess,threading,time,urllib.request,urllib.error
from pathlib import Path

class Gateway:
 def __init__(self,target,port,run):
  self.mode=None;self.count=0;self.station=1;self.action='feedback';self.delay=0;self.events=[];self.run=run;self.lock=threading.Lock();owner=self
  class Handler(http.server.BaseHTTPRequestHandler):
   def do_POST(self):
    start=time.time();body=self.rfile.read(int(self.headers.get('Content-Length',0)));fault=None
    with owner.lock:
     if owner.mode and f'/{owner.station}/engine/{owner.action}' in self.path and owner.count>0:fault=owner.mode;owner.count-=1
    record={'start':start,'path':self.path,'event_id':self.headers.get('X-Engine-Event-Id',''),'instance':self.headers.get('X-Engine-Instance',''),'claim_id':self.headers.get('X-Engine-Claim-Id',''),'fault':fault,'body':json.loads(body) if body else None}
    try:
     if fault=='reject':self.send_response(503);self.end_headers();record['status']=503;return
     if fault=='delay-before':time.sleep(owner.delay)
     headers={k:v for k,v in self.headers.items() if k.lower() not in ['host','connection','content-length']}
     req=urllib.request.Request(f'http://127.0.0.1:{target}'+self.path,data=body,headers=headers)
     try:
      with urllib.request.urlopen(req,timeout=45) as res:status=res.status;data=res.read();record['response']=json.loads(data)
     except urllib.error.HTTPError as res:status=res.code;data=res.read();record['response']=json.loads(data)
     record['app_completed']=time.time();record['status']=status
     if fault=='drop-after':self.connection.shutdown(socket.SHUT_RDWR);self.connection.close();return
     if fault=='delay-after':time.sleep(owner.delay)
     self.send_response(status);self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data)
    except (OSError,ValueError) as error:record['transport_error']=type(error).__name__
    finally:
     record['end']=time.time()
     with owner.lock:
      owner.events.append(record)
      with (run/'gateway-events.jsonl').open('a') as log:log.write(json.dumps(record)+'\n')
   def log_message(self,*args):pass
  self.server=http.server.ThreadingHTTPServer(('127.0.0.1',port),Handler);self.server.daemon_threads=True;self.thread=threading.Thread(target=self.server.serve_forever,daemon=True)
 def start(self):self.thread.start()
 def inject(self,mode,count=1,station=1,action='feedback',delay=0):
  with self.lock:self.mode=mode;self.count=count;self.station=station;self.action=action;self.delay=delay
 def close(self):self.server.shutdown();self.server.server_close();self.thread.join(timeout=3)

class Listener:
 def __init__(self,name,url,cache,run,env):
  self.name=name;self.run=run;self.events=[];self.closed=False;self.log=(run/(name+'-ffmpeg.log')).open('wb');self.out=(run/(name+'.pcm')).open('wb')
  binary=Path.home()/'.cache/azuracast-qualification/broadcast/bin/ffmpeg'
  self.command=[binary,'-hide_banner','-loglevel','warning','-reconnect','1','-reconnect_streamed','1','-reconnect_at_eof','1','-reconnect_delay_max','1','-reconnect_on_http_error','404,500,502,503','-i',url,'-ac','1','-ar','8000','-f','s16le','pipe:1']
  self.env=env;self.process=None;self.process_lock=threading.Lock();self.restarts=[]
  self.thread=threading.Thread(target=self.read,daemon=True);self.thread.start()
 def read(self):
  offset=0
  while not self.closed:
   with self.process_lock:
    if self.closed:break
    self.process=subprocess.Popen(self.command,env=self.env,stdout=subprocess.PIPE,stderr=self.log)
    process=self.process
   while True:
    data=process.stdout.read(1600)
    if not data:break
    self.out.write(data);samples=array.array('h');samples.frombytes(data);rms=math.sqrt(sum(v*v for v in samples)/max(len(samples),1));record={'time':time.time(),'offset_samples':offset,'samples':len(samples),'rms':rms}
    if offset//800%10==0:
     powers=[]
     for hz in [330,440,550,660,770,880,990]:
      coefficient=2*math.cos(2*math.pi*hz/8000);a=b=0.
      for value in samples:q=value+coefficient*a-b;b=a;a=q
      powers.append(a*a+b*b-coefficient*a*b)
     ratio=max(powers)/max(sum(powers),1);record['frequency']=[330,440,550,660,770,880,990][powers.index(max(powers))] if ratio>.95 else None;record['spectral_ratio']=ratio
    self.events.append(record);offset+=len(samples)
   process.wait();self.out.flush()
   if not self.closed:
    self.restarts.append({'time':time.time(),'decoder_exit':process.returncode});time.sleep(.5)
 def close(self):
  if self.closed:return
  self.closed=True
  with self.process_lock:
   if self.process is not None and self.process.poll() is None:
    self.process.terminate()
    try:self.process.wait(timeout=5)
    except subprocess.TimeoutExpired:self.process.kill();self.process.wait()
  self.thread.join(timeout=5);self.out.close();self.log.close();(self.run/(self.name+'-arrival.json')).write_text(json.dumps(self.events,indent=2)+'\n');(self.run/(self.name+'-decoder-restarts.json')).write_text(json.dumps(self.restarts,indent=2)+'\n')

def execute(root,cache,run,env,vendor,f,php,request,rows,sql,listeners,restarted,pool,gateway):
 report={};snapshots=[];start=time.time();admin=f['admin']
 def check(name,value,detail=None):
  report[name]={'passed':bool(value),'detail':detail};(run/'lifecycle-results.json').write_text(json.dumps(report,indent=2)+'\n');print(('PASS ' if value else 'FAIL ')+name,flush=True)
 def api(name,action):return request(f'/api/station/{f[name]["station_id"]}/{action}',{},bearer=admin)
 def tick():
  for name in ['a','b']:
   try:snapshots.append({'time':time.time(),'station':name,'state':php('sync',name),'public':request(f'/api/nowplaying/{f[name]["station_id"]}')})
   except Exception as error:snapshots.append({'time':time.time(),'station':name,'error':str(error)[-500:]})
 def heard(index,since,count=1):
  frequencies={m['frequency'] for m in f['a' if index in [0,2] else 'b']['media']}
  return len({e.get('frequency') for e in listeners[index].events if e['time']>=since and e.get('frequency') in frequencies})>=count
 def wait(predicate,timeout=30):
  until=time.time()+timeout
  while time.time()<until:
   tick()
   if predicate():return True
   time.sleep(.5)
  return False
 try:
  # Both frontend and backend are real application-generated station groups.
  for name in ['a','b']:
   result=api(name,'frontend/start');check('frontend_start_'+name,result[0]==200,result)
  starts=[pool.submit(api,name,'backend/start') for name in ['a','b']]
  for name in ['a','b']:
   item=f[name];listener=Listener(name+'-mp3',f'http://127.0.0.1:{item["ice_port"]}/{name}.mp3',cache,run,env);listeners.append(listener)
  ready=wait(lambda:all(len(x.events)>20 for x in listeners),35);check('two_actual_listener_streams',ready,[len(x.events) for x in listeners])
  check('application_backend_start',all(x.result()[0]==200 for x in starts))
  for name in ['a','b']:listeners.append(Listener(name+'-hls',f'http://127.0.0.1:{env["SLICE_HTTP_PORT"]}/hls/{name}/aac.m3u8',cache,run,env))
  check('two_actual_hls_streams',wait(lambda:all(len(x.events)>10 for x in listeners),30),[len(x.events) for x in listeners])
  initial=php('inspect','a');check('native_process_payloads',all(initial[x].get('pid',0)>0 for x in ['backend','frontend']),initial)
  service_status=request(f'/api/station/{f["a"]["station_id"]}/status',bearer=admin);status_body=service_status[1];check('authenticated_control_readiness',service_status[0]==200 and status_body.get('backendReady',status_body.get('backend_ready')) is True,service_status)
  if env['LIFECYCLE_SCENARIO']=='shutdown-probe':
   for name in ['a','b']:api(name,'backend/stop')
   pid=php('inspect','a')['frontend']['pid'];job=pool.submit(api,'a','frontend/stop');time.sleep(2)
   debugger=subprocess.run(['/usr/bin/lldb','-b','-o',f'process attach --pid {pid}','-o','thread backtrace all','-o','process detach','-o','quit'],text=True,capture_output=True,timeout=15)
   (run/'icecast-lldb.txt').write_text(debugger.stdout+debugger.stderr);print('LLDB status '+str(debugger.returncode),flush=True);job.result(timeout=45);return
  online=[x for x in snapshots if x.get('public',[0])[0]==200 and x['public'][1].get('is_online')];first_audio=min(e['time'] for l in listeners[:2] for e in l.events);first_online=min(x['time'] for x in online) if online else None;check('startup_status_matches_audio',first_online is not None and first_online-first_audio<3,{'first_audio':first_audio,'first_online':first_online,'delta':None if first_online is None else first_online-first_audio})
  from controls import exercise as protocol_controls
  retention_probe=protocol_controls(cache,run,env,f,php,request,rows,check)
  if env['LIFECYCLE_SCENARIO']=='endurance':
   from performance import run as endurance_run
   endurance_run(cache,run,env,f,php,request,rows,tick,listeners,retention_probe,check)
   if not all(x['passed'] for x in report.values()):raise AssertionError([k for k,v in report.items() if not v['passed']])
   return
  # Actual optional storage protection is exercised with PostgreSQL, not catalog doubles.
  before=php('storage-sync','a');media=Path(f['a']['media_dir']);hidden=media.with_name('media-offline');media.rename(hidden);media.mkdir()
  try:
   missing=php('storage-sync','a');check('empty_storage_preserves_catalog',missing['stats'] is None and missing['catalog']==before['catalog'] and missing['memberships']==before['memberships'],missing)
  finally:media.rmdir();hidden.rename(media)
  restored=php('storage-sync','a');check('restored_storage_inventory',restored['stats'] is not None and restored['catalog']==before['catalog'],restored['stats'])
  gateway.inject('drop-after',station=f['a']['station_id']);check('lost_feedback_ack_observed',wait(lambda:any(x['fault']=='drop-after' for x in gateway.events),20))
  time.sleep(2);tick();lost=next((x for x in gateway.events if x['fault']=='drop-after'),None);same=[x for x in gateway.events if lost and x['event_id']==lost['event_id']];check('lost_ack_deduplicated',len(same)>=2 and len(rows(f"SELECT event_key FROM engine_feedback_receipt WHERE station_id={f['a']['station_id']} AND event_key='{lost['event_id']}'"))==1,same)
  def hls_sequence():
   text=(Path(f['a']['hls_dir'])/'aac.m3u8').read_text()
   return int(next(line.split(':')[1] for line in text.splitlines() if line.startswith('#EXT-X-MEDIA-SEQUENCE:')))
  previous_hls_sequence=hls_sequence()
  # A killed engine must not strand its persisted, prepared-but-unplayed claim.
  old=php('inspect','a')['backend']
  wait(lambda:bool(rows(f"SELECT id FROM station_queue WHERE station_id={f['a']['station_id']} AND sent_to_autodj=true AND is_played=false")),12)
  pending_ids={int(json.loads(p.read_text())['payload']['sq_id']) for p in (Path(f['a']['config_dir']).parent/'temp/feedback').glob('*.json')}
  before_restart=[q for q in rows(f"SELECT id,media_id,sent_to_autodj,is_played FROM station_queue WHERE station_id={f['a']['station_id']} AND sent_to_autodj=true AND is_played=false ORDER BY timestamp_cued,id") if q['id'] not in pending_ids]
  killed_at=time.time();os.kill(old['pid'],signal.SIGKILL)
  check('engine_automatically_restarted',wait(lambda:php('inspect','a')['backend'].get('pid',0) not in [0,old['pid']],30))
  check('listener_resumes_after_engine_kill',wait(lambda:heard(0,killed_at+4),30))
  claims=[x for x in gateway.events if x['path'].endswith('/1/engine/nextsong') and x['start']>killed_at and x.get('status')==200]
  import re
  next_id=int(re.search(r'sq_id="(\d+)"',claims[0]['response']['uri'])[1]) if claims else None
  check('unplayed_claim_recovered_after_restart',bool(before_restart) and next_id==before_restart[0]['id'],{'before':before_restart,'first_new_claim':next_id})
  saved=next(x for x in gateway.events if x['path'].endswith('/1/engine/feedback') and x.get('status')==200)
  count=rows('SELECT COUNT(*) AS count FROM song_history')[0]['count'];current=rows('SELECT current_song_id FROM station WHERE id=1')
  replay=request(saved['path'],saved['body'],f['a']['key'],saved['event_id'])
  check('feedback_replay_after_engine_restart',replay==(200,True) and rows('SELECT current_song_id FROM station WHERE id=1')==current,replay)
  check('hls_sequence_does_not_rewind_after_engine_restart',hls_sequence()>=previous_hls_sequence,{'before':previous_hls_sequence,'after':hls_sequence()})
  if env['LIFECYCLE_SCENARIO']=='hls-probe':
   if not all(x['passed'] for x in report.values()):raise AssertionError([k for k,v in report.items() if not v['passed']])
   return
  # HLS storage is a different failure domain from Icecast and station B.
  hls=Path(f['a']['hls_dir']);original_mode=hls.stat().st_mode&0o777;fault_at=time.time();hls.chmod(0)
  try:
   until=time.time()+9
   while time.time()<until:tick();time.sleep(.7)
   check('hls_failure_isolates_icecast_and_station_b',listeners[0].events[-1]['time']>fault_at+7 and listeners[1].events[-1]['time']>fault_at+7)
  finally:hls.chmod(original_mode)
  restored_at=time.time();check('hls_output_recovers',wait(lambda:(hls/'aac.m3u8').exists() and (hls/'aac.m3u8').stat().st_mtime>restored_at,25))
  check('hls_listener_decodes_recovered_media',wait(lambda:heard(2,restored_at),35))
  # PostgreSQL and cache are only this runner's private owned processes.
  options=__import__('shlex').split((run/'database/postmaster.opts').read_text());pid=int((run/'database/postmaster.pid').read_text().splitlines()[0]);fault_at=time.time();os.kill(pid,signal.SIGINT)
  time.sleep(2);db_down=request('/api/station/1/status',bearer=admin);check('database_outage_reported',db_down[0]!=200,db_down)
  log=(run/'postgres-restart.log').open('w');pg=subprocess.Popen(options,env=env,stdout=log,stderr=subprocess.STDOUT);restarted.append(pg)
  check('database_recovers',wait(lambda:request('/api/station/1/status',bearer=admin)[0]==200,30))
  check('broadcast_recovers_after_database',wait(lambda:listeners[0].events[-1]['time']>fault_at+8,40))
  info=subprocess.check_output([cache/'runtime/usr/local/bin/valkey-cli','-p',env['REDIS_PORT'],'INFO','server'],env=env,text=True);cache_pid=int(next(x.split(':')[1] for x in info.splitlines() if x.startswith('process_id:')));os.kill(cache_pid,signal.SIGTERM);time.sleep(2)
  cache_down=request('/api/nowplaying/1');check('cache_outage_reported',cache_down[0]!=200,cache_down)
  log=(run/'valkey-restart.log').open('w');redis=subprocess.Popen([cache/'runtime/usr/local/bin/valkey-server','--bind','127.0.0.1','--port',env['REDIS_PORT'],'--save','','--appendonly','no','--dir',run],env=env,stdout=log,stderr=subprocess.STDOUT);restarted.append(redis)
  check('cache_recovers',wait(lambda:request('/api/nowplaying/1')[0]==200,30))
  check('cache_recovery_drains_feedback_backlog',wait(lambda:all(not list((Path(f[n]['config_dir']).parent/'temp/feedback').glob('*.json')) for n in ['a','b']),35))
  # The application rejects a bad candidate without stopping its working engine.
  config_file=Path(f['a']['config_dir'])/'engine.toml';good_hash=hashlib.sha256(config_file.read_bytes()).hexdigest();pid=php('inspect','a')['backend']['pid'];php('invalid','a')
  rejected=api('a','backend/restart');check('invalid_configuration_preserves_running_engine',rejected[0]!=200 and php('inspect','a')['backend']['pid']==pid and hashlib.sha256(config_file.read_bytes()).hexdigest()==good_hash,rejected);php('restore-config','a')
  # A missed handoff response retries the same persistent logical claim.
  began=time.time();gateway.inject('drop-after',station=f['a']['station_id'],action='nextsong')
  check('lost_queue_ack_observed',wait(lambda:any(x['fault']=='drop-after' and x['path'].endswith('/nextsong') and x['start']>=began for x in gateway.events),20))
  dropped=next(x for x in gateway.events if x['fault']=='drop-after' and x['path'].endswith('/nextsong') and x['start']>=began)
  check('lost_queue_ack_reuses_claim',wait(lambda:len([x for x in gateway.events if x['path']==dropped['path'] and x['claim_id']==dropped['claim_id'] and x['start']>=began])>=2,40))
  repeats=[x for x in gateway.events if x['path']==dropped['path'] and x['claim_id']==dropped['claim_id'] and x['start']>=began];check('lost_queue_ack_does_not_consume_another_row',len({x.get('response',{}).get('uri') for x in repeats if x.get('status')==200})==1,repeats)
  check('lost_queue_ack_recovers_without_long_silence',len(repeats)>=2 and repeats[1]['start']-repeats[0]['start']<3,{'retry_seconds':None if len(repeats)<2 else repeats[1]['start']-repeats[0]['start']})
  # Encoder termination is isolated and the existing output worker replaces it.
  engine=php('inspect','a')['backend']['pid'];children=subprocess.run(['pgrep','-P',str(engine)],capture_output=True,text=True).stdout.split();encoders=[]
  for child in children:
   command=subprocess.run(['ps','-p',child,'-o','args='],capture_output=True,text=True).stdout
   if 'ffmpeg' in command:encoders.append((int(child),command))
  killed=next((pid for pid,cmd in encoders if '-f mp3' in cmd),encoders[0][0] if encoders else None);fault_at=time.time()
  if killed:os.kill(killed,signal.SIGKILL)
  check('encoder_termination_recovers_without_engine_restart',killed is not None and wait(lambda:heard(0,fault_at+4),25) and php('inspect','a')['backend']['pid']==engine,{'killed_encoder':killed,'engine':engine,'seconds':time.time()-fault_at})
  # Delayed delivery and a lost acknowledgement retain one event identity.
  began=time.time();gateway.inject('delay-before',station=f['a']['station_id'],delay=12)
  check('delayed_feedback_commits_once',wait(lambda:any(x['fault']=='delay-before' and x['start']>=began for x in gateway.events),45))
  delayed=next(x for x in gateway.events if x['fault']=='delay-before' and x['start']>=began);same=[x for x in gateway.events if x['event_id']==delayed['event_id']]
  check('delayed_feedback_retry_is_deduplicated',len(same)>=2 and len(rows(f"SELECT event_key FROM engine_feedback_receipt WHERE station_id={f['a']['station_id']} AND event_key='{delayed['event_id']}'"))==1,same)
  # Unacknowledged, durably admitted feedback is replayed by the next real boot.
  began=time.time();gateway.inject('reject',count=100,station=f['a']['station_id']);spool=Path(f['a']['config_dir']).parent/'temp/feedback'
  check('pending_feedback_is_durable',wait(lambda:any(x['fault']=='reject' and x['start']>=began for x in gateway.events) and bool(list(spool.glob('*.json'))),20))
  pending=next(x for x in gateway.events if x['fault']=='reject' and x['start']>=began);old=php('inspect','a')['backend']['pid'];os.kill(old,signal.SIGKILL);gateway.inject(None)
  check('pending_feedback_replayed_across_restart',wait(lambda:any(x['event_id']==pending['event_id'] and x.get('status')==200 and x['start']>=began for x in gateway.events),35),{'event_id':pending['event_id'],'old_instance':pending['instance']})
  check('acknowledged_outbox_record_removed',wait(lambda:not(spool/(pending['event_id']+'.json')).exists(),10))
  # Actual application-controlled complete station restart; station B stays independent.
  old=php('inspect','a');began=time.time();restart=api('a','restart');restart_returned=time.time();check('application_complete_station_restart',restart[0]==200,restart)
  check('station_restart_restores_listener_audio',wait(lambda:heard(0,restart_returned+1,count=2),30),{'seconds':time.time()-began})
  check('station_restart_does_not_stop_station_b',listeners[1].events[-1]['time']>began+5)
  # Availability loss during broadcasting never authorizes catalog deletion.
  inventory=php('storage-sync','a');media=Path(f['a']['media_dir']);hidden=media.with_name('offline-again');began=time.time();media.rename(hidden)
  try:
   absent=php('storage-sync','a');until=time.time()+12
   while time.time()<until:tick();time.sleep(.7)
   check('missing_root_preserves_catalog_and_other_station',absent['stats'] is None and absent['catalog']==inventory['catalog'] and absent['memberships']==inventory['memberships'] and listeners[1].events[-1]['time']>began+9,absent['stats'])
  finally:hidden.rename(media)
  # Existing lookahead can admit two complete 27.5-second fallback files.
  # Availability restoration does not interrupt already admitted audio.
  ffprobe=Path.home()/'.cache/azuracast-qualification/broadcast/bin/ffprobe'
  fallback_seconds=float(subprocess.check_output([ffprobe,'-v','error','-show_entries','format=duration','-of','default=nw=1:nk=1',root/'resources/error.mp3'],text=True))
  recovery_budget=2*fallback_seconds+2*8+5
  restored_at=time.time();check('restored_media_resumes_audible_output',wait(lambda:heard(0,restored_at,count=2),recovery_budget),{'seconds':time.time()-restored_at,'fallback_file_seconds':fallback_seconds,'budget_seconds':recovery_budget,'budget_basis':'two admitted fallback files plus two normal eight-second tracks and five seconds listener margin'})
  # Service stop uses the application's default SIGTERM, not the old harness's INT override.
  stopped_pids=[]
  for name in ['a','b']:
   payload=php('inspect',name)
   for category in ['backend','frontend']:
    pid=payload[category].get('pid',0)
    if pid:
     stopped_pids.append(pid);stopped_pids.extend(int(x) for x in subprocess.run(['pgrep','-P',str(pid)],capture_output=True,text=True).stdout.split())
  for name in ['a','b']:check('backend_stop_'+name,api(name,'backend/stop')[0]==200)
  for name in ['a','b']:
   began=time.time();result=api(name,'frontend/stop');elapsed=time.time()-began;check('graceful_icecast_stop_'+name,result[0]==200 and elapsed<10,{'response':result,'seconds':elapsed})
  check('shutdown_publication_reports_offline',wait(lambda:all(request(f'/api/nowplaying/{f[name]["station_id"]}')[1].get('is_online') is False for name in ['a','b']),15))
  for name in ['a','b']:
   status=request(f'/api/station/{f[name]["station_id"]}/status',bearer=admin);body=status[1]
   check('shutdown_readiness_'+name,status[0]==200 and body.get('backendReady',body.get('backend_ready')) is False and body.get('backendRunning',body.get('backend_running')) is False and body.get('frontendRunning',body.get('frontend_running')) is False,status)
  remaining=subprocess.run(['ps','-p',','.join(map(str,stopped_pids)),'-o','pid=','-o','stat=','-o','comm='],capture_output=True,text=True).stdout
  check('shutdown_engine_encoder_frontend_cleanup',not any(line.split()[1][0]!='Z' for line in remaining.splitlines() if len(line.split())>=3),{'observed_pids':stopped_pids,'remaining':remaining})
 finally:
  (run/'lifecycle-snapshots.json').write_text(json.dumps(snapshots,indent=2)+'\n')
  for name in ['a','b']:
   for category in ['backend','frontend']:
    try:api(name,category+'/stop')
    except Exception:pass
 if not all(x['passed'] for x in report.values()):raise AssertionError([k for k,v in report.items() if not v['passed']])
