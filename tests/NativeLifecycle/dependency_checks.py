"""Private dependency interruption, database-independent native shutdown and resumption."""
import json,signal,subprocess,time
from pathlib import Path

def exercise(root,cache,run,env,vendor,f,native,request,rows,listeners,check,wait,heard):
 runtime=cache/'runtime/usr/local';restarted=[];logs=[]
 def command(args):return subprocess.run(args,env=env,cwd=root,capture_output=True,text=True,timeout=15)
 def probe(name):
  p=command([env['PHP_CLI_BINARY'],root/'backend/bin/azuractl','probe','-s',name,'--json']);return p.returncode==0
 def restore():
  log=(run/'postgres-recovery.log').open('ab');logs.append(log)
  pg=subprocess.Popen([runtime/'bin/postgres','-D',run/'database','-k',env['SLICE_SOCKET_DIR'],'-p',env['POSTGRES_PORT'],'-c','listen_addresses=','-c','timezone=UTC','-c','unix_socket_permissions=0700'],env=env,stdout=log,stderr=subprocess.STDOUT);restarted.append(pg)
  log=(run/'valkey-recovery.log').open('ab');logs.append(log)
  cache_process=subprocess.Popen([runtime/'bin/valkey-server','--bind','127.0.0.1','--port',env['REDIS_PORT'],'--save','','--appendonly','no','--dir',run],env=env,stdout=log,stderr=subprocess.STDOUT);restarted.append(cache_process)
  check('private_postgresql_valkey_restore_authenticated',wait(lambda:probe('postgresql')and probe('valkey'),15))
 try:
  old_ids={x['id']for x in rows('SELECT id FROM song_history')};at=time.time()
  stopped=command([runtime/'bin/pg_ctl','-D',run/'database','-m','fast','-w','stop']);check('private_postgresql_interrupted',stopped.returncode==0)
  stopped=command([runtime/'bin/valkey-cli','-p',env['REDIS_PORT'],'SHUTDOWN','NOSAVE']);check('private_valkey_interrupted',stopped.returncode==0)
  check('dependency_authentication_probes_fail',not probe('postgresql')and not probe('valkey'))
  check('prepared_audio_observed_during_dependency_loss',wait(lambda:heard('a-mp3',at)and heard('b-mp3',at),10))
  began=time.monotonic();state=native('stop');elapsed=time.monotonic()-began
  check('native_shutdown_without_database_or_cache',all(s['phase']in['stopped','unregistered']and not s['processes']for s in state.values()),{'seconds':elapsed,'states':state})
  state=native('stop');check('repeated_shutdown_without_dependencies_is_safe',all(s['phase']in['stopped','unregistered']for s in state.values()))
  pending={}
  for name in ['a','b']:
   path=Path(f[name]['config_dir']).parent/'temp/feedback/reporting-v2.json';data=json.loads(path.read_text());pending[name]=len(data['pending'])
  (run/'feedback-at-dependency-shutdown.json').write_text(json.dumps(pending,indent=2)+'\n')
  restore();at=time.time();result=native('start');check('application_resumes_after_dependency_restoration',result['dependencies']=={'postgresql':True,'valkey':True})
  check('all_codecs_audible_after_application_restart',wait(lambda:all(heard(name,at+1)for name in listeners),50))
  check('database_history_preserved_after_restart',old_ids.issubset({x['id']for x in rows('SELECT id FROM song_history')}))
  check('feedback_replayed_after_process_restart',wait(lambda:all(not json.loads((Path(f[name]['config_dir']).parent/'temp/feedback/reporting-v2.json').read_text())['pending']for name in ['a','b']),15))
 finally:
  # Drain the restarted integrated stack while the private dependencies are still available.
  try:
   if restarted:native('stop')
  finally:
   for process in reversed(restarted):
    if process.poll()is None:
     process.send_signal(signal.SIGINT if process.args[0].name=='postgres'else signal.SIGTERM)
     try:process.wait(timeout=15)
     except subprocess.TimeoutExpired:process.kill();process.wait()
   for log in logs:log.close()
