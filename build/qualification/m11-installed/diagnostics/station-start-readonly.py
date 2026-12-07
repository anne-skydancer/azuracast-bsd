"""REVIEW ONLY: fixed read-only diagnostic, not activation/repair/continuation.

Creates its own private evidence/output only. Never invokes application PHP, SQL,
service controls, package operations, acceptance, bootstrap or the scoped launcher.
"""
import hashlib
import json
import os
from pathlib import Path
import re
import resource
import stat
import subprocess
import tempfile

# Filled from immutable source literals before freeze, not supplied by an operator.
SAFE_ERRORS = ['azuractl: A previous service generation is still stopping; replacement is fenced.', 'azuractl: An application lifecycle operation is already in progress.', 'azuractl: An earlier session member cannot be corroborated; replacement is fenced.', 'azuractl: An owned descendant is still present; replacement is fenced.', 'azuractl: Another service lifecycle operation is in progress.', 'azuractl: Application shutdown is in progress; new launches are disabled.', 'azuractl: Cannot establish private native service state.', 'azuractl: Cannot open native action lock.', 'azuractl: Cannot persist native service state.', 'azuractl: Cannot publish native service state.', 'azuractl: Cannot write native service state.', 'azuractl: Configure a literal loopback NATIVE_READINESS_URL for the owned web server.', 'azuractl: Dependency or application operation failed (verify private configuration and logs).', 'azuractl: Historical control is unavailable in azuractl.', 'azuractl: Invalid native PID file.', 'azuractl: Invalid native action lock.', 'azuractl: Invalid native process inspection response.', 'azuractl: Invalid native readiness port.', 'azuractl: Invalid native service identifier.', 'azuractl: Invalid native service launch identity.', 'azuractl: Invalid native service state directory.', 'azuractl: Invalid native service state file.', 'azuractl: Invalid registered service arguments.', 'azuractl: Invalid service shutdown deadline.', 'azuractl: Invalid station identifier.', 'azuractl: Invalid station role.', 'azuractl: Launch ownership unavailable.', 'azuractl: Log reopening does not accept arbitrary service or station selectors.', 'azuractl: Native PID lock is unreadable.', 'azuractl: Native control is unavailable in the historical comparison profile.', 'azuractl: Native launch owner does not match registration.', 'azuractl: Native listener ownership is unavailable.', 'azuractl: Native process enumeration is unavailable.', 'azuractl: Native process identity is unavailable.', 'azuractl: Native process inspection exceeded its output bound.', 'azuractl: Native process inspection or signalling failed.', 'azuractl: Native process ownership cannot be verified.', 'azuractl: Native restart policy is outside its bounded range.', 'azuractl: Native service launch failed; inspect the private service log.', 'azuractl: Native service state must be private and owned by the application user.', 'azuractl: Native service state ownership is invalid.', 'azuractl: Owned HTTP services have not been started.', 'azuractl: Owned listener/application readiness failed; new components are being rolled back.', 'azuractl: Readiness is an explicit application status option.', 'azuractl: Refusing to signal a process outside this service launch.', 'azuractl: Refusing to signal an uncorroborated service session member.', 'azuractl: Registered service executable or working directory is unavailable.', 'azuractl: Required dependency authentication or current application schema is unavailable.', 'azuractl: Run application-owned services as the configured unprivileged user.', 'azuractl: Select a service supporting safe reload.', 'azuractl: Select one known dependency probe.', 'azuractl: Select shared services or a station, not both.', 'azuractl: Selected station role is not locally managed.', 'azuractl: Service child ownership cannot be corroborated.', 'azuractl: Service executable identity is unavailable or unexpected.', 'azuractl: Service generation changed; refusing stale rollback.', 'azuractl: Service is intentionally stopped or its launch has been superseded.', 'azuractl: Service is not enabled or managed by this application.', 'azuractl: Service is unavailable for reload.', 'azuractl: Shutdown is pending; application replacement remains fenced.', 'azuractl: Shutdown is pending; restart remains fenced.', 'azuractl: Station is absent or disabled.', 'azuractl: Station services require restart; safe reload is unsupported.', 'azuractl: Supervisor control is unavailable in the native lifecycle profile.', 'azuractl: Supply one service selector.', 'azuractl: The application configuration file must have an absolute path.', 'azuractl: The application data directory must have an absolute path.', 'azuractl: The scheduler does not accept service or station arguments.', 'azuractl: The selected application configuration is missing or invalid; complete local configuration before startup.', 'azuractl: This service does not provide a qualified safe reload operation.', 'azuractl: Unknown or disabled application service.', 'azuractl: Unsupported native process identity format.', 'azuractl: Unsupported operation.', 'azuractl: Unsupported option; arbitrary server arguments are not accepted.', 'azuractl: Unsupported service reload operation.', 'azuractl: Unsupported service signal.']
LOG = '/jails/azuracast-test/var/tmp/m11-installed-evidence.ryXYyWKe/station-start-a.log'
MAXIMUM = 65536

def project_log(data):
    text = data.decode('utf-8', errors='replace')
    lines = text.splitlines()
    safe = [line for line in lines if line in SAFE_ERRORS]
    projection = {'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest(),
        'recognized_error_lines': safe, 'unrecognized_nonempty_lines': sum(bool(line.strip()) and line not in SAFE_ERRORS for line in lines)}
    try:
        value = json.loads(text)
    except ValueError:
        value = None
    if isinstance(value, dict):
        fields = {}
        for role in ['frontend', 'backend']:
            item = value.get(role)
            if not isinstance(item, dict): continue
            picked = {}
            phase = item.get('phase')
            if phase in ['alive', 'stopped', 'starting', 'stopping', 'unregistered', 'failed', 'exited', 'unknown', 'fenced']:
                picked['phase'] = phase
            for name in ['pid', 'owner_pid', 'uid', 'exit_code']:
                number = item.get(name)
                if type(number) is int and 0 <= number <= 2147483647: picked[name] = number
            fields[role] = picked
        projection['status_projection'] = fields
    return projection

def read_fixed(path, owner, maximum=MAXIMUM):
    """No symlink component, no extraction, no chmod, no target writes."""
    parts = Path(path).parts
    descriptor = os.open('/', os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        for component in parts[1:-1]:
            next_fd = os.open(component, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=descriptor)
            os.close(descriptor); descriptor = next_fd
        file_fd = os.open(parts[-1], os.O_RDONLY | os.O_NOFOLLOW, dir_fd=descriptor)
        try:
            info = os.fstat(file_fd)
            if not stat.S_ISREG(info.st_mode) or info.st_uid != owner or info.st_nlink != 1 or info.st_size > maximum:
                raise ValueError('Unsafe fixed diagnostic input')
            with os.fdopen(file_fd, 'rb', closefd=False) as handle: data = handle.read(maximum + 1)
            if len(data) > maximum: raise ValueError('Diagnostic input exceeds bound')
            return data
        finally: os.close(file_fd)
    finally: os.close(descriptor)

def private_file(path, data):
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    try: os.write(fd, data)
    finally: os.close(fd)

def fixed_metadata(path):
    parts = Path(path).parts
    descriptor = os.open('/', os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        for component in parts[1:-1]:
            next_fd = os.open(component, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=descriptor)
            os.close(descriptor); descriptor = next_fd
        return os.stat(parts[-1], dir_fd=descriptor, follow_symlinks=False)
    finally: os.close(descriptor)

def fixed_command(args, output):
    def limit():
        resource.setrlimit(resource.RLIMIT_FSIZE, (MAXIMUM, MAXIMUM))
        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    with output.open('xb') as handle:
        result = subprocess.run(args, stdout=handle, stderr=subprocess.STDOUT, timeout=15, preexec_fn=limit,
            env={'PATH': '/sbin:/bin:/usr/sbin:/usr/bin:/usr/local/sbin:/usr/local/bin', 'LC_ALL': 'C'})
    output.chmod(0o600)
    if result.returncode != 0: raise ValueError('Fixed read-only diagnostic command failed')
    return read_fixed(str(output), 0).decode('utf-8', errors='strict')

def main():
    if os.getuid() != 0 or os.geteuid() != 0 or os.uname().nodename != 'gatekeeper.skydancerfamily.net':
        raise SystemExit('REVIEW ONLY: future approved root collector on Gatekeeper; no action performed')
    if len(os.sys.argv) != 1: raise SystemExit('No caller-selected inputs or operations')
    os.umask(0o077)
    work = Path(tempfile.mkdtemp(prefix='m11-station-readonly.', dir='/root'))
    jailed = fixed_command(['/sbin/sysctl', '-n', 'security.jail.jailed'], work / 'host-jail-flag.txt').strip()
    if jailed != '0': raise ValueError('Host only')
    jail = fixed_command(['/usr/sbin/jls', '-j', 'azuracast-test', '-n', 'jid', 'name', 'path'], work / 'jail-identity.txt').strip()
    match = re.fullmatch(r'jid=([1-9][0-9]*) name=azuracast-test path=/jails/azuracast-test', jail)
    if not match: raise ValueError('Unexpected named qualification jail identity')
    jid = int(match.group(1))
    data = read_fixed(LOG, 0)
    private_file(work / 'station-start-a.raw.PRIVATE', data)
    report = {'scope': 'fixed read-only error/process/file metadata; initialized application and all permissions preserved',
        'collector_sha256': hashlib.sha256(read_fixed(os.path.abspath(__file__), 0, 262144)).hexdigest(),
        'jail': {'name': 'azuracast-test', 'jid': jid, 'root': '/jails/azuracast-test'},
        'station_start': project_log(data), 'file_metadata': {}, 'processes': []}
    for relative in ['var/tmp/m11-installed-evidence.ryXYyWKe/station-start-a.log',
        'usr/local/bin/azuractl', 'usr/local/share/azuracast/backend/bin/azuractl',
        'var/db/azuracast', 'var/db/azuracast/config', 'var/db/azuracast/config/application.env',
        'var/db/azuracast/service-state', 'var/db/azuracast/stations/m11-installed-a',
        'var/db/azuracast/stations/m11-installed-a/config', 'var/db/azuracast/stations/m11-installed-b/config']:
        path = Path('/jails/azuracast-test') / relative
        try:
            info = fixed_metadata(path)
            report['file_metadata'][relative] = {'uid': info.st_uid, 'gid': info.st_gid,
                'mode': oct(stat.S_IMODE(info.st_mode)), 'bytes': info.st_size, 'mtime_ns': info.st_mtime_ns,
                'symlink': stat.S_ISLNK(info.st_mode)}
        except FileNotFoundError: report['file_metadata'][relative] = {'missing': True}
        except OSError: report['file_metadata'][relative] = {'unsafe_or_unavailable_parent': True}
    process_text = fixed_command(['/bin/ps', '-J', str(jid), '-o', 'jid,pid,ppid,uid,stat,comm'], work / 'process-metadata.PRIVATE')
    for line in process_text.splitlines()[1:]:
        fields = line.split()
        if len(fields) != 6 or not all(item.isdigit() for item in fields[:4]): continue
        if int(fields[0]) != jid: continue
        if not re.fullmatch(r'[A-Za-z0-9_.\[\]/-]{1,80}', fields[5]): continue
        if not re.fullmatch(r'[A-Za-z+<>NsLWX?]{1,12}', fields[4]): continue
        report['processes'].append({'pid': int(fields[1]), 'ppid': int(fields[2]), 'uid': int(fields[3]), 'state': fields[4], 'comm': fields[5]})
        if len(report['processes']) >= 128: break
    report['raw_error_private_only'] = str(work / 'station-start-a.raw.PRIVATE')
    report['unrecognized_content_exported'] = False
    encoded = (json.dumps(report, indent=2) + '\n').encode()
    if len(encoded) > MAXIMUM: raise ValueError('Curated diagnostic exceeds bound')
    private_file(work / 'diagnostic.json', encoded)
    # Existing unprivileged evidence handoff pattern; root never writes into anne's tree.
    name = work.name + '.json'
    if not re.fullmatch(r'm11-station-readonly\.[A-Za-z0-9_-]+\.json', name): raise ValueError('Invalid fixed handoff name')
    writer = 'set -eu; umask 077; [ "$(id -u)" -ne 0 ] || exit 77; set -C; cat > "/repos/$M11_DIAG_NAME"; chmod 0400 "/repos/$M11_DIAG_NAME"'
    subprocess.run(['/usr/sbin/jexec', 'build-bsd', '/usr/bin/env', '-i',
        'PATH=/sbin:/bin:/usr/sbin:/usr/bin:/usr/local/sbin:/usr/local/bin', 'M11_DIAG_NAME=' + name,
        'M11_DIAG_SCRIPT=' + writer, '/usr/bin/su', '-m', 'anne', '-c', 'exec /bin/sh -c "$M11_DIAG_SCRIPT"'],
        input=encoded, check=True, timeout=15)
    print('READ-ONLY diagnostic complete; no application, package, service or authorization operation performed.')
    print('Private raw evidence: ' + str(work))
    print('Readable build-bsd evidence: /repos/' + name)
    print('SHA256: ' + hashlib.sha256(encoded).hexdigest())
    print('Unknown log lines remain PRIVATE; no automatic fix, repeat, rearm or continuation.')

if __name__ == '__main__': main()
