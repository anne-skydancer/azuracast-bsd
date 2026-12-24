"""Disposable TTY test; never reads an actual password or calls the CA."""
import errno
import importlib.util
import json
import os
from pathlib import Path
import pty
import select
import sys
import tempfile
import time

sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("batch", Path(__file__).with_name("batch.py"))
batch = importlib.util.module_from_spec(spec)
spec.loader.exec_module(batch)
work = Path(tempfile.mkdtemp(prefix="radio-prompt-fixture.", dir="/home/anne/.cache/azuracast-qualification"))
token = b"DISPOSABLE-NONSECRET-FIXTURE-ONLY"
program = """import sys,termios
old=termios.tcgetattr(0)
new=old[:]
new[3] &= ~(termios.ECHO|termios.ECHONL)
termios.tcsetattr(0,termios.TCSANOW,new)
print('STDOUT fixture prompt:',end='',flush=True)
try:
 value=sys.stdin.readline().rstrip('\\n')
 assert value=='DISPOSABLE-NONSECRET-FIXTURE-ONLY'
 print('STDERR fixture prompt',file=sys.stderr,flush=True)
finally:
 termios.tcsetattr(0,termios.TCSANOW,old)
"""
pid, descriptor = pty.fork()
if pid == 0:
    job = batch.Job.__new__(batch.Job)
    job.work = work
    job.secrets = []
    try:
        job.run("owned-fixture", [sys.executable, "-I", "-c", program], interactive=True, timeout=8)
    except Exception:
        os._exit(1)
    os._exit(0)
output = bytearray()
sent = False
deadline = time.monotonic() + 10
try:
    while time.monotonic() < deadline:
        ready, _, _ = select.select([descriptor], [], [], 0.1)
        if not ready:
            continue
        try:
            chunk = os.read(descriptor, 8192)
        except OSError as error:
            if error.errno == errno.EIO:
                break
            raise
        if not chunk:
            break
        output.extend(chunk)
        if b"STDOUT fixture prompt:" in output and not sent:
            os.write(descriptor, token + b"\n")
            sent = True
    _, code = os.waitpid(pid, 0)
finally:
    os.close(descriptor)
assert sent and os.waitstatus_to_exitcode(code) == 0
assert b"STDERR fixture prompt" in output and token not in output
assert all(token not in path.read_bytes() for path in work.glob("*.PRIVATE"))
receipt = {"passed": True, "stdout_prompt_visible": True, "stderr_prompt_visible": True,
           "dummy_token_absent_from_terminal_and_logs": True, "work": str(work),
           "scope": "owned disposable pseudoterminal and test token only; no real authentication, PKI, DNS or service operation"}
(work / "result.json").write_text(json.dumps(receipt, indent=2) + "\n")
print(json.dumps(receipt, indent=2))
