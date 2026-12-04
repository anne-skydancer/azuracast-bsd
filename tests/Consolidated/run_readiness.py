"""Run accepted readiness assertions with explicit current binary selection."""
import argparse,os,sys
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('cache');p.add_argument('--engine',type=Path,required=True);p.add_argument('--vendor',type=Path);a=p.parse_args();root=Path(__file__).resolve().parents[2];original=root/'tests/Application/run.py';source=original.read_text();needle="root/'engine/target/release/azuracast-engine'";assert source.count(needle)==1;os.environ['CONSOLIDATED_ENGINE']=str(a.engine.resolve());source=source.replace(needle,"Path(os.environ['CONSOLIDATED_ENGINE'])");sys.path.insert(0,str(original.parent));sys.argv=[str(original),a.cache,'--script','tests/Consolidated/readiness.php'];
if a.vendor:sys.argv+=['--vendor',str(a.vendor)]
exec(compile(source,str(original),'exec'),{'__file__':str(original),'__name__':'__main__'})
