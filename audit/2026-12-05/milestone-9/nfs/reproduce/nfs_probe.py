"""Recognize and probe only the administrator's disposable NFS export."""
from pathlib import Path
import subprocess,os,json,uuid,hashlib,time
base=Path.home()/'.cache/azuracast-qualification/application/milestone9';target=base/'mount-fixtures/network';result={'time':time.time(),'target':str(target),'scope':'only the dedicated /Multimedia/m9-qualification export; no capacity or server outage operations'}
result['df']=subprocess.check_output(['df','-T',str(target)],text=True)
assert '10.4.100.200:/Multimedia/m9-qualification' in result['df'] and 'nfs' in result['df'],result['df']
result['device']=target.stat().st_dev;result['parent_device']=target.parent.stat().st_dev;assert result['device']!=result['parent_device']
work=target/('probe-'+uuid.uuid4().hex);work.mkdir();a=work/'write';b=work/'renamed';payload=os.urandom(65536)
try:
 with a.open('xb') as f:f.write(payload);f.flush();os.fsync(f.fileno())
 assert a.read_bytes()==payload;a.rename(b);assert b.read_bytes()==payload;b.unlink();result['write_read_fsync_rename_delete']=True
finally:
 for p in [a,b]:
  if p.exists():p.unlink()
 work.rmdir()
(base/'nfs-recognition.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
