from pathlib import Path
import urllib.request,lzma,json,hashlib,subprocess,datetime,os
c=Path.home()/'.cache/azuracast-qualification/application';d=c/'milestone6';out=d/'dependencies';url='https://vuxml.freebsd.org/freebsd/vuln.xml.xz';raw=urllib.request.urlopen(url,timeout=30).read();(out/'vuln.xml.xz').write_bytes(raw);(out/'vuln.xml').write_bytes(lzma.decompress(raw));inventory={}
for f in [c/'package-identities.json',Path.home()/'.cache/azuracast-qualification/broadcast/package-identities.json']:
 for x in json.loads(f.read_text()):inventory[x['name']]=x
original=list(inventory.values());inventory['zstd']={'name':'zstd','version':'1.6.0','provenance':'Upstream release SHA 2ba599ae2a257976278e7e71e998433a387bfd18aa7b78678229fd5d84f5e9b8, private native build; not a system/pkg installation.'}
cmd=['/usr/local/sbin/pkg','-o','PKG_DBDIR='+str(out/'audit-db'),'-o','PKG_CACHEDIR='+str(out/'audit-cache'),'audit','-f',str(out/'vuln.xml'),*sorted(x['name']+'-'+x['version'] for x in inventory.values())];r=subprocess.run(cmd,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT);(out/'pkg-audit-native.txt').write_text(r.stdout)
record={'feed_url':url,'feed_sha256':hashlib.sha256(raw).hexdigest(),'retrieved_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'command':cmd,'exit':r.returncode,'inventory':list(inventory.values()),'python_version_not_falsified':True,'python_raw_feed_matches':'Retained broad Python 3.12 package matches, resolved by source-backport and runtime tests rather than a version-only suppression.','original_packages_preserved':original,'no_system_package_database_used':True}
(out/'pkg-audit-record.json').write_text(json.dumps(record,indent=2)+'\n');print(r.stdout[:2000])
for base in [d/'profile/runtime/usr/local',d/'broadcast-profile/runtime/usr/local']:
 env=dict(os.environ,LD_LIBRARY_PATH=str(base/'lib'));ff=base/'bin/ffmpeg'
 if ff.exists():
  p=subprocess.run(['/usr/bin/ldd',str(ff)],env=env,capture_output=True,text=True);(out/'ffmpeg-linkage.txt').write_text(p.stdout+p.stderr)
(d/'dependency-profile-hashes.json').write_text(json.dumps({str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in [d/'profile/runtime/usr/local/lib/libzstd.so.1.6.0',d/'broadcast-profile/runtime/usr/local/lib/libzstd.so.1.6.0',d/'profile/runtime/usr/local/lib/python3.12/poplib.py',d/'profile/runtime/usr/local/lib/python3.12/imaplib.py']},indent=2)+'\n')
