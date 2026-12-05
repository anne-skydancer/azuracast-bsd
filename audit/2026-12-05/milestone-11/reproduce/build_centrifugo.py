from pathlib import Path
import urllib.request,json,subprocess,hashlib,os,time
r=Path('/repos/azuracast-bsd');d=Path.home()/'.cache/azuracast-qualification/application/milestone11';pin=json.loads((r/'audit/2026-12-05/milestone-11/component-source-pins.json').read_text())['centrifugo'];archive=d/'distfiles'/('centrifugo-'+pin['commit']+'.tar.gz');url='https://codeload.github.com/centrifugal/centrifugo/tar.gz/'+pin['commit']
if not archive.exists():
 with urllib.request.urlopen(url,timeout=60)as response:archive.write_bytes(response.read())
work=d/'build-centrifugo';work.mkdir(exist_ok=True,mode=0o700)
if not(work/'go.mod').exists():subprocess.run(['/usr/bin/tar','-xf',archive,'-C',work,'--strip-components','1','--no-same-owner'],check=True)
assert hashlib.sha256((work/'go.mod').read_bytes()).hexdigest()==pin['files']['go.mod']['sha256'];env=dict(os.environ,GOROOT=str(d/'toolchain/go'),GOTOOLCHAIN='local',GOMAXPROCS='2',GOPATH=str(d/'gopath'),GOCACHE=str(d/'gocache'),CGO_ENABLED='0');command=[d/'toolchain/go/bin/go','build','-mod=readonly','-trimpath','-buildvcs=false','-p','2','-ldflags','-s -w','-o',d/'artifacts/bin/centrifugo','.'];at=time.monotonic()
with(d/'centrifugo-build.log').open('w')as log:p=subprocess.run(list(map(str,command)),cwd=work,env=env,stdout=log,stderr=subprocess.STDOUT)
record={'command':list(map(str,command)),'exit':p.returncode,'seconds':time.monotonic()-at,'pin':pin,'archive_url':url,'archive_sha256':hashlib.sha256(archive.read_bytes()).hexdigest(),'system_packages_modified':False}
if p.returncode==0:record['sha256']=hashlib.sha256((d/'artifacts/bin/centrifugo').read_bytes()).hexdigest()
(d/'centrifugo-build.json').write_text(json.dumps(record,indent=2)+'\n');print('Centrifugo build exit',p.returncode,flush=True)
if p.returncode:print((d/'centrifugo-build.log').read_text()[-2500:])
raise SystemExit(p.returncode)
