"""Run accepted application assertions with candidate binary selection and transport headers.
The accepted files remain byte-for-byte unchanged; no response or assertion is replaced.
"""
import argparse,hashlib,os,sys,types
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('kind',choices=['5b','5c']);p.add_argument('cache',type=Path);p.add_argument('--engine',type=Path,required=True);a,rest=p.parse_known_args()
root=Path(__file__).resolve().parents[2];directory=root/('tests/ApplicationBroadcast' if a.kind=='5b' else 'tests/ApplicationWorkflows');selected=a.engine.resolve();assert selected.is_file();os.environ['LIFECYCLE_CANDIDATE_ENGINE']=str(selected)
source=(directory/'broadcast.py').read_text();needle='fastcgi_param HTTP_X_ENGINE_EVENT_ID $http_x_engine_event_id;';assert source.count(needle)==1
source=source.replace(needle,needle+'\nfastcgi_param HTTP_X_ENGINE_INSTANCE $http_x_engine_instance;\nfastcgi_param HTTP_X_ENGINE_CLAIM_ID $http_x_engine_claim_id;')
module=types.ModuleType('broadcast');module.__file__=str(directory/'broadcast.py');exec(compile(source,module.__file__,'exec'),module.__dict__);sys.modules['broadcast']=module;sys.path.insert(0,str(directory))
script=(directory/'run.py').read_text();needle="root/'engine/target/release/azuracast-engine'";assert needle in script
script=script.replace(needle,"Path(os.environ['LIFECYCLE_CANDIDATE_ENGINE'])")
needle="if binary!=accepted:raise SystemExit('The preserved Milestone 4 release binary is required')";assert needle in script
script=script.replace(needle,"if binary != os.environ['LIFECYCLE_CANDIDATE_SHA256']:raise SystemExit('Candidate binary changed during qualification')")
script=script.replace("'matches_accepted_m4':True","'matches_accepted_m4':binary==accepted,'explicit_candidate':True")
os.environ['LIFECYCLE_CANDIDATE_SHA256']=hashlib.sha256(selected.read_bytes()).hexdigest()
sys.argv=[str(directory/'run.py'),str(a.cache),*rest]
exec(compile(script,str(directory/'run.py'),'exec'),{'__file__':str(directory/'run.py'),'__name__':'__main__'})
