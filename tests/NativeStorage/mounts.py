"""Actual administrator-operated nullfs failure phases; real application and four decoded listeners."""
import json,time,urllib.request
from pathlib import Path
from faults import Listener

def execute(root,cache,run,env,vendor,f,php,request,rows,sql,listeners,restarted,pool,gateway):
 report={};snapshots=[];captures=[];sid=f['a']['station_id'];admin=f['admin'];base=Path(f['m9_mount_base']);coord=Path.home()/'.cache/azuracast-qualification/application/milestone9/mount-phase.json'
 def check(name,value,detail=None):
  report[name]={'passed':bool(value),'detail':detail};print(('PASS ' if value else 'FAIL ')+name,flush=True);(run/'storage-results.json').write_text(json.dumps(report,indent=2)+'\n')
 def available():return base.joinpath('catalog/nested').stat().st_dev!=base.joinpath('catalog').stat().st_dev
 def api(action,name='a'):return request(f'/api/station/{f[name]["station_id"]}/{action}',{},bearer=admin)
 def tick():
  for name in ['a','b']:
   try:
    php('build',name)
    if rows(f"SELECT id FROM song_history WHERE station_id={f[name]['station_id']} LIMIT 1"):php('sync',name)
   except Exception as error:snapshots.append({'time':time.time(),'station':name,'error':str(error)[-200:]})
 def wait(predicate,seconds=40):
  end=time.monotonic()+seconds
  while time.monotonic()<end:
   tick()
   if predicate():return True
   time.sleep(.25)
  return False
 def phase(name,wanted):
  coord.write_text(json.dumps({'phase':name,'run':str(run),'waiting_for_mounted':wanted,'jail_nested':str(base/'catalog/nested'),'host_unmount':'umount /jails/build-bsd'+str(base/'catalog/nested'),'host_remount':'mount_nullfs /jails/build-bsd'+str(base/'source')+' /jails/build-bsd'+str(base/'catalog/nested')},indent=2)+'\n');print('ADMIN PHASE '+name,flush=True)
  if not wait(lambda:available()==wanted,600):raise AssertionError('Administrator-controlled mount phase timed out: '+name)
  snapshots.append({'time':time.time(),'phase':name,'mounted':available()});print('OBSERVED '+name,flush=True)
 def heard(index,since):return any(e['time']>=since and e.get('frequency') in {m['frequency'] for m in f['a' if index<2 else 'b']['media']} for e in captures[index].events)
 def library():return rows(f"SELECT id,path FROM station_media WHERE storage_location_id=(SELECT media_storage_location_id FROM station WHERE id={sid}) ORDER BY id")
 try:
  check('actual_nested_nullfs_visible_before_failure',available())
  original=php('storage-sync','a');catalogue=library();check('mounted_catalogue_scan_complete',original['stats'] is not None)
  phase('UNMOUNT_BEFORE_STARTUP',False)
  missing=php('storage-sync','a');check('missing_mount_at_startup_preserves_catalogue',missing['stats'] is None and library()==catalogue)
  for name in ['a','b']:assert api('frontend/start',name)[0]==200
  starts=[pool.submit(api,'backend/start',name) for name in ['a','b']]
  for name in ['a','b']:
   a=f[name]
   for fmt,url in [('mp3',f'http://127.0.0.1:{a["ice_port"]}/{name}.mp3'),('hls',f'http://127.0.0.1:{env["SLICE_HTTP_PORT"]}/hls/{name}/aac.m3u8')]:captures.append(Listener(name+'-'+fmt,url,cache,run,env))
  check('startup_without_media_mount_keeps_real_outputs_and_station_b',wait(lambda:all(len(x.events)>20 for x in captures),40),[len(x.events) for x in captures]);check('application_start_returns',all(x.result()[0]==200 for x in starts))
  at=time.time();phase('REMOUNT_AFTER_STARTUP',True)
  check('startup_storage_restoration_recovers_actual_station_music',wait(lambda:heard(0,at) and heard(1,at),85),{'seconds':time.time()-at})
  restored=php('storage-sync','a');check('startup_restoration_preserves_identifiers',restored['stats'] is not None and library()==catalogue)
  phase('UNMOUNT_DURING_BROADCAST',False);at=time.time();missing=php('storage-sync','a')
  check('broadcast_mount_loss_preserves_media_and_memberships',missing['stats'] is None and library()==catalogue and missing['memberships']==original['memberships'])
  time.sleep(8);check('other_station_remains_audible_during_real_unmount',heard(2,at) and heard(3,at))
  phase('REMOUNT_DURING_BROADCAST',True);restored_at=time.time()
  check('real_mount_restoration_resumes_audible_music',wait(lambda:heard(0,restored_at) and heard(1,restored_at),85),{'seconds':time.time()-restored_at})
  restored=php('storage-sync','a');check('restored_catalogue_and_shared_memberships_unchanged',restored['stats'] is not None and library()==catalogue and restored['memberships']==original['memberships'])
  history=rows('SELECT station_id,engine_playback_id,count(*) AS n FROM song_history WHERE engine_playback_id IS NOT NULL GROUP BY station_id,engine_playback_id');check('m8_occurrence_identity_remains_unique',all(x['n']==1 for x in history))
 finally:
  for name in ['a','b']:api('backend/stop',name)
  for l in captures:l.close()
  for name in ['a','b']:api('frontend/stop',name)
  (run/'storage-snapshots.json').write_text(json.dumps(snapshots,indent=2)+'\n');coord.write_text(json.dumps({'phase':'FINISHED','run':str(run),'mount_restored':available()})+'\n')
 for l in captures:check('retained_decoded_audio_'+l.name,len(l.events)>100,{'decoded_seconds':sum(e['samples'] for e in l.events)/8000,'format':'s16le mono 8000 Hz; HLS decoded duration is not wall-clock acoustic latency'})
 if not all(x['passed'] for x in report.values()):raise AssertionError([k for k,v in report.items() if not v['passed']])
