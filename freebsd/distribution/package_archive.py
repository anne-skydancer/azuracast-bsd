"""Strict native package archive normalization; no extraction or package-manager mutation."""
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import resource
import subprocess
import tarfile
import tempfile

METADATA = ('+COMPACT_MANIFEST', '+MANIFEST')
MAX_METADATA = 16 * 1024 * 1024


def lifecycle_scripts(account_hook):
    stop = ('#!/bin/sh\nset -eu\n'
            '[ -d /var/db/azuracast/service-state ] || exit 0\n'
            '/usr/sbin/service azuracast onestop\n')
    # pre-install failures abort replacement; pkg may ignore pre-deinstall failures.
    pre_install = ('#!/bin/sh\nset -eu\n'
                   '[ "${PKG_UPGRADE:-}" = true ] || exit 0\n'
                   '[ -d /var/db/azuracast/service-state ] || exit 0\n'
                   '/usr/sbin/service azuracast onestop\n')
    # Native UCL emission trims ASCII edge whitespace; bind the canonical body explicitly.
    return {name: body.strip(' \t\r\n\v\f') for name, body in
            {'pre-install': pre_install, 'pre-deinstall': stop, 'post-install': account_hook}.items()}


def wire_encode(value):
    """pkg_manifest.c urlencode: UTF-8 bytes, percent/non-ASCII only, lowercase hex."""
    if not isinstance(value, str) or '\0' in value:
        raise ValueError('Manifest wire values must be NUL-free UTF-8 strings')
    return ''.join('%%%02x' % byte if byte == 37 or byte >= 128 else chr(byte)
                   for byte in value.encode('utf-8'))


def wire_decode(value):
    """Exactly one native percent decode. Never use form decoding or recursive decoding."""
    if not isinstance(value, str):
        raise ValueError('Manifest wire value is not a string')
    data = value.encode('utf-8'); result = bytearray(); index = 0
    while index < len(data):
        if (data[index] == 37 and index + 2 < len(data)
                and all(byte in b'0123456789abcdefABCDEF' for byte in data[index + 1:index + 3])):
            result.append(int(data[index + 1:index + 3], 16)); index += 3
        else:
            result.append(data[index]); index += 1
    if 0 in result:
        raise ValueError('NUL in decoded manifest value')
    return result.decode('utf-8')


def wire_manifest(package):
    """Input and emitted manifests use wire strings; callers retain semantic expectations."""
    result = dict(package)
    result['scripts'] = {name: wire_encode(body) for name, body in package['scripts'].items()}
    if 'desc' in result:
        result['desc'] = wire_encode(result['desc'].strip(' \t\r\n\v\f'))
    if 'files' in result:
        result['files'] = {wire_encode(name): value for name, value in result['files'].items()}
    return result


def _fingerprint(value):
    if not isinstance(value, str):
        return {'type': type(value).__name__}
    data = value.encode('utf-8')
    return {'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()}


def hook_bindings(scripts):
    return {name: {'semantic': _fingerprint(body), 'wire': _fingerprint(wire_encode(body))}
            for name, body in scripts.items()}


def validate_hooks(actual, expected):
    # Native pkg omits an empty scripts mapping; no required hooks are waived.
    if actual is None and expected == {}:
        actual = {}
    # Exact canonical wire equality AND a separate single-decoded semantic comparison.
    valid = isinstance(actual, dict) and set(actual) == set(expected)
    diagnostics = {}
    for name in sorted(expected):
        observed = actual.get(name) if isinstance(actual, dict) else None
        try:
            decoded = wire_decode(observed)
        except (ValueError, UnicodeError):
            decoded = None
        wanted = expected[name]; wire = wire_encode(wanted)
        representation = ('canonical-wire' if observed == wire else
                          'unencoded-semantic' if observed == wanted else
                          'double-encoded' if observed == wire_encode(wire) else 'different-or-missing')
        diagnostics[name] = {'representation': representation,
            'expected_semantic': _fingerprint(wanted), 'actual_decoded': _fingerprint(decoded),
            'expected_wire': _fingerprint(wire), 'actual_wire': _fingerprint(observed)}
        valid = valid and observed == wire and decoded == wanted
    if not valid:
        # Fixed hook names, lengths and hashes only; never emit script bodies or unknown keys.
        raise ValueError('Lifecycle hook wire/semantic mismatch: ' + json.dumps(diagnostics, sort_keys=True))


def validate_full_manifest(full, expected_package, files):
    wire = wire_manifest(expected_package)
    for key in ['name', 'version', 'origin', 'prefix', 'abi', 'arch', 'deps', 'annotations', 'desc']:
        default = {} if key in ['deps', 'annotations'] else None
        if full.get(key, default) != wire.get(key, default):
            raise ValueError('Package manifest identity differs: ' + key)
    validate_hooks(full.get('scripts'), expected_package['scripts'])
    actual_files = full.get('files', {})
    if not isinstance(actual_files, dict) or set(actual_files) != {wire_encode(name) for name in files}:
        raise ValueError('Manifest wire payload inventory differs from the stage')
    decoded = [wire_decode(name) for name in actual_files]
    if len(set(decoded)) != len(decoded) or set(decoded) != set(files):
        raise ValueError('Manifest decoded payload inventory differs from the stage')


def _object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('Duplicate manifest key: ' + key)
        result[key] = value
    return result


def validate_manifests(blobs, expected_package, files):
    if set(blobs) != set(METADATA):
        raise ValueError('Both package manifests are required')
    values = {name: json.loads(data, object_pairs_hook=_object) for name, data in blobs.items()}
    compact, full = (values[name] for name in METADATA)
    if not isinstance(compact, dict) or not isinstance(full, dict):
        raise ValueError('Package manifests must be objects')
    for key in ['name', 'version', 'origin', 'prefix', 'abi', 'arch', 'deps', 'annotations']:
        wanted = expected_package.get(key, {} if key in ['deps', 'annotations'] else None)
        for manifest in [compact, full]:
            if manifest.get(key, {} if key in ['deps', 'annotations'] else None) != wanted:
                raise ValueError('Package manifest identity differs: ' + key)
    validate_full_manifest(full, expected_package, files)
    # Native compact manifests intentionally omit files and scripts.
    if compact.get('scripts') not in (None, {}):
        validate_hooks(compact['scripts'], expected_package['scripts'])
    for key in set(compact) & set(full) - {'files', 'directories', 'scripts', 'config'}:
        if compact[key] != full[key]:
            raise ValueError('Package manifests disagree: ' + key)
    return {name: hashlib.sha256(data).hexdigest() for name, data in blobs.items()}


def _checked_member(member, files, epoch, strict):
    if member.type not in (tarfile.REGTYPE, tarfile.AREGTYPE) or member.linkname:
        raise ValueError('Non-regular archive member: ' + member.name)
    if member.devmajor or member.devminor or member.sparse is not None:
        raise ValueError('Unexpected device or sparse archive metadata')
    if member.uname != 'root' or member.gname != 'wheel':
        raise ValueError('Unexpected archive owner labels: ' + member.name)
    if set(member.pax_headers) - {'path', 'mtime'}:
        raise ValueError('Unexpected extended archive metadata: ' + member.name)
    if member.pax_headers.get('path', member.name) != member.name:
        raise ValueError('Conflicting extended pathname')
    numeric = (member.uid, member.gid)
    if member.name in METADATA:
        if numeric != (0, 0) or member.mode != 0o644 or member.mtime != 0 or member.size > MAX_METADATA:
            raise ValueError('Unsafe package metadata header: ' + member.name)
        return None
    path = PurePosixPath(member.name)
    if (not member.name.startswith('/usr/local/') or '..' in path.parts or '.' in member.name.split('/')
            or any(character in member.name for character in '\0\r\n')
            or str(path) != member.name or member.name not in files):
        raise ValueError('Unexpected payload path: ' + member.name)
    entry = files[member.name]
    if member.mode & 0o6022 or member.mode != entry['mode']:
        raise ValueError('Unsafe or changed payload mode: ' + member.name)
    if member.size != entry['size'] or member.mtime != epoch:
        raise ValueError('Changed payload size or timestamp: ' + member.name)
    allowed = {(0, 0)} if strict else {(0, 0), (65534, 65534)}
    if numeric not in allowed:
        raise ValueError('Unexpected numeric payload ownership: ' + member.name)
    return numeric


def inspect_tar(source, files, expected_package, epoch, output=None, strict=False):
    """Validate complete bytes/headers; optionally write a deterministic 0/0 tar."""
    seen = set()
    blobs = {}
    ownership = set()
    writer = tarfile.open(output, 'w', format=tarfile.PAX_FORMAT) if output is not None else None
    try:
        with tarfile.open(source, 'r:') as archive:
            for index, member in enumerate(archive):
                if member.name in seen:
                    raise ValueError('Duplicate archive member: ' + member.name)
                seen.add(member.name)
                numeric = _checked_member(member, files, epoch, strict)
                if index < 2:
                    if member.name != METADATA[index]:
                        raise ValueError('Package manifests must lead the archive in native order')
                elif member.name in METADATA:
                    raise ValueError('Late package metadata')
                if numeric is not None:
                    ownership.add(numeric)
                    if len(ownership) != 1:
                        raise ValueError('Mixed numeric payload ownership')
                with archive.extractfile(member) as handle:
                    if member.name in METADATA:
                        data = handle.read(MAX_METADATA + 1)
                        if len(data) != member.size:
                            raise ValueError('Truncated package metadata')
                        blobs[member.name] = data
                    else:
                        if len(blobs) != 2:
                            raise ValueError('Missing package manifests')
                        checksum = hashlib.sha256()
                        length = 0
                        for block in iter(lambda: handle.read(1024 * 1024), b''):
                            checksum.update(block); length += len(block)
                        if length != files[member.name]['size'] or checksum.hexdigest() != files[member.name]['sha256']:
                            raise ValueError('Payload bytes differ from the stage: ' + member.name)
                if writer is not None:
                    clean = tarfile.TarInfo(member.name)
                    clean.uid = clean.gid = 0
                    clean.uname, clean.gname = 'root', 'wheel'
                    clean.mode, clean.mtime, clean.size = member.mode, member.mtime, member.size
                    # Bytes are copied unchanged; no filesystem path is extracted.
                    with archive.extractfile(member) as handle:
                        writer.addfile(clean, handle)
            trailing_offset = archive.offset
        with open(source, 'rb') as handle:
            handle.seek(trailing_offset)
            for block in iter(lambda: handle.read(1024 * 1024), b''):
                if any(block):
                    raise ValueError('Nonzero data after the tar end marker')
        if seen != set(files) | set(METADATA):
            raise ValueError('Incomplete archive inventory')
        metadata_hashes = validate_manifests(blobs, expected_package, files)
        return {'files': len(files), 'incoming_payload_ownership': sorted(ownership),
                'metadata_sha256': metadata_hashes}
    finally:
        if writer is not None:
            writer.close()


def _codec(command, target, maximum):
    # A finite local file is processed; failure/timeout never publishes its output.
    def bound_output():
        _, hard = resource.getrlimit(resource.RLIMIT_FSIZE)
        limit = maximum if hard == resource.RLIM_INFINITY else min(maximum, hard)
        resource.setrlimit(resource.RLIMIT_FSIZE, (limit, limit))
        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    with open(target, 'wb') as handle:
        subprocess.run(command, stdout=handle, stderr=subprocess.PIPE, check=True, timeout=120,
                       preexec_fn=bound_output)
        handle.flush(); os.fsync(handle.fileno())
    if Path(target).stat().st_size > maximum:
        raise ValueError('Package codec output exceeded the frozen payload bound')


def normalize_package(package, files, expected_package, epoch, zstd='/usr/local/bin/zstd', validator=None):
    """Atomic publication only after strict revalidation and optional native reader."""
    package = Path(package)
    if package.is_symlink() or not package.is_file() or package.stat().st_nlink != 1:
        raise ValueError('Package input must be an ordinary private file')
    limit = sum(entry['size'] for entry in files.values()) + 4096 * (len(files) + 2) + 2 * MAX_METADATA + 10240
    with tempfile.TemporaryDirectory(prefix='.package-normalize.', dir=package.parent) as scratch:
        scratch = Path(scratch)
        raw, normalized, candidate, checked = (scratch / name for name in ['raw.tar', 'normalized.tar', 'candidate.tar.zst', 'checked.tar'])
        _codec([zstd, '-q', '-d', '-c', str(package)], raw, limit)
        original = inspect_tar(raw, files, expected_package, epoch, output=normalized)
        final = inspect_tar(normalized, files, expected_package, epoch, strict=True)
        if original['metadata_sha256'] != final['metadata_sha256']:
            raise ValueError('Normalization changed manifest bytes')
        _codec([zstd, '-q', '-19', '-T1', '-c', str(normalized)], candidate, limit)
        _codec([zstd, '-q', '-d', '-c', str(candidate)], checked, limit)
        if inspect_tar(checked, files, expected_package, epoch, strict=True) != final:
            raise ValueError('Compressed archive failed strict verification')
        if validator is not None:
            validator(candidate)
        os.replace(candidate, package)
        directory = os.open(package.parent, os.O_RDONLY | os.O_DIRECTORY)
        try: os.fsync(directory)
        finally: os.close(directory)
    return {'normalization': 'root-wheel numeric 0/0, exact staged modes/payload, unchanged manifests',
            'incoming_payload_ownership': original['incoming_payload_ownership'],
            'final_numeric_payload_ownership': final['incoming_payload_ownership'],
            'files': final['files'], 'metadata_sha256': final['metadata_sha256']}
