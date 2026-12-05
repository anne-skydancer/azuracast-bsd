"""Deterministic protocol fixtures through real middleware and PostgreSQL; not audio evidence."""
import copy,concurrent.futures,json,re,secrets,time,subprocess

def execute(root,cache,run,env,vendor,f,php,request,rows,sql,listeners,restarted,pool,gateway):
 def execute_sql(query):subprocess.run([cache/'runtime/usr/local/bin/psql','-X','--set=ON_ERROR_STOP=1','-d','app_qualification','--username=app_qualification','-c',query],env=env,stdout=subprocess.DEVNULL,check=True)
 report={};c=f['c'];sid=c['station_id'];path=f'/api/internal/{sid}/engine/';now=int(time.time()*1000);nonce=secrets.token_hex(16);instance=f'v1.{now}.{nonce}';sequence=0
 def check(name,value,detail=None):
  report[name]={'passed':bool(value),'detail':detail};print(('PASS ' if value else 'FAIL ')+name,flush=True);(run/'m8-protocol-results.json').write_text(json.dumps(report,indent=2)+'\n')
 def claim(number):
  response=request(path+'nextsong',{'protocol_version':2},c['key'],instance=instance,claim=str(number));assert response[0]==200,response
  return dict(re.findall(r'(media_id|playlist_id|sq_id)="([^"]+)"',response[1]['uri']))
 def event(number,kind='started',seq=None,body=None,position=None):
  nonlocal sequence
  sequence=max(sequence+1,seq or 0);eid=f'v1.{int(time.time()*1000)}.{nonce}.{sequence}';position=(132300 if kind=='completed' else 0) if position is None else position
  payload=dict(body or {},station_id=sid,playback={'version':2,'occurrence_id':instance+':'+str(number),'kind':kind,'source':'autodj','sample_rate':44100,'output_frame':number*200000+position,'position_frames':position,'duration_frames':132300,'cue_in_frames':0,'observed_at_ms':now})
  return eid,payload
 def send(item,inst=instance):return request(path+'feedback',item[1],c['key'],item[0],instance=inst)
 def history(number):return rows(f"SELECT id,engine_playback,engine_started_at,timestamp_end FROM song_history WHERE station_id={sid} AND engine_playback_id='{instance}:{number}'")
 def carrier(item,**extra):
  nonlocal sequence
  sequence+=1
  return f'v1.{int(time.time()*1000)}.{nonce}.{sequence}',dict(station_id=sid,reporting=dict(version=2,original=dict(event_id=item[0],instance=instance,payload=item[1]),terminated=False,start=None,checkpoint=None,loss={},executions=[],**extra))
 b=claim(1);start=event(1,body=b);end=event(1,'completed',body=b);check('completion_before_commencement_ack',send(end)==(200,True));check('unknown_start_is_not_fabricated',history(1)[0]['engine_started_at'] is None)
 check('late_commencement_fills_start_only',send(start)==(200,True) and history(1)[0]['engine_playback']['kind']=='completed' and history(1)[0]['engine_started_at'] is not None)
 snapshot=history(1);check('identical_replay_idempotent',all(x==(200,True) for x in pool.map(send,[end]*8)) and history(1)==snapshot)
 conflict=copy.deepcopy(end);conflict[1]['playback']['position_frames']=1;check('conflicting_identity_rejected_without_mutation',send(conflict)[0]!=200 and history(1)==snapshot)
 late=event(1,'interrupted',body=b,position=44100);check('completed_occurrence_never_reopened',send(late)==(200,True) and history(1)[0]['engine_playback']['kind']=='completed')
 b2=claim(2);r=event(2,body=b2);foreign=copy.deepcopy(r);foreign[1]['station_id']=f['b']['station_id'];check('foreign_station_body_rejected',send(foreign)[0]!=200 and not history(2))
 wrong=copy.deepcopy(r);wrong[1]['media_id']=str(f['b']['media'][0]['media_id']);check('foreign_media_rejected',send(wrong)[0]!=200 and not history(2))
 check('same_millisecond_distinct_occurrences',send(r)==(200,True) and len(history(1))==len(history(2))==1 and history(1)[0]['id']!=history(2)[0]['id'])
 endpoint=event(2,'completed',body=b2);old=copy.deepcopy(r[1]['playback']);checkpoint={k:old[k] for k in ['occurrence_id','position_frames','observed_at_ms','output_frame']};checkpoint['source_active']=True;recovery=carrier(endpoint);recovery[1]['reporting']['checkpoint']=checkpoint
 check('stale_checkpoint_does_not_block_completed_evidence',send(recovery)==(200,True) and history(2)[0]['engine_playback']['kind']=='completed')
 b3=claim(3);open_event=event(3,body=b3);check('open_occurrence_persisted',send(open_event)==(200,True))
 dead=carrier(open_event);dead[1]['reporting']['terminated']=True;dead[1]['reporting']['executions']=[{'instance':instance,'last_durable_sequence':sequence,'unknown_tail':True,'clean':False,'reported':False,'loss':{}}]
 check('terminated_open_position_remains_unknown',send(dead)==(200,True) and history(3)[0]['timestamp_end'] is None and history(3)[0]['engine_playback']['reporting_active'] is False and history(3)[0]['engine_playback']['final_position_known'] is False)
 # An expired transport is refused; the retained observation is accepted in a fresh bounded carrier.
 expired=event(4,body={'artist':'Fixture','title':'expired retained observation'});expired=(f'v1.{now-301000}.{nonce}.{sequence}',expired[1]);expired[1]['playback']['observed_at_ms']=now-301000;check('expired_transport_rejected',send(expired)[0]!=200 and not history(4))
 restored=carrier(expired);check('fresh_reconciliation_preserves_old_observation',send(restored)==(200,True) and history(4)[0]['engine_playback']['reconciled'])
 # Failed statements after the receipt INSERT must roll back BOTH occurrence and receipt.
 execute_sql("CREATE FUNCTION m8_abort_receipt() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN IF current_setting('m8.abort',true) IS NULL THEN RAISE EXCEPTION 'qualification interrupted transaction'; END IF; RETURN NEW; END $$")
 execute_sql('CREATE TRIGGER m8_abort BEFORE INSERT ON engine_feedback_receipt FOR EACH ROW EXECUTE FUNCTION m8_abort_receipt()')
 rollback=event(5,body={'artist':'Fixture','title':'rollback'});answer=send(rollback)
 check('transaction_failure_rolls_back_history_and_receipt',answer[0]!=200 and not history(5) and not rows(f"SELECT event_key FROM engine_feedback_receipt WHERE event_key='{rollback[0]}'"))
 execute_sql('DROP TRIGGER m8_abort ON engine_feedback_receipt');execute_sql('DROP FUNCTION m8_abort_receipt()');check('retry_after_rollback_commits_once',send(rollback)==(200,True) and len(history(5))==1)
 # Age receipts by SQL only in this private fixture; no sleeping or production clock changes.
 execute_sql(f"UPDATE engine_feedback_receipt SET expires_at_ms=0 WHERE station_id={sid}")
 flush=event(6,body={'artist':'Fixture','title':'retirement boundary'});check('receipt_expiration_advances_causal_fence',send(flush)==(200,True))
 old_state=history(5);check('retired_replay_cannot_mutate_history',send(rollback)==(200,True) and history(5)==old_state)
 # More than the execution-note bound must remain explicit rather than silently complete.
 state=rows(f'SELECT engine_reporting FROM station WHERE id={sid}')[0]['engine_reporting'];check('database_feedback_bookkeeping_bounded',len(state['executions'])<=16 and rows(f'SELECT count(*) AS n FROM engine_feedback_receipt WHERE station_id={sid} AND protocol_version=2')[0]['n']<=4096)
 # Deleted queue rows are legitimate after retention; no fabricated track or ownership substitution.
 missing=event(7,body={'sq_id':'2147483647','media_id':str(c['media'][0]['media_id']),'playlist_id':str(c['playlist_id'])} if 'playlist_id' in c else {'sq_id':'2147483647','media_id':str(c['media'][0]['media_id'])});lost=carrier(missing);answer=send(lost)
 check('unrecoverable_reference_has_committed_disposition',answer==(200,True) and not history(7),answer)
 # Importing an accepted M7 occurrence must preserve its already confirmed commencement.
 legacy_body=claim(9);legacy_start=event(9,body=legacy_body);legacy_start[1]['playback']['version']=1;del legacy_start[1]['station_id']
 assert send(legacy_start)==(200,True)
 legacy_end=event(9,'completed',body=legacy_body);legacy_end[1]['playback']['version']=1;del legacy_end[1]['station_id']
 legacy_recovery=carrier(legacy_end);answer=send(legacy_recovery)
 check('m7_import_preserves_confirmed_commencement',answer==(200,True) and history(9)[0]['engine_started_at'] is not None,history(9))
 # Bounded receipt pruning is tested above its production cap, without an expensive wall-clock run.
 execute_sql(f"INSERT INTO engine_feedback_receipt (station_id,event_key,payload_hash,acknowledged_at,expires_at_ms,protocol_version) SELECT {sid},'v1.{now}.{nonce}.'||(100000+n)::text,repeat('0',64),clock_timestamp(),{now+300000},2 FROM generate_series(1,4200) n")
 cap=event(8,body={'artist':'Fixture','title':'receipt cap'});answer=send(cap)
 check('production_receipt_cap_enforced_transactionally',answer==(200,True) and rows(f'SELECT count(*) AS n FROM engine_feedback_receipt WHERE station_id={sid} AND protocol_version=2')[0]['n']<=4096)
 # An old nonce has a high retired-through fence; a legitimate next boot carries previous-execution proof.
 newnonce=secrets.token_hex(16);newinstance=f'v1.{now-1000}.{newnonce}'
 claim_reply=request(path+'nextsong',{'protocol_version':2,'previous_instance':instance},c['key'],instance=newinstance,claim='1')
 check('clock_rollback_restart_uses_explicit_previous_execution',claim_reply[0]==200,claim_reply)
 old_claim=request(path+'nextsong',{'protocol_version':2},c['key'],instance=instance,claim='99')
 check('retired_execution_cannot_reclaim_station',old_claim[0]!=200)
 # An interruption is not resumed merely by a later metadata observation.
 newbody=dict(re.findall(r'(media_id|playlist_id|sq_id)="([^"]+)"',claim_reply[1]['uri']))
 def fresh(seq,kind,position):
  payload=dict(newbody,station_id=sid,playback={'version':2,'occurrence_id':newinstance+':1','kind':kind,'source':'autodj','sample_rate':44100,'output_frame':position,'position_frames':position,'duration_frames':132300,'cue_in_frames':0,'observed_at_ms':now})
  return request(path+'feedback',payload,c['key'],f'v1.{int(time.time()*1000)}.{newnonce}.{seq}',instance=newinstance)
 assert fresh(1,'started',0)==(200,True);assert fresh(2,'interrupted',44100)==(200,True);assert fresh(3,'metadata',44100)==(200,True)
 interrupted=rows(f"SELECT engine_playback FROM song_history WHERE station_id={sid} AND engine_playback_id='{newinstance}:1'")
 check('metadata_does_not_resume_interrupted_audio',interrupted[0]['engine_playback']['kind']=='interrupted' and not interrupted[0]['engine_playback']['reporting_active'])
 assert fresh(4,'resumed',44100)==(200,True)
 resumed=rows(f"SELECT engine_playback FROM song_history WHERE station_id={sid} AND engine_playback_id='{newinstance}:1'")
 check('emitted_resume_explicitly_reopens_interrupted_occurrence',resumed[0]['engine_playback']['kind']=='resumed' and resumed[0]['engine_playback']['reporting_active'])
 if not all(x['passed'] for x in report.values()):raise AssertionError([k for k,v in report.items() if not v['passed']])
