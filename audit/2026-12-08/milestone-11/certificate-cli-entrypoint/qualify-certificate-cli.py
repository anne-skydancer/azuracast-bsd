"""Actual CLI import/rollback with private UID-owned nginx and generated fixture TLS."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import socket
import ssl
import subprocess
import tempfile
import time

os.umask(0o077)
B=Path('/home/anne/.cache/azuracast-qualification/application')
source=B/'milestone11/stereo-package-upgrade-20261208/qualified-app-stage/stage/usr/local/share/azuracast'
W=Path(tempfile.mkdtemp(prefix='certificate-cli-full.',dir=B/'milestone11'))
data=W/'data';data.mkdir(mode=0o700)
acme=data/'acme';acme.mkdir(mode=0o700)
nginx=data/'nginx';nginx.mkdir(mode=0o700)
old=(source/'backend/bin/azuractl').read_text()
needle="    } elseif (in_array($action,['certificate-import','certificate-rollback'],true)) {\n"
assert old.count(needle)==1
fixed=Path('/repos/azuracast-bsd/backend/bin/azuractl').read_text()
assert '\\App\\Environment::setInstance($environment);' in fixed
for name,text in [('old',old),('fixed',fixed)]:
    code=W/name
    (code/'backend/bin').mkdir(parents=True)
    (code/'vendor').symlink_to(source/'vendor',target_is_directory=True)
    (code/'backend/src').symlink_to(source/'backend/src',target_is_directory=True)
    (code/'backend/bin/azuractl').write_text(text)
with socket.socket() as sock:
    sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
php=B/'bin/php'
native_nginx=B/'runtime/usr/local/sbin/nginx'
launcher=B/'milestone10/bin/daemon-launch'
configuration=data/'application.env'
configuration.write_text('\n'.join([
 'LANG=en_US','APPLICATION_ENV=production','AZURACAST_HTTP_PORT=18080',f'AZURACAST_HTTPS_PORT={port}',
 'POSTGRES_PASSWORD=certificate-cli-fixture-secret',
 'AZURACAST_SFTP_PORT=12022','AUTO_ASSIGN_PORT_MIN=8000','AUTO_ASSIGN_PORT_MAX=8499',
 'SERVICE_LIFECYCLE_DRIVER=native',f'PHP_CLI_BINARY={php}',f'NATIVE_DAEMON_LAUNCHER={launcher}',
 f'NATIVE_NGINX_BINARY={native_nginx}',f'NATIVE_NGINX_PREFIX={nginx}/',f'NATIVE_NGINX_CONFIG={nginx}/nginx.conf',
 'NATIVE_CENTRIFUGO_ENABLED=false','NATIVE_SFTPGO_ENABLED=false'])+'\n')
env=dict(os.environ,AZURACAST_DATA_DIR=str(data),AZURACAST_ENV_FILE=str(configuration),
         SERVICE_STATE_DIR=str(data/'native-services'),COMPOSER_VENDOR_DIR=str(source/'vendor'),
         LD_LIBRARY_PATH=str(B/'runtime/usr/local/lib')+':'+str(B/'runtime/usr/local/lib/compat'))
report={'work':str(W),'uid':os.getuid(),'production_vendor':str(source/'vendor'),
        'old_cli_sha256':hashlib.sha256(old.encode()).hexdigest(),'fixed_cli_sha256':hashlib.sha256(fixed.encode()).hexdigest(),
        'scope':'Exact CLI entry point, isolated native-owned nginx and generated fixture TLS; no infrastructure credentials/services', 'commands':[]}
def cli(label,args,which='fixed',expected=0):
    command=[str(php),str(W/which/'backend/bin/azuractl'),*args,'--json']
    result=subprocess.run(command,env=env,capture_output=True,text=True,timeout=25)
    (W/(label+'.stdout.json')).write_text(result.stdout)
    (W/(label+'.stderr.log')).write_text(result.stderr)
    for private in ('certificate-cli-fixture-secret','-----BEGIN PRIVATE KEY-----','-----BEGIN CERTIFICATE-----',str(W)):
        assert private not in result.stdout+result.stderr, label+' leaked private fixture detail'
    try:payload=json.loads(result.stdout)
    except ValueError:payload=None
    report['commands'].append({'label':label,'exit':result.returncode,'expected_exit':expected,'json':payload})
    if result.returncode!=expected:
        raise RuntimeError(label+' unexpected exit; private fixture evidence '+str(W))
    return payload
negative=cli('old-cli-before-input',['certificate-import','--certificate',str(W/'not-created.crt'),'--private-key',str(W/'not-created.key')],which='old',expected=1)
assert not (W/'not-created.crt').exists() and not (W/'not-created.key').exists()
report['old_cli_failure_before_reading_input']=negative
host=socket.gethostname()
for name,hostname in [('old',host),('new',host),('wrong','wrong.fixture.invalid')]:
    subprocess.run(['/usr/bin/openssl','req','-x509','-newkey','rsa:2048','-nodes','-subj','/CN='+hostname,
                    '-addext','subjectAltName=DNS:'+hostname,'-addext','basicConstraints=critical,CA:FALSE',
                    '-addext','extendedKeyUsage=serverAuth','-days','1','-keyout',str(W/(name+'.key')),
                    '-out',str(W/(name+'.crt'))],check=True,capture_output=True,timeout=20)
    (W/(name+'.key')).chmod(0o600)
for suffix in ('crt','key'):
    shutil.copyfile(W/('old.'+suffix),acme/('ssl.'+suffix));(acme/('ssl.'+suffix)).chmod(0o600)
(acme/'ssl_combined.pem').write_bytes((W/'old.crt').read_bytes()+(W/'old.key').read_bytes())
(nginx/'nginx.conf').write_text('error_log '+str(nginx/'error.log')+';\npid '+str(nginx/'nginx.pid')+';\nevents {}\nhttp {access_log off;\n'+
 ''.join(key+'_temp_path '+str(nginx/key)+';\n' for key in ['client_body','proxy','fastcgi','uwsgi','scgi'])+
 'server {listen 127.0.0.1:'+str(port)+' ssl; ssl_certificate '+str(acme/'ssl.crt')+'; ssl_certificate_key '+str(acme/'ssl.key')+';location / {return 200 "fixture";}}}\n')
def fingerprint(name):
    der=subprocess.check_output(['/usr/bin/openssl','x509','-in',str(W/(name+'.crt')),'-outform','DER'])
    return hashlib.sha256(der).hexdigest()
def observed(wanted):
    until=time.monotonic()+6
    while True:
        try:
            context=ssl._create_unverified_context()
            with socket.create_connection(('127.0.0.1',port),timeout=.5) as connection:
                with context.wrap_socket(connection,server_hostname=host) as tls:
                    actual=hashlib.sha256(tls.getpeercert(binary_form=True)).hexdigest()
            if actual==wanted:return actual
        except OSError:pass
        if time.monotonic()>until:raise RuntimeError('Fixture listener fingerprint did not reach expected value')
        time.sleep(.05)
started=False
try:
    started=True
    initial=cli('owned-nginx-start',['start','-s','nginx'])
    old_sha,new_sha=fingerprint('old'),fingerprint('new')
    observed(old_sha)
    before=cli('owned-status-before',['status','-s','nginx'])
    imported=cli('actual-cli-import',['certificate-import','--certificate',str(W/'new.crt'),'--private-key',str(W/'new.key')])
    observed(new_sha)
    after=cli('owned-status-after-import',['status','-s','nginx'])
    for key in ('owner_pid','child_pid','generation','attempts'):
        assert before['nginx'][key] == after['nginx'][key]
    rolled=cli('actual-cli-rollback',['certificate-rollback'])
    observed(old_sha)
    rejected=cli('actual-cli-wrong-san',['certificate-import','--certificate',str(W/'wrong.crt'),'--private-key',str(W/'wrong.key')],expected=1)
    observed(old_sha)
    report.update(passed=True,actual_cli_import_passed=True,actual_cli_rollback_passed=True,
                  wrong_san_rejected_without_leaf_change=True,old_fingerprint=old_sha,new_fingerprint=new_sha,
                  owned_status_before=before,owned_status_after_import=after,nginx_master_identity_preserved=True,
                  fixture_credentials_and_pem_absent_from_cli_output=True)
finally:
    if started:
        try:report['cleanup']=cli('owned-nginx-stop',['stop','-s','nginx'])
        except Exception as error:report['cleanup_error']=str(error)
    (W/'result.json').write_text(json.dumps(report,indent=2)+'\n')
    Path('/home/anne/certificate-cli-full-result.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({'work':str(W),'passed':report.get('passed',False),'fixed_cli_sha256':report['fixed_cli_sha256'],
                 'result':str(W/'result.json')},indent=2))
