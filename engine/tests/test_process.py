"""Native process regressions: isolated loopback sockets and temporary media only."""
import contextlib
import json
import os
import pathlib
import signal
import socket
import subprocess
import tempfile
import time
import unittest
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[2]
BINARY = ROOT / "engine/target/debug/azuracast-engine"

def free_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]

class EngineCase(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="engine-regression-")
        self.addCleanup(self.temp.cleanup)
        self.root = pathlib.Path(self.temp.name)
        self.processes = []
        self.addCleanup(self.stop_all)

    def stop_all(self):
        for process in self.processes:
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=4)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait(timeout=4)

    def start(self, extra="", callback_port=9, control_port=None):
        port = free_port() if control_port is None else control_port
        config = self.root / (str(len(self.processes)) + ".toml")
        config.write_text(f'''[station]
id = 1
name = "Regression"
[control_api]
bind_address = "127.0.0.1"
port = {port}
api_key = "regression-only"
[callbacks]
base_url = "http://127.0.0.1:{callback_port}"
api_key = "regression-only"
station_id = 1
[paths]
log_file = "unused.log"
pipeline_output_path = {json.dumps(str(self.root / "audio.pcm"))}
{extra}
''')
        log = (self.root / (config.stem + ".log")).open("w+")
        self.addCleanup(log.close)
        process = subprocess.Popen([str(BINARY), "--config", str(config)], stdout=log, stderr=subprocess.STDOUT, env=dict(os.environ, RUST_LOG="info"))
        self.processes.append(process)
        return process, port, log

    def healthy(self, port, process, timeout=3):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if process.poll() is not None:
                self.fail(f"engine exited unexpectedly: {process.returncode}")
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=0.2) as response:
                    if response.status == 200:
                        return
            except OSError:
                time.sleep(0.02)
        self.fail("engine did not become healthy")

    def test_disabled_harbor_stays_running_and_sigterm_exits_cleanly(self):
        process, port, log = self.start()
        self.healthy(port, process)
        time.sleep(0.3)
        self.assertIsNone(process.poll())
        process.send_signal(signal.SIGTERM)
        self.assertEqual(process.wait(timeout=4), 0)

    def test_enabled_harbor_bind_failure_is_nonzero(self):
        with socket.socket() as occupied:
            occupied.bind(("127.0.0.1", 0))
            occupied.listen()
            process, _, _ = self.start(f'''[harbor]
enabled = true
bind_address = "127.0.0.1"
port = {occupied.getsockname()[1]}
''')
            self.assertNotEqual(process.wait(timeout=4), 0)

    def test_control_bind_failure_is_nonzero(self):
        with socket.socket() as occupied:
            occupied.bind(("127.0.0.1", 0))
            occupied.listen()
            process, _, _ = self.start(control_port=occupied.getsockname()[1])
            self.assertNotEqual(process.wait(timeout=4), 0)
