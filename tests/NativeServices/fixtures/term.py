"""Disposable child that records graceful termination; never opens a listener."""
import signal,sys,time
from pathlib import Path
base=Path(sys.argv[1]);base.with_suffix('.ready').write_text('ready\n')
def terminate(*_):
 base.with_suffix('.term').write_text('TERM\n');time.sleep(float(sys.argv[2])if len(sys.argv)>2 else 0);raise SystemExit(0)
signal.signal(signal.SIGTERM,terminate)
while True:time.sleep(.05)
