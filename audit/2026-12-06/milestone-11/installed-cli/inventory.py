from pathlib import Path
import json,subprocess,hashlib
base=Path('/usr/local/poudriere/data/packages/freebsd151-amd64-default-m11deps/All').resolve();out=Path.home()/'.cache/azuracast-qualification/application/milestone11/installed-cli-handoff';out.mkdir(mode=0o700,parents=True,exist_ok=True)
root=Path('/repos/azuracast-bsd');accepted=json.loads((root/'audit/2026-12-05/milestone-11/bootstrap-core/administrator-batch1-published-results.json').read_text())
assert base==Path(accepted['packages']['icecast-azuracast-2.5.0_2,1.pkg']['path']).parent,'Published repository generation changed; do not silently rebuild handoff v1.'
all_packages={}
for path in sorted(base.glob('*.pkg')):
 manifest=json.loads(subprocess.check_output(['/usr/bin/tar','-xOf',str(path),'+COMPACT_MANIFEST']))
 assert manifest['name'] not in all_packages,manifest['name']
 all_packages[manifest['name']]={'path':path,'manifest':manifest}
order=[];seen=set();active=set()
def visit(name,expected=None):
 assert name in all_packages,('missing dependency',name)
 item=all_packages[name];m=item['manifest'];assert expected is None or m['version']==expected,(name,expected,m['version'])
 assert m['abi']=='FreeBSD:15:amd64',(name,m['abi'])
 if name in seen:return
 assert name not in active,('dependency cycle',name)
 active.add(name)
 for dep,info in sorted(m.get('deps',{}).items()):
  assert all_packages[dep]['manifest']['origin']==info['origin']
  visit(dep,info['version'])
 active.remove(name);seen.add(name);order.append(name)
for root_name in ['pkg','icecast-azuracast','sftpgo','zstd']:visit(root_name)
selected=[]
for name in order:
 item=all_packages[name];p=item['path'];m=item['manifest'];full=json.loads(subprocess.check_output(['/usr/bin/tar','-xOf',str(p),'+MANIFEST']));hooks={k:v for k,v in full.items() if k not in m and k not in ['files','directories']};selected.append({'name':name,'version':m['version'],'origin':m['origin'],'filename':p.name,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'size':p.stat().st_size,'manifest':m,'additional_install_metadata':hooks})
pkg=all_packages['pkg']['path'];binary=subprocess.check_output(['/usr/bin/tar','-xOf',str(pkg),'/usr/local/sbin/pkg-static'])
assert all(i['filename']==i['name']+'-'+i['version']+'.pkg' for i in selected)
expected_ledger=root/'build/qualification/m11-installed-cli/packages.sha256'
if expected_ledger.exists():
 expected={line.split()[1]:line.split()[0] for line in expected_ledger.read_text().splitlines()}
 assert expected=={i['filename']:i['sha256'] for i in selected},'Frozen runtime closure changed; a new reviewed handoff is required.'
result={'scope':'Offline administrator dependency prerequisite only, not a main application package or completed CLI installer.','frozen_source_directory':str(base),'target_repository':'/packages/m11/All','package_count_total':len(all_packages),'runtime_plus_pkg_count':len(selected),'total_archive_bytes':sum(i['size'] for i in selected),'total_installed_flatsize_bytes':sum(i['manifest']['flatsize'] for i in selected),'roots':['pkg','icecast-azuracast','sftpgo','zstd'],'packages':selected,'pkg_static_member':'/usr/local/sbin/pkg-static','pkg_static_sha256':hashlib.sha256(binary).hexdigest(),'pkg_archive':pkg.name}
(out/'package-closure.json').write_text(json.dumps(result,indent=2)+'\n')
(out/'packages.sha256').write_text(''.join(i['sha256']+' '+i['filename']+'\n' for i in selected))
(out/'packages.list').write_text(''.join(i['filename']+'\n' for i in selected))
(out/'packages.identity').write_text(''.join(i['name']+'|'+i['version']+'|'+i['origin']+'\n' for i in selected))
print(json.dumps({'total':len(all_packages),'runtime_plus_pkg_count':len(selected),'order':order,'pkg_static_sha256':result['pkg_static_sha256']},indent=2))
for i in selected:
 if i['manifest'].get('scripts'):print('SCRIPTS',i['name'],json.dumps(i['manifest']['scripts']))
 if i['additional_install_metadata']:print('ADDITIONAL',i['name'],json.dumps(i['additional_install_metadata'])[:6000])
