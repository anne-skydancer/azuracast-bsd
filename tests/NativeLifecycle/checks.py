"""Focused actual application/native ownership and decoded broadcasting checks."""
import concurrent.futures,hashlib,json,os,signal,subprocess,time,types
from pathlib import Path

def execute(root,cache,run,env,vendor,f,native,request,rows,sql):
 source=(root/'tests/ApplicationLifecycle/faults.py').read_text().replace('.cache/azuracast-qualification/broadcast','.cache/azuracast-qualification/application/milestone6/broadcast-profile');module=types.ModuleType('native_listener');exec(compile(source,'accepted-listener-observations','exec'),module.__dict__);Listener=module.Listener
 (run/'private-environment.json').write_text(json.dumps(env));os.chmod(run/'private-environment.json',0o600)
 start_timestamp=int(time.time());report={};listeners={};snapshots=[]
 def check(name,value,detail=None):
  report[name]={'passed':bool(value),'observed_at':time.time(),'detail':detail};(run/'native-results.json').write_text(json.dumps(report,indent=2)+'\n');print(('PASS 'if value else'FAIL ')+name,flush=True)
  if not value:raise AssertionError(name)
  if name in ['both_stations_decode_mp3_ogg_aac_aac_hls','existing_stations_continue_through_dynamic_deletion','station_a_audible_after_crash','real_background_workers_running']:
   from resources import observe
   observe(run,name,native('status'))
 def wait(predicate,seconds=35):
  end=time.monotonic()+seconds
  while time.monotonic()<end:
   if predicate():return True
   time.sleep(.2)
  return False
 def api(station,action,bearer=None,body=None):return request(f'/api/station/{f[station]["station_id"]}/{action}',{}if body is None else body,bearer=f['admin']if bearer is None else bearer)
 def status(station):return request(f'/api/station/{f[station]["station_id"]}/status',bearer=f['admin'])[1]
 def lifecycle(station):
  s=status(station);return s.get('backendLifecycle',s.get('backend_lifecycle'))
 def heard(name,since=0):
  allowed={m['frequency']for m in f[name[0]]['media']};return any(e['time']>=since and e.get('frequency')in allowed for e in listeners[name].events)
 try:
  started=native('start');check('native_application_start_authenticated_dependencies',started['dependencies']=={'postgresql':True,'valkey':True},started)
  check('native_http_readiness',started['application_http_ready']is True)
  explicit=native('status','--readiness');check('explicit_administrative_owned_readiness_probe',explicit['readiness']=={'dependencies':{'postgresql':True,'valkey':True},'owned_http_ready':True})
  first=native('status');again=native('start');second=native('status');check('repeated_application_start_preserves_generations',{k:v.get('generation')for k,v in first['components'].items()}=={k:v.get('generation')for k,v in second['components'].items()})
  for station in ['a','b']:
   for codec in ['mp3','ogg','aac','hls']:
    url=f'http://127.0.0.1:{f[station]["ice_port"]}/{station}.{codec}'if codec!='hls'else f'http://127.0.0.1:{env["SLICE_HTTP_PORT"]}/hls/{station}/aac.m3u8'
    name=station+'-'+codec;listeners[name]=Listener(name,url,cache,run,env)
  check('both_stations_decode_mp3_ogg_aac_aac_hls',wait(lambda:all(heard(name)for name in listeners),50),{name:len(x.events)for name,x in listeners.items()})
  if os.environ.get('M10_REPRO_INITIAL_START')=='1':
   native('start','--station',str(f['dynamic']['station_id']));state=subprocess.run([env['PHP_CLI_BINARY'],root/'tests/NativeLifecycle/ops.php',vendor,run,str(f['dynamic']['station_id']),'has-started'],env=env,cwd=root,capture_output=True,text=True)
   check('demonstrated_initial_cli_start_does_not_activate_station_metadata',state.returncode==0 and json.loads(state.stdout)['has_started']is False)
   return
  if os.environ.get('M10_REPRO_RETIRED_ROLE')=='1':
   subprocess.run([env['PHP_CLI_BINARY'],root/'tests/NativeLifecycle/ops.php',vendor,run,str(f['a']['station_id']),'disable-backend-role'],env=env,cwd=root,check=True,capture_output=True)
   response=api('a','restart');state=native('status')['components']['station_'+str(f['a']['station_id'])+'_backend']
   check('demonstrated_disabled_backend_role_leaves_old_engine_running',response[0]==200 and state['phase']=='alive'and state['desired']=='running',{'http':response[0],'state':state})
   return
  if os.environ.get('M10_REPRO_FRONTEND')=='1':
   path=Path(f['a']['config_dir'])/'icecast.xml';before=hashlib.sha256(path.read_bytes()).hexdigest()
   subprocess.run([env['PHP_CLI_BINARY'],root/'tests/NativeLifecycle/ops.php',vendor,run,str(f['a']['station_id']),'invalid-frontend'],env=env,cwd=root,check=True,capture_output=True)
   response=api('a','frontend/restart');after=hashlib.sha256(path.read_bytes()).hexdigest()
   front_status=native('status')['components']['station_'+str(f['a']['station_id'])+'_frontend']
   check('demonstrated_invalid_frontend_disrupts_working_configuration',before!=after and front_status['generation']!=first['components']['station_'+str(f['a']['station_id'])+'_frontend']['generation'],{'http':response[0],'working_config_replaced':before!=after,'frontend_state':front_status})
   return
  check('authenticated_engine_readiness',all(status(s).get('backendReady',status(s).get('backend_ready'))is True for s in ['a','b']))
  for role in ['frontend','backend']:
   path=Path(f['a']['config_dir'])/('icecast.xml'if role=='frontend'else'engine.toml');before_hash=hashlib.sha256(path.read_bytes()).hexdigest()
   before_state=native('status')['components']['station_'+str(f['a']['station_id'])+'_'+role]
   subprocess.run([env['PHP_CLI_BINARY'],root/'tests/NativeLifecycle/ops.php',vendor,run,str(f['a']['station_id']),'invalid-'+role],env=env,cwd=root,check=True,capture_output=True)
   response=api('a',role+'/restart');after_state=native('status')['components']['station_'+str(f['a']['station_id'])+'_'+role]
   check('invalid_'+role+'_configuration_preserves_functioning_service',response[0]>=400 and before_hash==hashlib.sha256(path.read_bytes()).hexdigest()and before_state['generation']==after_state['generation'],{'http':response[0],'phase':after_state['phase']})
   subprocess.run([env['PHP_CLI_BINARY'],root/'tests/NativeLifecycle/ops.php',vendor,run,str(f['a']['station_id']),'restore-'+role],env=env,cwd=root,check=True,capture_output=True)
  before=lifecycle('a')
  with concurrent.futures.ThreadPoolExecutor(4)as pool:starts=list(pool.map(lambda _:api('a','backend/start'),range(8)))
  check('concurrent_authenticated_start_is_idempotent',all(x[0]==200 for x in starts)and lifecycle('a')['generation']==before['generation'])
  shared_before=native('status')['components']['nginx'];denied=request('/api/admin/services/restart/nginx',{},bearer=f['station_admin']);shared_after=native('status')['components']['nginx']
  check('station_operator_cannot_restart_shared_services',denied[0]in[401,403]and shared_before['generation']==shared_after['generation'],{'http':denied[0]})
  denied=request('/api/admin/services/restart/../../bin/sh',{},bearer=f['admin']);check('invalid_shared_service_selector_denied',denied[0]>=400)
  services=request('/api/admin/services',bearer=f['admin']);check('admin_service_diagnostics_without_supervisor',services[0]==200 and any(x['name']=='postgresql'and x['running']and not x['controllable']for x in services[1]),{'http':services[0]})
  before=lifecycle('b');a_before=lifecycle('a');attempt=api('a','backend/start',bearer=f['station_admin'],body={'station_id':f['b']['station_id'],'pid':before['child_pid'],'command':'/bin/sh','executable':'/bin/sh'})
  check('body_identifiers_and_commands_cannot_redirect_station_control',attempt[0]==200 and lifecycle('b')['generation']==before['generation']and lifecycle('a')['generation']==a_before['generation'])
  view=request(f'/api/station/{f['a']['station_id']}/profile',bearer=f['viewer']);services=view[1].get('services',{})
  check('view_only_profile_preserves_sensitive_diagnostics_boundary',view[0]==200 and services.get('backendLifecycle')is None and services.get('frontendLifecycle')is None and services.get('feedback')is None and services.get('playbackReporting')is None)
  denied=api('a','backend/restart',bearer=f['viewer']);check('view_only_user_cannot_restart_station',denied[0]in[401,403]and lifecycle('a')['generation']==a_before['generation'])
  fpm_before=native('status')['components']['php_fpm'];denied=request('/api/admin/services/restart/php-fpm',{},bearer=f['admin']);check('http_runtime_requires_administrator_cli_restart',denied[0]>=400 and native('status')['components']['php_fpm']['generation']==fpm_before['generation'])
  native('start','--station',str(f['dynamic']['station_id']));state=subprocess.run([env['PHP_CLI_BINARY'],root/'tests/NativeLifecycle/ops.php',vendor,run,str(f['dynamic']['station_id']),'has-started'],env=env,cwd=root,capture_output=True,text=True)
  check('administrative_initial_station_activation_persists_metadata',state.returncode==0 and json.loads(state.stdout)['has_started']is True)
  dynamic=Listener('dynamic-mp3',f'http://127.0.0.1:{f['dynamic']['ice_port']}/dynamic.mp3',cache,run,env)
  try:
   check('dynamically_started_station_decodes_its_own_audio',wait(lambda:any(e.get('frequency')==330 for e in dynamic.events),30))
   import urllib.request
   proxy_path='/listen/native_dynamic/dynamic.mp3'
   with urllib.request.urlopen(f'http://127.0.0.1:{env['SLICE_HTTP_PORT']}'+proxy_path,timeout=3)as response:proxied=response.status==200 and len(response.read(512))>0
   check('dynamic_station_generated_proxy_route_is_active',proxied)
   at=time.time();deleted=request(f'/api/admin/station/{f['dynamic']['station_id']}',bearer=f['admin'],method='DELETE')
   state=native('status')['components'];ids=['station_'+str(f['dynamic']['station_id'])+'_'+role for role in ['backend','frontend']]
   check('application_deletion_stops_all_registered_station_roles',deleted[0]==200 and all(state[id]['phase']=='stopped'and not state[id]['processes']for id in ids),{'http':deleted[0]})
   deleted_route=request(proxy_path)
   if os.environ.get('M10_REPRO_DELETE_ROUTE')=='1':
    check('demonstrated_deleted_station_proxy_remains_active',deleted_route[0]==502,{'http':deleted_route[0]})
    return
   check('station_deletion_removes_active_proxy_configuration',deleted_route[0]==404,{'http':deleted_route[0]})
   check('existing_stations_continue_through_dynamic_deletion',wait(lambda:all(heard(s+'-'+c,at+1)for s in ['a','b']for c in['mp3','ogg','aac','hls']),15))
  finally:dynamic.close()
  from port_conflict import exercise as qualify_port_conflict
  qualify_port_conflict(root,cache,run,env,native,check,wait,heard)
  before=lifecycle('b');denied=api('b','backend/stop',bearer='invalid');check('invalid_bearer_denied_without_process_mutation',denied[0]in[401,403]and lifecycle('b')['generation']==before['generation'],{'http':denied[0]})
  if 'station_admin' in f:
   denied=api('b','backend/stop',bearer=f['station_admin']);check('cross_station_control_denied_without_mutation',denied[0]in[401,403]and lifecycle('b')['generation']==before['generation'],{'http':denied[0]})
  at=time.time();stopped=api('a','backend/stop');check('application_station_a_stops',stopped[0]==200 and lifecycle('a')['phase']=='stopped',{'http':stopped[0]})
  native('start')
  time.sleep(2);check('intentional_stop_does_not_resurrect',lifecycle('a')['phase']=='stopped')
  check('station_b_remains_audible_when_a_stops',wait(lambda:all(heard('b-'+c,at+1)for c in['mp3','ogg','aac','hls']),15))
  started=api('a','backend/start');check('application_station_a_restart_request',started[0]==200,{'http':started[0]});check('station_a_returns_to_own_decoded_audio',wait(lambda:all(heard('a-'+c,time_mark)for c in['mp3','ogg','aac','hls']),35)if(time_mark:=time.time())else False)
  before=lifecycle('a');pid=before['child_pid'];crash_at=time.time();subprocess.run(['/bin/kill','-KILL',str(pid)],check=True)
  check('native_station_crash_recovery_admitted',wait(lambda:(lifecycle('a')['child_pid']not in[None,pid]and lifecycle('a')['attempts']>=2),15),{'terminated_pid':pid,'terminated_at':crash_at,'admission_observed_at':time.time(),'elapsed_seconds':time.time()-crash_at,'state':lifecycle('a')})
  check('station_a_audible_after_crash',wait(lambda:all(heard('a-'+c,crash_at+2)for c in['mp3','ogg','aac','hls']),35),{'terminated_at':crash_at,'decoded_observation_at':time.time(),'elapsed_seconds':time.time()-crash_at,'meaning':'Expected-frequency decoded listener data observed after engine recovery; HLS arrival time is not acoustic elapsed time.'})
  check('station_b_audible_through_a_recovery',all(heard('b-'+c,crash_at)for c in['mp3','ogg','aac','hls']))
  histories=rows('SELECT sh.id,sh.station_id,sh.media_id,sh.playlist_id,sm.storage_location_id FROM song_history sh JOIN station_media sm ON sm.id=sh.media_id ORDER BY sh.id')
  check('persisted_history_attributed_to_station_libraries',all(x['media_id']in{m['media_id']for m in f['a'if x['station_id']==f['a']['station_id']else'b']['media']}for x in histories)and all(any(x['station_id']==f[s]['station_id']for x in histories)for s in['a','b']),histories)
  at=time.time();subprocess.run([env['PHP_CLI_BINARY'],root/'tests/NativeLifecycle/ops.php',vendor,run,str(f['a']['station_id']),'disable-backend-role'],env=env,cwd=root,check=True,capture_output=True)
  response=api('a','restart');state=native('status')['components']['station_'+str(f['a']['station_id'])+'_backend']
  check('disabling_role_stops_previously_registered_engine',response[0]==200 and state['phase']=='stopped'and not state['processes'])
  check('station_b_independent_during_role_configuration_change',wait(lambda:all(heard('b-'+c,at+1)for c in['mp3','ogg','aac','hls']),15))
  subprocess.run([env['PHP_CLI_BINARY'],root/'tests/NativeLifecycle/ops.php',vendor,run,str(f['a']['station_id']),'restore-backend-role'],env=env,cwd=root,check=True,capture_output=True);at=time.time();response=api('a','restart')
  check('restored_role_returns_to_own_audio',response[0]==200 and wait(lambda:all(heard('a-'+c,at+1)for c in['mp3','ogg','aac','hls']),35))
  states=native('status')['components'];check('real_background_workers_running',all(states[name]['phase']=='alive'and states[name]['attempts']==1 for name in ['php_worker','php_nowplaying']),{name:states[name]for name in ['php_worker','php_nowplaying']})
  worker_log=(run/'native-services/php_nowplaying/output.log').read_text();query=subprocess.run([env['PHP_CLI_BINARY'],root/'tests/NativeLifecycle/ops.php',vendor,run,str(f['a']['station_id']),'np-query'],env=env,cwd=root,capture_output=True,text=True);check('nowplaying_worker_postgresql_query_executes',query.returncode==0 and set(json.loads(query.stdout))=={'life_a','life_b'} and 'boolean = integer'not in worker_log,{'query_exit':query.returncode,'log_bytes':len(worker_log)})
  package_data=json.loads((vendor.parent/'composer/installed.json').read_text());installed={x['name']for x in package_data['packages']};check('production_vendor_has_no_supervisor_or_xmlrpc',not installed.intersection({'supervisorphp/supervisor','lstrojny/fxmlrpc'}))
  (run/'native-live-state.json').write_text(json.dumps(native('status'),indent=2)+'\n')
  scheduled=native('schedule');check('native_cron_command_uses_shared_ownership',scheduled.get('desired')=='running'and 'php_scheduler'in native('status')['components'])
  check('periodic_task_has_no_crash_respawn_loop',wait(lambda:native('status')['components']['php_scheduler']['phase']=='owner_exited',40))
  sync_stamp=subprocess.run([env['PHP_CLI_BINARY'],root/'tests/NativeLifecycle/ops.php',vendor,run,str(f['a']['station_id']),'sync-last'],env=env,cwd=root,capture_output=True,text=True);check('real_scheduler_persisted_successful_completion',sync_stamp.returncode==0 and json.loads(sync_stamp.stdout)['sync_last_run']>=start_timestamp)
  from dependency_checks import exercise
  exercise(root,cache,run,env,vendor,f,native,request,rows,listeners,check,wait,heard)
 finally:
  for name,listener in listeners.items():listener.close()
  (run/'native-observations.json').write_text(json.dumps({'report':report,'snapshots':snapshots},indent=2)+'\n')
