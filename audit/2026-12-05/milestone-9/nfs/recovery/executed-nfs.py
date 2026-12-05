"""Actual dedicated NFS mount; administrator unmount/remount, not physical network-failure qualification."""
import json,time,subprocess,os,signal,hashlib
from pathlib import Path
from faults import Listener

def execute(root,cache,run,env,vendor,f,php,request,rows,sql,listeners,restarted,pool,gateway):
 target=Path(f['m9_network_path']);work=Path(f['m9_network_work']);expected=Path.home()/'.cache/azuracast-qualification/application/milestone9/mount-fixtures/network'
 assert target==expected and work.parent==target and work.name.startswith('nfs-lifecycle-')
 sid=f['a']['station_id'];admin=f['admin'];report={};snapshots=[];captures=[];coord=expected.parents[1]/'nfs-phase.json'
 host='/jails/build-bsd'+str(target)
 remount='mount -t nfs -o nfsv4,minorversion=1,tcp,hard,sec=sys,rsize=65536,wsize=65536,rw,noexec,nosuid,nfsv4acls 10.4.100.200:/Multimedia/m9-qualification '+host
 def check(name,value,detail=None):
  report[name]={'passed':bool(value),'detail':detail};print(('PASS ' if value else 'FAIL ')+name,flush=True);(run/'nfs-results.json').write_text(json.dumps(report,indent=2)+'\n')
  if not value:raise AssertionError(name)
 def available():
  return target.stat().st_dev!=target.parent.stat().st_dev
 def api(action,name='a'):return request(f'/api/station/{f[name]["station_id"]}/{action}',{},bearer=admin)
 def tick():
  for name in ['a','b']:
   try:
    php('build',name)
    if rows(f"SELECT id FROM song_history WHERE station_id={f[name]['station_id']} LIMIT 1"):php('sync',name)
   except Exception as error:snapshots.append({'time':time.time(),'station':name,'error':str(error)[-200:]})
 def wait(predicate,seconds=40):
  until=time.monotonic()+seconds
  while time.monotonic()<until:
   tick()
   if predicate():return True
   time.sleep(.5)
  return False
 def phase(name,wanted):
  record={'phase':name,'run':str(run),'waiting_for_mounted':wanted,'jail_target':str(target),'host_unmount':'umount '+host,'host_remount':remount,'intervention_timeout_seconds':1800,'ready_at':time.time(),'scope':'administrative unmount/remount of this dedicated export only; no server or physical network interruption'}
  coord.write_text(json.dumps(record,indent=2)+'\n');print('ADMIN READY '+name,flush=True)
  began=time.monotonic()
  if not wait(lambda:available()==wanted,1800):raise AssertionError('Administrator intervention timeout: '+name)
  record.update(observed_at=time.time(),wait_seconds=time.monotonic()-began,mounted=available());snapshots.append(record);print('OBSERVED '+name,flush=True)
  return record['observed_at']
 def heard(index,since):return any(e['time']>=since and e.get('frequency') in {m['frequency'] for m in f['a' if index<2 else 'b']['media']} for e in captures[index].events)
 def library():return rows(f"SELECT id,path FROM station_media WHERE storage_location_id=(SELECT media_storage_location_id FROM station WHERE id={sid}) ORDER BY id")
 def copy_events(since,success):
  return [e for e in gateway.events if e['path'].endswith('/cp') and e['start']>=since and ((e.get('status')==200)==success)]
 def recovered(label,observed):
  began=time.monotonic();fresh=[None]
  def evidence():
   successes=[e for e in copy_events(observed,True) if str(e.get('response',{}).get('uri','')).startswith(str(work)+'/media/')]
   if not successes:return False
   fresh[0]=min(e['end'] for e in successes)
   return heard(0,fresh[0]) and heard(1,fresh[0])
  ok=wait(evidence,100)
  check(label,ok,{'runner_seconds_after_observed_mount':time.monotonic()-began,'observed_mount_at':observed,'first_fresh_copy_completed_at':fresh[0],
   'listener_observations':{l.name:min((e['time']-observed for e in l.events if e['time']>=max(observed,fresh[0] or observed) and e.get('frequency') in {m['frequency'] for m in f['a']['media']}),default=None) for l in captures[:2]},
   'interpretation':'decoded station-frequency observations after a new successful authenticated NFS copy callback; includes delivery/preparation buffers, not pure acoustic or kernel remount latency'})
 def underlay_guard(label):
  args=[str(cache/'bin/php'),str(root/'tests/NativeStorage/nfs_copy.php'),str(vendor),str(target),str(work),'guard-probe']
  answer=subprocess.run(args,cwd=root,env=env,capture_output=True,text=True)
  check(label,answer.returncode==0 and json.loads(answer.stdout).get('guard_denied') is True,{'stdout':answer.stdout,'stderr':answer.stderr,'scope':'actual application filesystem guard rejects the write; no assumption that an inaccessible underlying directory can be enumerated'})
 def interrupted_copy():
  atomic=work/'.atomic';atomic.mkdir();destination=atomic/'destination.bin';destination.write_bytes(b'original-valid-destination');original=hashlib.sha256(destination.read_bytes()).hexdigest()
  source=Path(f['m9_network_copy_source']);ready=run/'nfs-copy.ready';args=[str(cache/'bin/php'),str(root/'tests/NativeStorage/nfs_copy.php'),str(vendor),str(source),str(destination)]
  command_env=dict(env,M9_COPY_PAUSE_FILE=str(ready));child=subprocess.Popen(args,cwd=root,env=command_env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,start_new_session=True)
  try:
   until=time.monotonic()+15
   while not ready.exists() and child.poll() is None and time.monotonic()<until:time.sleep(.05)
   if not ready.exists():raise AssertionError('NFS copy did not reach actual staged-write boundary: '+child.communicate(timeout=35)[0].decode(errors='replace'))
   progress=json.loads(ready.read_text());partial=Path(progress['uri']);assert partial.parent==atomic/'.media-staging' and progress['partial_bytes']>=65536
   os.killpg(child.pid,signal.SIGKILL);output=child.communicate(timeout=10)[0];(run/'nfs-killed-copy.txt').write_bytes(output)
   check('nfs_interrupted_copy_keeps_original_destination',child.returncode==-signal.SIGKILL and hashlib.sha256(destination.read_bytes()).hexdigest()==original and partial.exists() and partial.stat().st_size>=65536,
    {'command':args,'signal':'SIGKILL to this disposable copying child only','partial':progress,'original_sha256':original,'scope':'actual NFS write interrupted by process termination; not a simulated network outage'})
   os.utime(partial,(time.time()-600,time.time()-600))
   clean=subprocess.run(args+['cleanup'],cwd=root,env=env,capture_output=True,text=True);assert clean.returncode==0,clean.stdout+clean.stderr
   check('nfs_killed_writer_releases_lease_and_orphan_is_cleaned',not partial.exists() and not list((atomic/'.media-staging').glob('*.ready*')))
   complete=subprocess.run(args,cwd=root,env=env,capture_output=True,text=True);(run/'nfs-complete-copy.txt').write_text(complete.stdout+complete.stderr);assert complete.returncode==0
   check('nfs_complete_retry_atomically_replaces_destination',hashlib.sha256(destination.read_bytes()).hexdigest()==hashlib.sha256(source.read_bytes()).hexdigest())
  finally:
   if child.poll() is None:os.killpg(child.pid,signal.SIGKILL);child.wait(timeout=10)
 try:
  if f.get('m9_nfs_resume_fixture'):
   check('nfs_resume_starts_with_administratively_absent_mount',not available(),{'prior_preflight_fixture':f['m9_nfs_resume_fixture'],'prior_results':'actual NFS recognition, killed-copy protection, mounted catalogue and initial unmount preservation already passed; no NAS writes performed while mount absent'})
   original=php('storage-sync','a');catalogue=library();check('nfs_missing_startup_fixture_has_original_shared_catalogue',original['stats'] is None and len(catalogue)==len(f['a']['media']))
  else:
   df=subprocess.check_output(['df','-T',str(target)],text=True)
   check('actual_dedicated_nfs_export_recognized',available() and '10.4.100.200:/Multimedia/m9-qualification' in df and 'nfs' in df,{'df':df,'flags':os.statvfs(target).f_flag,'identity_mapping':'administrator verified: squash all to azurabackup:Users','protocol':'administrator verified NFSv4.1 over TCP, hard, sec=sys, 65536-byte read/write, close-to-open; no global server interruption'})
   interrupted_copy()
   original=php('storage-sync','a');catalogue=library();check('nfs_mounted_catalogue_and_shared_playlists_complete',original['stats'] is not None and len(catalogue)>=len(f['a']['media']))
   phase('UNMOUNT_BEFORE_STARTUP',False)
  (run/'nfs-catalogue-before.json').write_text(json.dumps(original,indent=2)+'\n')
  missing=php('storage-sync','a')
  check('nfs_missing_mount_startup_retains_catalogue_and_playlists',missing['stats'] is None and library()==catalogue and missing['memberships']==original['memberships'])
  underlay_guard('nfs_missing_mount_guard_rejects_underlay_write')
  for name in ['a','b']:assert api('frontend/start',name)[0]==200
  starts=[pool.submit(api,'backend/start',name) for name in ['a','b']]
  for name in ['a','b']:
   a=f[name]
   for fmt,url in [('mp3',f'http://127.0.0.1:{a["ice_port"]}/{name}.mp3'),('hls',f'http://127.0.0.1:{env["SLICE_HTTP_PORT"]}/hls/{name}/aac.m3u8')]:captures.append(Listener(name+'-'+fmt,url,cache,run,env))
  check('nfs_missing_mount_startup_returns_and_station_b_audible',wait(lambda:all(len(l.events)>20 for l in captures) and heard(2,0) and heard(3,0),45) and all(x.result()[0]==200 for x in starts))
  check('nfs_missing_mount_copy_callbacks_reject_unavailable_media',bool(copy_events(0,False)))
  restored_at=phase('REMOUNT_AFTER_STARTUP',True);recovered('nfs_startup_restoration_returns_decoded_station_a_music',restored_at)
  restored=php('storage-sync','a');check('nfs_startup_restore_preserves_original_identities',restored['stats'] is not None and library()==catalogue and restored['memberships']==original['memberships'])
  lost_at=phase('UNMOUNT_DURING_BROADCAST',False);missing=php('storage-sync','a')
  check('nfs_active_loss_retains_catalogue_and_shared_memberships',missing['stats'] is None and library()==catalogue and missing['memberships']==original['memberships'])
  check('nfs_active_loss_station_b_remains_audible_and_callbacks_fail',wait(lambda:heard(2,lost_at) and heard(3,lost_at) and bool(copy_events(lost_at,False)),40),{'observation':'decoded independent station audio plus actual failed media callback during missing mount; prepared audio may bridge the outage'})
  underlay_guard('nfs_active_loss_guard_rejects_underlay_write')
  restored_at=phase('REMOUNT_DURING_BROADCAST',True);recovered('nfs_active_restore_returns_fresh_copy_and_decoded_station_a_music',restored_at)
  restored=php('storage-sync','a');(run/'nfs-catalogue-after.json').write_text(json.dumps(restored,indent=2)+'\n');check('nfs_final_restore_preserves_original_identities',restored['stats'] is not None and library()==catalogue and restored['memberships']==original['memberships'])
  history=rows('SELECT id,station_id,media_id,engine_playback_id,engine_playback FROM song_history WHERE engine_playback_id IS NOT NULL ORDER BY id');(run/'nfs-history.json').write_text(json.dumps(history,indent=2)+'\n')
  check('nfs_m8_occurrence_identity_remains_unique',len({(h['station_id'],h['engine_playback_id']) for h in history})==len(history))
  (run/'nfs-queue.json').write_text(json.dumps(rows('SELECT id,station_id,media_id,playlist_id FROM station_queue ORDER BY id'),indent=2)+'\n')
 finally:
  for name in ['a','b']:
   try:api('backend/stop',name)
   except Exception:pass
  for l in captures:l.close()
  for name in ['a','b']:
   try:api('frontend/stop',name)
   except Exception:pass
  (run/'nfs-snapshots.json').write_text(json.dumps(snapshots,indent=2)+'\n');coord.write_text(json.dumps({'phase':'FINISHED','run':str(run),'mounted':available(),'scope':'administrative NFS unmount/remount only'})+'\n')
 for l in captures:check('retained_nfs_decoded_audio_'+l.name,len(l.events)>100,{'decoded_seconds':sum(e['samples'] for e in l.events)/8000,'format':'s16le mono 8000 Hz; HLS decoded duration is not wall-clock acoustic latency'})
