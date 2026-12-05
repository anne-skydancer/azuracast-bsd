import argparse,importlib.util,os,sys,socket,types
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('cache');p.add_argument('--engine',type=Path,required=True);p.add_argument('--icecast',type=Path,required=True);p.add_argument('--vendor',type=Path,required=True);p.add_argument('--reproduce',action='store_true');a=p.parse_args();root=Path(__file__).resolve().parents[2];original=root/'tests/ApplicationLifecycle/run.py';sys.path.insert(0,str(original.parent));import faults
spec=importlib.util.spec_from_file_location('security_http',Path(__file__).with_name('checks.py'));module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);faults.execute=module.execute;os.environ['M6_REPRODUCE']='1' if a.reproduce else '0';sys.argv=[str(original),a.cache,'--scenario','faults','--script','tests/SecurityParity/setup.php','--engine',str(a.engine),'--icecast',str(a.icecast),'--vendor',str(a.vendor)];# Separate loopback listeners exercise public/internal trust through actual nginx FastCGI parameters.
with socket.socket() as probe:
 probe.bind(('127.0.0.1',0));public_port=probe.getsockname()[1]
os.environ['M6_PUBLIC_HTTP_PORT']=str(public_port)
source=(original.parent/'broadcast.py').read_text()
source=source.replace('http {{ access_log',f'http {{{{ map $server_port $m6_internal {{{{ {public_port} 0; default 1; }}}} access_log')
source=source.replace('server {{ listen 127.0.0.1:{http};',f'server {{{{ listen 127.0.0.1:{{http}}; listen 127.0.0.1:{public_port};')
source=source.replace('fastcgi_param IS_INTERNAL 1;','fastcgi_param IS_INTERNAL $m6_internal;')
transport=types.ModuleType('broadcast');transport.__file__=str(original.parent/'broadcast.py');exec(compile(source,transport.__file__,'exec'),transport.__dict__);sys.modules['broadcast']=transport
exec(compile(original.read_text(),str(original),'exec'),{'__file__':str(original),'__name__':'__main__'})

