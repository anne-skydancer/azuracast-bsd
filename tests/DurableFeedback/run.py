"""M8 native broadcaster: real scheduler/callbacks, bounded feedback outage, independent listeners."""
import argparse,importlib.util,os,sys,types
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('cache');p.add_argument('--checks',default='checks',choices=['checks','protocol','recovery','lifecycle']);p.add_argument('--engine',type=Path,required=True);p.add_argument('--icecast',type=Path,required=True);p.add_argument('--vendor',type=Path,required=True);a=p.parse_args();root=Path(__file__).resolve().parents[2];original=root/'tests/ApplicationLifecycle/run.py';sys.path.insert(0,str(original.parent));sys.path.insert(0,str(Path(__file__).parent))
for name in ['faults','broadcast']:
 source=original.with_name(name+'.py');module=types.ModuleType(name);module.__file__=str(source);exec(compile(source.read_text().replace('.cache/azuracast-qualification/broadcast','.cache/azuracast-qualification/application/milestone6/broadcast-profile'),str(source),'exec'),module.__dict__);sys.modules[name]=module
execute=__import__(a.checks).execute
sys.modules['faults'].execute=execute
import socket
with socket.socket() as reservation:
 reservation.bind(('127.0.0.1',0));os.environ['M8_DJ_PORT']=str(reservation.getsockname()[1])
sys.argv=[str(original),a.cache,'--scenario','faults','--script',('tests/DurableFeedback/setup.php' if a.checks in ['checks','protocol'] else 'tests/DurableFeedback/recovery_setup.php'),'--engine',str(a.engine),'--icecast',str(a.icecast),'--vendor',str(a.vendor)];source=original.read_text().replace('.cache/azuracast-qualification/broadcast','.cache/azuracast-qualification/application/milestone6/broadcast-profile').replace("'tests/ApplicationLifecycle/','build/patches/'","'tests/ApplicationLifecycle/','tests/DurableFeedback/','build/patches/'");exec(compile(source,str(original),'exec'),{'__file__':str(original),'__name__':'__main__'})
