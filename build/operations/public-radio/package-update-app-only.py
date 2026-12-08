"""Two-package offline upgrade component for the single coordinated root job.

No service start, bootstrap, repository access, database change or cache flush.
Caller owns quiescence, data snapshots, certificate/network rollback and restart.
"""
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import stat
import subprocess
import tarfile
import tempfile

TARGET = 'azuracast-bsd'
BUILD = 'build-bsd'
BUILD_ROOT = Path('/jails/build-bsd')
NAMES = ('azuracast-engine', 'azuracast-bsd')
ENGINE_SOURCE_REVISION = '4cd2747ed2b002a29a17d2b6f25d31023a134a7d'
ENGINE_ARCHIVE = Path('/root/radio-public-proxy.g2fCirpw/package-update/new/azuracast-engine-0.1.0.1796748429.g4cd2747ed2b0.pkg')
ENGINE_ARCHIVE_SHA256 = '4c9cf63db8164b5336d9b779648e75f6bf7dfe61172f8c064dea6275ab66541e'


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for b in iter(lambda: f.read(1024 * 1024), b''):
            h.update(b)
    return h.hexdigest()


def run(args, timeout=300, capture=False):
    return subprocess.run([str(x) for x in args], check=True, stdin=subprocess.DEVNULL,
                          timeout=timeout, capture_output=capture, text=capture)


def native(args, capture=False, run_scripts=True):
    options = [] if run_scripts else ['-o', 'RUN_SCRIPTS=false']
    return run(['/usr/sbin/jexec', TARGET, '/usr/local/sbin/pkg', *options, *args], capture=capture)


def raw(name=None, archive=None):
    args = ['/usr/local/sbin/pkg', 'info', '-R', '--raw-format', 'json']
    if archive:
        args += ['-F', str(archive)]
        value = json.loads(run(args, capture=True).stdout)
    else:
        value = json.loads(native(['info', '-R', '--raw-format', 'json', name], capture=True).stdout)
    return value[0] if isinstance(value, list) else value


def checked_root(base):
    base = Path(base)
    if os.geteuid() != 0 or base != Path('/jails/azuracast-bsd'):
        raise RuntimeError('Requires root and the exact azuracast-bsd jail root')
    protected(base, directory=True)
    return base


def protected(path, directory=False, cache=None):
    path = Path(path)
    for ancestor in reversed(path.parents):
        if cache is not None and ancestor in cache:
            continue
        info = ancestor.lstat()
        if not stat.S_ISDIR(info.st_mode) or info.st_uid != 0 or info.st_gid != 0 or info.st_mode & 0o022:
            raise RuntimeError('Unprotected package ancestor: ' + str(ancestor))
        if cache is not None:
            cache.add(ancestor)
    info = path.lstat()
    wanted = stat.S_ISDIR(info.st_mode) if directory else stat.S_ISREG(info.st_mode) and info.st_nlink == 1
    if not wanted or info.st_uid != 0 or info.st_gid != 0 or info.st_mode & 0o022:
        raise RuntimeError('Unprotected package object: ' + str(path))
    return info


def extract(bundle, directory, expected):
    if sha(bundle) != expected:
        raise RuntimeError('Package input archive hash changed')
    directory.mkdir(mode=0o700)
    with tarfile.open(bundle) as archive:
        seen = set()
        for member in archive:
            p = PurePosixPath(member.name)
            if not member.isfile() or p.is_absolute() or '..' in p.parts or member.name in seen:
                raise RuntimeError('Unsafe input archive member')
            seen.add(member.name)
            dest = directory / member.name
            dest.parent.mkdir(parents=True, exist_ok=True)
            with archive.extractfile(member) as src, dest.open('xb') as out:
                shutil.copyfileobj(src, out)
            dest.chmod(0o600)


def archive_ledger(archive, expected):
    """Native zstd package reader, without extracting payload or executing hooks."""
    proc = subprocess.Popen(['/usr/local/bin/zstd', '-q', '-d', '-c', str(archive)],
                            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE)
    ledger = {}
    try:
        with tarfile.open(fileobj=proc.stdout, mode='r|') as tar:
            metadata = {}
            for m in tar:
                if m.name in ('+MANIFEST', '+COMPACT_MANIFEST'):
                    metadata[m.name] = json.load(tar.extractfile(m))
                    continue
                p = PurePosixPath(m.name)
                if not m.isfile() or '..' in p.parts or not m.name.startswith('/usr/local/') or m.name in ledger:
                    raise RuntimeError('Unsafe package payload member')
                h = hashlib.sha256()
                with tar.extractfile(m) as src:
                    for data in iter(lambda: src.read(1024 * 1024), b''):
                        h.update(data)
                ledger[m.name] = {'sha256': h.hexdigest(), 'mode': m.mode & 0o7777}
        if proc.wait(timeout=30):
            raise RuntimeError('Package decompression failed')
        full = metadata['+MANIFEST']
        for k in ('name', 'version', 'origin', 'deps', 'annotations'):
            if full.get(k, {}) != expected.get(k, {}):
                raise RuntimeError('Package metadata mismatch: ' + k)
        if set(ledger) != set(full['files']):
            raise RuntimeError('Package payload inventory mismatch')
        return ledger
    finally:
        proc.stdout.close()
        if proc.poll() is None:
            proc.kill()
            proc.wait()


def check_files(base, ledger):
    checked = set()
    for name, info in ledger.items():
        path = base / name.lstrip('/')
        status = protected(path, cache=checked)
        if sha(path) != info['sha256'] or status.st_mode & 0o7777 != info['mode']:
            raise RuntimeError('Installed package payload changed: ' + name)


def canonical(value):
    if value is None or value == '' or value == {} or value == []:
        return None
    if isinstance(value, dict):
        return {key: canonical(item) for key, item in sorted(value.items())}
    if isinstance(value, list):
        return sorted((canonical(item) for item in value), key=lambda item: json.dumps(item, sort_keys=True))
    return value


def identity(actual, expected, partial=False):
    fields = ('name', 'version', 'origin', 'deps', 'annotations', 'scripts', 'files',
              'prefix', 'abi', 'arch', 'comment', 'maintainer', 'www', 'licenselogic',
              'licenses', 'categories', 'options', 'shlibs_required', 'shlibs_provided')
    for key in fields:
        if partial and key not in expected:
            continue
        if canonical(actual.get(key)) != canonical(expected.get(key)):
            raise RuntimeError('Registered package changed: ' + expected['name'] + ':' + key)


def prepare(base: Path, bundle: Path, expected_sha: str, work: Path, source_revision: str, count: int):
    base = checked_root(base)
    if count != 2:
        raise RuntimeError('Exactly two package replacements are supported')
    work = Path(work)
    protected(work.parent, directory=True)
    work.mkdir(mode=0o700, parents=True, exist_ok=False)
    frozen = work / 'frozen'
    extract(Path(bundle), frozen, expected_sha)
    data = json.loads((frozen / 'candidate.json').read_text())
    if data['source_commit'] != source_revision:
        raise RuntimeError('Source revision mismatch')
    baseline = json.loads((frozen / 'baseline.json').read_text())
    print('PACKAGE: verify unchanged registered baseline and package-owned files', flush=True)
    current = {}
    for old in baseline['packages']:
        current[old['name']] = raw(old['name'])
        identity(current[old['name']], old, partial=True)
    check_files(base, baseline['current_files'])
    # Construct inside the existing build jail using a private root-owned copy.
    protected(BUILD_ROOT / 'root', directory=True)
    build_host = Path(tempfile.mkdtemp(prefix='radio-package-', dir=BUILD_ROOT / 'root'))
    build_in = Path('/') / build_host.relative_to(BUILD_ROOT)
    shutil.copytree(frozen, build_host / 'input')
    inputs = json.loads((build_host / 'input/inputs.json').read_text())
    for name, entry in inputs['artifacts'].items():
        entry['path'] = str(build_in / 'input/artifacts' / Path(entry['path']).name)
    (build_host / 'input/inputs.json').write_text(json.dumps(inputs, indent=2) + '\n')
    print('PACKAGE: assemble only the repaired application package; reuse the already verified engine unchanged', flush=True)
    run(['/usr/sbin/jexec', BUILD, '/usr/local/bin/python3.12', '-I', build_in / 'input/build-package.py',
         '--inputs',build_in/'input/inputs.json','--output',build_in/'application'])
    built = build_host / 'application/packages'
    protected(ENGINE_ARCHIVE)
    if sha(ENGINE_ARCHIVE) != ENGINE_ARCHIVE_SHA256:
        raise RuntimeError('Previously verified engine package changed')
    payload = work / 'new'
    payload.mkdir(mode=0o700)
    records = {}
    for name in NAMES:
        paths = [ENGINE_ARCHIVE] if name == 'azuracast-engine' else list(built.glob(name + '-*.pkg'))
        if len(paths) != 1:
            raise RuntimeError('Expected exactly one constructed package: ' + name)
        dest = payload / paths[0].name
        shutil.copyfile(paths[0], dest)
        manifest = raw(archive=dest)
        expected = inputs['manifest'] if name == 'azuracast-bsd' else json.loads((frozen / 'engine-manifest.json').read_text())
        for key in ('name', 'version', 'origin', 'deps', 'annotations'):
            if manifest.get(key, {}) != expected.get(key, {}):
                raise RuntimeError('Constructed package identity differs: ' + key)
        ledger = archive_ledger(dest, manifest)
        records[name] = {'archive': str(dest), 'sha256': sha(dest), 'metadata': manifest, 'files': ledger}
    print('PACKAGE: create and validate native rollback packages before any service stop', flush=True)
    originals = base / 'var/db/azuracast-fresh-inputs.WaaatBoC/packages'
    old_hashes = {'azuracast-bsd': '1a12e7f1e51f4041e52b10ed642a708793de0c70dbaeae53537b97776945aa90',
                  'azuracast-engine': '4f2f18d3f6c0679059ab975cdd5a4a545b00151eaf4522ade63b48bc7dabb7cf'}
    previous = {}
    for name in NAMES:
        old = next(p for p in baseline['packages'] if p['name'] == name)
        original = originals / (name + '-' + old['version'] + '.pkg')
        if sha(original) != old_hashes[name]:
            raise RuntimeError('Original qualified rollback archive checksum differs: ' + name)
        manifest = raw(archive=original)
        identity(manifest, current[name])
        ledger = archive_ledger(original, manifest)
        check_files(base, ledger)
        dest = work / original.name
        shutil.copyfile(original, dest)
        previous[name] = {'archive': str(dest), 'sha256': sha(dest), 'metadata': manifest, 'files': ledger}
    plan = {'source_revision': source_revision, 'engine_source_revision': ENGINE_SOURCE_REVISION,
            'reused_engine_sha256': ENGINE_ARCHIVE_SHA256,
            'records': records, 'geolite_optional': True, 'bundled_geolocation_databases': []}
    rollback = {'records': previous, 'source_revision': next(p for p in baseline['packages'] if p['name'] == 'azuracast-bsd')['annotations'].get('source_commit')}
    for name, value in (('plan.json', plan), ('rollback.json', rollback)):
        (work / name).write_text(json.dumps(value, indent=2) + '\n')
    print('PACKAGE: both new archives and exact prior rollback payloads ready; service unchanged', flush=True)
    return plan, payload, rollback


def install(base, records, rollback=False):
    base = checked_root(base)
    protected(base / 'var/db', directory=True)
    host = Path(tempfile.mkdtemp(prefix='radio-package-install-', dir=base / 'var/db'))
    inside = Path('/') / host.relative_to(base)
    args = []
    for name in NAMES:
        record = records[name]
        source = Path(record['archive'])
        if sha(source) != record['sha256']:
            raise RuntimeError('Package archive changed before replacement')
        dest = host / source.name
        shutil.copyfile(source, dest)
        args.append(str(inside / dest.name))
    # Explicit archive inputs only: pkg add performs no repository update/download.
    # Caller has already proved quiescence. Restore must not invoke a stop hook
    # through potentially incomplete new application code. RUN_SCRIPTS retains
    # the archive's registered scripts; unlike --no-scripts, it only disables
    # execution for this invocation. Existing identities/directories are retained.
    native(['add', '-f', *args], run_scripts=not rollback)


def apply(base, plan, payload):
    install(base, plan['records'])


def verify(base, plan):
    base = checked_root(base)
    for name, record in plan['records'].items():
        identity(raw(name), record['metadata'])
        check_files(base, record['files'])
    print('PACKAGE: registered identities and every installed package payload byte verified', flush=True)


def restore(base, rollback):
    print('PACKAGE: restore original archives without executing application-dependent hooks; caller quiescence is required', flush=True)
    install(base, rollback['records'], rollback=True)
    verify(base, rollback)
