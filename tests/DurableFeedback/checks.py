"""Actual decoded audio is separate from transaction/protocol fixture evidence."""
import concurrent.futures,json,time,urllib.request,urllib.error
from pathlib import Path
from faults import Listener

def execute(root,cache,run,env,vendor,f,php,request,rows,sql,listeners,restarted,pool,gateway):
 report={};snapshots=[];captures=[];admin=f['admin'];starts=[]
 def check(name,value,detail=None):
  report[name]={'passed':bool(value),'detail':detail};print(('PASS ' if value else 'FAIL ')+name,flush=True);(run/'m8-results.json').write_text(json.dumps(report,indent=2)+'\n')
 def diagnostics(name):
  a=f[name];req=urllib.request.Request('http://127.0.0.1:'+str(a['control_port'])+'/feedback',headers={'X-Engine-Api-Key':a['key']})
  try:
   with urllib.request.urlopen(req,timeout=1) as response:return json.load(response)
  except (OSError,ValueError):return None
 def tick():
  for name in ['a','b']:
   php('build',name)
   if rows(f"SELECT id FROM song_history WHERE station_id={f[name]['station_id']} LIMIT 1"):php('sync',name)
  snapshots.append({'time':time.time(),'a':diagnostics('a'),'b':diagnostics('b')})
 try:
  for name in ['a','b']:
   status,_=request(f"/api/station/{f[name]['station_id']}/frontend/start",{},bearer=admin);check('frontend_start_'+name,status==200)
  gateway.inject('reject',count=10000,station=f['a']['station_id'],action='feedback')
  for name in ['a','b']:starts.append(pool.submit(request,f"/api/station/{f[name]['station_id']}/backend/start",{},bearer=admin))
  for name in ['a','b']:
   a=f[name]
   for fmt,url in [('mp3',f'http://127.0.0.1:{a["ice_port"]}/{name}.mp3'),('hls',f'http://127.0.0.1:{env["SLICE_HTTP_PORT"]}/hls/{name}/aac.m3u8')]:captures.append(Listener(name+'-'+fmt,url,cache,run,env))
  began=time.monotonic();skipped=False
  while time.monotonic()-began<30:
   tick()
   if not skipped and time.monotonic()-began>10:
    at=time.monotonic();answer=request(f"/api/station/{f['a']['station_id']}/backend/skip",{},bearer=admin);check('skip_responsive_during_feedback_outage',answer[0]==200 and time.monotonic()-at<1,{'elapsed_seconds':time.monotonic()-at});skipped=True
   time.sleep(.1)
  for i,future in enumerate(starts):check('backend_start_'+str(i),future.result(timeout=5)[0]==200)
  a=diagnostics('a');b=diagnostics('b')
  import subprocess
  for name,diag in [('a',a),('b',b)]:
   if diag is None:continue
   journal=Path(f[name]['config_dir']).parent/'temp/feedback/reporting-v2.json';pid=php('inspect',name)['backend']['pid']
   ps=subprocess.run(['ps','-p',str(pid),'-o','rss','-o','pcpu'],text=True,capture_output=True)
   descriptors=subprocess.run(['/usr/bin/procstat','-f',str(pid)],text=True,capture_output=True)
   diag['resource_observation']={'journal_bytes':journal.stat().st_size,'rss_kib_and_cpu_percent':ps.stdout.strip(),'descriptor_rows':max(0,len(descriptors.stdout.splitlines())-1) if descriptors.returncode==0 else None,'scope':'single bounded-outage observation, not a stability/endurance claim'}
  check('full_outbox_uses_bounded_recovery_evidence',a is not None and a['pending_events']<=64 and a['retained_occurrences']<=512 and a['capacity_compactions']>0,a)
  check('unavailable_feedback_does_not_create_false_history',rows(f"SELECT count(*) AS n FROM song_history WHERE station_id={f['a']['station_id']}")[0]['n']==0)
  check('other_station_acknowledges_independently',b is not None and b['last_acknowledged_ms'] is not None and b['pending_events']<8,b)
  before_restore=time.time();gateway.inject(None);recovery_start=time.monotonic()
  until=recovery_start+45
  while time.monotonic()<until:
   tick();a=diagnostics('a')
   if a and a['pending_events']==0 and a['retained_occurrences']<=2 and a['last_acknowledged_ms'] is not None:break
   time.sleep(.1)
  check('backlog_recovers_after_application_feedback_returns',a is not None and a['pending_events']==0,{'seconds':time.monotonic()-recovery_start,'state':a})
  for name in ['a','b']:
   answer=request(f"/api/station/{f[name]['station_id']}/backend/stop",{},bearer=admin);check('backend_stop_'+name,answer[0]==200)
  history=rows('SELECT id,station_id,media_id,playlist_id,engine_playback_id,engine_playback,engine_started_at,timestamp_end FROM song_history WHERE engine_playback_id IS NOT NULL ORDER BY station_id,id');(run/'history.json').write_text(json.dumps(history,indent=2)+'\n')
  ah=[h for h in history if h['station_id']==f['a']['station_id']];bh=[h for h in history if h['station_id']==f['b']['station_id']]
  check('reconciliation_creates_distinct_confirmed_occurrences',len(ah)>32 and len({h['engine_playback_id'] for h in ah})==len(ah) and any(h['engine_playback'].get('reconciled') for h in ah),{'a_rows':len(ah),'b_rows':len(bh)})
  check('retained_endpoints_close_without_fabricated_positions',all(h['engine_started_at'] is not None and h['timestamp_end'] is not None and h['engine_playback']['kind'] in ['completed','interrupted'] for h in history))
  check('independent_station_media_ownership',all(h['media_id'] in {m['media_id'] for m in f['a']['media']} for h in ah) and all(h['media_id'] in {m['media_id'] for m in f['b']['media']} for h in bh))
 finally:
  (run/'m8-snapshots.json').write_text(json.dumps(snapshots,indent=2)+'\n')
  for name in ['a','b']:request(f"/api/station/{f[name]['station_id']}/backend/stop",{},bearer=admin)
  for listener in captures:listener.close()
  for name in ['a','b']:request(f"/api/station/{f[name]['station_id']}/frontend/stop",{},bearer=admin)
 for listener in captures:
  events=listener.events;silence=maximum=0
  for e in events:
   silence=silence+e['samples']/8000 if e['rms']<50 else 0;maximum=max(maximum,silence)
  during=[e for e in events if before_restore-20<e['time']<before_restore]
  check('decoded_audio_continues_'+listener.name,len(during)>20 and maximum<=.3,{'decoded_seconds':sum(e['samples'] for e in events)/8000,'during_outage_windows':len(during),'maximum_silent_decoded_seconds':maximum,'decoded_format':'s16le mono 8000 Hz; arrival time is not HLS acoustic duration'})
 if not all(x['passed'] for x in report.values()):raise AssertionError([name for name,value in report.items() if not value['passed']])
