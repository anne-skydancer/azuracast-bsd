"""Focused read-only lifecycle resource observations, never a sustained stability claim."""
import json,os,subprocess,time

def observe(run,label,status):
 known={p['pid'] for s in status['components'].values() for p in s.get('processes',[])}
 ps=subprocess.run(['/bin/ps','--libxo','json','-U',str(os.getuid()),'-o','pid,ppid,uid,jid,pgid,sid,lstart,state,comm,pcpu,rss,time'],capture_output=True,text=True,timeout=3)
 data=json.loads(ps.stdout).get('process-information',{}).get('process',[]);result=[]
 for row in data:
  if int(row['pid'])not in known:continue
  fd=subprocess.run(['/usr/bin/procstat','--libxo','json','-f',str(row['pid'])],capture_output=True,text=True,timeout=3)
  try:
   entries=json.loads(fd.stdout).get('procstat',{}).get('files',{}).get(str(row['pid']),{})
   files=entries.get('files',[])if isinstance(entries,dict)else[]
   count=len(files)
   numeric=sum(isinstance(entry.get('fd'),int)or str(entry.get('fd','')).isdigit()for entry in files)
  except ValueError:count=None;numeric=None
  result.append({'process':row,'open_descriptor_entries':count,'numeric_open_descriptors':numeric})
 with(run/'resource-observations.jsonl').open('a')as log:log.write(json.dumps({'time':time.time(),'label':label,'native_process_count':len(known),'observed_count':len(result),'processes':result})+'\n')
