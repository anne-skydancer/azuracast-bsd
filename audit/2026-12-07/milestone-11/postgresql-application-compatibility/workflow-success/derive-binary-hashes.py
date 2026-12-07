from pathlib import Path
import json,subprocess,hashlib
r=Path('/repos/azuracast-bsd');c=Path.home()/'.cache/azuracast-qualification/application/milestone11';old=r/'audit/2026-12-06/milestone-11/postgresql-application-compatibility';out=r/'audit/2026-12-07/milestone-11/postgresql-application-compatibility/workflow-success'
inputs=json.loads((old/'prepared-inputs.json').read_text());packages={p['name']:p for p in inputs['packages']};manifests=json.loads((c/'runtime2-verified.wzfz4vc1/package-manifests.json').read_text());result={}
for path in ['/usr/local/bin/postgres','/usr/local/bin/initdb','/usr/local/bin/pg_ctl','/usr/local/bin/psql','/usr/local/bin/pg_dump','/usr/local/bin/php']:
 name='php85' if path.endswith('/php') else ('postgresql18-client' if path.endswith(('/psql','/pg_dump')) else 'postgresql18-server');p=packages[name];archive=Path(inputs['frozen_candidate_snapshot'])/'All'/p['filename'];assert hashlib.sha256(archive.read_bytes()).hexdigest()==p['sha256']
 full=json.loads(subprocess.check_output(['/usr/bin/tar','-xOf',str(archive),'+MANIFEST']));assert path in full['files'];
 data=subprocess.check_output(['/usr/bin/tar','-xOf',str(archive),path]);assert data.startswith(b'\x7fELF')
 result[path]={'package':name,'version':p['version'],'package_sha256':p['sha256'],'binary_payload_sha256':hashlib.sha256(data).hexdigest(),'bytes':len(data),'native_manifest_checksum':full['files'][path]}
record={'method':'SHA-256 computed from checksum-pinned package payloads on build-bsd. Administrator pkg check -s passed on installed target before workflow execution; binary hashes are payload-derived, not a separately captured target sha256 command.','binaries':result}
(out/'binary-payload-hashes.json').write_text(json.dumps(record,indent=2)+'\n')
print(json.dumps(record,indent=2))
