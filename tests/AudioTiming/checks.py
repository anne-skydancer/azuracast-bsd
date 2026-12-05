import json,time,urllib.request,urllib.error,subprocess
from pathlib import Path

def execute(root,cache,run,env,vendor,f,php,request,rows,sql,listeners,restarted,pool,gateway):
 a=f['a'];variant=f['m7'].get('variant','ordinary');sid=a['station_id'];admin=f['admin'];snapshots=[];report={};decoders=[]
 def check(name,value,detail=None):
  report[name]={'passed':bool(value),'detail':detail};print(('PASS ' if value else 'FAIL ')+name,flush=True);(run/'timing-results.json').write_text(json.dumps(report,indent=2)+'\n')
 def playback():
  req=urllib.request.Request('http://127.0.0.1:'+str(a['control_port'])+'/playback',headers={'X-Engine-Api-Key':a['key']})
  with urllib.request.urlopen(req,timeout=2) as res:return json.load(res)
 try:
  status,body=request(f'/api/station/{sid}/frontend/start',{},bearer=admin);check('application_frontend_start',status==200)
  import concurrent.futures
  startup=concurrent.futures.ThreadPoolExecutor(1);started=startup.submit(request,f'/api/station/{sid}/backend/start',{},bearer=admin)
  start=time.monotonic();skipped=False;skipped_occurrence=None
  ff=Path.home()/'.cache/azuracast-qualification/application/milestone6/broadcast-profile/bin/ffmpeg'
  for name,url in [('icecast',f'http://127.0.0.1:{a["ice_port"]}/a.mp3'),('hls',f'http://127.0.0.1:{env["SLICE_HTTP_PORT"]}/hls/a/aac.m3u8')]:
   log=(run/(name+'-decoder.log')).open('wb');proc=subprocess.Popen([ff,'-v','warning','-reconnect','1','-reconnect_streamed','1','-reconnect_on_http_error','404,500,502,503','-i',url,'-ac','2','-ar','44100','-f','f32le','-y',run/(name+'.f32')],env=env,stdout=subprocess.DEVNULL,stderr=log);decoders.append((proc,log))
  while time.monotonic()-start<20:
   read_before=time.monotonic()
   try:snapshot=playback()
   except (urllib.error.URLError,ConnectionError):
    php('build','a');time.sleep(.1);continue
   read_after=time.monotonic()
   if not rows(f'SELECT id FROM song_history WHERE station_id={sid} LIMIT 1'):
    php('build','a');time.sleep(.1);continue
   if variant=='skip' and not skipped and snapshot['active'] and snapshot['active'][0]['position_frames']>44100:
    skipped_occurrence=snapshot['active'][0]['occurrence_id']
    status,body=request(f'/api/station/{sid}/backend/skip',{},bearer=admin);check('application_skip_accepted',status==200);skipped=True
   php('sync','a');public=request(f'/api/nowplaying/{sid}');snapshots.append({'monotonic':(read_before+read_after)/2,'snapshot_request_seconds':read_after-read_before,'playback':snapshot,'public':public})
   time.sleep(.15)
  status,body=started.result(timeout=15);startup.shutdown();check('application_backend_start',status==200)
  stop_issued_ms=int(time.time()*1000)
  request(f'/api/station/{sid}/backend/stop',{},bearer=admin)
  history=rows(f'SELECT id,engine_playback_id,engine_playback,timestamp_start,timestamp_end,duration,media_id,playlist_id FROM song_history WHERE station_id={sid} ORDER BY id');(run/'history.json').write_text(json.dumps(history,indent=2)+'\n')
  check('authoritative_history_occurrences',len(history)>=3 and all(x['engine_playback_id'] for x in history),{'rows':len(history)})
  check('completed_occurrences_persisted',sum(x['engine_playback'].get('kind')=='completed' for x in history)>=2)
  check('frame_progress_monotonic',all(b['playback']['output_frames']>=a['playback']['output_frames'] for a,b in zip(snapshots,snapshots[1:])))
  check('public_native_timing_available',any(x['public'][0]==200 and x['public'][1].get('now_playing') and x['public'][1]['now_playing'].get('timing_available') for x in snapshots))
  check('ordinary_transitions_have_no_spurious_resume',all(x['engine_playback']['kind']=='completed' or x['engine_playback']['kind']=='interrupted' and (x['engine_playback']['observed_at_ms']>=stop_issued_ms or x['engine_playback_id']==skipped_occurrence) for x in history))
  if variant=='repeat':check('repeated_media_and_identical_titles_have_distinct_occurrences',len(history)>len({x['media_id'] for x in history}) and len({x['engine_playback_id'] for x in history})==len(history))
  if variant=='skip':check('skipped_history_is_interrupted',[x['engine_playback_id'] for x in history if x['engine_playback']['kind']=='interrupted' and x['engine_playback']['observed_at_ms']<stop_issued_ms]==[skipped_occurrence])
  timed=[x['public'][1]['now_playing'] for x in snapshots if x['public'][0]==200 and (x['public'][1].get('now_playing') or {}).get('timing_available')]
  check('public_elapsed_uses_engine_frames',bool(timed) and all(x['elapsed']==x['playback']['position_frames']//44100 for x in timed))
  actual=[json.loads(line) for line in (run/'http-events.jsonl').read_text().splitlines()]
  actual=[event for event in actual if '/engine/feedback' in event['path']]
  starts=[e for e in actual if e['request'].get('playback',{}).get('kind')=='started']
  check('one_history_per_started_occurrence',len(starts)==len(history) and {e['request']['playback']['occurrence_id'] for e in starts}=={h['engine_playback_id'] for h in history})
  event=starts[0];before=rows(f'SELECT id,engine_playback FROM song_history WHERE station_id={sid} ORDER BY id');receipts=rows(f'SELECT event_key FROM engine_feedback_receipt WHERE station_id={sid} ORDER BY event_key')
  import concurrent.futures
  with concurrent.futures.ThreadPoolExecutor(2) as workers:
   answers=list(workers.map(lambda _:request(event['path'],event['request'],a['key'],event['event_id'],instance=event['instance']),range(2)))
  after=rows(f'SELECT id,engine_playback FROM song_history WHERE station_id={sid} ORDER BY id')
  # The engine is still running; compare the replayed completed occurrence, not unrelated new audio.
  check('native_start_replay_is_idempotent',answers==[(200,True),(200,True)] and before[0]==after[0])
  check('callbacks_no_application_errors',all(x.get('status')==200 for x in gateway.events if '/engine/feedback' in x['path']),{'feedback_statuses':[x.get('status') for x in gateway.events if '/engine/feedback' in x['path']]})
 finally:
  (run/'timeline-snapshots.json').write_text(json.dumps(snapshots,indent=2)+'\n')
  request(f'/api/station/{sid}/backend/stop',{},bearer=admin)
  ended=rows(f'SELECT id,engine_playback_id,engine_playback,timestamp_end FROM song_history WHERE station_id={sid} ORDER BY id')
  (run/'shutdown-history.json').write_text(json.dumps(ended,indent=2)+'\n')
  check('graceful_stop_closes_emitted_occurrences',bool(ended) and all(x['timestamp_end'] is not None and x['engine_playback']['kind'] in ['completed','interrupted'] for x in ended))

  for proc,log in decoders:
   if proc.poll() is None:proc.terminate()
   try:proc.wait(timeout=5)
   except subprocess.TimeoutExpired:proc.kill();proc.wait()
   log.close()
  request(f'/api/station/{sid}/frontend/stop',{},bearer=admin)
 from analyze import analyze
 analyze(run)
 if not all(x['passed'] for x in report.values()):raise AssertionError([k for k,v in report.items() if not v['passed']])
