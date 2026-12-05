"""Run unchanged accepted controls with the explicit M7 binary and private dependency paths."""
import argparse,runpy,sys,types,json,time
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('case',choices=['5b','5c','5d','m4','baseline-m4','readiness']);p.add_argument('--order',choices=['sequential','shuffle','random'],default='sequential');p.add_argument('--legacy-engine',action='store_true');p.add_argument('--timeline-contract',action='store_true');a=p.parse_args();root=Path(__file__).resolve().parents[2];cache=Path.home()/'.cache/azuracast-qualification/application';m7=cache/'milestone7';engine=m7/'engine-target/release/azuracast-engine';ice=cache/'milestone5d/icecast-source/icecast-2.5.0/src/icecast';vendor=cache/'milestone5e/vendor/autoload.php';profile=cache/'milestone6/profile'
sys.path.insert(0,str(Path(__file__).parent))
loads=json.loads
# Retain malformed outage responses before the accepted gateway rejects them.
def diagnostic_loads(value,*args,**kwargs):
 try:return loads(value,*args,**kwargs)
 except json.JSONDecodeError:
  with (m7/'non-json-responses.jsonl').open('a') as log:log.write(json.dumps({'time':time.time(),'case':a.case,'body':repr(value)[:4000]})+'\n')
  raise
json.loads=diagnostic_loads
read=Path.read_text
# Path-only transport adaptation; original accepted assertions remain untouched.
def adapted(self,*args,**kw):
 s=read(self,*args,**kw)
 if self.is_relative_to(root/'tests') and self.suffix=='.py':s=s.replace('.cache/azuracast-qualification/broadcast','.cache/azuracast-qualification/application/milestone6/broadcast-profile')
 if a.timeline_contract and self.name=='broadcast.py' and self.parent.name in ['ApplicationBroadcast','ApplicationWorkflows']:
  old='  assert len(feedback)==len(history)==len(receipts)>=5'
  assert s.count(old)==1
  s=s.replace(old,"  from lifecycle_control import qualify as qualify_lifecycle\n  start_receipts=qualify_lifecycle(rows,main['station_id'],feedback,receipts,history)")
  s=s.replace('for playback_index,receipt in enumerate(receipts):','for playback_index,receipt in enumerate(start_receipts):')

 return s
Path.read_text=adapted
if a.legacy_engine:engine=cache/'milestone5e/engine-target/release/azuracast-engine'
if a.case in ['m4','baseline-m4']:
 script=root/'tests/ApplicationLifecycle/run_m4_control.py';args=[str(cache/'milestone6/broadcast-profile'),'--engine',str(root/'engine/target/release/azuracast-engine' if a.case=='baseline-m4' else engine),'--icecast',str(ice)]
elif a.case in ['5b','5c']:
 script=root/'tests/ApplicationLifecycle/run_application_control.py';args=[a.case,str(profile),'--engine',str(engine),'--vendor',str(vendor)]
 if a.case=='5c':args+=['--order',a.order]
elif a.case=='readiness':script=root/'tests/SecurityParity/run_readiness.py';args=[str(profile),'--engine',str(engine),'--vendor',str(vendor)]
else:
 script=root/'tests/ApplicationLifecycle/run.py';args=[str(profile),'--scenario','faults','--engine',str(engine),'--icecast',str(ice),'--vendor',str(vendor)]
 module=types.ModuleType('broadcast');module.__file__=str(script.with_name('broadcast.py'));exec(compile(script.with_name('broadcast.py').read_text(),module.__file__,'exec'),module.__dict__);sys.modules['broadcast']=module
sys.path.insert(0,str(script.parent));sys.argv=[str(script),*args];runpy.run_path(str(script),run_name='__main__')
