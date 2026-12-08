"""Private native proxy integration against the actual restored application; no privileged operations."""
from pathlib import Path
import array,ast,hashlib,http.client,json,os,re,signal,socket,ssl,subprocess,tempfile,threading,time
BASE=Path('/home/anne/.cache/azuracast-qualification/application')
ROOT=Path('/repos/azuracast-bsd')
WORK=Path(tempfile.mkdtemp(prefix='public-proxy-complete.',dir=BASE/'milestone11'))
os.chmod(WORK,0o700)
NGINX=BASE/'runtime/usr/local/sbin/nginx'
FFMPEG=Path('/home/anne/.cache/azuracast-qualification/broadcast/bin/ffmpeg')
ENV=dict(os.environ,LD_LIBRARY_PATH=str(BASE/'runtime/usr/local/lib')+':'+str(BASE/'runtime/usr/local/lib/compat'))
with socket.socket() as sock:sock.bind(('127.0.0.1',0));TLS_PORT=sock.getsockname()[1]
with socket.socket() as sock:sock.bind(('127.0.0.1',0));HTTP_PORT=sock.getsockname()[1]
subprocess.run(['/usr/bin/openssl','req','-x509','-newkey','rsa:2048','-nodes','-days','1','-subj','/CN=private-proxy-fixture',
 '-addext','subjectAltName=DNS:radioskydancer.skydancerfamily.net,DNS:radio.skydancerfamily.net,DNS:skydancerfamily.net',
 '-addext','basicConstraints=critical,CA:FALSE','-addext','extendedKeyUsage=serverAuth',
 '-keyout',str(WORK/'fixture.key'),'-out',str(WORK/'fixture.crt')],check=True,capture_output=True)
(WORK/'fixture.key').chmod(0o600)
src=ROOT/'build/operations/public-radio'
radio=(src/'radio-public.conf').read_text()
radio=re.sub(r'^\s*listen \[::\]:(?:80|443)(?: ssl)?;\n','\n',radio,flags=re.M)
radio=radio.replace('listen 80;',f'listen 127.0.0.1:{HTTP_PORT};').replace('listen 443 ssl;',f'listen 127.0.0.1:{TLS_PORT} ssl;')
radio=radio.replace('/storage/tls/origin.crt',str(WORK/'fixture.crt')).replace('/storage/tls/origin.key',str(WORK/'fixture.key'))
radio=radio.replace('/usr/local/etc/nginx/radio-cloudflare-realip.conf',str(src/'radio-cloudflare-realip.conf'))
radio=radio.replace('/usr/local/etc/nginx/azuracast-origin.pem',str(src/'azuracast-origin.pem'))
(WORK/'radio.conf').write_text(radio)
prefix=f'''daemon off;
worker_processes 1;
error_log {WORK}/error.log notice;
pid {WORK}/nginx.pid;
events {{worker_connections 128;}}
http {{
access_log off;
'''+''.join(f'{name}_temp_path {WORK}/{name};\n' for name in ['client_body','proxy','fastcgi','uwsgi','scgi'])+f'''
server {{
listen 127.0.0.1:{TLS_PORT} ssl;
server_name skydancerfamily.net;
ssl_certificate {WORK}/fixture.crt;
ssl_certificate_key {WORK}/fixture.key;
default_type text/html;
location / {{return 404 '<html>old portal</html>';}}
}}
'''
configuration=WORK/'nginx.conf'
configuration.write_text(prefix+'}\n')
tree=ast.parse((ROOT/'build/operations/public-radio/host-template.py.in').read_text())
defs=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in ['request_https','wait_origin_api','hls_names']]
assert len(defs)==3
namespace=dict(hashlib=hashlib,http=http,json=json,ssl=ssl,socket=socket,time=time,re=re)
exec(compile(ast.Module(body=defs,type_ignores=[]),'actual-proxy-control-functions','exec'),namespace)
request=namespace['request_https'];wait_origin=namespace['wait_origin_api'];hls_names=namespace['hls_names']
def get(host,path,maximum=1048576):
 return request(host,path,'127.0.0.1',WORK/'fixture.crt',maximum,port=TLS_PORT)
def decode(label,arguments,data=None):
 result=subprocess.run([str(FFMPEG),'-hide_banner','-nostdin','-v','error',*arguments,'-t','8','-vn','-ac','1','-ar','8000','-f','s16le','pipe:1'],input=data,capture_output=True,timeout=25)
 samples=array.array('h');samples.frombytes(result.stdout);peak=max(map(abs,samples),default=0)
 evidence={'exit':result.returncode,'pcm_bytes':len(result.stdout),'audio_seconds':len(samples)/8000,'peak':peak,'sha256':hashlib.sha256(result.stdout).hexdigest(),'stderr':result.stderr.decode(errors='replace')[-2000:]}
 report['audio'][label]=evidence
 assert result.returncode==0 and len(result.stdout)>=128000 and peak>=32,evidence
report={'work':str(WORK),'uid':os.getuid(),'scope':'Owned unprivileged native nginx and generated fixture TLS; ACTUAL restored application and live media; no production mutation or substituted application callbacks',
 'audio':{},'http_checks':{},'production_package_qualification':False}
p=None;resumer=None
try:
 with (WORK/'launcher.log').open('w') as log:
  p=subprocess.Popen([str(NGINX),'-e',str(WORK/'error.log'),'-p',str(WORK)+'/', '-c',str(configuration)],env=ENV,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
 for _ in range(50):
  if (WORK/'nginx.pid').exists():break
  if p.poll() is not None:raise RuntimeError('Private nginx failed; inspect private fixture log')
  time.sleep(.05)
 assert int((WORK/'nginx.pid').read_text())==p.pid
 code,_,body=get('radioskydancer.skydancerfamily.net','/api/nowplaying/radio_skydancer')
 assert code==404
 os.kill(p.pid,signal.SIGSTOP)
 configuration.write_text(prefix+f'include {WORK}/radio.conf;\n}}\n')
 subprocess.run([str(NGINX),'-e',str(WORK/'error.log'),'-p',str(WORK)+'/', '-c',str(configuration),'-t'],check=True,capture_output=True,env=ENV)
 os.kill(p.pid,signal.SIGHUP)
 code,_,body=get('radioskydancer.skydancerfamily.net','/api/nowplaying/radio_skydancer')
 try:json.loads(body)
 except json.JSONDecodeError:report['original_failure_reproduced']={'http':code,'json_decode_error':True}
 else:raise AssertionError('The old route must reproduce the observed non-JSON response')
 resumer=threading.Timer(.5,lambda:os.kill(p.pid,signal.SIGCONT));resumer.start()
 value,observations=wait_origin('radioskydancer.skydancerfamily.net','/api/nowplaying/radio_skydancer','127.0.0.1',WORK/'fixture.crt',timeout=10,
  requester=lambda host,path,peer,trust:get(host,path))
 report['reload_readiness']=observations
 assert value is not None and value['station']['id']==1
 assert any(item.get('http')==404 for item in observations) and sum(item.get('station_matches',False) for item in observations)>=2
 checks=[('radio.skydancerfamily.net','/',302),('radio.skydancerfamily.net','/public/radio_skydancer',200)]
 for host in ['radio.skydancerfamily.net','radioskydancer.skydancerfamily.net']:
  checks.extend((host,path,404) for path in ['/admin.html','/status-json.xsl','/listen/radio_skydancer/admin/','/radio/8000/admin/'])
 checks.append(('radio.skydancerfamily.net','/admin/',404))
 for host,path,wanted in checks:
  code,_,body=get(host,path,maximum=1048576)
  report['http_checks'][host+path]=code
  assert code==wanted,(host,path,code,wanted)
 code,headers,mp3=get('radio.skydancerfamily.net','/radio.mp3',maximum=256000)
 assert code==200 and headers.get('content-type','').startswith('audio/mpeg') and headers.get('access-control-allow-origin')=='*'
 decode('mp3',['-f','mp3','-i','pipe:0'],mp3)
 code,_,master=get('radio.skydancerfamily.net','/hls/radio_skydancer/live.m3u8')
 variants=hls_names(master,'m3u8');assert code==200 and variants
 code,_,media=get('radio.skydancerfamily.net','/hls/radio_skydancer/'+variants[0])
 segments=hls_names(media,'ts');assert code==200 and len(segments)>=3
 for segment in segments:
  code,_,data=get('radio.skydancerfamily.net','/hls/radio_skydancer/'+segment,maximum=2*1024*1024)
  assert code==200 and data and data[0]==0x47
  (WORK/segment).write_bytes(data)
 playlist=WORK/'captured-live.m3u8';playlist.write_bytes(media+b'\n#EXT-X-ENDLIST\n')
 decode('hls',['-i',str(playlist)])
 report['station_id']=value['station']['id'];report['observed_history_id']=(value.get('now_playing') or {}).get('sh_id')
 report['passed']=True
finally:
 if p is not None and p.poll() is None:
  os.kill(p.pid,signal.SIGCONT)
  if resumer is not None:resumer.join(timeout=2)
  os.kill(p.pid,signal.SIGQUIT)
  try:p.wait(timeout=8)
  except subprocess.TimeoutExpired:os.killpg(p.pid,signal.SIGTERM);p.wait(timeout=5)
 report['fixture_stopped']=p is None or p.poll() is not None
 (WORK/'result.json').write_text(json.dumps(report,indent=2)+'\n')
 print(json.dumps(report,indent=2))
