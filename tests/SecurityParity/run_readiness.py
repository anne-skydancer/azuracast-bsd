"""Run unchanged readiness assertions with short private sockets and the corrected interpreter."""
import argparse,os,sys,types
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('cache');p.add_argument('--engine',type=Path,required=True);p.add_argument('--vendor',type=Path,required=True);a=p.parse_args();root=Path(__file__).resolve().parents[2];original=root/'tests/Application/run.py';web=original.with_name('web_ready.py');source=web.read_text()
for name in ['supervisor.sock','fpm.sock']:
 source=source.replace("run/'"+name+"'","Path(env['POSTGRES_HOST'])/'"+name+"'")
 source=source.replace('{run}/'+name,'{env["POSTGRES_HOST"]}/'+name)
source=source.replace("'/usr/local/bin/python3.12'","runtime/'bin/python3.12'")
module=types.ModuleType('web_ready');module.__file__=str(web);exec(compile(source,str(web),'exec'),module.__dict__);sys.modules['web_ready']=module
source=original.read_text().replace("root/'engine/target/release/azuracast-engine'","Path(os.environ['M6_ENGINE'])");os.environ['M6_ENGINE']=str(a.engine.resolve());sys.path.insert(0,str(original.parent));sys.argv=[str(original),a.cache,'--script','tests/Consolidated/readiness.php','--vendor',str(a.vendor)];exec(compile(source,str(original),'exec'),{'__file__':str(original),'__name__':'__main__'})
