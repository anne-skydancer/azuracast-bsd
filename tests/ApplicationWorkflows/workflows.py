"""Real middleware, requests, storage and concurrent scheduler qualification."""
import concurrent.futures,json,os,shutil,subprocess,time
from pathlib import Path

def exercise(root,cache,run,env,vendor,f,request,rows,sql):
 runtime=cache/'runtime/usr/local';expect_defects=env['WORKFLOW_EXPECT_DEFECTS']=='1';report={};failures=[]
 def check(name,condition,detail=None):
  report[name]={'passed':bool(condition),'detail':detail}
  if not condition:failures.append(name)
 def op(action,*args):
  p=subprocess.run([cache/'bin/php',root/'tests/ApplicationWorkflows/ops.php',vendor,run,action,*map(str,args)],env=env,cwd=root,capture_output=True,text=True)
  if p.returncode:raise RuntimeError(p.stdout+p.stderr)
  return json.loads(p.stdout)
 def overlap(lock,operations):
  gate=subprocess.Popen([runtime/'bin/psql','-X','-A','-t','-d','app_qualification','--username=app_qualification'],env=env,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,bufsize=1)
  gate.stdin.write("BEGIN; "+lock+"; SELECT 'READY';\n");gate.stdin.flush()
  while 'READY' not in gate.stdout.readline():
   if gate.poll() is not None:raise RuntimeError('Gate failed')
  with concurrent.futures.ThreadPoolExecutor(2) as pool:
   futures=[pool.submit(fn) for fn in operations]
   waiting=[]
   for _ in range(60):
    waiting=rows("SELECT wait_event_type,query FROM pg_stat_activity WHERE usename='app_qualification' AND wait_event_type='Lock'")
    if len(waiting)>=2:break
    time.sleep(.04)
   gate.stdin.write('COMMIT;\n\\q\n');gate.stdin.flush();gate.communicate(timeout=10)
   results=[x.result() for x in futures]
  return results,waiting
 main,probe,foreign,shared,rules,manual=[f[k] for k in ['slice','probe','foreign','shared','rules','manual']]
 admin,operator=f['api']['admin'],f['api']['operator']
 uri=lambda station,media:f'/api/station/{station["station_id"]}/request/{media["unique_id"]}'
 response=request(f'/api/station/{main["station_id"]}/requests')
 check('postgres_request_list',response[0]==200,response)
 # Overlap two actual anonymous requests behind a native parent-row lock.
 began=time.monotonic();target=probe['media'][-1]
 pair,waiting=overlap(f'SELECT id FROM station WHERE id={probe["station_id"]} FOR UPDATE',[lambda:request(uri(probe,target),{}),lambda:request(uri(probe,target),{})])
 count=len(rows(f'SELECT id FROM station_requests WHERE station_id={probe["station_id"]} AND track_id={target["media_id"]}'))
 check('concurrent_submission',sorted(x[0] for x in pair)==[200,400] and count==1,{'responses':pair,'rows':count,'blocked':waiting})
 response=request(uri(rules,rules['media'][0]),{})
 check('cross_station_ip_cooldown',response[0]==400 and len(rows(f'SELECT id FROM station_requests WHERE station_id={rules["station_id"]}'))==0,response)
 response=request(uri(shared,foreign['media'][-1]),{},bearer=admin)
 check('station_local_request_eligibility',response[0]==400,response)
 response=request(uri(main,foreign['media'][1]),{},bearer=admin)
 check('foreign_media_request',response[0]==404,response)
 # Real negative middleware and positive scoped API-key cases.
 acl={
  'anonymous_storage':request('/api/admin/storage_locations'),
  'operator_storage':request('/api/admin/storage_locations',bearer=operator),
  'operator_own_media':request(f'/api/station/{main["station_id"]}/files',bearer=operator),
  'operator_foreign_media':request(f'/api/station/{foreign["station_id"]}/files',bearer=operator),
  'anonymous_foreign_playlist':request(f'/api/station/{foreign["station_id"]}/playlist/{foreign["playlist_id"]}',{'name':'unauthorized'},method='PUT'),
  'operator_foreign_playlist_id':request(f'/api/station/{main["station_id"]}/playlist/{foreign["playlist_id"]}',{'name':'unauthorized'},bearer=operator,method='PUT'),
 }
 for name,value in acl.items():check(name,value[0]==200 if name=='operator_own_media' else value[0] in [401,403,404],value)
 # A station-scoped URL must not authorize foreign playlist IDs inside an edit body.
 memberships=rows('SELECT id,playlist_id,media_id,weight FROM station_playlist_media ORDER BY id')
 response=request(f'/api/station/{main["station_id"]}/file/{main["media"][0]["media_id"]}',{'playlists':[main['playlist_id'],foreign['playlist_id']]},bearer=operator,method='PUT')
 check('foreign_playlist_assignment',response[0] in [400,403,404] and rows('SELECT id,playlist_id,media_id,weight FROM station_playlist_media ORDER BY id')==memberships,response)
 response=request(f'/api/internal/{probe["station_id"]}/engine/feedback',{'media_id':str(probe['media'][1]['media_id']),'request_id':'999999'},probe['key'],'unbound-request-identifier')
 check('unbound_request_feedback',response[0]==400,response)
 # DJ authorization uses actual adapter authentication and real persisted schedules.
 for name,expected in [('allowed',True),('blocked',False),('inactive',False),('foreign',False)]:
  response=request(f'/api/internal/{main["station_id"]}/engine/auth',{'user':name,'password':f['dj_password']},main['key'])
  check('dj_'+name,response[0]==200 and response[1].get('allow') is expected,response)
 response=request(f'/api/internal/{main["station_id"]}/engine/auth',{'user':'allowed','password':'wrong'},main['key'])
 check('dj_bad_password',response[0]==200 and response[1].get('allow') is False,response)
 # Actual global storage administration, then local and explicitly shared adapter resolution.
 directory=run/'configured-local';directory.mkdir()
 old=Path(foreign['media'][0]['path']).parent
 for file in old.iterdir():
  if file.is_file():shutil.copyfile(file,directory/file.name)
 location=request('/api/admin/storage_locations',{'type':'station_media','adapter':'local','path':str(run/'unused-local')},bearer=admin)
 check('storage_create_admin',location[0]==200,location)
 paths=op('paths');storage_id=paths['foreign']['storage_id']
 update=request(f'/api/admin/storage_location/{storage_id}',{'path':str(directory)},bearer=admin,method='PUT')
 paths_after=op('paths')
 check('configured_shared_storage',update[0]==200 and paths_after['shared']['path']==paths_after['foreign']['path'] and paths_after['slice']['path']!=paths_after['foreign']['path'] and str(directory) in paths_after['foreign']['path'],{'update':update,'paths':paths_after})
 for name in ['foreign','shared']:
  response=request(f'/api/internal/{f[name]["station_id"]}/engine/cp',{'uri':'Native - Tone 440.wav'},f[name]['key'])
  check('copy_'+name,response[0]==200 and response[1].get('uri')==str(directory/'Native - Tone 440.wav'),response)
 response=request(f'/api/internal/{main["station_id"]}/engine/cp',{'uri':'../../foreign/media/Native - Tone 440.wav'},main['key'])
 check('copy_traversal',response[0]==400,response)
 own_shared=op('sharing');response=request(f'/api/station/{shared["station_id"]}/request/{own_shared["shared_media"]}',{},bearer=admin)
 check('explicit_shared_request',response[0]==200,response)
 # Eligibility changes must be re-evaluated, including direct IDs and cached catalog views.
 response=request(uri(rules,f['future']['media']),{},bearer=admin)
 check('future_request_rejected',response[0]==400,response)
 before=request(f'/api/station/{rules["station_id"]}/requests');op('future-active')
 after=request(f'/api/station/{rules["station_id"]}/requests');op('future-inactive')
 check('schedule_catalog_refresh',before[0]==after[0]==200 and f['future']['media']['unique_id'] not in json.dumps(before[1]) and f['future']['media']['unique_id'] in json.dumps(after[1]),{'before':before,'after':after})
 # Concurrent real queue builders must consume one request once.
 response=request(uri(rules,rules['media'][0]),{},bearer=admin);check('builder_request_submitted',response[0]==200,response)
 rid=rows(f'SELECT id FROM station_requests WHERE station_id={rules["station_id"]} ORDER BY id')[-1]['id']
 pair,waiting=overlap(f'SELECT id FROM station_requests WHERE id={rid} FOR UPDATE',[lambda:op('build',rules['station_id']),lambda:op('build',rules['station_id'])])
 q=rows(f'SELECT id,request_id FROM station_queue WHERE station_id={rules["station_id"]} ORDER BY id')
 check('concurrent_request_consumption',sum(x['request_id']==rid for x in q)==1,{'queues':q,'blocked':waiting})
 # Listener submission and existing operator priority path; no manual queue insertion.
 response=request(uri(manual,manual['media'][0]),{},bearer=admin);check('normal_delayed_request',response[0]==200,response)
 response=request(f'/api/station/{manual["station_id"]}/files/batch',{'do':'queue','files':[Path(manual['media'][1]['path']).name]},bearer=admin,method='PUT')
 check('operator_priority_request',response[0]==200,response)
 policy=op('request-policy')
 check('priority_and_delay',policy['priority_selected']==policy['urgent_id'] and not policy['delay_lower'] and policy['delay_upper'] and policy['playlist_suppresses_request'],policy)
 check('rejected_request_no_mutation',policy['rejected_event_selected']==0 and policy['rejected_event_queue_delta']==0 and not policy['rejected_event_marked_queued'],policy)
 check('pending_request_lookup',policy.get('pending_lookup')==policy['normal_id'],policy)
 if not expect_defects:
  accepted=op('accept-request')
  bad=request(f'/api/internal/{manual["station_id"]}/engine/feedback',dict(accepted,request_id=rid),manual['key'],'foreign-request-identifier')
  check('foreign_request_feedback',bad[0]==400,bad)
  good=request(f'/api/internal/{manual["station_id"]}/engine/feedback',accepted,manual['key'],'valid-request-identifier')
  check('valid_request_feedback',good==(200,True),good)

 check('recent_track_cooldown',op('recent')['recent'])
 matrix=json.loads((run/'matrix-results.json').read_text());mismatch=[x for x in matrix['checks'] if not x['passed']]
 check('calendar_rotation_matrix',not mismatch,mismatch)
 (run/'workflow-results.json').write_text(json.dumps(report,indent=2)+'\n')
 if expect_defects:
  expected={'postgres_request_list','concurrent_submission','station_local_request_eligibility','concurrent_request_consumption','rejected_request_no_mutation','pending_request_lookup','calendar_rotation_matrix'}
  assert expected<=set(failures),failures
  print('REPRODUCED workflow defects: '+str(failures),flush=True)
  return
 assert not failures,failures
 # Preserve the real anonymous cooldown, then demonstrate admission after it expires.
 remaining=float(sql("SELECT COALESCE(GREATEST(0,EXTRACT(EPOCH FROM(MAX(timestamp)+INTERVAL '15 seconds'-clock_timestamp()))),0) FROM station_requests"))+.3
 if remaining>0:time.sleep(remaining)
 requested=next(m for m in main['media'] if m['frequency']==880)
 response=request(uri(main,requested),{})
 check('anonymous_after_cooldown',response[0]==200,response)
 assert response[0]==200,response
 (run/'request-submitted.json').write_text(json.dumps(rows(f'SELECT id,station_id,track_id,timestamp,played_at,skip_delay FROM station_requests WHERE station_id={main["station_id"]}'),indent=2))
 op('prepare')
 (run/'workflow-results.json').write_text(json.dumps(report,indent=2)+'\n')
 print('PASS workflow middleware, request concurrency, DJ schedules and configured/shared storage',flush=True)
