from pathlib import Path
import subprocess,os,json,time,hashlib
r=Path('/repos/azuracast-bsd');d=Path.home()/'.cache/azuracast-qualification/application/milestone11';src=d/'build-sftpgo';dest=d/'artifacts/bin';dest.mkdir(parents=True,exist_ok=True);pin=json.loads((r/'audit/2026-12-05/milestone-11/component-source-pins.json').read_text())['sftpgo'];env=dict(os.environ,GOROOT=str(d/'toolchain/go'),GOTOOLCHAIN='local',GOMAXPROCS='2',GOPATH=str(d/'gopath'),GOCACHE=str(d/'gocache'),CGO_ENABLED='1');command=[d/'toolchain/go/bin/go','build','-mod=vendor','-trimpath','-buildvcs=false','-p','2','-ldflags','-s -w -X github.com/drakkan/sftpgo/v2/internal/version.commit='+pin['commit'],'-o',dest/'sftpgo','.'];at=time.monotonic()
with(d/'sftpgo-build.log').open('w')as log:p=subprocess.run(list(map(str,command)),cwd=src,env=env,stdout=log,stderr=subprocess.STDOUT)
record={'command':list(map(str,command)),'exit':p.returncode,'seconds':time.monotonic()-at,'pin':pin,'go_version':subprocess.check_output([d/'toolchain/go/bin/go','version'],env=env,text=True).strip(),'installed_system_packages':False}
if p.returncode==0:
 record['sha256']=hashlib.sha256((dest/'sftpgo').read_bytes()).hexdigest();record['version']=subprocess.check_output([dest/'sftpgo','--version'],env=env,text=True).strip()
(d/'sftpgo-build.json').write_text(json.dumps(record,indent=2)+'\n');print('SFTPGo native build exit',p.returncode,'seconds',record['seconds'],flush=True)
if p.returncode:print((d/'sftpgo-build.log').read_text()[-3000:])
raise SystemExit(p.returncode)
