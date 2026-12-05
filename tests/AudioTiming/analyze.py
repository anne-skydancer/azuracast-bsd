"""Correlate generated and decoded listener PCM with persisted native occurrences."""
import array,json,math,sys
from pathlib import Path

def analyze(run):
 f=json.loads((run/'fixture-private.json').read_text());h=json.loads((run/'history.json').read_text());media={m['media_id']:m for m in f['a']['media']};tones=[330,440,550,660];results={};windows={}
 for name in ['pipeline','icecast','hls']:
  a=array.array('f');a.frombytes((run/(name+'.f32')).read_bytes());a=a[::2];stride=4410;observations=[]
  for off in range(0,len(a)-stride,stride):
   x=a[off:off+stride:10];energy=sum(v*v for v in x)/len(x);powers=[]
   for hz in tones:
    w=2*math.pi*hz/4410;co=2*math.cos(w);s0=s1=0.
    for value in x:s=value+co*s0-s1;s1=s0;s0=s
    powers.append((s0*s0+s1*s1-co*s0*s1)/len(x)**2)
   best=max(range(len(tones)),key=powers.__getitem__);observations.append({'frame':off,'frequency':tones[best] if energy>1e-8 and powers[best]>energy*.1 else None,'rms':math.sqrt(energy)})
  windows[name]=observations;results[name]={'frames':len(a),'decoded_seconds':len(a)/44100,'tone_order':[x['frequency'] for i,x in enumerate(observations) if x['frequency'] is not None and (i==0 or x['frequency']!=observations[i-1]['frequency'])]}
 starts=[]
 for row in h:
  e=row['engine_playback'];start=e.get('start',e);freq=media[row['media_id']]['frequency'];n=e['duration_frames'];startframe=start['output_frame']-start['position_frames'];end=e['output_frame']
  starts.append({'history_id':row['id'],'occurrence_id':row['engine_playback_id'],'media_id':row['media_id'],'playlist_id':row['playlist_id'],'frequency':freq,'start_frame':startframe,'end_frame':end,'duration_frames':n,'played_frames':e['position_frames'],'kind':e['kind']})
  inner=[x for x in windows['pipeline'] if startframe+min(22050,n//4)<x['frame']<min(end if e['kind'] in ['completed','interrupted'] else results['pipeline']['frames'],startframe+n)-min(22050,n//4)]
  assert (inner or e['kind']!='completed') and all(x['frequency']==freq for x in inner),(row['id'],freq,inner)
 complete=[x for x in starts if x['kind']=='completed'];assert len(complete)>=2
 assert all(x['end_frame']-x['start_frame']==x['duration_frames'] for x in complete),complete
 mode=f['m7']['mode'];fade=f['m7']['fade'];expected_overlap=0 if mode in ['none','smart'] else (44100 if f['m7'].get('variant')=='cue' else round(fade*44100))
 for old,new in zip(starts,starts[1:]):
  if old['kind']=='completed':assert old['end_frame']-new['start_frame']==expected_overlap,(old,new,expected_overlap)
 for name in ['icecast','hls']:
  order=results[name]['tone_order'];expected=[x['frequency'] for x in starts]
  assert len(order)>=3 and any(order[:3]==expected[i:i+3] for i in range(len(expected)-2)),(name,order,expected)
  changes=[x for i,x in enumerate(windows[name]) if x['frequency'] is not None and (i==0 or x['frequency']!=windows[name][i-1]['frequency'])]
  measured=[];alignment=next(i for i in range(len(expected)-2) if order[:3]==expected[i:i+3])
  for index,(old,new) in enumerate(zip(changes[1:],changes[2:]),start=1):
   if alignment+index>=len(starts):break
   source=starts[alignment+index];assert source['frequency']==old['frequency'];expected=(source['played_frames'] if source['kind']=='interrupted' else source['duration_frames'])/44100-expected_overlap/44100;actual=(new['frame']-old['frame'])/44100;assert abs(actual-expected)<.16,(name,actual,expected);measured.append({'frequency':old['frequency'],'decoded_interval_seconds':actual,'expected_seconds':expected,'tolerance_seconds':.16})
  results[name]['transition_intervals']=measured
 snapshots=json.loads((run/'timeline-snapshots.json').read_text());execution=snapshots[-1]['monotonic']-snapshots[0]['monotonic'];audio=(snapshots[-1]['playback']['output_frames']-snapshots[0]['playback']['output_frames'])/44100
 tolerance=.12+(snapshots[0].get('snapshot_request_seconds',0)+snapshots[-1].get('snapshot_request_seconds',0))/2 if 'snapshot_request_seconds' in snapshots[0] else .35
 assert abs(audio-execution)<tolerance,(audio,execution,tolerance)
 out={'paced_audio_seconds':audio,'observed_monotonic_seconds':execution,'pacing_difference_seconds':audio-execution,'pacing_tolerance_seconds':tolerance,'pacing_observation':'HTTP snapshot midpoint; 100 ms emission quantum plus request bracket and 20 ms scheduling allowance' if 'snapshot_request_seconds' in snapshots[0] else 'Legacy end-of-loop observation; includes application synchronization/query latency','passed':True,'mode':mode,'fade_seconds':fade,'occurrences':starts,'listeners':results,'analysis_window_frames':4410,'onset_resolution_seconds':.1,'note':'PCM-relative intervals; encoder priming and capture offset are not acoustic wall-clock latency.'}
 (run/'audio-correlation.json').write_text(json.dumps(out,indent=2)+'\n');print('PASS decoded pipeline, Icecast MP3 and HLS AAC occurrence correlation',flush=True);return out
if __name__=='__main__':analyze(Path(sys.argv[1]))
