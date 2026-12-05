"""Independent read-only residue audit. Never signals a process or emits argv/environment."""
import hashlib,json,os,subprocess

def audit(run):
 generations=set();known=[]
 def collect(value):
  if isinstance(value,dict):
   if 'generation'in value:generations.add(value['generation'])
   if isinstance(value.get('processes'),list):known.extend(value['processes'])
   for item in value.values():collect(item)
  elif isinstance(value,list):
   for item in value:collect(item)
 for name in ['native-cli.jsonl','http-events.jsonl']:
  path=run/name
  if not path.exists():continue
  for line in path.read_text().splitlines():
   entry=json.loads(line)
   if name=='native-cli.jsonl':
    if entry['exit']==0:
     try:collect(json.loads(entry['stdout']))
     except ValueError:pass
   else:collect(entry.get('response'))
 def command(args):
  p=subprocess.run(args,capture_output=True,text=True,timeout=3)
  try:return json.loads(p.stdout)
  except ValueError:return{}
 data=command(['/bin/ps','--libxo','json','-U',str(os.getuid()),'-o','pid,ppid,uid,jid,pgid,sid,lstart,state,comm']);surviving=[];tagged=[];supervisors=[];unavailable=0
 for row in data.get('process-information',{}).get('process',[]):
  if str(row.get('state','')).startswith('Z'):continue
  pid=int(row['pid']);fields={'pid':pid,'uid':int(row['uid']),'jail':int(row['jail-id']),'group':int(row['process-group']),'session':int(row['sid']),'started':row['start-time']}
  if any(all(record.get(k)==v for k,v in fields.items())for record in known):surviving.append(fields)
  env=command(['/usr/bin/procstat','--libxo','json','-e',str(pid)]).get('procstat',{}).get('environment',{}).get(str(pid),{}).get('environment')
  if isinstance(env,list):
   for value in env:
    if value.startswith('AZURACAST_LAUNCH_ID=')and hashlib.sha256(value.partition('=')[2].encode()).hexdigest()in generations:tagged.append(fields)
  else:unavailable+=1
  if 'python'in row['command']or 'supervisor'in row['command']:
   args=command(['/usr/bin/procstat','--libxo','json','-c',str(pid)]).get('procstat',{}).get('arguments',{}).get(str(pid),{}).get('arguments',[])
   if not isinstance(args,list):args=[]
   if any(str(arg).endswith('/supervisord')or str(arg)=='supervisor.supervisord'for arg in args):supervisors.append({'pid':pid,'name':row['command']})
 result={'surviving_known_native_members':surviving,'surviving_native_launch_markers':tagged,'supervisor_processes':supervisors,'unavailable_environment_vectors':unavailable,'scope':'Same-UID metadata and private launch associations only. Unrelated processes were neither signalled nor classified as application residue.'}
 (run/'independent-cleanup-audit.json').write_text(json.dumps(result,indent=2)+'\n')
 if surviving or tagged or supervisors:raise RuntimeError('Native residue or an active Supervisor was independently observed')
 return result
