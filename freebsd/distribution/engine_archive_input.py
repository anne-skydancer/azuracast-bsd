"""Flatten only a contract-bound regular engine GNU-sparse 1.0 input.

This does not weaken the strict package validator: output is independently
validated as a dense ordinary tar before publication. No filesystem extraction.
"""
import copy
import hashlib
import io
import json
import os
from pathlib import Path
import tarfile
import tempfile

ENGINE = '/usr/local/bin/azuracast-engine'
SPARSE_KEYS = {'GNU.sparse.major','GNU.sparse.minor','GNU.sparse.name','GNU.sparse.realsize'}


def canonicalize(package, files, expected, epoch, validator):
    package = Path(package)
    if package.is_symlink() or not package.is_file() or package.stat().st_nlink != 1:
        raise ValueError('Engine archive copy must be a private regular file')
    limit = sum(entry['size'] for entry in files.values()) + 4096 * (len(files)+2) + 2*validator.MAX_METADATA + 10240
    original_sha = hashlib.sha256(package.read_bytes()).hexdigest()
    sparse_records = []
    metadata_hashes = {}
    with tempfile.TemporaryDirectory(prefix='.engine-dense.',dir=package.parent) as temp:
        temp = Path(temp)
        raw, dense, candidate = (temp/name for name in ('input.tar','dense.tar','candidate.pkg'))
        validator._codec(['/usr/local/bin/zstd','-q','-d','-c',str(package)],raw,limit)
        seen = set()
        with tarfile.open(raw,'r:') as source, tarfile.open(dense,'w',format=tarfile.PAX_FORMAT) as output:
            for member in source:
                if member.name in seen:
                    raise ValueError('Duplicate engine archive member')
                seen.add(member.name)
                clean = copy.copy(member)
                clean.pax_headers = dict(member.pax_headers)
                if member.sparse is not None:
                    if (member.name != ENGINE or member.type not in (tarfile.REGTYPE,tarfile.AREGTYPE)
                            or member.linkname or member.devmajor or member.devminor):
                        raise ValueError('Only a regular contract-bound engine sparse input is supported')
                    wanted = files[ENGINE]['size']
                    pax = member.pax_headers
                    if (set(pax)-{'path','mtime'} != SPARSE_KEYS or pax['GNU.sparse.major'] != '1'
                            or pax['GNU.sparse.minor'] != '0' or pax['GNU.sparse.name'] != ENGINE
                            or pax['GNU.sparse.realsize'] != str(wanted) or member.size != wanted
                            or pax.get('path',ENGINE) != ENGINE):
                        raise ValueError('Unknown engine sparse header representation')
                    if not member.sparse or len(member.sparse) > 65536:
                        raise ValueError('Invalid engine sparse extent count')
                    previous = 0
                    total = 0
                    for pair in member.sparse:
                        if not isinstance(pair,(tuple,list)) or len(pair) != 2:
                            raise ValueError('Invalid engine sparse extent')
                        offset,length = pair
                        if (type(offset) is not int or type(length) is not int or offset < previous
                                or length < 0 or offset < 0 or offset+length > wanted):
                            raise ValueError('Engine sparse extents are unordered, overlapping or out of bounds')
                        previous = offset+length
                        total += length
                    if not total:
                        raise ValueError('Engine sparse input has no data extents')
                    clean.sparse = None
                    clean.pax_headers = {key:value for key,value in pax.items() if key not in SPARSE_KEYS}
                    sparse_records.append({'path':ENGINE,'logical_size':wanted,'extent_count':len(member.sparse),
                        'extent_map_sha256':hashlib.sha256(json.dumps(member.sparse).encode()).hexdigest()})
                validator._checked_member(clean,files,epoch,strict=False)
                with source.extractfile(member) as stream:
                    data = stream.read(member.size+1)
                if len(data) != member.size:
                    raise ValueError('Engine archive logical payload size differs')
                if member.name not in validator.METADATA and hashlib.sha256(data).hexdigest() != files[member.name]['sha256']:
                    raise ValueError('Engine archive reconstructed payload checksum differs')
                if member.name in validator.METADATA:
                    metadata_hashes[member.name] = hashlib.sha256(data).hexdigest()
                output.addfile(clean,io.BytesIO(data))
            source.fileobj.seek(source.offset)
            for trailing in iter(lambda:source.fileobj.read(65536),b''):
                if any(trailing):
                    raise ValueError('Nonzero trailing engine archive data')
        inspected = validator.inspect_tar(dense,files,expected,epoch,strict=False)
        if inspected['metadata_sha256'] != metadata_hashes:
            raise ValueError('Engine dense canonicalization changed manifest bytes')
        validator._codec(['/usr/local/bin/zstd','-q','-19','-T1','-c',str(dense)],candidate,limit)
        os.replace(candidate,package)
    return {'original_sha256':original_sha,'dense_input_sha256':hashlib.sha256(package.read_bytes()).hexdigest(),
            'sparse_inputs':sparse_records,'payloads_rebuilt':False,'manifests_rewritten':False}
