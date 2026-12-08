from pathlib import Path
import tempfile,subprocess,os,socket,time,json
b=Path('/home/anne/.cache/azuracast-qualification/application');w=Path(tempfile.mkdtemp(prefix='certificate-import.',dir=b/'milestone11'));(w/'acme').mkdir(mode=0o700)
for name,host in [('old','fixture.example.test'),('new','fixture.example.test'),('third','fixture.example.test'),('wrong','wrong.example.test')]:
 subprocess.run(['/usr/bin/openssl','req','-x509','-newkey','rsa:2048','-nodes','-subj','/CN='+host,'-addext','subjectAltName=DNS:'+host,'-addext','basicConstraints=critical,CA:FALSE','-addext','extendedKeyUsage=serverAuth','-days','1','-keyout',str(w/(name+'.key')),'-out',str(w/(name+'.crt'))],check=True,capture_output=True)
 (w/(name+'.key')).chmod(0o600)
for suffix in ['crt','key']:(w/'acme'/('ssl.'+suffix)).write_bytes((w/('old.'+suffix)).read_bytes());(w/'acme'/('ssl.'+suffix)).chmod(0o600)
(w/'acme/ssl_combined.pem').write_bytes((w/'old.crt').read_bytes()+(w/'old.key').read_bytes());(w/'acme/ssl_combined.pem').chmod(0o600)
with socket.socket()as s:s.bind(('127.0.0.1',0));port=s.getsockname()[1]
nginx=b/'runtime/usr/local/sbin/nginx';env=dict(os.environ,LD_LIBRARY_PATH=str(b/'runtime/usr/local/lib')+':'+str(b/'runtime/usr/local/lib/compat'))
(w/'nginx.conf').write_text('daemon off;\nerror_log '+str(w/'error.log')+';\npid '+str(w/'nginx.pid')+';\nevents {}\nhttp { access_log off;\n'+''.join(k+'_temp_path '+str(w/k)+';\n'for k in ['client_body','proxy','fastcgi','uwsgi','scgi'])+'server { listen 127.0.0.1:'+str(port)+' ssl; ssl_certificate '+str(w/'acme/ssl.crt')+'; ssl_certificate_key '+str(w/'acme/ssl.key')+'; location / {return 200 "fixture";} } }\n')
with(w/'nginx-launch.log').open('w')as log:
 p=subprocess.Popen([str(nginx),'-e',str(w/'error.log'),'-p',str(w)+'/', '-c',str(w/'nginx.conf')],env=env,stdout=log,stderr=subprocess.STDOUT)
 try:
  for i in range(50):
   if(w/'nginx.pid').exists():break
   if p.poll()is not None:raise RuntimeError('Fixture nginx exited')
   time.sleep(.1)
  command=[str(b/'milestone6/profile/bin/php'),'/repos/azuracast-bsd/tests/NativeDistribution/certificate_import.php',str(b/'milestone10/production-vendor/autoload.php'),str(w),str(port),str(nginx)]
  result=subprocess.run(command,env=env,capture_output=True,text=True,timeout=60)
  (w/'results.txt').write_text(result.stdout+result.stderr)
  print(json.dumps({'work':str(w),'exit':result.returncode,'results':result.stdout+result.stderr,'command':command,'scope':'unprivileged own nginx fixture and generated certificates; no existing services or data changed'}))
 finally:
  p.terminate()
  try:p.wait(timeout=5)
  except subprocess.TimeoutExpired:p.kill();p.wait()
raise SystemExit(result.returncode)

