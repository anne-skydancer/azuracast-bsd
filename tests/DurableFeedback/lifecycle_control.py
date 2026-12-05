"""V2 extends the accepted M7 source assertions with delivery-only carrier receipts."""
def qualify(rows,station,feedback,receipts,history):
 assert len(history)>=5
 assert all(e['status']==200 and e['response'] is True for e in feedback)
 assert len({e['event_id'] for e in feedback})==len(feedback)==len(receipts)
 assert {e['event_id'] for e in feedback}=={r['event_key'] for r in receipts}
 source=[e for e in feedback if e['request'].get('playback',{}).get('source')=='autodj']
 starts=[e for e in source if e['request']['playback']['kind']=='started']
 assert len(starts)==len(history)
 start_ids={e['event_id'] for e in starts};start_receipts=[r for r in receipts if r['event_key'] in start_ids]
 assert {r['history_id'] for r in start_receipts}=={h['id'] for h in history}
 native=rows(f'SELECT id,engine_playback_id,engine_playback FROM song_history WHERE station_id={station} ORDER BY id')
 for h in native:
  phases=[e['request']['playback'] for e in source if e['request']['playback']['occurrence_id']==h['engine_playback_id']]
  assert phases[0]['kind']=='started' and sum(e['kind']=='started' for e in phases)==1
  assert all(a['output_frame']<=b['output_frame'] and a['position_frames']<=b['position_frames'] for a,b in zip(phases,phases[1:]))
  assert phases[-1]['kind'] in ['completed','interrupted'],phases
  for e in phases:
   assert e['sample_rate']==44100 and e['position_frames']<=e['duration_frames']
   if e['kind']=='completed':assert e['position_frames']==e['duration_frames']
  assert h['engine_playback']['kind']==phases[-1]['kind']
 print('PASS M8 source lifecycle, exact callback/receipt identities and distinct carrier receipts',flush=True)
 return start_receipts
