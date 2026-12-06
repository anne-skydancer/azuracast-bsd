from pathlib import Path
import json,subprocess,hashlib,tarfile,gzip,io,os
r=Path('/repos/azuracast-bsd');c=Path.home()/'.cache/azuracast-qualification/application/milestone11';cache=c/'installed-cli-handoff';source=r/'build/qualification/m11-installed-cli';audit=r/'audit/2026-12-06/milestone-11/installed-cli';source.mkdir(parents=True,exist_ok=True);audit.mkdir(parents=True,exist_ok=True)
inventory=json.loads((cache/'package-closure.json').read_text());script=(c/'administrator-template.sh').read_text()
(source/'administrator.sh.in').write_text(script)
(audit/'ADMINISTRATOR-PROCEDURE.md.in').write_bytes((c/'administrator-procedure-template.md').read_bytes())
for token,file in [('LEDGER_SHA','packages.sha256'),('LIST_SHA','packages.list'),('IDENTITY_SHA','packages.identity')]:script=script.replace('@'+token+'@',hashlib.sha256((cache/file).read_bytes()).hexdigest())
script=script.replace('@PKG_STATIC_SHA@',inventory['pkg_static_sha256']);assert '@PKG_STATIC' not in script
(source/'administrator.sh').write_text(script)
for name in ['package-closure.json','packages.sha256','packages.list','packages.identity']:(source/name).write_bytes((cache/name).read_bytes())
subprocess.run(['/bin/sh','-n',source/'administrator.sh'],check=True)
checks={}
for mode,expected in [('--help',0),('preflight',1),('install-dependencies',1)]:
 cmd=['/bin/sh',str(source/'administrator.sh'),mode];p=subprocess.run(cmd,capture_output=True,text=True);checks[mode]={'command':cmd,'exit':p.returncode,'stdout':p.stdout,'stderr':p.stderr};assert p.returncode==expected,(mode,p.stdout,p.stderr)
 if mode!='--help':assert 'Wrong hostname' in p.stderr
# Native package-manager argument/version check in a private EMPTY package DB, never the build jail DB.
probe=cache/'pkg-tool-probe';probe.mkdir(mode=0o700,exist_ok=True);binary=probe/'pkg-static';archive=Path(inventory['frozen_source_directory'])/inventory['pkg_archive']
if not binary.exists():binary.write_bytes(subprocess.check_output(['/usr/bin/tar','-xOf',archive,inventory['pkg_static_member']]));binary.chmod(0o500)
assert hashlib.sha256(binary.read_bytes()).hexdigest()==inventory['pkg_static_sha256']
(probe/'empty-repositories').mkdir(exist_ok=True);(probe/'empty-package-db').mkdir(exist_ok=True)
(probe/'pkg.conf').write_text('PKG_DBDIR: "'+str(probe/'empty-package-db')+'";\nREPO_AUTOUPDATE: false;\nHANDLE_RC_SCRIPTS: false;\nPKG_ENABLE_PLUGINS: false;\n')
for args,expected in [(['-v'],0),(['-N','query','-a','%n|%v|%o'],1)]:
 cmd=list(map(str,[binary,'-C',probe/'pkg.conf','-R',probe/'empty-repositories',*args]));p=subprocess.run(cmd,env={'PATH':'/sbin:/bin:/usr/sbin:/usr/bin'},capture_output=True,text=True);checks['pkg '+args[0]]={'command':cmd,'exit':p.returncode,'stdout':p.stdout,'stderr':p.stderr};assert p.returncode==expected,(args,p.returncode,p.stdout,p.stderr)
assert not (probe/'empty-package-db/local.sqlite').exists()
(audit/'preparation-checks.json').write_text(json.dumps({'scope':'Shell syntax, actual wrong-jail denial and private empty-DB pkg-static probe only; no root/target-jail installation executed.','checks':checks,'empty_probe_db_not_created':True},indent=2)+'\n')
(source/'README.md').write_text('# Disposable installed CLI prerequisites\n\nAdministrator-only, azuracast-test only. The default mode is system preflight.\n\nUse the full procedure in audit/2026-12-06/milestone-11/installed-cli/ADMINISTRATOR-PROCEDURE.md. This bundle installs no AzuraCast application and does not qualify the installed CLI. Runtime package scripts are preserved; the only supported installation mode is the explicitly selected offline dependency prerequisite batch. No application services are enabled or started; standard package hooks may refresh linker caches.\n')
names=['administrator.sh','README.md','packages.sha256','packages.list','packages.identity','package-closure.json']
def archive_bytes():
 result=io.BytesIO()
 with gzip.GzipFile(fileobj=result,mode='wb',mtime=0,filename='') as gz:
  with tarfile.open(fileobj=gz,mode='w') as archive:
   for name in sorted(names):
    data=(source/name).read_bytes();entry=tarfile.TarInfo(name);entry.size=len(data);entry.mode=0o500 if name.endswith('.sh') else 0o400;entry.uid=0;entry.gid=0;entry.uname='root';entry.gname='wheel';entry.mtime=0;archive.addfile(entry,io.BytesIO(data))
 return result.getvalue()
payload=archive_bytes();assert payload==archive_bytes();bundle=c/'m11-cli-prerequisites-v1.tar.gz';bundle.write_bytes(payload);sha=hashlib.sha256(payload).hexdigest();scriptsha=hashlib.sha256((source/'administrator.sh').read_bytes()).hexdigest()
doc=(c/'administrator-procedure-template.md').read_text().replace('@BUNDLE_SHA@',sha).replace('@SCRIPT_SHA@',scriptsha);(audit/'ADMINISTRATOR-PROCEDURE.md').write_text(doc)
(audit/'bundle-manifest.json').write_text(json.dumps({'source_baseline':'3acdb0cb2b0a1eaff0a0d7ae835cd46dd48d3b92','archive':str(bundle),'sha256':sha,'repeated_archive_generation_identical':True,'administrator_script_sha256':scriptsha,'members':{name:hashlib.sha256((source/name).read_bytes()).hexdigest() for name in names},'package_count':inventory['runtime_plus_pkg_count'],'all_build_packages':inventory['package_count_total'],'target':{'name':'azuracast-test','initial_jid':24,'host_root':'/jails/azuracast-test','hostname':'azuracast-test.skydancerfamily.net','ipv4':'10.8.0.101','userland':'15.1-RELEASE-p8','repository':'/packages/m11'},'privileged_execution_performed':False,'qualification_complete':False},indent=2)+'\n')
# Keep the generator and its read-only inventory recipe reproducible; no system package changes.
for src,dst in [('cli-qualification-inventory.py','inventory.py'),('cli-qualification-prepare.py','prepare.py')]:
 (audit/dst).write_bytes((c/src).read_bytes())
subprocess.run(['git','diff','--check'],cwd=r,check=True)
print(json.dumps({'bundle':str(bundle),'sha256':sha,'script_sha256':scriptsha,'package_count':26,'bytes':len(payload),'preparation_checks':{k:v['exit'] for k,v in checks.items()}},indent=2))
