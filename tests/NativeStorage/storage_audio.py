"""Real scheduler/SDK/copy callback/staged Rust preparation/Icecast/HLS/feedback slice."""
import json,time,subprocess
from pathlib import Path
from faults import Listener
def execute(root,cache,run,env,vendor,f,php,request,rows,sql,listeners,restarted,pool,gateway):
 admin=f['admin'];report={};captures=[];fault=Path.home()/'.cache/azuracast-qualification/application/milestone9/library-fault-mode.txt'
 def check(name,value,detail=None):
  report[name]={'passed':bool(value),'detail':detail};print(('PASS ' if value else 'FAIL ')+name,flush=True);(run/'storage-results.json').write_text(json.dumps(report,indent=2)+'\n')
 def api(action,name='a'):return request(f'/api/station/{f[name]["station_id"]}/{action}',{},bearer=admin)
 def tick():
  for name in ['a','b']:
   php('build',name)
   if rows(f"SELECT id FROM song_history WHERE station_id={f[name]['station_id']} LIMIT 1"):php('sync',name)
 def wait(fn,seconds=40):
  until=time.monotonic()+seconds
  while time.monotonic()<until:
   tick()
   if fn():return True
   time.sleep(.25)
  return False
 def heard(index,since):return any(e['time']>=since and e.get('frequency') in {m['frequency'] for m in f['a' if index<2 else 'b']['media']} for e in captures[index].events)
 try:
  for name in ['a','b']:assert api('frontend/start',name)[0]==200
  starts=[pool.submit(api,'backend/start',name) for name in ['a','b']]
  for name in ['a','b']:
   a=f[name]
   for fmt,url in [('mp3',f'http://127.0.0.1:{a["ice_port"]}/{name}.mp3'),('hls',f'http://127.0.0.1:{env["SLICE_HTTP_PORT"]}/hls/{name}/aac.m3u8')]:captures.append(Listener(name+'-'+fmt,url,cache,run,env))
  check('remote_and_independent_local_stations_audible',wait(lambda:all(len(l.events)>20 for l in captures) and heard(0,0) and heard(1,0),45));check('application_starts_both',all(x.result()[0]==200 for x in starts))
  check('actual_application_callback_returns_remote_temporary_leases',any(e['path'].endswith('/cp') and e.get('response',{}).get('isTemp') is True for e in gateway.events))
  fault.write_text('short');at=time.time();until=time.monotonic()+12
  while time.monotonic()<until:tick();time.sleep(.25)
  check('partial_remote_transfer_is_rejected_by_real_copy_callback',any(e['path'].endswith('/cp') and e['start']>=at and e.get('status')!=200 for e in gateway.events))
  fault.write_text('normal');at=time.time();check('remote_transfer_restoration_returns_actual_music',wait(lambda:heard(0,at) and heard(1,at),85),{'seconds':time.time()-at})
  fault.write_text('unavailable');at=time.time();until=time.monotonic()+12
  while time.monotonic()<until:tick();time.sleep(.25)
  check('independent_station_remains_audible_during_remote_outage',heard(2,at) and heard(3,at))
  elapsed=time.monotonic();answer=api('backend/skip');check('storage_outage_does_not_starve_station_control',answer[0]==200 and time.monotonic()-elapsed<1)
  fault.write_text('normal');at=time.time();check('remote_outage_recovers_actual_station_music',wait(lambda:heard(0,at) and heard(1,at),85),{'seconds':time.time()-at})
 finally:
  fault.write_text('normal')
  for name in ['a','b']:api('backend/stop',name)
  for l in captures:l.close()
  for name in ['a','b']:api('frontend/stop',name)
 history=rows('SELECT id,station_id,media_id,engine_playback_id,engine_playback FROM song_history WHERE engine_playback_id IS NOT NULL ORDER BY id');(run/'history.json').write_text(json.dumps(history,indent=2)+'\n')
 check('incomplete_media_not_reported_as_complete_playback',all(h['engine_playback']['position_frames']==352800 for h in history if h['engine_playback']['kind']=='completed'))
 check('m8_history_occurrences_unique',len({(h['station_id'],h['engine_playback_id']) for h in history})==len(history))
 for l in captures:
  silent=maximum=0
  for e in l.events:silent=silent+e['samples']/8000 if e['rms']<50 else 0;maximum=max(maximum,silent)
  check('decoded_listener_evidence_'+l.name,len(l.events)>100,{'decoded_seconds':sum(e['samples'] for e in l.events)/8000,'maximum_silent_decoded_seconds':maximum,'format':'s16le mono 8000 Hz; HLS duration is not wall-clock acoustic latency'})
 if not all(x['passed'] for x in report.values()):raise AssertionError([k for k,v in report.items() if not v['passed']])
