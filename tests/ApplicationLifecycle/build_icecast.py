"""Build the pinned Icecast dependency patch in an owned private cache, without installation."""
import argparse,hashlib,json,os,platform,subprocess,tarfile,urllib.request
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('cache',type=Path);p.add_argument('--broadcast-cache',type=Path,default=Path.home()/'.cache/azuracast-qualification/broadcast');a=p.parse_args()
if platform.system()!='FreeBSD' or os.getuid()==0:raise SystemExit('Use the native unprivileged qualification account')
root=Path(__file__).resolve().parents[2];cache=a.cache.resolve()
if cache==root or cache.is_relative_to(root):raise SystemExit('Use an external private cache')
work=cache/'milestone5d/icecast-source';work.mkdir(parents=True,exist_ok=True);archive=work/'icecast-2.5.0.tar.gz';url='https://downloads.xiph.org/releases/icecast/icecast-2.5.0.tar.gz';expected='d9aa07c7429aec19d950ff6fd425c371f77158cd34ff220fc191b2c186c67c7a'
if not archive.exists():urllib.request.urlretrieve(url,archive)
assert hashlib.sha256(archive.read_bytes()).hexdigest()==expected
source=work/'icecast-2.5.0'
if not source.exists():
 with tarfile.open(archive) as tar:tar.extractall(work,filter='data')
patch=root/'build/patches/icecast-2.5.0-admin-listener-locks.patch'
with tarfile.open(archive) as tar:original=tar.extractfile('icecast-2.5.0/src/admin.c').read().decode()
patched=original
for name in ['real','effective']:
 line='            xmlNewTextChild(node, NULL, XMLSTR("listensocket'+name+'"), XMLSTR(sock));\n';assert line in patched;patched=patched.replace(line,line+'        listensocket_release_listener(con->listensocket_'+name+');\n')
current=(source/'src/admin.c').read_text();assert current in [original,patched],'Refusing to overwrite an unrelated source change'
if current==original:subprocess.run(['patch','-p1','-i',str(patch)],cwd=source,check=True)
assert (source/'src/admin.c').read_text()==patched
runtime=a.broadcast_cache.resolve()/'runtime';env=dict(os.environ,PKG_CONFIG_SYSROOT_DIR=str(runtime),PKG_CONFIG_PATH=str(runtime/'usr/local/libdata/pkgconfig'),CFLAGS='-O2 -g -I'+str(runtime/'usr/local/include'),LDFLAGS='-L'+str(runtime/'usr/local/lib')+' -Wl,-rpath,'+str(runtime/'usr/local/lib'),LD_LIBRARY_PATH=str(runtime/'usr/local/lib'))
for label,cmd in [('configure-patched',['./configure','--prefix='+str(work/'debug-install')]),('build-patched',['gmake','-j4'])]:
 with (work/(label+'-native.txt')).open('w') as log:result=subprocess.run(cmd,cwd=source,env=env,stdout=log,stderr=subprocess.STDOUT)
 if result.returncode:raise SystemExit('Inspect '+str(work/(label+'-native.txt')))
binary=source/'src/icecast';record={'source_url':url,'source_sha256':expected,'patch_sha256':hashlib.sha256(patch.read_bytes()).hexdigest(),'patched_admin_sha256':hashlib.sha256((source/'src/admin.c').read_bytes()).hexdigest(),'binary':str(binary),'binary_sha256':hashlib.sha256(binary.read_bytes()).hexdigest(),'commands':[['./configure','--prefix='+str(work/'debug-install')],['gmake','-j4']],'build_environment':{k:env[k] for k in ['PKG_CONFIG_SYSROOT_DIR','PKG_CONFIG_PATH','CFLAGS','LDFLAGS','LD_LIBRARY_PATH']},'uid':os.getuid(),'installed_system_packages':False}
(work/'qualified-build.json').write_text(json.dumps(record,indent=2)+'\n');print(binary)
