"""Focused unprivileged CRL generation, expiry-boundary and cleanup regressions."""
from datetime import datetime, timedelta, timezone
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location('crl_tested', Path(__file__).with_name('gatekeeper_crl.py'))
crl = importlib.util.module_from_spec(spec)
spec.loader.exec_module(crl)


def main():
    results = {'uid': __import__('os').geteuid(), 'tests': []}
    assert results['uid'] != 0
    mail = '''Dec 24 host gk-crl-test[abc][1]: mail to=<recipient@example.net> queued as abc.123
Dec 24 host gk-crl-test[abc.123][1]: remote delivery failed after MAIL FROM: 550 blocked using Spamhaus
Dec 24 host gk-crl-test[abc.123][1]: delivery failed, bouncing as xyz
Dec 24 host gk-crl-test[xyz.456][1]: <root> delivery successful
'''
    assert crl.delivery_status(mail, 'gk-crl-test', 'recipient@example.net') == 'rejected: Spamhaus block'
    successful = mail.splitlines()[0]+'\nDec 24 host gk-crl-test[abc.123][1]: <recipient@example.net> delivery successful\n'
    assert crl.delivery_status(successful, 'gk-crl-test', 'recipient@example.net') == 'accepted by destination mail server'
    assert crl.delivery_status(successful, 'different-tag', 'recipient@example.net') == 'unconfirmed'
    results['tests'].append('Actual SMTP bounce pattern rejected; successful local bounce cannot mask failed recipient delivery')
    crl.validate_addresses('anne', 'root@gatekeeper.skydancerfamily.net')
    crl.validate_addresses('recipient@example.net', 'root@gatekeeper.skydancerfamily.net')
    local = '''Dec 24 host gk-crl-local[abc][1]: mail to=<anne> queued as abc.123
Dec 24 host gk-crl-local[abc.123][1]: <anne> delivery successful
'''
    assert crl.delivery_status(local, 'gk-crl-local', 'anne') == 'delivered to local mailbox'
    for bad in ('-root', 'anne\nBcc: other@example.net', 'crl_fixture_missing_account_92399'):
        try:
            crl.validate_addresses(bad, 'root@gatekeeper.skydancerfamily.net')
            raise AssertionError('Invalid recipient accepted')
        except RuntimeError:
            pass
    results['tests'].append('Existing local BSD recipient accepted; nonexistent accounts and header/option injection rejected')
    if '--mail-only' in sys.argv:
        results['source_sha256'] = hashlib.sha256(Path(__file__).with_name('gatekeeper_crl.py').read_bytes()).hexdigest()
        results['passed'] = True
        print(json.dumps(results, indent=2))
        return
    with tempfile.TemporaryDirectory(prefix='pki-crl-fixture.') as name:
        work = Path(name)
        def openssl(*args):
            return subprocess.run(['/usr/bin/openssl', *map(str, args)], check=True,
                                  capture_output=True, timeout=20).stdout
        openssl('req', '-new', '-x509', '-newkey', 'rsa:2048', '-nodes', '-days', '1',
                '-subj', '/CN=Disposable CRL fixture CA', '-keyout', work/'ca.key', '-out', work/'ca.pem',
                '-addext', 'basicConstraints=critical,CA:true', '-addext', 'keyUsage=critical,keyCertSign,cRLSign')
        (work/'index').write_text('')
        (work/'number').write_text('1000\n')
        root_settings = b'default_crl_days = 365\n'
        (work/'root-config').write_bytes(root_settings)
        text = f'''[ca]
default_ca = local
[local]
database = {work}/index
crlnumber = {work}/number
certificate = {work}/ca.pem
private_key = {work}/ca.key
default_md = sha384
default_crl_days = 30 # preserve comment
x509_extensions = server_cert
[server_cert]
crlDistributionPoints = URI:http://pki.skydancerfamily.net/infrastructure.crl
authorityInfoAccess = caIssuers;URI:http://pki.skydancerfamily.net/infrastructure.crt
'''
        updated, report = crl.config_180(text)
        assert updated == text.replace('default_crl_days = 30 #', 'default_crl_days = 180 #')
        assert report['CRL_address_in_default_server_profile']
        missing, _ = crl.config_180(text.replace('default_crl_days = 30 # preserve comment\n', ''))
        assert missing.count('default_crl_days = 180') == 1
        assert (work/'root-config').read_bytes() == root_settings
        (work/'openssl.cnf').write_text(updated)
        openssl('ca', '-gencrl', '-batch', '-config', work/'openssl.cnf', '-crldays', '180', '-out', work/'new.pem')
        data = openssl('crl', '-in', work/'new.pem', '-outform', 'DER')
        (work/'infrastructure.crl').write_bytes(data)
        info = crl.verify_new_crl(work/'infrastructure.crl', work/'ca.pem')
        assert datetime.fromisoformat(info['nextUpdate'])-datetime.fromisoformat(info['lastUpdate']) == timedelta(days=180)
        results['tests'].append('Native gencrl: exact 180 days; active setting changed; Root settings preserved; signature verified')
        bad = bytearray(data)
        bad[-1] ^= 1
        (work/'bad.der').write_bytes(bad)
        try:
            crl.verify_new_crl(work/'bad.der', work/'ca.pem')
            raise AssertionError('Bad signature accepted')
        except RuntimeError:
            pass
        results['tests'].append('Damaged signature rejected')
        (work/'root.crl').write_bytes(data)
        expiration = datetime.fromisoformat(info['nextUpdate'])
        assert crl.warnings(work, expiration-timedelta(days=30)) == []
        assert len(crl.warnings(work, expiration-timedelta(days=29))) == 2
        assert len(crl.warnings(work, expiration+timedelta(seconds=1))) == 2
        (work/'root.crl').unlink()
        assert any('ERROR' in line for line in crl.warnings(work))
        results['tests'].append('Both CRLs: strict under-30-day boundary, expiration and missing-file warnings')
        crl.atomic(work/'published.der', data, 0o644)
        assert (work/'published.der').read_bytes() == data
        assert (work/'published.der').stat().st_mode & 0o777 == 0o644
        assert not list(work.glob('.published.der.*'))
        results['tests'].append('Atomic DER publication and temporary-file cleanup')
        real_state, real_command = crl.state, crl.command
        observed = {'mounted': 'yes', 'keystatus': 'available'}
        calls = []
        crl.state = lambda: dict(observed)
        def fake_command(*args):
            calls.append(args[1])
            if args[1] == 'unmount':
                observed['mounted'] = 'no'
            elif args[1] == 'unload-key':
                observed['keystatus'] = 'unavailable'
        crl.command = fake_command
        assert crl.close_storage() == {'mounted': 'no', 'keystatus': 'unavailable'}
        assert calls == ['unmount', 'unload-key']
        observed.update(mounted='yes', keystatus='available')
        crl.command = lambda *args: (_ for _ in ()).throw(RuntimeError('simulated unmount failure'))
        try:
            crl.close_storage()
            raise AssertionError('Lock failure concealed')
        except RuntimeError as error:
            assert 'CRITICAL' in str(error)
        crl.state, crl.command = real_state, real_command
        results['tests'].append('Cleanup locks successful sessions and reports an unmount failure explicitly')
        results['generated_CRL_dates'] = info
    results['source_sha256'] = hashlib.sha256(Path(__file__).with_name('gatekeeper_crl.py').read_bytes()).hexdigest()
    results['passed'] = True
    print(json.dumps(results, indent=2))


if __name__ == '__main__':
    main()
