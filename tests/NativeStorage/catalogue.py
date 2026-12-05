"""Actual PostgreSQL catalogue/storage tests; constructed filesystem fixtures, no audio claim."""
import json,subprocess
def execute(root,cache,run,env,vendor,f,php,request,rows,sql,listeners,restarted,pool,gateway):
 p=subprocess.run([cache/'bin/php',root/'tests/NativeStorage/catalogue.php',vendor,run],env=env,cwd=root,capture_output=True,text=True)
 (run/'native-storage.txt').write_text(p.stdout+p.stderr);print(p.stdout+p.stderr,flush=True)
 if p.returncode:raise AssertionError('Native storage application checks failed')

 from s3_fixture import Server
 from pathlib import Path
 import os,struct
 with Server(run,run/'media/Native - Tone 770.wav') as server:
  remote_env=dict(env,M9_S3_ENDPOINT='http://127.0.0.1:'+str(server.server.server_port))
  result=subprocess.run([cache/'bin/php',root/'tests/NativeStorage/remote_app.php',vendor,run],env=remote_env,cwd=root,capture_output=True,text=True)
  (run/'remote-app-native.txt').write_text(result.stdout+result.stderr);print(result.stdout+result.stderr,flush=True)
  if result.returncode:raise AssertionError('Actual SDK staging checks failed')
  assert any(e['query'].get('max-keys')==['1'] for e in server.events),'S3 validation did not send MaxKeys=1'
  copies=json.loads((run/'remote-copy.json').read_text());source=Path(copies['complete']['uri']);output=run/'staged-decoded.wav'
  command=[env['ENGINE_BINARY'],'--crossfade-test',str(source),str(source),'--duration','0','--mode','disabled','--output',str(output)]
  decoded=subprocess.run(command,cwd=root,env=env,capture_output=True,text=True);(run/'remote-native-decode.txt').write_text(decoded.stdout+decoded.stderr);assert decoded.returncode==0
  data=output.read_bytes();offset=12;channels=rate=bits=0;frames=0
  while offset+8<len(data):
   kind,size=struct.unpack_from('<4sI',data,offset);body=data[offset+8:offset+8+size]
   if kind==b'fmt ':_,channels,rate,_,_,bits=struct.unpack_from('<HHIIHH',body)
   if kind==b'data':frames=len(body)//(channels*bits//8)
   offset+=8+size+(size&1)
  assert (frames,channels,rate)==(16*44100,2,44100),(frames,channels,rate)
  (run/'remote-decode-results.json').write_text(json.dumps({'passed':True,'frames':frames,'channels':channels,'rate':rate,'command':command,'scope':'staged bytes decoded by native Rust; station broadcasting evidenced separately'},indent=2)+'\n')
  for item in copies['complete'],copies['recovered']:Path(item['uri']).unlink()
  print('PASS native Rust decodes staged S3 bytes with exact frame count',flush=True)

 from pathlib import Path
 stage=Path(f['a']['config_dir']).parent/'temp/.media-staging';stage.mkdir(parents=True,exist_ok=True)
 corrupt=stage/('f'*32+'.ready.mp3');corrupt.symlink_to(run/'media/Native - Tone 770.wav')
 try:
  status,body=request('/api/admin/storage_locations',bearer=f['admin'])
  (run/'diagnostics-response.json').write_text(json.dumps({'status':status,'body':body},indent=2)+'\n')
  assert status==200,'Corrupt staging diagnostic makes administrator storage listing fail: '+str(status)
  assert 'Unexpected staging symbolic link' in json.dumps(body),'Staging failure is hidden from administrator'
  print('PASS actual authenticated storage administration remains available and reports staging failure',flush=True)
 finally:corrupt.unlink()


 p=subprocess.run([cache/'bin/php',root/'tests/NativeStorage/recordings.php',vendor,run],env=env,cwd=root,capture_output=True,text=True)
 (run/'recording-storage-native.txt').write_text(p.stdout+p.stderr);print(p.stdout+p.stderr,flush=True)
 if p.returncode:raise AssertionError('Recording storage capacity checks failed')
