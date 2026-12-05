"""M10 uses the accepted disposable PostgreSQL/media bootstrap with native lifecycle infrastructure."""
import argparse,os,sys,types
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('cache',type=Path);p.add_argument('--engine',type=Path,required=True);p.add_argument('--icecast',type=Path,required=True);p.add_argument('--vendor',type=Path,required=True);a=p.parse_args();root=Path(__file__).resolve().parents[2];original=root/'tests/ApplicationLifecycle/run.py';directory=Path(__file__).parent
sys.path.insert(0,str(original.parent));sys.path.insert(0,str(directory))
import socket
for name in ['M10_NEW_ICE','M10_NEW_CONTROL']:
 with socket.socket()as probe:
  probe.bind(('127.0.0.1',0));os.environ[name]=str(probe.getsockname()[1])
os.environ.update(SERVICE_LIFECYCLE_DRIVER='native',SERVICE_STATE_DIR='',PHP_CLI_BINARY=str(a.cache/'bin/php'),NATIVE_DAEMON_LAUNCHER=str(Path.home()/'.cache/azuracast-qualification/application/milestone10/bin/daemon-launch'),COMPOSER_VENDOR_DIR=str(a.vendor.parent),NATIVE_CENTRIFUGO_ENABLED='false',NATIVE_SFTPGO_ENABLED='false',NOW_PLAYING_DELAY_TIME='5',NOW_PLAYING_MAX_CONCURRENT_PROCESSES='2')
transport=types.ModuleType('broadcast');transport.__file__=str(directory/'broadcast.py');exec(compile(Path(transport.__file__).read_text(),transport.__file__,'exec'),transport.__dict__);sys.modules['broadcast']=transport
sys.argv=[str(original),str(a.cache),'--scenario','faults','--script','tests/NativeLifecycle/setup.php','--engine',str(a.engine),'--icecast',str(a.icecast),'--vendor',str(a.vendor)]
source=original.read_text().replace('.cache/azuracast-qualification/broadcast','.cache/azuracast-qualification/application/milestone6/broadcast-profile')
source=source.replace("INTERNAL_API_URL=f'http://127.0.0.1:{env_ports[\"LIFECYCLE_PROXY\"]}'","INTERNAL_API_URL=f'http://127.0.0.1:{http}'")
source=source.replace("cache_server = None", "env['SERVICE_STATE_DIR']=str(run/'native-services')\ncache_server = None")
source=source.replace("'tests/ApplicationLifecycle/','build/patches/'","'tests/ApplicationLifecycle/','tests/NativeLifecycle/','freebsd/native-services/','build/patches/'")
import hashlib,json,subprocess
names=subprocess.check_output(['git','ls-files','--cached','--others','--exclude-standard'],cwd=root,text=True).splitlines()
paths=[n for n in names if (n.startswith(('backend/','frontend/','freebsd/','tests/NativeServices/','tests/NativeLifecycle/')) or n in ['composer.json','composer.lock']) and (root/n).is_file() and '__pycache__'not in n]
def manifest():return {n:hashlib.sha256((root/n).read_bytes()).hexdigest()for n in paths}
before=manifest();revision=subprocess.check_output(['git','rev-parse','HEAD'],cwd=root,text=True).strip()
try:
 exec(compile(source,str(original),'exec'),{'__file__':str(original),'__name__':'__main__'})
finally:
 after=manifest();run=Path((a.cache/'latest-lifecycle-run.txt').read_text().strip())
 (run/'exact-source.json').write_text(json.dumps({'revision':revision,'before':before,'after':after,'unchanged':before==after},indent=2)+'\n')
 if before!=after:raise RuntimeError('Source changed during native qualification')
