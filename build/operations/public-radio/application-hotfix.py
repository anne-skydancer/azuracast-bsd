"""Frozen application hotfix payload. No package or database operation; called by the reviewed host job."""
import hashlib,io,json,os,shutil,stat,tarfile,tempfile
from pathlib import Path
MANIFEST='/usr/local/share/azuracast/web/static/vite_dist/.vite/manifest.json'
def sha(data):return hashlib.sha256(data).hexdigest()
def protected(path,directory=False):
 for parent in path.parents:
  s=parent.lstat()
  if not stat.S_ISDIR(s.st_mode) or s.st_uid!=0 or s.st_mode&0o022:raise RuntimeError('Unsafe application ancestor')
 s=path.lstat()
 if (not stat.S_ISDIR(s.st_mode) if directory else not stat.S_ISREG(s.st_mode)) or s.st_uid!=0 or s.st_mode&0o022 or (not directory and s.st_nlink!=1):raise RuntimeError('Unsafe application payload')
 return s

def load(bundle,expected,revision,count):
 data=Path(bundle).read_bytes()
 if len(data)>40*2**20 or sha(data)!=expected:raise RuntimeError('Frozen hotfix checksum differs')
 with tarfile.open(fileobj=io.BytesIO(data)) as archive:
  entries=archive.getmembers();names=[m.name for m in entries]
  if len(names)!=len(set(names)) or any(not m.isfile() or m.size>15*2**20 for m in entries):raise RuntimeError('Unsafe hotfix inventory')
  raw={m.name:archive.extractfile(m).read() for m in entries}
 plan=json.loads(raw.pop('plan.json'));records=plan['records'];payload={}
 if plan['source_revision']!=revision or len(records)!=count:raise RuntimeError('Unexpected frozen application source')
 for name,item in records.items():
  if not name.startswith('/usr/local/share/azuracast/') and name!='/usr/local/bin/azuracast-engine':raise RuntimeError('Out-of-scope hotfix path')
  if '..' in Path(name).parts or item['mode'] not in [0o444,0o555]:raise RuntimeError('Invalid payload path or mode')
  if item['after'] is not None:
   data=raw.pop('payload/'+name.lstrip('/'))
   if sha(data)!=item['after']:raise RuntimeError('Frozen hotfix member differs')
   payload[name]=data
 if raw:raise RuntimeError('Unexpected hotfix member')
 return plan,payload

def prepare(base,bundle,expected,work,revision,count):
 plan,payload=load(bundle,expected,revision,count);records=plan['records'];backups=work/'application-backup';backups.mkdir(mode=0o700)
 previous={}
 for name,digest in plan['old_assets'].items():
  p=base/'usr/local/share/azuracast/web/static/vite_dist'/name;protected(p)
  if sha(p.read_bytes())!=digest:raise RuntimeError('Installed frontend baseline changed')
 for index,(name,item) in enumerate(records.items()):
  p=base/name.lstrip('/')
  if item['before'] is None:
   if os.path.lexists(p):raise RuntimeError('Unexpected existing hotfix destination')
   ancestor=p.parent
   while not ancestor.exists():
    if ancestor.is_symlink():raise RuntimeError('Symlink application destination')
    ancestor=ancestor.parent
   protected(ancestor,True);previous[name]=None
  else:
   s=protected(p);data=p.read_bytes()
   if sha(data)!=item['before']:raise RuntimeError('Installed application/engine differs from frozen baseline')
   dest=backups/str(index);dest.write_bytes(data);dest.chmod(0o400)
   previous[name]={'backup':str(dest),'uid':s.st_uid,'gid':s.st_gid,'mode':stat.S_IMODE(s.st_mode),'sha256':item['before']}
 (work/'hotfix-plan.json').write_text(json.dumps(plan,indent=2)+'\n')
 (work/'application-backups.json').write_text(json.dumps(previous,indent=2)+'\n')
 if shutil.disk_usage(work).free<128*2**20 or shutil.disk_usage(base/'usr/local').free<128*2**20:raise RuntimeError('Insufficient hotfix recovery space')
 return plan,payload,previous

def atomic(base,name,data,mode,uid=0,gid=0):
 p=base/name.lstrip('/');missing=[];parent=p.parent
 while not parent.exists():
  if parent.is_symlink():raise RuntimeError('Symlink hotfix parent')
  missing.append(parent);parent=parent.parent
 protected(parent,True)
 for parent in reversed(missing):parent.mkdir(mode=0o755)
 protected(p.parent,True)
 if os.path.lexists(p):protected(p)
 fd,tmp=tempfile.mkstemp(prefix='.radio-update-',dir=p.parent)
 with os.fdopen(fd,'wb') as f:f.write(data);f.flush();os.fsync(f.fileno())
 os.chown(tmp,uid,gid);os.chmod(tmp,mode);os.replace(tmp,p)

def apply(base,plan,payload):
 for name,item in sorted(plan['records'].items(),key=lambda row:row[0]==MANIFEST):
  if item['after'] is None:
   p=base/name.lstrip('/');protected(p);p.unlink()
  else:atomic(base,name,payload[name],item['mode'])
 verify(base,plan)

def verify(base,plan):
 for name,item in plan['records'].items():
  p=base/name.lstrip('/')
  if item['after'] is None:
   if os.path.lexists(p):raise RuntimeError('Removed integration still exists')
  else:
   s=protected(p)
   if sha(p.read_bytes())!=item['after'] or stat.S_IMODE(s.st_mode)!=item['mode']:raise RuntimeError('Applied payload differs')

def restore(base,previous):
 # Restore the old manifest last, retaining no active reference to incomplete assets.
 for name,item in sorted(previous.items(),key=lambda row:row[0]==MANIFEST):
  p=base/name.lstrip('/')
  if item is None:
   if os.path.lexists(p):protected(p);p.unlink()
  else:
   data=Path(item['backup']).read_bytes()
   if sha(data)!=item['sha256']:raise RuntimeError('Private rollback copy differs')
   atomic(base,name,data,item['mode'],item['uid'],item['gid'])
