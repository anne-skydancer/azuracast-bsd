"""Isolated actual middleware and PostgreSQL handoff/retention probes; no audio claims."""
import concurrent.futures,json,re,secrets,subprocess,time

def exercise(cache,run,env,f,php,request,rows,check):
 c=f['c'];sid=c['station_id'];path=f'/api/internal/{sid}/engine/';now=lambda:int(time.time()*1000)
 def claim(identity=None,number=None):return request(path+'nextsong',{},c['key'],instance=identity,claim=number)
 def payload(response):return dict(re.findall(r'(media_id|playlist_id|sq_id|request_id)="([^"]+)"',response[1]['uri']))
 def event(identity,number,issued=None):return f'v1.{issued or now()}.{identity.split(".")[-1]}.{number}'
 def feedback(body,eid,identity):return request(path+'feedback',body,c['key'],eid,instance=identity)
 def state():return rows(f'SELECT id,current_song_id,engine_instance FROM station WHERE id={sid}')
 def overlap(lock,operations):
  gate=subprocess.Popen([cache/'runtime/usr/local/bin/psql','-X','-A','-t','-d','app_qualification','--username=app_qualification'],env=env,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,bufsize=1)
  gate.stdin.write('BEGIN; '+lock+"; SELECT 'READY';\n");gate.stdin.flush()
  while 'READY' not in gate.stdout.readline():
   if gate.poll() is not None:raise RuntimeError('Private PostgreSQL gate failed')
  with concurrent.futures.ThreadPoolExecutor(2) as pool:
   futures=[pool.submit(fn) for fn in operations];waiting=[]
   for _ in range(60):
    waiting=rows("SELECT wait_event_type,query FROM pg_stat_activity WHERE usename='app_qualification' AND wait_event_type='Lock'")
    if len(waiting)>=2:break
    time.sleep(.04)
   gate.stdin.write('COMMIT;\n\\q\n');gate.stdin.flush();gate.communicate(timeout=10);answers=[x.result() for x in futures]
  return answers,waiting
 # Compatibility receipts are finite once a versioned boot takes ownership.
 legacy_claim=claim();legacy_body=payload(legacy_claim);legacy_event='legacy-retained-probe'
 check('legacy_receipt_created_before_upgrade',feedback(legacy_body,legacy_event,None)==(200,True))
 identity=f'v1.{now()}.{secrets.token_hex(16)}';lock=f'SELECT id FROM station WHERE id={sid} FOR UPDATE'
 pair,waiting=overlap(lock,[lambda:claim(identity,'1'),lambda:claim(identity,'1')]);ids=[payload(x)['sq_id'] for x in pair]
 check('concurrent_identical_claim_is_idempotent',len(waiting)>=2 and len(set(ids))==1,{'responses':pair,'waiting':waiting})
 first=payload(pair[0]);q=rows(f"SELECT id,timestamp_cued,engine_claim_key FROM station_queue WHERE id={int(first['sq_id'])}");again=claim(identity,'1')
 check('repeated_claim_does_not_mutate_cue',again==pair[0] and q==rows(f"SELECT id,timestamp_cued,engine_claim_key FROM station_queue WHERE id={int(first['sq_id'])}"))
 pair,waiting=overlap(lock,[lambda:claim(identity,'2'),lambda:claim(identity,'3')]);others=[payload(x) for x in pair]
 check('concurrent_distinct_claims_are_distinct',len(waiting)>=2 and len({x['sq_id'] for x in others})==2,{'responses':pair,'waiting':waiting})
 eid=event(identity,1);valid=feedback(first,eid,identity);before=state();count=rows(f'SELECT COUNT(*) AS count FROM song_history WHERE station_id={sid}')
 check('versioned_feedback_commits_and_acknowledges',valid==(200,True),valid)
 check('versioned_feedback_replay_is_idempotent',feedback(first,eid,identity)==(200,True) and state()==before and rows(f'SELECT COUNT(*) AS count FROM song_history WHERE station_id={sid}')==count)
 bad=feedback(dict(first,title='changed'),eid,identity);check('conflicting_feedback_identity_rejected',bad[0]==400,bad)
 duplicate=feedback(first,event(identity,2),identity);check('different_identity_cannot_repeat_queue_history',duplicate[0]==400 and rows(f'SELECT COUNT(*) AS count FROM song_history WHERE station_id={sid}')==count,duplicate)
 # Delayed historical feedback must not replace a more recent current song.
 old_q=others[0];cued=rows(f"SELECT floor(extract(epoch FROM timestamp_cued)*1000)::bigint AS issued FROM station_queue WHERE id={int(old_q['sq_id'])}")[0]['issued'];late=feedback(old_q,event(identity,3,cued),identity)
 check('late_feedback_is_historical_without_rewind',late==(200,True) and state()[0]['current_song_id']==before[0]['current_song_id'],late)
 count=rows(f'SELECT COUNT(*) AS count FROM song_history WHERE station_id={sid}');before=state()
 for label,issued in [('expired',now()-300001),('future',now()+31000)]:
  answer=feedback(others[1],event(identity,4,issued),identity);check('feedback_'+label+'_rejected',answer[0]==400 and rows(f'SELECT COUNT(*) AS count FROM song_history WHERE station_id={sid}')==count and state()==before,answer)
 foreign=rows(f"SELECT id,media_id,playlist_id FROM station_queue WHERE station_id={f['b']['station_id']} ORDER BY id LIMIT 1")[0];answer=feedback({'sq_id':str(foreign['id']),'media_id':str(foreign['media_id']),'playlist_id':str(foreign['playlist_id'])},event(identity,5),identity)
 check('foreign_queue_and_media_rejected',answer[0]==400 and rows(f'SELECT COUNT(*) AS count FROM song_history WHERE station_id={sid}')==count,answer)
 answer=request(path+'nextsong',{},f['b']['key'],instance=identity,claim='4');check('foreign_station_key_rejected',answer[0]==400,answer)
 answer=feedback(others[1],'unversioned-new-probe',identity);check('legacy_receipt_growth_fenced_after_upgrade',answer[0]==400,answer)
 check('existing_legacy_receipt_still_acknowledges',feedback(legacy_body,legacy_event,None)==(200,True))
 # Reproduce real concurrent submissions and actual scheduler consumption, with no queue insertions.
 target=c['media'][0];uri=f'/api/station/{sid}/request/{target["unique_id"]}'
 pair,waiting=overlap(lock,[lambda:request(uri,{},bearer=f['admin']),lambda:request(uri,{},bearer=f['admin'])])
 pending=rows(f'SELECT id FROM station_requests WHERE station_id={sid}');check('concurrent_request_admission_remains_unique',sorted(x[0] for x in pair)==[200,400] and len(pending)==1 and len(waiting)>=2,{'responses':pair,'waiting':waiting,'pending':pending})
 php('clear','c');pair,waiting=overlap(lock,[lambda:php('build','c'),lambda:php('build','c')]);linked=rows(f"SELECT id,request_id FROM station_queue WHERE station_id={sid} AND request_id={pending[0]['id']}")
 check('concurrent_scheduler_request_consumption_remains_unique',len(linked)==1 and len(waiting)>=2,{'linked':linked,'waiting':waiting})
 metadata={'station_id':sid,'instance':identity,'event_id':eid,'body':first,'legacy_event':legacy_event,'legacy_body':legacy_body,'history_count':len(rows(f'SELECT id FROM song_history WHERE station_id={sid}')),'created_at':time.time()}
 (run/'retention-probe.json').write_text(json.dumps(metadata,indent=2)+'\n');return metadata

def expiration(probe,php,request,rows,f,check):
 sid=probe['station_id'];path=f'/api/internal/{sid}/engine/feedback';php('cleanup','c')
 old=rows(f"SELECT event_key FROM engine_feedback_receipt WHERE station_id={sid} AND event_key='{probe['event_id']}'")
 check('expired_receipt_is_pruned',not old,old)
 before=rows(f'SELECT id FROM song_history WHERE station_id={sid}')
 response=request(path,probe['body'],f['c']['key'],probe['event_id'],instance=probe['instance'])
 check('expired_replay_cannot_recreate_history',response[0]==400 and rows(f'SELECT id FROM song_history WHERE station_id={sid}')==before,response)
 fresh=f'v1.{int(time.time()*1000)}.{probe["instance"].split(".")[-1]}.9999';response=request(path,probe['body'],f['c']['key'],fresh,instance=probe['instance'])
 check('queue_identity_survives_receipt_expiration',response[0]==400 and rows(f'SELECT id FROM song_history WHERE station_id={sid}')==before,response)
 cutoff=php('advance-cutoff','c');response=request(path,probe['body'],f['c']['key'],fresh,instance=probe['instance'])
 check('persistent_watermark_prevents_clock_rollback_resurrection',response[0]==400 and rows(f'SELECT id FROM song_history WHERE station_id={sid}')==before,{'response':response,'watermark':cutoff})
 check('legacy_receipt_is_not_arbitrarily_expired',request(path,probe['legacy_body'],f['c']['key'],probe['legacy_event'])==(200,True))
