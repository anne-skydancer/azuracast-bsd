"""Two dummy payload files only; never rebuilds or installs application/engine."""
import json
import os
from pathlib import Path
import subprocess
import tarfile
import tempfile

base = Path('/home/anne/.cache/azuracast-qualification/application/milestone11')
root = Path(tempfile.mkdtemp(prefix='native-engine-header-fixture.',dir=base))
stage = root / 'stage'
files = {'usr/local/bin/azuracast-engine':(b'format-fixture-only\n',0o555),
         'usr/local/share/licenses/azuracast-engine/LICENSE.md':(b'license-format-fixture-only\n',0o444)}
plist = ['@owner root','@group wheel']
for name,(data,mode) in files.items():
    dest=stage/name
    dest.parent.mkdir(parents=True,exist_ok=True)
    dest.write_bytes(data)
    dest.chmod(mode)
    plist.extend(['@mode '+format(mode,'04o'),name.removeprefix('usr/local/')])
if os.environ.get('SPARSE_FIXTURE') == '1':
    dest=stage/'usr/local/bin/azuracast-engine'
    dest.chmod(0o755)
    with dest.open('wb') as stream:
        stream.write(b'sparse-format-fixture-start\n')
        stream.seek(24*1024*1024)
        stream.write(b'sparse-format-fixture-end\n')
    dest.chmod(0o555)
manifest=json.loads((base/'stereo-package-upgrade-20261208/engine-manifest.json').read_text())
manifest['name']='azuracast-engine-header-fixture'
manifest['origin']='local/azuracast-engine-header-fixture'
metadata=root/'metadata';metadata.mkdir()
(metadata/'+MANIFEST').write_text(json.dumps(manifest,indent=2)+'\n')
(metadata/'plist').write_text('\n'.join(plist)+'\n')
out=root/'output';out.mkdir()
command=['/usr/local/sbin/pkg','create','-n','-m',str(metadata),'-p',str(metadata/'plist'),'-r',str(stage),'-o',str(out),'-t','1796748429','-T','2']
subprocess.run(command,check=True,stdin=subprocess.DEVNULL)
package=next(out.glob('*.pkg'))
raw=root/'native.tar'
with raw.open('wb') as stream:
    subprocess.run(['/usr/local/bin/zstd','-q','-d','-c',str(package)],stdout=stream,check=True)
members=[]
with tarfile.open(raw) as tar:
    for member in tar:
        members.append({'name':member.name,'type':member.type.decode('ascii'),
                        'devmajor':member.devmajor,'devminor':member.devminor,'sparse':member.sparse,
                        'pax_headers':member.pax_headers,'uid':member.uid,'gid':member.gid,
                        'uname':member.uname,'gname':member.gname,'mode':oct(member.mode),'size':member.size})
result={'root':str(root),'sparse_fixture':os.environ.get('SPARSE_FIXTURE')=='1','command':command,'members':members,'actual_payloads_rebuilt':False,'installed':False}
(root/'headers.json').write_text(json.dumps(result,indent=2)+'\n')
Path('/home/anne/native-engine-header-fixture.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2))
