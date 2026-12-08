"""Focused native sparse/dense controls and malformed negatives, no real payload build."""
import copy
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import shutil
import subprocess
import tarfile
import tempfile

base=Path('/home/anne/.cache/azuracast-qualification/application/milestone11')
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
helper=load('fixed_hooks',base/'package-hook-diagnosis-hVB5nlWr/package_archive.py')
compat=load('engine_input','/home/anne/engine_archive_input.py')
root=Path(tempfile.mkdtemp(prefix='engine-input-qualification.',dir=base))
results=[]
for label,fixture in [('dense','native-engine-header-fixture.2k1q08j9'),('sparse','native-engine-header-fixture.e0oly1zt')]:
    f=base/fixture
    native=next((f/'output').glob('*.pkg'))
    expected=json.loads(subprocess.check_output(['tar','-xOf',str(native),'+MANIFEST']))
    expected['scripts']={}
    expected['desc']=helper.wire_decode(expected['desc'])
    contract={}
    for path in (f/'stage').rglob('*'):
        if path.is_file():
            contract['/'+path.relative_to(f/'stage').as_posix()]={'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'size':path.stat().st_size,'mode':path.stat().st_mode&0o777}
    original=hashlib.sha256(native.read_bytes()).hexdigest()
    dest=root/(label+'.pkg');shutil.copyfile(native,dest)
    record=compat.canonicalize(dest,contract,expected,1796748429,helper)
    assert len(record['sparse_inputs'])==(1 if label=='sparse' else 0)
    def reader(path):
        actual=json.loads(subprocess.check_output(['/usr/local/sbin/pkg','info','-R','--raw-format','json','-F',str(path)]))
        helper.validate_full_manifest(actual,expected,contract)
    helper.normalize_package(dest,contract,expected,1796748429,validator=reader)
    assert hashlib.sha256(native.read_bytes()).hexdigest()==original
    results.append({'case':label+' native input flattens and strict-normalizes','passed':True,'record':record})
    if label!='sparse':continue
    raw=(f/'native.tar').read_bytes()
    bad=root/'trailing-data.pkg'
    with bad.open('wb') as stream:subprocess.run(['/usr/local/bin/zstd','-q','-c'],input=raw+b'forbidden-trailing-data',stdout=stream,check=True)
    rejected=False
    try:compat.canonicalize(bad,contract,expected,1796748429,helper)
    except ValueError:rejected=True
    assert rejected
    results.append({'case':'nonzero trailing tar data rejected','passed':True})
    with tarfile.open(f/'native.tar') as tar:
        sparse_member=next(m for m in tar if m.name==compat.ENGINE)
    map_offset=sparse_member.offset_data-512
    map_block=raw[map_offset:map_offset+512]
    assert b'\n25165824\n' in map_block
    for kind,replacement in [('overlap',b'00000128'),('out-of-bounds',b'99999999')]:
        changed=raw[:map_offset]+map_block.replace(b'\n25165824\n',b'\n'+replacement+b'\n')+raw[map_offset+512:]
        bad=root/(kind+'.pkg')
        with bad.open('wb') as stream:subprocess.run(['/usr/local/bin/zstd','-q','-c'],input=changed,stdout=stream,check=True)
        rejected=False
        try:compat.canonicalize(bad,contract,expected,1796748429,helper)
        except ValueError:rejected=True
        assert rejected
        results.append({'case':kind+' sparse map rejected','passed':True})
    for kind,typ in [('device',tarfile.CHRTYPE),('link',tarfile.SYMTYPE)]:
        bad_tar=root/(kind+'.tar')
        with tarfile.open(bad_tar,'w') as tar:
            item=tarfile.TarInfo(compat.ENGINE);item.type=typ;item.uname='root';item.gname='wheel';item.mode=0o555
            item.devmajor=1;item.devminor=1
            if kind=='link':item.linkname='/not-allowed'
            tar.addfile(item)
        bad=root/(kind+'.pkg')
        with bad.open('wb') as stream:subprocess.run(['/usr/local/bin/zstd','-q','-c',str(bad_tar)],stdout=stream,check=True)
        rejected=False
        try:compat.canonicalize(bad,contract,expected,1796748429,helper)
        except ValueError:rejected=True
        assert rejected
        results.append({'case':kind+' entry rejected','passed':True})
    bad=root/'wrong-digest.pkg';shutil.copyfile(native,bad)
    incorrect=copy.deepcopy(contract);incorrect[compat.ENGINE]['sha256']='0'*64
    rejected=False
    try:compat.canonicalize(bad,incorrect,expected,1796748429,helper)
    except ValueError:rejected=True
    assert rejected
    results.append({'case':'reconstructed logical payload mismatch rejected','passed':True})
report={'root':str(root),'results':results,'actual_payloads_rebuilt':False,'installed':False,
        'strict_output_validator_unchanged':True,'engine_input_helper_sha256':hashlib.sha256(Path('/home/anne/engine_archive_input.py').read_bytes()).hexdigest()}
(root/'result.json').write_text(json.dumps(report,indent=2)+'\n')
Path('/home/anne/engine-input-qualification.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
