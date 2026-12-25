"""Finite nginx Ogg-route correction; no application, media, TLS or PF writes."""
import hashlib
import http.client
import json
import os
from pathlib import Path
import pwd
import socket
import ssl
import stat
import subprocess
import sys
import time

sys.dont_write_bytecode = True
TARGETS = {
    'dashboard.conf': Path('/jails/proxy-in/usr/local/etc/nginx/conf.d/radioskydancer.conf'),
    'stations.conf': Path('/jails/proxy-in/usr/local/etc/nginx/conf.d/zz-radio-stations.conf'),
    'public.conf': Path('/jails/proxy-out/usr/local/etc/nginx/radio-public.conf'),
}
STATIONS = {'radio.skydancerfamily.net': 'radio_skydancer',
            'entanglementsradio.skydancerfamily.net': 'radio_entanglements'}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


class Connection(http.client.HTTPSConnection):
    def __init__(self, host, peer, context):
        super().__init__(host, timeout=8, context=context)
        self.peer = peer

    def connect(self):
        self.sock = self._context.wrap_socket(socket.create_connection((self.peer, 443), 8), server_hostname=self.host)


def response(host, peer, path, context):
    connection = Connection(host, peer, context)
    try:
        connection.request('GET', path, headers={'Connection': 'close', 'Cache-Control': 'no-cache'})
        reply = connection.getresponse()
        return {'host': host, 'peer': peer, 'path': path, 'http': reply.status,
                'content_type': reply.getheader('Content-Type'), 'tls_verified': True, 'audio_body_saved': False}
    finally:
        connection.close()  # Inspect headers only; do not capture music.


def main():
    assert os.geteuid() == 0 and os.uname().nodename == 'gatekeeper.skydancerfamily.net'
    os.umask(0o077)
    work = Path(sys.argv[1])
    assert work.parent == Path('/root') and work.name.startswith('radio-ogg-routing.') and not work.is_symlink()
    result = {'status': 'running', 'root_evidence': str(work), 'checks': {},
              'application_or_media_modified': False, 'certificates_modified': False, 'PF_modified': False}
    replaced, reload_started = [], False
    def native(label, args):
        p = subprocess.run(args, capture_output=True, timeout=30)
        (work/(label+'.stdout.PRIVATE')).write_bytes(p.stdout)
        (work/(label+'.stderr.PRIVATE')).write_bytes(p.stderr)
        if p.returncode:
            raise RuntimeError(label+' failed (exit '+str(p.returncode)+')')
        if '-t' in args and any(term in p.stderr.lower() for term in (b'conflicting server name', b'duplicate')):
            raise RuntimeError(label+' reported a configuration conflict')
    def install(path, data, mode):
        temporary = path.parent/('.ogg-route-'+work.name+'-'+path.name)
        with temporary.open('xb') as handle:
            handle.write(data)
            os.fchmod(handle.fileno(), mode)
            os.fsync(handle.fileno())
        os.replace(temporary, path)
    try:
        plan = json.loads((work/'plan.json').read_text())
        result['source_revision'] = plan['source_revision']
        result['files'] = plan['files']
        modes = {}
        for name, path in TARGETS.items():
            item = plan['files'][name]
            assert item['target'] == str(path) and item['outside_additions_unchanged']
            metadata = path.lstat()
            assert stat.S_ISREG(metadata.st_mode) and metadata.st_uid == 0 and metadata.st_nlink == 1
            assert sha(path) == item['before_sha256'], 'Current nginx config changed; preserve it: '+str(path)
            assert sha(work/name) == item['after_sha256'], 'Frozen input differs: '+name
            (work/(name+'.before')).write_bytes(path.read_bytes())
            modes[name] = stat.S_IMODE(metadata.st_mode)
        pf_before = sha(Path('/etc/pf.conf'))
        for name, path in TARGETS.items():
            install(path, (work/name).read_bytes(), modes[name])
            replaced.append(name)
        for jail in ('proxy-in', 'proxy-out'):
            native('validate-'+jail, ['/usr/sbin/jexec', jail, '/usr/local/sbin/nginx', '-t'])
        reload_started = True
        for jail in ('proxy-in', 'proxy-out'):
            native('reload-'+jail, ['/usr/sbin/jexec', jail, '/usr/sbin/service', 'nginx', 'reload'])
        private = ssl.create_default_context(cadata=ssl.DER_cert_to_PEM_cert(Path('/storage/pki-public/root.crt').read_bytes()))
        checks = []
        for station_host, station in STATIONS.items():
            for host, path in (('radioskydancer.skydancerfamily.net', '/listen/'+station+'/radio.ogg'),
                               (station_host, '/listen/'+station+'/radio.ogg'), (station_host, '/radio.ogg')):
                deadline = time.monotonic()+12
                while True:
                    check = response(host, '10.8.0.80', path, private)
                    if check['http'] == 200 and check['content_type'].split(';')[0] in ('application/ogg', 'audio/ogg'):
                        break
                    if time.monotonic() >= deadline:
                        raise RuntimeError('Private Ogg route failed: '+host+path+' HTTP '+str(check['http']))
                    time.sleep(.2)
                checks.append(check)
        for station in STATIONS.values():
            check = response('radioskydancer.skydancerfamily.net', '10.8.0.80', '/listen/'+station+'/admin/stats', private)
            assert check['http'] == 404, 'Icecast namespace protection changed'
            checks.append(check)
        assert sha(Path('/etc/pf.conf')) == pf_before
        result['checks']['private'] = checks
        # Public reachability is reported separately from the validated local correction.
        public_checks = []
        try:
            context = ssl.create_default_context()
            for station_host, station in STATIONS.items():
                for host, path in (('radioskydancer.skydancerfamily.net', '/listen/'+station+'/radio.ogg'),
                                   (station_host, '/listen/'+station+'/radio.ogg'), (station_host, '/radio.ogg')):
                    public_checks.append(response(host, plan['public_peer'], path, context))
            result['checks']['public'] = public_checks
            result['public_passed'] = all(c['http'] == 200 and (c['content_type'] or '').split(';')[0] in ('application/ogg', 'audio/ogg') for c in public_checks)
        except Exception as error:
            result['public_passed'] = False
            result['public_failure_class'] = type(error).__name__
        result['status'] = 'passed' if result['public_passed'] else 'private-passed-public-check-incomplete'
    except Exception as error:
        result['status'] = 'failed'
        result['failure'] = str(error)
        recovery = []
        for name in reversed(replaced):
            path = TARGETS[name]
            try:
                assert sha(path) == plan['files'][name]['after_sha256'], 'Concurrent edit preserved'
                install(path, (work/(name+'.before')).read_bytes(), modes[name])
            except Exception as restore_error:
                recovery.append(name+': '+str(restore_error))
        if reload_started:
            for jail in ('proxy-in', 'proxy-out'):
                try:
                    native('restore-validate-'+jail, ['/usr/sbin/jexec', jail, '/usr/local/sbin/nginx', '-t'])
                    native('restore-reload-'+jail, ['/usr/sbin/jexec', jail, '/usr/sbin/service', 'nginx', 'reload'])
                except Exception as restore_error:
                    recovery.append(str(restore_error))
        result['recovery_failures'] = recovery
    finally:
        result['finished_utc'] = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
        payload = (json.dumps(result, indent=2)+'\n').encode()
        (work/'result.json').write_bytes(payload)
        destination = Path(pwd.getpwnam('anne').pw_dir)/(work.name+'-result.json')
        fd = os.open(destination, os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW, 0o640)
        with os.fdopen(fd, 'wb') as handle:
            handle.write(payload)
            os.fchmod(handle.fileno(), 0o640)
        print(payload.decode(), end='')
    return 0 if result['status'] == 'passed' else 1


if __name__ == '__main__':
    raise SystemExit(main())
