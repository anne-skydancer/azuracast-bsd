from pathlib import Path
import hashlib,json,gzip,tarfile,io,subprocess
r=Path('/repos/azuracast-bsd');d=Path.home()/'.cache/azuracast-qualification/application/milestone11';p=r/'build/ports/m11_prepare.py';s=p.read_text();origins='audio/icecast-azuracast\nftp/sftpgo\narchivers/zstd\n';readme='''M11 dependency inputs, not an installed distribution.

Base ports are pinned by overlay-inputs.json. The custom Icecast package preserves the accepted listener-lock patch and uses a distinct package name/origin. It intentionally conflicts with stock Icecast because both own the same files; it does not conflict with unrelated packages.

SFTPGo is mandatory production capability but remains functionally unqualified. zstd uses the pinned stock 1.6.0 port. Neither native package installation nor service enablement is performed by this input tree. AzuraCast-owned Icecast/SFTPGo instances must use azuractl; do not enable competing standalone rc owners.

Use native Poudriere 3.4.8 and the administrator-controlled dependency batch. No root privileges are granted to the engineering account. No application deployment or actual installed qualification is claimed.
'''
needle="files={str(x.relative_to(output))";assert needle in s;s=s.replace(needle,"(output/'dependency-origins').write_text("+repr(origins)+")\n(output/'README').write_text("+repr(readme)+")\n"+needle,1);p.write_text(s);o=r/'build/ports/m11-overlay';(o/'dependency-origins').write_text(origins);(o/'README').write_text(readme);m=json.loads((o/'overlay-inputs.json').read_text());m['overlay_files']={str(x.relative_to(o)):hashlib.sha256(x.read_bytes()).hexdigest()for x in sorted(o.rglob('*'))if x.is_file()and x.name!='overlay-inputs.json'};(o/'overlay-inputs.json').write_text(json.dumps(m,indent=2)+'\n')
def archive():
 buffer=io.BytesIO()
 with gzip.GzipFile(fileobj=buffer,mode='wb',mtime=0,filename='')as gz:
  with tarfile.open(fileobj=gz,mode='w',format=tarfile.PAX_FORMAT)as tar:
   for path in sorted(o.rglob('*')):
    if path.is_symlink():raise RuntimeError('No symlink build input permitted')
    info=tar.gettarinfo(str(path),arcname=str(path.relative_to(r)));info.uid=info.gid=0;info.uname='root';info.gname='wheel';info.mtime=0;info.mode=0o755 if path.is_dir()else 0o644
    if path.is_file():
     with path.open('rb')as f:tar.addfile(info,f)
    else:tar.addfile(info)
 return buffer.getvalue()
first=archive();assert first==archive();target=d/'m11-dependency-overlay.tar.gz';target.write_bytes(first);record={'file':str(target),'sha256':hashlib.sha256(first).hexdigest(),'size':len(first),'input_archive_repeat_bytes_identical':True,'scope':'Ports input archive only, not package construction. Package builds remain administrator-controlled.'};(d/'dependency-overlay-archive.json').write_text(json.dumps(record,indent=2)+'\n');print(json.dumps(record))
