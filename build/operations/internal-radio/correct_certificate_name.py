"""Correct the station certificate name and PKI extensions with the existing CA/key."""
import hashlib
import http.client
import importlib.util
import json
import os
from pathlib import Path
import stat
import sys
import time
import ssl

OLD_LEAF = "d3834365368767be6114ebfd51085e8808f240be3560d044e9439ab016869a37"
EXPECTED_CONFIG = "1303de65c8612602ac2438d2d3063be45cc9a934277f1d196f1b28a4d2e7ef07"
CORRECT_NAME = "radio.skydancerfamily.net"


def published_revocation(job, workflow):
    """Verify signed, current CRLs over the existing HTTP publication path."""
    checks = {}
    crls = bytearray()
    def fetch(path):
        connection = http.client.HTTPConnection('pki.skydancerfamily.net', timeout=10)
        try:
            connection.request('GET', '/' + path.name, headers={'Connection': 'close'})
            response = connection.getresponse()
            data = response.read(65537)
            assert response.status == 200 and len(data) <= 65536, 'Published PKI object unavailable'
        finally:
            connection.close()
        assert data == path.read_bytes(), 'Published PKI object differs from the native publication file'
        return data
    for ca in ('root', 'infrastructure'):
        path = Path('/storage/pki-public') / (ca + '.crl')
        data = fetch(path)
        issuer_data = fetch(path.parent / (ca + '.crt'))
        output = job.work / (ca + '.crl.pem')
        pem = job.run('decode-' + ca + '-CRL', ['/usr/bin/openssl', 'crl', '-inform', 'DER', '-outform', 'PEM'], data=data)
        output.write_bytes(pem)
        crls.extend(pem)
        certificate = job.work / (ca + '-issuer.pem')
        certificate.write_text(ssl.DER_cert_to_PEM_cert(issuer_data))
        job.run('verify-' + ca + '-CRL-signature', ['/usr/bin/openssl', 'crl', '-in', str(output), '-noout', '-verify', '-CAfile', str(certificate)])
        metadata = job.run('inspect-' + ca + '-CRL', ['/usr/bin/openssl', 'crl', '-in', str(output), '-noout', '-issuer', '-lastupdate', '-nextupdate', '-crlnumber']).decode()
        checks[ca] = {'http': 200, 'sha256': hashlib.sha256(data).hexdigest(), 'metadata': metadata,
                      'issuer_http': 200, 'issuer_sha256': hashlib.sha256(issuer_data).hexdigest()}
    (job.work / 'published-crls.pem').write_bytes(crls)
    return checks


def main():
    assert os.geteuid()==0 and os.uname().nodename=="gatekeeper.skydancerfamily.net"
    os.umask(0o077)
    sys.dont_write_bytecode=True
    work=Path(sys.argv[1])
    assert work.parent==Path('/root') and work.name.startswith('radio-cert-name-fix.') and not work.is_symlink()
    spec=importlib.util.spec_from_file_location('certificate_workflow',work/'batch.py')
    workflow=importlib.util.module_from_spec(spec);spec.loader.exec_module(workflow)
    job=workflow.Job.__new__(workflow.Job)
    job.work=work;job.plan=json.loads((work/'plan.json').read_text());job.counter=0;job.secrets=[]
    job.state={'status':'preparing','phase':'initializing','operation':'correct-issued-certificate-name-and-PKI-extensions',
        'job':work.name,'root_evidence':str(work),'source_revision':job.plan['source_revision'],
        'checks':{},'started_utc':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),
        'DNS_changed':False,'certificate_authority_changed':False,'player_changed':False,
        'application_or_media_modified':False,'public_proxy_or_PF_modified':False}
    live=workflow.TLS/'server.fullchain.pem';key=workflow.TLS/'server.key.pem'
    replaced=False
    try:
        job.publish('certificate-name-preflight')
        assert workflow.CERTIFICATE_SUBJECT.endswith('/CN='+CORRECT_NAME)
        assert workflow.sha(workflow.TARGET)==EXPECTED_CONFIG,'Private station config changed; preserve it'
        for path in (live,key):
            st=path.lstat()
            assert stat.S_ISREG(st.st_mode) and st.st_uid==0 and st.st_nlink==1
        old=live.read_bytes();old_key_hash=workflow.sha(key)
        der=job.run('current-leaf',['/usr/bin/openssl','x509','-in',str(live),'-outform','DER'])
        assert hashlib.sha256(der).hexdigest()==OLD_LEAF,'Current certificate differs from the issued one; preserve it'
        certificate_public=job.run('current-certificate-public-key',['/usr/bin/openssl','x509','-in',str(live),'-noout','-pubkey'])
        key_public=job.run('current-key-public',['/usr/bin/openssl','pkey','-in',str(key),'-pubout'])
        assert certificate_public==key_public,'Current certificate/key do not match'
        (work/'previous.fullchain.pem').write_bytes(old)
        fd=os.open('/root/radio-certificate-correct-name.once',os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
        with os.fdopen(fd,'w') as handle:json.dump({'work':str(work),'source_revision':job.plan['source_revision']},handle)
        job.prepare_trust()
        revocation = published_revocation(job, workflow)
        job.certificate(existing_key=key)
        corrected=work/'server.fullchain.pem'
        subject=job.run('verify-exact-common-name',['/usr/bin/openssl','x509','-in',str(corrected),'-noout','-subject','-nameopt','RFC2253']).decode().strip()
        assert 'CN='+CORRECT_NAME in subject.split('=',1)[1].split(','),'Issued common name is not the requested station name'
        new_public=job.run('corrected-public-key',['/usr/bin/openssl','x509','-in',str(corrected),'-noout','-pubkey'])
        assert new_public==key_public,'Reissued certificate changed the server key'
        extensions=job.run('verify-revocation-extensions',['/usr/bin/openssl','x509','-in',str(corrected),'-noout','-ext','crlDistributionPoints,authorityInfoAccess']).decode()
        assert 'URI:http://pki.skydancerfamily.net/infrastructure.crl' in extensions
        assert 'CA Issuers - URI:http://pki.skydancerfamily.net/infrastructure.crt' in extensions
        for name in workflow.STATIONS:
            job.run('verify-published-revocation-'+name,['/usr/bin/openssl','verify','-x509_strict','-purpose','sslserver','-verify_hostname',name,
                '-CAfile',str(work/'root-ca.pem'),'-untrusted',str(work/'infrastructure-issuer.pem'),
                '-CRLfile',str(work/'published-crls.pem'),'-crl_check_all',str(corrected)])
        assert live.read_bytes()==old and workflow.sha(key)==old_key_hash,'Live TLS files changed concurrently; preserve them'
        assert workflow.sha(workflow.TARGET)==EXPECTED_CONFIG,'Private station config changed concurrently; preserve it'
        temp=workflow.TLS/('.name-corrected-'+work.name+'.pem')
        with temp.open('xb') as handle:handle.write(corrected.read_bytes())
        temp.chmod(0o644)
        job.publish('installing-corrected-certificate',status='running')
        os.replace(temp,live);replaced=True
        job.nginx_check('validate-corrected-certificate-config')
        job.run('reload-corrected-certificate',['/usr/sbin/jexec','proxy-in','/usr/sbin/service','nginx','reload'])
        deadline=time.monotonic()+15
        while True:
            try:
                for name in workflow.STATIONS:
                    for peer in (workflow.PRIVATE4, workflow.PRIVATE6):
                        meta,_=job.request(name,'/api/nowplaying/'+workflow.STATIONS[name][1],peer,True)
                        assert meta['certificate_sha256']==job.state['certificate_sha256']
                        assert meta['http']==200
                break
            except Exception:
                if time.monotonic()>=deadline:raise
                time.sleep(.5)
        assert workflow.sha(key)==old_key_hash and workflow.sha(workflow.TARGET)==EXPECTED_CONFIG
        job.state['checks'].update(common_name=CORRECT_NAME,revocation=revocation,revocation_extensions=extensions,
            private_IPv4_IPv6_TLS_and_API=True,key_unchanged=True,nginx_config_unchanged=True)
        job.publish('completed',status='passed',finished_utc=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()))
        print('Certificate corrected for both '+', '.join(workflow.STATIONS)+', with verified revocation URLs. Evidence: '+str(work),flush=True)
        return 0
    except Exception as error:
        recovery=[]
        if replaced:
            try:
                assert live.read_bytes()==(work/'server.fullchain.pem').read_bytes(),'Concurrent TLS change; preserve it'
                temp=workflow.TLS/('.restore-name-fix-'+work.name+'.pem')
                temp.write_bytes((work/'previous.fullchain.pem').read_bytes());temp.chmod(0o644);os.replace(temp,live)
                job.nginx_check('validate-restored-certificate')
                job.run('reload-restored-certificate',['/usr/sbin/jexec','proxy-in','/usr/sbin/service','nginx','reload'])
                recovery.append('Previous certificate restored; server key/config/DNS preserved')
            except Exception as restore_error:recovery.append(job.safe(restore_error))
        job.publish('failed',status='failed',failure=job.safe(error),recovery=recovery)
        print('Certificate-name correction failed: '+job.safe(error),file=sys.stderr,flush=True)
        return 1


if __name__=='__main__':
    raise SystemExit(main())
