"""Private native build prerequisites only: no system package installation."""
from pathlib import Path
import urllib.request,json,hashlib,subprocess,re,os
r=Path('/repos/azuracast-bsd');d=Path.home()/'.cache/azuracast-qualification/application/milestone11';dist=d/'distfiles';dist.mkdir(exist_ok=True,mode=0o700)
def download(url,target,expected=None):
 if not target.exists():
  with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'AzuraCast-BSD-native-build'}),timeout=120)as response,target.with_suffix(target.suffix+'.part').open('wb')as output:
   while block:=response.read(1048576):output.write(block)
  target.with_suffix(target.suffix+'.part').rename(target)
 digest=hashlib.sha256(target.read_bytes()).hexdigest()
 if expected and digest!=expected:raise RuntimeError('Source hash mismatch')
 return digest
manifest=json.loads((d/'go-toolchain-candidate.json').read_text());archive=manifest['archive'];path=dist/archive['filename'];download('https://go.dev/dl/'+archive['filename'],path,archive['sha256']);toolchain=d/'toolchain';toolchain.mkdir(exist_ok=True,mode=0o700)
if not(toolchain/'go/bin/go').exists():subprocess.run(['/usr/bin/tar','-xf',path,'-C',toolchain,'--no-same-owner'],check=True)
env=dict(os.environ,GOROOT=str(toolchain/'go'),GOTOOLCHAIN='local');version=subprocess.check_output([toolchain/'go/bin/go','version'],env=env,text=True).strip();assert manifest['version']in version
pin=json.loads((r/'audit/2026-12-05/milestone-11/component-source-pins.json').read_text())['sftpgo'];name='sftpgo_'+pin['tag']+'_src_with_deps.tar.xz';info=(d/'ports-reference/ftp/sftpgo/distinfo').read_text();expected=re.search(r'SHA256 \('+re.escape(name)+r'\) = ([a-f0-9]{64})',info);assert expected,info
source=dist/name;sha=download(f'https://github.com/drakkan/sftpgo/releases/download/{pin["tag"]}/{name}',source,expected[1]);work=d/'build-sftpgo';work.mkdir(exist_ok=True,mode=0o700)
if not(work/'go.mod').exists():subprocess.run(['/usr/bin/tar','-xf',source,'-C',work,'--no-same-owner'],check=True)
assert hashlib.sha256((work/'go.mod').read_bytes()).hexdigest()==pin['files']['go.mod']['sha256']
record={'go':manifest,'go_version':version,'sftpgo_source':{'url':f'https://github.com/drakkan/sftpgo/releases/download/{pin["tag"]}/{name}','sha256':sha,'matches_pinned_ports_distinfo':True,'go_mod_matches_pinned_git_source':True},'system_packages_modified':False};(d/'build-prerequisite-identities.json').write_text(json.dumps(record,indent=2)+'\n');print(version);print('Validated vendored SFTPGo source against pinned ports distinfo and pinned git go.mod')
