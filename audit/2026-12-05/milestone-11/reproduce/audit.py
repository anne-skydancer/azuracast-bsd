"""M11 read-only distribution audit of accepted sources, package inputs and private profiles."""
from pathlib import Path
import subprocess,json,hashlib,os,platform
r=Path('/repos/azuracast-bsd');c=Path.home()/'.cache/azuracast-qualification/application';d=c/'milestone11';d.mkdir(mode=0o700,exist_ok=True);a=r/'audit/2026-12-05/milestone-11';a.mkdir(parents=True,exist_ok=True)
def call(args,cwd=None):
 p=subprocess.run(list(map(str,args)),cwd=cwd,capture_output=True,text=True,timeout=30);return {'command':list(map(str,args)),'exit':p.returncode,'stdout':p.stdout,'stderr':p.stderr}
head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=r,text=True).strip();assert head=='552507d786a666011aab35f4f50504243ad15298'
profile=c/'milestone6/profile';ports=c/'milestone5e/upstream/ports-source';snapshot=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ports,text=True).strip()
report={'accepted_base':head,'uid':os.getuid(),'platform':platform.platform(),'native_pkg':call(['/usr/local/sbin/pkg','--version']),'system_packages':call(['/usr/local/sbin/pkg','query','-a','%n|%v|%o|%L']),'php_modules':call([profile/'bin/php','-m']),'ports_snapshot':snapshot,'ports_sparse':call(['git','sparse-checkout','list'],ports),'pkg_base_capabilities':call(['/usr/local/sbin/pkg','create','--help'])}
(a/'native-audit-capabilities.json').write_text(json.dumps(report,indent=2)+'\n')
selected=['ftp/sftpgo/Makefile','ftp/sftpgo/distinfo','ftp/sftpgo/files/sftpgo.in','lang/go127/Makefile','audio/icecast/Makefile','audio/icecast/distinfo','UIDs','GIDs'];inputs={}
for name in selected:
 p=call(['git','show',snapshot+':'+name],ports)
 if p['exit']:inputs[name]=p;continue
 target=d/'ports-reference'/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_text(p['stdout']);inputs[name]={'sha256':hashlib.sha256(p['stdout'].encode()).hexdigest(),'bytes':len(p['stdout'].encode())}
(a/'ports-reference-manifest.json').write_text(json.dumps({'snapshot':snapshot,'source':'https://git.FreeBSD.org/ports.git','files':inputs},indent=2)+'\n')
archives=[];seen=set()
for folder in [c/'packages/All',c/'milestone6/dependencies/pkg-cache',c/'milestone7/frontend-packages',c/'milestone7/packages']:
 if not folder.exists():continue
 for path in sorted(folder.rglob('*.pkg')):
  if path.name in seen:continue
  seen.add(path.name);p=call(['/usr/bin/tar','-xOf',path,'+COMPACT_MANIFEST'])
  if p['exit']:continue
  m=json.loads(p['stdout']);archives.append({k:m.get(k)for k in ['name','version','origin','abi','arch','prefix','licenselogic','licenses','deps','options','shlibs_required','annotations']})
(a/'cached-package-metadata.json').write_text(json.dumps(archives,indent=2)+'\n')
components={
 'php':{'class':'existing runtime package','qualified':'8.5.13','origin':'lang/php85','license':'PHP301','note':'Required extensions from Composer plus qualified FPM/CLI; no development tools at installation.'},
 'composer':{'class':'build-only','qualified':'exact lockfile','license':'Per-package identities in composer.lock','note':'M10 no-dev tree; Supervisor and XML-RPC remain development-only.'},
 'engine':{'class':'application package component','qualified':'accepted M9 binary','license':'Project license and Cargo dependencies','note':'No source changes authorized without demonstrated installed-runtime defect.'},
 'helper':{'class':'application package component','qualified':'accepted M10 closefrom/daemon boundary','license':'Project license','note':'Build native, non-setuid; verify installed owner/mode.'},
 'ffmpeg':{'class':'existing runtime package','qualified':'9.0.2','origin':'multimedia/ffmpeg','license':'GPL-compatible configured build; inspect package options','note':'Actual MP3/Vorbis/AAC encoders and HLS; stock package equivalence not assumed.'},
 'icecast':{'class':'separately packaged corrected native dependency','qualified':'2.5.0 with accepted listener-lock patch','origin':'audio/icecast overlay','license':'GPLv2','note':'New reproducible patched package and shutdown regression required.'},
 'postgresql':{'class':'runtime client / administrator-provided capability','qualified':'18.7','license':'PostgreSQL','note':'Local or external; app package must never initialize/destroy a server cluster.'},
 'valkey':{'class':'runtime dependency / administrator-managed service','qualified':'9.1.3','license':'BSD3CLAUSE','note':'Retain authenticated readiness; local/external configuration.'},
 'nginx':{'class':'existing runtime package','qualified':'1.30.8','license':'BSD2CLAUSE','note':'Application-owned instance, not competing stock rc owner; TLS/reverse proxy qualification required.'},
 'sftpgo':{'class':'mandatory native SFTP capability, administrator-disableable listener','qualified':None,'legacy_pin':'2.6.4','origin':'ftp/sftpgo','license':'Review selected source license','note':'Existing app credentials/ownership/storage retained. Legacy pin is not a qualified safe target; advisory and callback compatibility review required.'},
 'centrifugo':{'class':'retained parity dependency, feature qualification required','qualified':None,'legacy_pin':'6.9.0','license':'Review selected source license','note':'Actual service hardcodes loopback publish API 6025; legacy config exposes insecure admin/internal listeners, not an installed production template.'},
 'go':{'class':'build-only','qualified':None,'origin':'lang/go127 or selected compatible toolchain','license':'BSD3CLAUSE','note':'Build SFTPGo/Centrifugo only. No interpreter/orchestration layer or Rust port.'},
 'frontend':{'class':'application package build artifact','qualified':'accepted npm lockfile; native type check only at M10','license':'Project and npm dependency licenses','note':'Actual Vite production build must be constructed; Node/npm build-only.'},
 'zstd':{'class':'corrected runtime dependency','qualified':'1.6.0 private build','license':'BSD3CLAUSE/GPLv2 alternative','note':'Private replaced library is not a reproducible package. Preserve accepted correction in a native dependency package.'},
 'python':{'class':'qualification/build unless actual runtime dependency requires it','qualified':'3.12.16 with accepted imap/pop backports in private profile','license':'Python-2.0','note':'No Supervisor production requirement; derive whether packaged runtime still needs Python transitively before declaring it required.'},
 'base':{'class':'base system','qualified':'FreeBSD 15.1-RELEASE-p7','license':'FreeBSD base licenses','note':'rc.subr/service/sysrc, daemon, ps/procstat/sockstat, cron/newsyslog. No new resident controller.'},
 'obsolete':{'class':'obsolete upstream/install dependencies','qualified':None,'note':'No MySQL/MariaDB, SHOUTcast, Stereo Tool, Docker, Linuxulator, runtime compilers, production Supervisor or installation-time source downloads.'}}
(a/'component-ledger-initial.json').write_text(json.dumps(components,indent=2)+'\n')
print('Read-only audit:',len(archives),'cached package identities;',len(components),'component dispositions; ports',snapshot)
