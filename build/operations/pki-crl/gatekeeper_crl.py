#!/usr/local/bin/python3.12
"""Manual Infrastructure CRL renewal and read-only daily expiry warnings."""
import argparse
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from email.utils import format_datetime, make_msgid
import fcntl
import hashlib
import http.client
import json
import os
from pathlib import Path
import pwd
import re
import signal
import ssl
import stat
import subprocess
import tempfile
import time
import uuid

DATASET = 'gatekeeper/storage/pki'
CA = Path('/storage/pki')
CONF = CA/'infrastructure/openssl.cnf'
PUBLIC = Path('/storage/pki-public')
SETTINGS = Path('/usr/local/etc/gatekeeper-crl-monitor.json')
PROGRAM = Path('/usr/local/sbin/gatekeeper-crl')
DAILY = Path('/usr/local/etc/periodic/daily/480.gatekeeper-crl-expiry')
URL = 'http://pki.skydancerfamily.net/infrastructure.crl'
UTC = timezone.utc


class DeliveryError(RuntimeError):
    def __init__(self, result):
        self.result = result
        super().__init__('Warning delivery not confirmed: '+result['delivery'])


def delivery_status(text, tag, recipient):
    lines = [line for line in text.splitlines() if tag+'[' in line]
    queued = [line.split(' queued as ', 1)[1].strip() for line in lines
              if f'mail to=<{recipient}> queued as ' in line]
    if not queued:
        return 'unconfirmed'
    relevant = [line for line in lines if tag+'['+queued[-1]+']' in line]
    if any('delivery failed' in line for line in relevant):
        return 'rejected: Spamhaus block' if any('Spamhaus' in line for line in relevant) else 'delivery failed'
    if any('delivery successful' in line for line in relevant):
        return 'delivered to local mailbox' if '@' not in recipient else 'accepted by destination mail server'
    return 'unconfirmed'


def validate_addresses(recipient, sender):
    email = r'[A-Za-z0-9.!#$%&\x27*+/=?^_`{|}~-]+@[A-Za-z0-9.-]+'
    if not re.fullmatch(email, sender):
        raise RuntimeError('Invalid notification sender address')
    if re.fullmatch(email, recipient):
        return
    if not re.fullmatch(r'[a-z_][a-z0-9_-]*', recipient):
        raise RuntimeError('Invalid notification recipient')
    try:
        pwd.getpwnam(recipient)
    except KeyError:
        raise RuntimeError('Local notification recipient does not exist') from None


def command(*args, data=None):
    process = subprocess.run(list(map(str, args)), input=data, capture_output=True, timeout=30)
    if process.returncode:
        raise RuntimeError(f'{Path(str(args[0])).name} failed (exit {process.returncode})')
    return process.stdout


def dates(path):
    raw = command('/usr/bin/openssl', 'crl', '-in', path, '-inform', 'DER', '-noout', '-lastupdate', '-nextupdate').decode()
    fields = dict(line.split('=', 1) for line in raw.splitlines())
    return {name: datetime.strptime(fields[name], '%b %d %H:%M:%S %Y %Z').replace(tzinfo=UTC)
            for name in ('lastUpdate', 'nextUpdate')}


def warnings(directory=PUBLIC, now=None):
    now = now or datetime.now(UTC)
    lines = []
    for ca in ('infrastructure', 'root'):
        try:
            info = dates(directory/(ca+'.crl'))
            left = (info['nextUpdate']-now).total_seconds()
            if left < 30*86400:
                lines.append(f'{ca}.crl: {left/86400:.2f} days remaining; nextUpdate {info["nextUpdate"].isoformat()}')
            if info['lastUpdate'] > now+timedelta(minutes=5):
                lines.append(f'{ca}.crl: ERROR: lastUpdate is in the future')
        except Exception as error:
            lines.append(f'{ca}.crl: ERROR: cannot read a valid published CRL ({type(error).__name__})')
    return lines


def send_warning(test=False):
    settings = json.loads(SETTINGS.read_text())
    recipient, sender = settings['recipient'], settings['sender']
    validate_addresses(recipient, sender)
    lines = warnings()
    if not lines and not test:
        return {'warning_sent': False, 'reason': 'Both CRLs have at least 30 days remaining'}
    message = EmailMessage()
    token = make_msgid(domain='gatekeeper.skydancerfamily.net')
    message['From'], message['To'] = sender, recipient
    message['Date'], message['Message-ID'] = format_datetime(datetime.now(UTC)), token
    message['Subject'] = ('TEST: ' if test else 'WARNING: ')+'Gatekeeper CRL expiry'
    body = ['Gatekeeper published-CRL expiry check.', '']
    if test:
        body += ['This is the requested test of the SAME daily warning delivery path.', '']
    body += lines or ['Both published CRLs currently have at least 30 days remaining.']
    for ca in ('infrastructure', 'root'):
        try:
            info = dates(PUBLIC/(ca+'.crl'))
            body.append(f'http://pki.skydancerfamily.net/{ca}.crl — nextUpdate {info["nextUpdate"].isoformat()}')
        except Exception:
            body.append(f'http://pki.skydancerfamily.net/{ca}.crl — unreadable or invalid')
    message.set_content('\n'.join(body)+'\n')
    # Native dma: -D stays in foreground; no SMTP credentials are read by this script.
    tag = 'gk-crl-'+uuid.uuid4().hex[:12]
    log = Path('/var/log/maillog')
    before = log.stat()
    result = subprocess.run(['/usr/libexec/dma', '-D', '-i', '-L', tag, recipient],
                            input=message.as_bytes(), capture_output=True, timeout=90)
    if result.returncode:
        raise RuntimeError(f'Native mail submission failed (exit {result.returncode}); see private maillog')
    deadline = time.monotonic()+3
    while True:
        after = log.stat()
        start = before.st_size if before.st_ino == after.st_ino else max(0, after.st_size-262144)
        with log.open('rb') as handle:
            handle.seek(start)
            text = handle.read(262144).decode(errors='replace')
        delivery = delivery_status(text, tag, recipient)
        if delivery != 'unconfirmed' or time.monotonic() >= deadline:
            break
        time.sleep(.1)
    report = {'warning_sent': delivery in ('accepted by destination mail server', 'delivered to local mailbox'),
              'test': test, 'recipient': recipient, 'message_id': token, 'log_tag': tag,
              'native_mail_exit': result.returncode, 'delivery': delivery, 'inbox_receipt_verified': False}
    if not report['warning_sent']:
        raise DeliveryError(report)
    return report


def sections(text):
    current = None
    values = {}
    for number, line in enumerate(text.splitlines(), 1):
        part = line.split('#', 1)[0].strip()
        if not part:
            continue
        match = re.fullmatch(r'\[\s*([^]]+?)\s*\]', part)
        if match:
            current = match[1]
        elif '=' in part:
            key, value = (s.strip() for s in part.split('=', 1))
            values.setdefault((current, key), []).append((number, value, line))
    return values


def config_180(text):
    """Change only default_crl_days in the configured active Infrastructure CA."""
    parsed = sections(text)
    selector = parsed.get(('ca', 'default_ca'), [])
    if len(selector) != 1:
        raise RuntimeError('Cannot identify the active CA section unambiguously')
    active = selector[0][1].strip('"')
    entries = parsed.get((active, 'default_crl_days'), [])
    if len(entries) > 1:
        raise RuntimeError('Multiple active Infrastructure default_crl_days settings')
    rows = text.splitlines(keepends=True)
    if entries:
        number, _, old = entries[0]
        prefix = old.split('=', 1)[0]+'= 180'
        if '#' in old:
            prefix += ' #'+old.split('#', 1)[1]
        rows[number-1] = prefix+'\n'
    else:
        headers = [i for i, line in enumerate(rows) if re.fullmatch(r'\[\s*'+re.escape(active)+r'\s*\]', line.strip())]
        if len(headers) != 1:
            raise RuntimeError('Cannot find one active CA section for the new default')
        number = headers[0]+2
        rows.insert(number-1, 'default_crl_days = 180\n')
    parsed = sections(''.join(rows))
    profile_entries = parsed.get((active, 'x509_extensions'), [])
    evidence = [{'line': number, 'text': rows[number-1].rstrip()}]
    server_profile = None
    if len(profile_entries) == 1:
        server_profile = profile_entries[0][1].strip('"')
        evidence += [{'line': n, 'text': line} for n, value, line in profile_entries]
        evidence += [{'line': n, 'text': line} for key in ('crlDistributionPoints', 'authorityInfoAccess')
                     for n, value, line in parsed.get((server_profile, key), [])]
    crl_entries = parsed.get((server_profile, 'crlDistributionPoints'), [])
    referenced = [value[1:] for _, value, _ in crl_entries if value.startswith('@')]
    evidence += [{'line': n, 'text': line} for (section, _), entries in parsed.items()
                 if section in referenced for n, value, line in entries]
    return ''.join(rows), {'active_CA_section': active, 'default_server_profile': server_profile,
                          'relevant_lines': evidence,
                          'CRL_address_in_default_server_profile': any(
                              'http://pki.skydancerfamily.net/infrastructure.crl' in item['text'] for item in evidence)}


def atomic(path, data, mode):
    fd, temporary = tempfile.mkstemp(prefix='.'+path.name+'.', dir=path.parent)
    try:
        with os.fdopen(fd, 'wb') as handle:
            handle.write(data)
            handle.flush()
            os.fchmod(handle.fileno(), mode)
            os.fsync(handle.fileno())
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def state():
    output = command('/sbin/zfs', 'get', '-H', '-o', 'property,value', 'mounted,keystatus', DATASET).decode()
    return dict(row.split('\t', 1) for row in output.splitlines())


def close_storage():
    failures = []
    try:
        if state()['mounted'] == 'yes':
            command('/sbin/zfs', 'unmount', DATASET)
    except Exception:
        failures.append('PKI unmount failed')
    try:
        if state()['mounted'] == 'no' and state()['keystatus'] == 'available':
            command('/sbin/zfs', 'unload-key', DATASET)
    except Exception:
        failures.append('PKI key unload failed')
    final = state()
    if failures or final != {'mounted': 'no', 'keystatus': 'unavailable'}:
        raise RuntimeError('CRITICAL: PKI storage could not be fully locked: '+str(final))
    return final


def audit_jobs():
    paths = [Path('/etc/crontab'), Path('/etc/daily.local'), Path('/etc/weekly.local'), Path('/etc/monthly.local')]
    for base in ('/var/cron/tabs', '/etc/cron.d', '/usr/local/etc/cron.d', '/etc/periodic', '/usr/local/etc/periodic'):
        directory = Path(base)
        if directory.exists():
            paths.extend(p for p in directory.rglob('*') if p.is_file())
    matches, checked = [], []
    pending = list(sorted(set(paths)))
    while pending and len(checked) < 400:
        path = pending.pop(0)
        if str(path) in checked:
            continue
        if not path.is_file() or path.stat().st_size > 512*1024:
            continue
        text = path.read_text(errors='replace')
        if '\x00' in text:
            continue
        checked.append(str(path))
        for number, line in enumerate(text.splitlines(), 1):
            if line.strip().startswith('#'):
                continue
            terms = re.findall(r'gencrl|infrastructure\.crl|root\.crl|(?:renew|refresh)[-\w]*crl|pki', line, re.I)
            if terms:
                # Never export arbitrary cron arguments, which might contain credentials.
                matches.append({'file': str(path), 'line': number, 'terms': terms})
            # Inspect referenced local job scripts too; export no command/secret text.
            for name in re.findall(r'/(?:usr/local/(?:sbin|bin|libexec)|root|etc)/[A-Za-z0-9_./-]+', line):
                target = Path(name)
                if target.is_file() and str(target) not in checked:
                    with target.open('rb') as handle:
                        is_script = handle.read(2) == b'#!'
                    if is_script or target.suffix in ('.sh', '.py', '.pl'):
                        pending.append(target)
    return {'checked_schedule_files': checked, 'CRL_related_entries_before_install': matches}


def verify_new_crl(path, issuer):
    verified = subprocess.run(['/usr/bin/openssl', 'crl', '-in', str(path), '-inform', 'DER',
                 '-noout', '-verify', '-CAfile', str(issuer)], capture_output=True, timeout=30)
    if verified.returncode or b'verify OK' not in verified.stderr:
        raise RuntimeError('New CRL signature verification failed')
    info = dates(path)
    if info['nextUpdate']-info['lastUpdate'] != timedelta(days=180):
        raise RuntimeError('New CRL validity is not exactly 180 days')
    if abs((datetime.now(UTC)-info['lastUpdate']).total_seconds()) > 300:
        raise RuntimeError('New CRL lastUpdate is not current')
    return {key: value.isoformat() for key, value in info.items()}


def renew(work, receipt):
    if state() != {'mounted': 'no', 'keystatus': 'unavailable'}:
        raise RuntimeError('PKI is already in use; no storage or CA changes performed')
    try:
        subprocess.run(['/sbin/zfs', 'load-key', DATASET], check=True)  # Native terminal prompt.
        command('/sbin/zfs', 'mount', DATASET)
        original = CONF.read_bytes()
        root_hash = hashlib.sha256((CA/'root/openssl.cnf').read_bytes()).hexdigest()
        (work/'infrastructure.openssl.cnf.before').write_bytes(original)
        updated, profile = config_180(original.decode())
        receipt['Infrastructure_config'] = profile
        atomic(CONF, updated.encode(), stat.S_IMODE(CONF.stat().st_mode))
        issuer = work/'infrastructure-issuer.pem'
        issuer.write_text(ssl.DER_cert_to_PEM_cert((PUBLIC/'infrastructure.crt').read_bytes()))
        generated = work/'infrastructure.new.pem'
        subprocess.run(['/usr/bin/openssl', 'ca', '-gencrl', '-batch', '-config', str(CONF),
                        '-crldays', '180', '-out', str(generated)], check=True)  # No -passin or credential capture.
        candidate = work/'infrastructure.new.der'
        candidate.write_bytes(command('/usr/bin/openssl', 'crl', '-in', generated, '-outform', 'DER'))
        receipt['new_CRL'] = verify_new_crl(candidate, issuer)
        old = PUBLIC/'infrastructure.crl'
        if old.is_symlink() or not stat.S_ISREG(old.lstat().st_mode):
            raise RuntimeError('Published CRL must be a regular file')
        (work/'infrastructure.previous.der').write_bytes(old.read_bytes())
        atomic(old, candidate.read_bytes(), 0o644)
        receipt['published_sha256'] = hashlib.sha256(old.read_bytes()).hexdigest()
        receipt['Root_CA_config_unchanged'] = hashlib.sha256((CA/'root/openssl.cnf').read_bytes()).hexdigest() == root_hash
        if not receipt['Root_CA_config_unchanged']:
            raise RuntimeError('Root CA configuration changed unexpectedly')
    finally:
        receipt['storage_lock_status'] = close_storage()
    connection = http.client.HTTPConnection('pki.skydancerfamily.net', timeout=10)
    try:
        connection.request('GET', '/infrastructure.crl', headers={'Cache-Control': 'no-cache', 'Connection': 'close'})
        response = connection.getresponse()
        data = response.read(1024*1024+1)
        if response.status != 200 or hashlib.sha256(data).hexdigest() != receipt['published_sha256']:
            raise RuntimeError('Downloaded CRL does not match the new publication')
    finally:
        connection.close()
    downloaded = work/'infrastructure.downloaded.der'
    downloaded.write_bytes(data)
    receipt['downloaded_CRL'] = {'url': URL, 'http': 200, **verify_new_crl(downloaded, issuer)}


def install_monitor(recipient):
    sender = 'root@gatekeeper.skydancerfamily.net'
    for line in Path('/etc/dma/dma.conf').read_text().splitlines():
        parts = line.split()
        if len(parts) == 2 and parts[0] == 'MASQUERADE' and '@' in parts[1]:
            sender = parts[1]
    validate_addresses(recipient, sender)
    atomic(SETTINGS, (json.dumps({'recipient': recipient, 'sender': sender})+'\n').encode(), 0o644)
    wrapper = '#!/bin/sh\n# Read-only CRL expiry check; no CA unlock/signing.\nexec /usr/local/bin/python3.12 -I /usr/local/sbin/gatekeeper-crl check\n'
    if DAILY.exists() and DAILY.read_text() != wrapper:
        raise RuntimeError('A different CRL expiry job already exists; preserve it')
    atomic(DAILY, wrapper.encode(), 0o555)


def mail_route():
    """Only non-secret transport fields, never auth.conf or credentials."""
    keys = {'SMARTHOST', 'PORT', 'STARTTLS', 'SECURETRANSFER', 'MASQUERADE', 'DEFER', 'NULLCLIENT'}
    result = {}
    for line in Path('/etc/dma/dma.conf').read_text().splitlines():
        parts = line.split()
        if parts and parts[0] in keys:
            result[parts[0]] = ' '.join(parts[1:]) or True
    return result


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('renew', 'setup', 'configure-warnings', 'check', 'test-warning'))
    parser.add_argument('--recipient')
    args = parser.parse_args()
    if args.action in ('check', 'test-warning'):
        print(json.dumps(send_warning(test=args.action == 'test-warning')))
        return
    if os.geteuid() != 0 or os.uname().nodename != 'gatekeeper.skydancerfamily.net':
        raise RuntimeError('Run on Gatekeeper as administrator')
    if args.action in ('setup', 'configure-warnings') and not args.recipient:
        parser.error('This action requires --recipient')
    for signum in (signal.SIGTERM, signal.SIGHUP):
        signal.signal(signum, lambda number, frame: (_ for _ in ()).throw(SystemExit(128+number)))
    with open('/var/run/gatekeeper-pki-maintenance.lock', 'a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        notification_only = args.action == 'configure-warnings'
        prefix = 'pki-crl-notify.' if notification_only else 'pki-crl-renewal.'
        work = Path(tempfile.mkdtemp(prefix=prefix, dir='/root'))
        receipt = {'status': 'running', 'root_evidence': str(work), 'notification_only': notification_only,
                   'program_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
        try:
            if not notification_only:
                receipt['audit'] = audit_jobs()
                renew(work, receipt)
            else:
                receipt['storage_before'] = state()
            if args.action in ('setup', 'configure-warnings'):
                install_monitor(args.recipient)
                receipt['daily_job'] = str(DAILY)
                receipt['mail_route'] = mail_route()
                receipt['test_warning'] = send_warning(test=True)
            if notification_only:
                receipt['storage_after'] = state()
                receipt['CA_storage_changed'] = receipt['storage_before'] != receipt['storage_after']
                if receipt['CA_storage_changed']:
                    raise RuntimeError('PKI lock state changed concurrently; no PKI action was performed by this notification operation')
            receipt['status'] = 'passed'
        except BaseException as error:
            receipt['status'] = 'failed'
            receipt['failure_class'] = type(error).__name__
            receipt['failure'] = str(error) if isinstance(error, RuntimeError) else 'Operation interrupted or native command failed; see attended terminal'
            if isinstance(error, DeliveryError):
                receipt['test_warning'] = error.result
            raise
        finally:
            receipt['finished_utc'] = datetime.now(UTC).isoformat()
            payload = (json.dumps(receipt, indent=2)+'\n').encode()
            (work/'result.json').write_bytes(payload)
            destination = Path('/home/anne')/(work.name+'-result.json')
            fd = os.open(destination, os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW, 0o640)
            with os.fdopen(fd, 'wb') as handle:
                handle.write(payload)
                os.fchmod(handle.fileno(), 0o640)
            print(payload.decode(), end='')


if __name__ == '__main__':
    main()
