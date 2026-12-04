import argparse,importlib.util,os,sys
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('cache');p.add_argument('--engine',type=Path,required=True);p.add_argument('--icecast',type=Path,required=True);p.add_argument('--vendor',type=Path);p.add_argument('--expect-vulnerable',action='store_true');a=p.parse_args();root=Path(__file__).resolve().parents[2];original=root/'tests/ApplicationLifecycle/run.py';sys.path.insert(0,str(original.parent));import faults
spec=importlib.util.spec_from_file_location('security_http',Path(__file__).with_name('security_http.py'));module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);faults.execute=module.execute;os.environ['CONSOLIDATED_EXPECT_VULNERABLE']='1' if a.expect_vulnerable else '0';sys.argv=[str(original),a.cache,'--scenario','faults','--script','tests/Consolidated/security_setup.php','--engine',str(a.engine),'--icecast',str(a.icecast)];
if a.vendor:sys.argv+=['--vendor',str(a.vendor)]
exec(compile(original.read_text(),str(original),'exec'),{'__file__':str(original),'__name__':'__main__'})
