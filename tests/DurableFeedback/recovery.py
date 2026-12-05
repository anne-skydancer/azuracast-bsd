"""Short real-stack failure/restart tests; never uses a deployment database."""
import json,time,os,signal,subprocess,shlex,urllib.request
from pathlib import Path
from faults import Listener

def execute(root,cache,run,env,vendor,f,php,request,rows,sql,listeners,restarted,pool,gateway):
 report={};snapshots=[];captures=[];admin=f['admin'];a=f['a'];sid=a['station_id'];spool=Path(a['config_dir']).parent/'temp/feedback'
 def check(name,value,detail=None):
  report[name]={'passed':bool(value),'detail':detail};print(('PASS ' if value else 'FAIL ')+name,flush=True);(run/'m8-recovery-results.json').write_text(json.dumps(report,indent=2)+'\n')
 def control(route='feedback'):
  try:
   req=urllib.request.Request(f'http://127.0.0.1:{a["control_port"]}/{route}',headers={'X-Engine-Api-Key':a['key']})
   with urllib.request.urlopen(req,timeout=.5) as res:return json.load(res)
  except (OSError,ValueError):return {}
 def api(action,name='a'):return request(f'/api/station/{f[name]["station_id"]}/{action}',{},bearer=admin)
 def tick():
  for name in ['a','b']:
   try:
    php('build',name)
    if rows(f"SELECT id FROM song_history WHERE station_id={f[name]['station_id']} LIMIT 1"):php('sync',name)
   except Exception:pass
  snapshots.append({'time':time.time(),'diagnostics':control(),'playback':control('playback')})
 def wait(predicate,seconds=25,dt=.15):
  end=time.monotonic()+seconds
  while time.monotonic()<end:
   tick()
   if predicate():return True
   time.sleep(dt)
  return False
 def heard_since(t,index=0):return sum(e['time']>t and e['rms']>50 for e in captures[index].events)>10
 def state():
  try:return json.loads((spool/'reporting-v2.json').read_text())
  except (OSError,ValueError):return {}
 try:
  for name in ['a','b']:assert api('frontend/start',name)[0]==200
  starts=[pool.submit(api,'backend/start',name) for name in ['a','b']]
  for name in ['a','b']:
   s=f[name]
   for fmt,url in [('mp3',f'http://127.0.0.1:{s["ice_port"]}/{name}.mp3'),('hls',f'http://127.0.0.1:{env["SLICE_HTTP_PORT"]}/hls/{name}/aac.m3u8')]:captures.append(Listener(name+'-'+fmt,url,cache,run,env))
  check('four_actual_decoded_streams',wait(lambda:all(len(l.events)>20 for l in captures),35))
  check('application_starts_both_engines',all(job.result()[0]==200 for job in starts))
  # Real DJ authentication and emitted live transitions use the actual application.
  live=f['m8_live'];at=time.time();ff=Path.home()/'.cache/azuracast-qualification/application/milestone6/broadcast-profile/bin/ffmpeg'
  log=(run/'m8-live-source.log').open('w');source=subprocess.Popen([ff,'-hide_banner','-loglevel','warning','-re','-i',run/'media/Native - Tone 880.wav','-c:a','libmp3lame','-b:a','128k','-content_type','audio/mpeg','-f','mp3',f"icecast://{live['username']}:{live['password']}@127.0.0.1:{live['port']}/live"],env=env,stdout=log,stderr=subprocess.STDOUT)
  while source.poll() is None:tick();time.sleep(.15)
  check('native_live_source_authenticated_and_decoded',source.returncode==0 and wait(lambda:any(e.get('frequency')==880 and e['time']>=at for e in captures[0].events),20),{'source_exit':source.returncode})
  check('live_lifecycle_feedback_acknowledged',wait(lambda:all(any(e['path'].endswith('/'+action) and e.get('status')==200 and e['start']>=at for e in gateway.events) for action in ['djon','djoff']),20) and any(e['body'].get('playback',{}).get('source')=='live' and e.get('status')==200 for e in gateway.events))
  # A committed HTTP response is deliberately lost, then the actual engine retries its same identity.
  at=time.time();gateway.inject('drop-after',station=sid)
  check('lost_acknowledgement_occurs',wait(lambda:any(e['fault']=='drop-after' and e['start']>=at for e in gateway.events)))
  dropped=next(e for e in gateway.events if e['fault']=='drop-after' and e['start']>=at)
  check('lost_acknowledgement_retries_without_duplicate_receipt',wait(lambda:sum(e['event_id']==dropped['event_id'] for e in gateway.events)>=2) and len(rows(f"SELECT event_key FROM engine_feedback_receipt WHERE station_id={sid} AND event_key='{dropped['event_id']}'"))==1)
  # Kill after the real PHP transaction commits but while its response is withheld.
  at=time.time();gateway.inject('delay-after',station=sid,delay=12)
  def committed_without_ack():
   events=[json.loads(line) for line in (run/'http-events.jsonl').read_text().splitlines()]
   return next((e for e in events if e['start']>=at and e['path'].endswith('/feedback')
     and e['path'].split('/')[3]==str(sid) and e.get('status')==200),None)
  check('application_commit_precedes_withheld_ack',wait(lambda:bool(committed_without_ack()),20))
  committed=committed_without_ack();old=php('inspect','a')['backend']['pid'];killed=time.time()
  check('committed_event_is_still_locally_pending',any(p['event_id']==committed['event_id'] for p in state()['pending']))
  os.kill(old,signal.SIGKILL);gateway.inject(None)
  check('kill_before_ack_replays_committed_identity_once',wait(lambda:any(e['event_id']==committed['event_id'] and e.get('status')==200 and e['start']>killed for e in gateway.events),35)
    and len(rows(f"SELECT event_key FROM engine_feedback_receipt WHERE station_id={sid} AND event_key='{committed['event_id']}'"))==1,{'event_id':committed['event_id'],'old_pid':old})
  # Prove kill while ordinary audio is active, with durable feedback pending.
  at=time.time();gateway.inject('reject',count=10000,station=sid)
  check('pending_durable_before_process_termination',wait(lambda:bool(state().get('pending')) and len(control('playback').get('active',[]))==1))
  saved=state();pending=saved['pending'][0];old=php('inspect','a')['backend']['pid'];before=control('playback');killed=time.time();os.kill(old,signal.SIGKILL);gateway.inject(None)
  check('ordinary_kill_restarts_and_replays_same_event',wait(lambda:php('inspect','a')['backend'].get('pid',0) not in [0,old] and any(e['event_id']==pending['event_id'] and e.get('status')==200 and e['start']>killed for e in gateway.events),35),{'old_pid':old,'pending_id':pending['event_id']})
  check('ordinary_kill_audio_recovers',wait(lambda:heard_since(killed+3),35),{'seconds':time.time()-killed})
  oldid=before['engine_instance'];oldrows=rows(f"SELECT engine_playback,timestamp_end FROM song_history WHERE station_id={sid} AND engine_playback_id LIKE '{oldid}:%'")
  check('old_execution_is_not_current_or_fabricated_complete',bool(oldrows) and any(r['timestamp_end'] is None and not r['engine_playback'].get('reporting_active',True) and not r['engine_playback'].get('final_position_known',True) for r in oldrows),oldrows)
  # Kill the actual engine while both sources are emitted during a crossfade.
  check('crossfade_has_two_actual_sources',wait(lambda:len(control('playback').get('active',[]))==2,25))
  before=control('playback');old=php('inspect','a')['backend']['pid'];killed=time.time();os.kill(old,signal.SIGKILL)
  check('crossfade_kill_recovers_with_new_execution',wait(lambda:control('playback').get('engine_instance') not in [None,'',before['engine_instance']] and heard_since(killed+3),35),{'seconds':time.time()-killed,'old_sources':[p['occurrence_id'] for p in before['active']]})
  check('crossfade_old_occurrences_are_not_active',all(not r['engine_playback'].get('reporting_active',True) for r in rows(f"SELECT engine_playback FROM song_history WHERE station_id={sid} AND engine_playback_id LIKE '{before['engine_instance']}:%'")))
  # Pause the actual PHP worker group, then resume it. Audio and bounded local persistence remain independent.
  ctl=[cache/'runtime/usr/local/bin/python3.12','-m','supervisor.supervisorctl','-s','unix://'+env['SUPERVISOR_SOCKET']]
  # Use already-qualified host Python plus private Supervisor module, as the accepted harness does.
  ctl[0]='/usr/local/bin/python3.12'
  subprocess.run([*ctl,'stop','php-fpm'],env=env,stdout=subprocess.DEVNULL,check=True);at=time.time();time.sleep(5)
  check('application_outage_does_not_stop_audio',heard_since(at,0) and heard_since(at,2))
  subprocess.run([*ctl,'start','php-fpm'],env=env,stdout=subprocess.DEVNULL,check=True)
  check('application_restart_drains_pending',wait(lambda:control().get('pending_events',99)==0,35))
  # Failed spool writes retain the last atomic snapshot; the renderer never waits for disk recovery.
  original_mode=spool.stat().st_mode&0o777;spool.chmod(0);at=time.time()
  try:
   check('feedback_storage_failure_visible_without_audio_stop',wait(lambda:not control().get('durable',True) and control().get('storage_failures',0)>0 and heard_since(at,0),12),control())
  finally:spool.chmod(original_mode)
  check('feedback_storage_restoration_recovers',wait(lambda:control().get('durable') is True and control().get('pending_events',99)==0,35))
  # Stop and restart only this runner's socket-only PostgreSQL process.
  options=shlex.split((run/'database/postmaster.opts').read_text());pid=int((run/'database/postmaster.pid').read_text().splitlines()[0]);at=time.time();os.kill(pid,signal.SIGINT);time.sleep(5)
  check('database_outage_does_not_stop_audio',heard_since(at,0) and heard_since(at,2))
  pglog=(run/'postgres-restart.log').open('w');pg=subprocess.Popen(options,env=env,stdout=pglog,stderr=subprocess.STDOUT);restarted.append(pg)
  check('database_restart_recovers_pending_feedback',wait(lambda:control().get('pending_events',99)==0,35))
  # Genuine delay exceeds callback timeout; receipt/state commit remains once.
  at=time.time();gateway.inject('delay-before',station=sid,delay=12)
  check('delayed_delivery_is_observed',wait(lambda:any(e['fault']=='delay-before' and e['start']>=at for e in gateway.events),35))
  delayed=next(e for e in gateway.events if e['fault']=='delay-before' and e['start']>=at)
  check('delayed_delivery_is_idempotent',wait(lambda:sum(e['event_id']==delayed['event_id'] for e in gateway.events)>=2,25) and len(rows(f"SELECT event_key FROM engine_feedback_receipt WHERE station_id={sid} AND event_key='{delayed['event_id']}'"))==1)
  history=rows('SELECT station_id,engine_playback_id,count(*) AS n FROM song_history WHERE engine_playback_id IS NOT NULL GROUP BY station_id,engine_playback_id');check('no_duplicate_occurrences_across_failures',all(r['n']==1 for r in history))
 finally:
  gateway.inject(None)
  for name in ['a','b']:api('backend/stop',name)
  for l in captures:l.close()
  for name in ['a','b']:api('frontend/stop',name)
  (run/'m8-recovery-snapshots.json').write_text(json.dumps(snapshots,indent=2)+'\n')
  (run/'m8-final-history.json').write_text(json.dumps(rows('SELECT id,station_id,engine_playback_id,engine_playback,engine_started_at,timestamp_end FROM song_history WHERE engine_playback_id IS NOT NULL ORDER BY id'),indent=2)+'\n')
 for l in captures:check('actual_audio_evidence_'+l.name,len(l.events)>100,{'decoded_seconds':sum(e['samples'] for e in l.events)/8000,'decoder_restarts':l.restarts,'scope':'outage assertions use wall-clock arrivals; acoustic duration uses decoded sample count'})
 if not all(x['passed'] for x in report.values()):raise AssertionError([k for k,v in report.items() if not v['passed']])
