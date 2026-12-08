"""Read-only installed payload validation against a fixed reviewed archive."""
import argparse,hashlib,json,os,stat,subprocess,tarfile
from pathlib import Path,PurePosixPath
QUALIFIED_DELTAS={'/usr/local/share/azuracast/backend/bin/azuractl':'100caac2fe12a1f0cbc31c6128fbc53bc39a44c041a42b91578f9a29760434fd',
'/usr/local/share/azuracast/backend/src/Bootstrap/NativeConfiguration.php':'6c1d733ebc2ff11972b2a27c8d4c949efae94cbac33d8debfcf59ac2596a76e6'}

def expected_file(name, mode, archive_hash, archive_mode):
 if mode=='registered-with-deltas' and name in QUALIFIED_DELTAS:
  return QUALIFIED_DELTAS[name],0o555
 return archive_hash,archive_mode

p=argparse.ArgumentParser();p.add_argument('inputs',type=Path);p.add_argument('mode',choices=['registered-with-deltas','exact']);a=p.parse_args()
if os.geteuid()!=0 or os.uname().nodename!='azuracast-test.skydancerfamily.net':p.error('Fixed qualification jail root only')
if a.inputs.parent!=Path('/var/db') or not a.inputs.name.startswith('m11-transactions-inputs.'):p.error('Fixed private inputs required')
deltas=QUALIFIED_DELTAS if a.mode=='registered-with-deltas' else {}
reference=a.inputs/'app-reference.pkg';seen=set();applied=set();total=0
proc=subprocess.Popen(['/usr/local/bin/zstd','-q','-d','-c',str(reference)],stdout=subprocess.PIPE)
try:
 with tarfile.open(fileobj=proc.stdout,mode='r|') as t:
  for m in t:
   if m.name in ['+MANIFEST','+COMPACT_MANIFEST']:continue
   n='/'+m.name.lstrip('/');rel=PurePosixPath(n)
   if not m.isfile() or not n.startswith('/usr/local/') or '..' in rel.parts or n in seen:raise RuntimeError('Invalid reference archive member')
   seen.add(n);total+=m.size
   if len(seen)>20000 or total>2**32:raise RuntimeError('Reference payload bound exceeded')
   path=Path(n)
   for parent in path.parents:
    info=parent.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid!=0 or info.st_mode&0o022:raise RuntimeError('Unsafe installed payload ancestor')
   fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
   try:
    info=os.fstat(fd)
    if not stat.S_ISREG(info.st_mode) or info.st_uid!=0 or info.st_gid!=0 or info.st_nlink!=1 or stat.S_IMODE(info.st_mode)!=expected_file(n,a.mode,None,m.mode)[1]:raise RuntimeError('Installed payload identity/mode differs: '+n)
    with os.fdopen(fd,'rb',closefd=False) as f:actual=hashlib.file_digest(f,'sha256').hexdigest()
   finally:os.close(fd)
   content=hashlib.sha256()
   with t.extractfile(m) as f:
    for chunk in iter(lambda:f.read(1048576),b''):content.update(chunk)
   expected=expected_file(n,a.mode,content.hexdigest(),m.mode)[0]
   if actual!=expected:raise RuntimeError('Installed payload differs: '+n)
   if n in deltas:applied.add(n)
 if proc.wait(timeout=30)!=0:raise RuntimeError('Reference decompression failed')
 if applied!=set(deltas) or len(seen)!=(14459 if a.mode=='registered-with-deltas' else 14460):raise RuntimeError('Incomplete exact installed application inventory')
 for path in Path('/usr/local/share/azuracast').rglob('*'):
  if path.is_symlink() or (path.is_file() and str(path) not in seen):raise RuntimeError('Unregistered installed application member')
 print(json.dumps({'status':'passed','files':len(seen),'mode':a.mode,'qualified_deltas':sorted(applied)}))
finally:
 if proc.poll() is None:proc.kill();proc.wait()
