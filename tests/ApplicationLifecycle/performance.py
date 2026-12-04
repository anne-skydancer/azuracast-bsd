"""Bounded two-station endurance observations; production components and observer costs are distinct."""
import collections,hashlib,json,math,os,statistics,subprocess,time
from pathlib import Path

def run(cache,folder,env,f,php,request,rows,tick,listeners,probe,check):
 duration=int(env['LIFECYCLE_DURATION']);began=time.time();finish=began+duration;points=[];submissions=[];expired=False;next_sample=began;next_request=began+30;request_index=0
 runtime=cache/'runtime/usr/local';supervisor=int((folder/'supervisor.pid').read_text());postgres=int((folder/'database/postmaster.pid').read_text().splitlines()[0])
 def redis_info(section):
  raw=subprocess.check_output([runtime/'bin/valkey-cli','-p',env['REDIS_PORT'],'INFO',section],env=env,text=True);return {k:v for line in raw.splitlines() if ':' in line for k,v in [line.split(':',1)]}
 redis_pid=int(redis_info('server')['process_id'])
 def cpu(value):
  fields=value.split(':');total=0.
  for field in fields:total=total*60+float(field)
  return total
 def processes():
  command=['ps','-U',str(os.getuid())]
  for field in ['pid','ppid','pcpu','rss','vsz','nlwp','time','comm']:command+=['-o',field+'=']
  data=[]
  for line in subprocess.check_output(command,text=True).splitlines():
   values=line.split(None,7)
   if len(values)!=8:continue
   pid,ppid,pcpu,rss,vsz,threads,used,name=values
   data.append({'pid':int(pid),'ppid':int(ppid),'pcpu':float(pcpu),'rss_kib':int(rss),'vsz_kib':int(vsz),'threads':int(threads),'cpu_seconds':cpu(used),'name':Path(name).name})
  owned={supervisor,postgres,redis_pid};changed=True
  while changed:
   new={p['pid'] for p in data if p['ppid'] in owned};changed=not new<=owned;owned|=new
  return [p for p in data if p['pid'] in owned]
 def sample():
  data=processes();counts=collections.Counter();text=subprocess.run(['procstat','-f',*map(str,[p['pid'] for p in data])],capture_output=True,text=True)
  for line in text.stdout.splitlines()[1:]:
   v=line.split()
   if len(v)>2 and v[0].isdigit() and v[2].isdigit():counts[int(v[0])]+=1
  for p in data:p['file_descriptors']=counts[p['pid']]
  db=rows("SELECT numbackends,xact_commit,xact_rollback,blks_read,blks_hit,temp_files,deadlocks FROM pg_stat_database WHERE datname=current_database()")
  queues=rows('SELECT station_id,COUNT(*) AS total,COUNT(*) FILTER(WHERE is_played=false) AS unplayed,COUNT(*) FILTER(WHERE is_played=false AND sent_to_autodj=true) AS prepared FROM station_queue GROUP BY station_id ORDER BY station_id')
  receipts=rows('SELECT station_id,COUNT(*) AS count,COUNT(*) FILTER(WHERE expires_at_ms IS NULL) AS legacy FROM engine_feedback_receipt GROUP BY station_id ORDER BY station_id')
  sizes=rows("SELECT pg_total_relation_size('engine_feedback_receipt') AS receipts_bytes,pg_total_relation_size('station_queue') AS queue_bytes")
  record={'time':time.time(),'seconds':time.time()-began,'processes':data,'process_count':len(data),'fd_total':sum(counts.values()),'rss_total_kib':sum(p['rss_kib'] for p in data),'database':db,'queues':queues,'receipts':receipts,'relation_sizes':sizes,'cache_memory':redis_info('memory'),'cache_clients':redis_info('clients'),'cache_stats':redis_info('stats'),'audio':[{'name':l.name,'samples':sum(e['samples'] for e in l.events),'last_arrival':l.events[-1]['time'] if l.events else None,'decoder_restarts':len(l.restarts)} for l in listeners]}
  points.append(record)
  with (folder/'endurance-metrics.jsonl').open('a') as log:log.write(json.dumps(record)+'\n')
 print(f'ENDURANCE beginning {duration}s, two stations, four decoded listeners',flush=True)
 while time.time()<finish:
  tick();now=time.time()
  if now>=next_sample:sample();next_sample=now+5
  if now>=next_request:
   item=f['a']['media'][request_index%len(f['a']['media'])];response=request(f'/api/station/{f["a"]["station_id"]}/request/{item["unique_id"]}',{},bearer=f['admin']);submissions.append({'time':now,'media_id':item['media_id'],'response':response});request_index+=1;next_request=now+60
  if not expired and now-probe['created_at']>310:
   from controls import expiration
   expiration(probe,php,request,rows,f,check);expired=True
  if int(now-began)//60>int((now-began-1)//60):print('ENDURANCE elapsed '+str(int(now-began))+'s',flush=True)
  time.sleep(.7)
 sample();ended=time.time();(folder/'endurance-requests.json').write_text(json.dumps(submissions,indent=2)+'\n')
 check('endurance_selected_duration_completed',ended-began>=duration,{'requested_seconds':duration,'actual_seconds':ended-began})
 check('endurance_receipt_expiration_exercised',expired)
 check('endurance_request_activity',bool(submissions) and all(x['response'][0] in [200,400] for x in submissions) and any(x['response'][0]==200 for x in submissions),submissions)
 check('endurance_database_has_no_deadlocks',all(p['database'][0]['deadlocks']==0 for p in points))
 check('endurance_prepared_queue_bounded',all(q['prepared']<=2 and q['unplayed']<=9 for p in points for q in p['queues'] if q['station_id'] in [f['a']['station_id'],f['b']['station_id']]))
 # 300s / 5s native transition cadence is 60 receipts, plus four slots for jitter.
 check('endurance_versioned_receipt_growth_bounded',all(q['count']<=64 for p in points if p['seconds']>330 for q in p['receipts'] if q['station_id'] in [f['a']['station_id'],f['b']['station_id']]),points[-1]['receipts'])
 audio=[]
 for l in listeners:
  e=[x for x in l.events if began<=x['time']<=ended];gaps=[b['time']-a['time'] for a,b in zip(e,e[1:])];silent=sum(x['samples']/8000 for x in e if x['rms']<100);restarts=[x for x in l.restarts if began<=x['time']<=ended];item={'listener':l.name,'observed_decoded_seconds':sum(x['samples'] for x in e)/8000,'unexpected_silent_seconds':silent,'maximum_arrival_gap_seconds':max(gaps,default=0),'decoder_restarts':restarts};audio.append(item)
  check('endurance_audio_continuity_'+l.name,len(e)>100 and silent==0 and not restarts and item['maximum_arrival_gap_seconds']<(8 if 'hls' in l.name else 5),item)
 # Report memory trends rather than equating a short plateau with a proof of no leaks.
 engines={p['pid'] for pt in points for p in pt['processes'] if 'azuracast-engine' in p['name']};trends=[]
 for pid in engines:
  samples=[(pt['seconds'],p) for pt in points for p in pt['processes'] if p['pid']==pid];early=[p for sec,p in samples if 60<=sec<180];late=[p for sec,p in samples if sec>=duration-180]
  if early and late:trends.append({'pid':pid,'early_rss_median_kib':statistics.median(p['rss_kib'] for p in early),'late_rss_median_kib':statistics.median(p['rss_kib'] for p in late),'rss_growth_kib':statistics.median(p['rss_kib'] for p in late)-statistics.median(p['rss_kib'] for p in early),'early_fd_median':statistics.median(p['file_descriptors'] for p in early),'late_fd_median':statistics.median(p['file_descriptors'] for p in late),'maximum_sampled_pcpu':max(p['pcpu'] for sec,p in samples),'cpu_seconds_delta':samples[-1][1]['cpu_seconds']-samples[0][1]['cpu_seconds']})
 check('endurance_engine_instances_stable',len(engines)==2,sorted(engines));check('endurance_engine_descriptors_stable',bool(trends) and all(x['late_fd_median']<=x['early_fd_median']+4 for x in trends),trends)
 summary={'started':began,'ended':ended,'duration_seconds':ended-began,'requested_duration_seconds':duration,'samples':len(points),'audio':audio,'engine_trends':trends,'stack_rss_min_kib':min(p['rss_total_kib'] for p in points),'stack_rss_max_kib':max(p['rss_total_kib'] for p in points),'stack_fd_min':min(p['fd_total'] for p in points),'stack_fd_max':max(p['fd_total'] for p in points),'stack_process_min':min(p['process_count'] for p in points),'stack_process_max':max(p['process_count'] for p in points),'request_submissions':len(submissions),'scope':'Intermediate functional endurance with short local files, two MP3/HLS stations; not production soak or comparative performance benchmark. Qualifier/listener processes are not included in production component RSS/CPU.'}
 (folder/'endurance-summary.json').write_text(json.dumps(summary,indent=2)+'\n');print('ENDURANCE completed',flush=True)
