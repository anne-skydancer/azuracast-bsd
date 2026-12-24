"""Owned disposable CA fixture plus read-only checks of published native CRLs."""
import hashlib
import importlib.util
import json
from pathlib import Path
import socket
import ssl
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main():
    here = Path(__file__).resolve().parent
    workflow = load('certificate_workflow_test', here / 'batch.py')
    correction = load('certificate_correction_test', here / 'correct_certificate_name.py')
    result = {'source_sha256': {name: hashlib.sha256((here/name).read_bytes()).hexdigest()
              for name in ('batch.py', 'correct_certificate_name.py')}, 'privileged_operation': False}
    with tempfile.TemporaryDirectory(prefix='radio-certificate-fixture.') as directory:
        work = Path(directory)
        def run(*arguments):
            return subprocess.run(['/usr/bin/openssl', *map(str, arguments)], check=True,
                                  capture_output=True, timeout=20).stdout
        run('req', '-new', '-x509', '-newkey', 'rsa:2048', '-nodes', '-days', '1',
            '-subj', '/CN=Disposable radio profile fixture CA', '-keyout', work/'ca.key',
            '-out', work/'ca.pem', '-addext', 'basicConstraints=critical,CA:true',
            '-addext', 'keyUsage=critical,keyCertSign,cRLSign', '-addext', 'subjectKeyIdentifier=hash')
        run('genpkey', '-algorithm', 'RSA', '-pkeyopt', 'rsa_keygen_bits:2048', '-out', work/'server.key')
        run('req', '-new', '-sha384', '-key', work/'server.key', '-out', work/'server.csr',
            '-subj', workflow.CERTIFICATE_SUBJECT)
        (work/'index').write_text('')
        (work/'serial').write_text('1000\n')
        (work/'newcerts').mkdir()
        (work/'ca.cnf').write_text('[ca]\ndefault_ca=fixture\n[fixture]\n'
            f'database={work}/index\nserial={work}/serial\nnew_certs_dir={work}/newcerts\n'
            f'certificate={work}/ca.pem\nprivate_key={work}/ca.key\n'
            'default_md=sha384\npolicy=names\n[names]\ncountryName=optional\norganizationName=optional\ncommonName=supplied\n')
        (work/'extensions.cnf').write_text(workflow.CERTIFICATE_PROFILE)
        run('ca', '-batch', '-config', work/'ca.cnf', '-extfile', work/'extensions.cnf',
            '-extensions', 'server_cert', '-days', '1', '-md', 'sha384', '-notext',
            '-in', work/'server.csr', '-out', work/'leaf.pem')
        subject = run('x509', '-in', work/'leaf.pem', '-noout', '-subject', '-nameopt', 'RFC2253').decode()
        assert 'CN=radio.skydancerfamily.net' in subject.split('=', 1)[1].strip().split(',')
        extensions = run('x509', '-in', work/'leaf.pem', '-noout', '-ext',
                         'subjectAltName,crlDistributionPoints,authorityInfoAccess').decode()
        assert 'DNS:radio.skydancerfamily.net, DNS:entanglementsradio.skydancerfamily.net' in extensions
        assert 'URI:http://pki.skydancerfamily.net/infrastructure.crl' in extensions
        assert 'CA Issuers - URI:http://pki.skydancerfamily.net/infrastructure.crt' in extensions
        assert run('x509', '-in', work/'leaf.pem', '-noout', '-pubkey') == run('pkey', '-in', work/'server.key', '-pubout')
        for name in workflow.STATIONS:
            run('verify', '-x509_strict', '-purpose', 'sslserver', '-verify_hostname', name,
                '-CAfile', work/'ca.pem', work/'leaf.pem')
        result['fixture'] = {'subject': subject.strip(), 'extensions': extensions,
                             'both_hostname_verifications': True, 'same_server_key': True}
        job = workflow.Job.__new__(workflow.Job)
        job.work = work
        job.secrets = []
        result['published_revocation'] = correction.published_revocation(job, workflow)
        root = (work/'root-issuer.pem').read_text()
        context = ssl.create_default_context(cadata=root)
        with socket.create_connection(('10.8.0.80', 443), timeout=8) as raw:
            with context.wrap_socket(raw, server_hostname='radioskydancer.skydancerfamily.net') as connection:
                certificate = connection.getpeercert(binary_form=True)
        (work/'existing-dashboard.pem').write_text(ssl.DER_cert_to_PEM_cert(certificate))
        checked = run('verify', '-x509_strict', '-purpose', 'sslserver',
            '-verify_hostname', 'radioskydancer.skydancerfamily.net', '-CAfile', work/'root-issuer.pem',
            '-untrusted', work/'infrastructure-issuer.pem', '-CRLfile', work/'published-crls.pem',
            '-crl_check_all', work/'existing-dashboard.pem')
        result['existing_chain_full_revocation_check'] = checked.decode().endswith(': OK\n')
        assert result['existing_chain_full_revocation_check']
    result['passed'] = True
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
