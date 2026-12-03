"""Isolated audit probes; no application, database, Icecast, or real media needed.

Run after cargo build --locked:
  python audit/2026-12-03/reproduce.py engine/target/debug/azuracast-engine.exe
Linux/FreeBSD: use the corresponding native executable path.
Only loopback listeners and a temporary directory are used.
"""
import hashlib
import http.server
import json
import os
import pathlib
import socket
import struct
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
import wave


def unused_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def run_probe(executable, scenario):
    with tempfile.TemporaryDirectory(prefix="azuracast-audit-") as temporary:
        root = pathlib.Path(temporary)
        media = root / "fixture.wav"
        with wave.open(str(media), "wb") as writer:
            writer.setparams((2, 2, 44100, 0, "NONE", "not compressed"))
            writer.writeframes(struct.pack("<hh", 3276, 3276) * (44100 * 12))
        feedback = []

        class Callback(http.server.BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_POST(self):
                self.rfile.read(int(self.headers.get("Content-Length", 0)))
                action = self.path.rsplit("/", 1)[-1]
                if action == "nextsong":
                    result = {"uri": 'annotate:title="Audit fixture",artist="Audit":media:fixture.wav'}
                elif action == "cp":
                    result = {"uri": str(media), "isTemp": False}
                else:
                    if action == "feedback":
                        feedback.append(time.monotonic())
                        if scenario == "feedback_stall":
                            time.sleep(2)
                    result = True
                encoded = json.dumps(result).encode()
                self.send_response(200)
                self.send_header("Content-Length", str(len(encoded)))
                self.end_headers()
                self.wfile.write(encoded)

        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Callback)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        port = unused_port()
        pcm = root / "output.pcm"
        config = root / "engine.toml"
        config.write_text(f'''[station]
id = 1
name = "Isolated audit"
[control_api]
bind_address = "127.0.0.1"
port = {port}
api_key = "audit-only"
[callbacks]
base_url = "http://127.0.0.1:{server.server_port}"
api_key = "audit-only"
station_id = 1
[paths]
log_file = "unused.log"
pipeline_output_path = {json.dumps(pcm.as_posix())}
[harbor]
enabled = {str(scenario != 'disabled_harbor').lower()}
bind_address = "127.0.0.1"
port = 0
mount_point = "/"
charset = "UTF-8"
''', encoding="utf-8")
        result = {"scenario": scenario, "fixture_sha256": hashlib.sha256(media.read_bytes()).hexdigest()}
        with (root / "engine.log").open("w+") as log:
            environment = dict(os.environ, RUST_LOG="info")
            process = subprocess.Popen([str(executable), "--config", str(config)], stdout=log, stderr=subprocess.STDOUT, env=environment)
            started = time.monotonic()
            try:
                if scenario == "disabled_harbor":
                    result["exit_code"] = process.wait(timeout=5)
                    result["elapsed_seconds"] = round(time.monotonic() - started, 3)
                elif scenario == "skip":
                    deadline = started + 8
                    while time.monotonic() < deadline and process.poll() is None:
                        if pcm.exists() and pcm.stat().st_size >= 352800:
                            break
                        time.sleep(0.02)
                    if not pcm.exists() or pcm.stat().st_size < 352800:
                        raise RuntimeError("playback did not reach one second")
                    request = urllib.request.Request(f"http://127.0.0.1:{port}/skip", data=b"", headers={"X-Engine-Api-Key": "audit-only"}, method="POST")
                    with urllib.request.urlopen(request, timeout=2) as response:
                        result["skip_http_status"] = response.status
                    time.sleep(2)
                    log.flush()
                    log.seek(0)
                    result["skip_applied_log_within_two_seconds"] = "skip requested; abandoning" in log.read()
                    result["pcm_seconds_after_observation"] = round(pcm.stat().st_size / 352800, 3)
                else:
                    deadline = started + 8
                    while not feedback and time.monotonic() < deadline and process.poll() is None:
                        time.sleep(0.01)
                    if not feedback:
                        raise RuntimeError("feedback callback was not reached")
                    time.sleep(1)
                    result["pcm_bytes_one_second_into_blocked_feedback"] = pcm.stat().st_size if pcm.exists() else 0
                    time.sleep(1.3)
                    result["pcm_seconds_after_feedback_unblocks"] = round(pcm.stat().st_size / 352800, 3)
            finally:
                if process.poll() is None:
                    process.terminate()
                    try:
                        process.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        process.kill()
                        process.wait(timeout=5)
                server.shutdown()
                server.server_close()
            log.seek(0)
            result["engine_log"] = log.read()
        return result


if __name__ == "__main__":
    binary = pathlib.Path(sys.argv[1]).resolve(strict=True)
    print(json.dumps({"binary_sha256": hashlib.sha256(binary.read_bytes()).hexdigest(), "probes": [run_probe(binary, name) for name in ("disabled_harbor", "skip", "feedback_stall")]}, indent=2))
