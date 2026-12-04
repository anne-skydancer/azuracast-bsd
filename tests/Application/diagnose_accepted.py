#!/usr/bin/env python3
"""Characterize accepted source with existing legacy tools; no transitional runtime changes."""
import argparse,io,os,subprocess,tarfile
from pathlib import Path

BASELINE='2024cbdb76e3384643787cc6a7169e6407883983'
p=argparse.ArgumentParser();p.add_argument('cache',type=Path);p.add_argument('legacy_runtime',type=Path);a=p.parse_args()
root=Path(__file__).resolve().parents[2];cache=a.cache.resolve();source=cache/'accepted-2024cbdb7';source.mkdir(parents=True,exist_ok=True)
archive=subprocess.check_output(['git','archive',BASELINE],cwd=root)
with tarfile.open(fileobj=io.BytesIO(archive)) as t:t.extractall(source,filter='data')
runner=(source/'tests/Storage/run_integration.py').read_text()
runner=runner.replace('root = Path(__file__).resolve().parents[2]','root = Path('+repr(str(source))+')')
runner=runner.replace('str(root / "tests/Storage/integration.php")',repr(str(root/'tests/Application/diagnose_accepted.php')))
runner=runner.replace('subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()',repr(BASELINE))
runner_path=cache/'diagnose-accepted-runner.py';runner_path.write_text(runner)
result=subprocess.run(['python3.12',runner_path,a.legacy_runtime.resolve(),'--evidence',cache/'concern-evidence'],env=dict(os.environ,ACCEPTED_BASELINE=str(source)),text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
(cache/'concern-diagnostic-transcript.txt').write_text(result.stdout)
print(result.stdout)
raise SystemExit(result.returncode)
