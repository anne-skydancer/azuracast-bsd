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
BINARY = pathlib.Path(os.environ.get("ENGINE_TEST_BINARY", str(ROOT / "engine/target/debug/azuracast-engine")))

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

    def start(self, extra="", callback_port=9, control_port=None, env_extra=None):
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
        process = subprocess.Popen([str(BINARY), "--config", str(config)], stdout=log, stderr=subprocess.STDOUT, env=dict(os.environ, RUST_LOG="info", **(env_extra or {})))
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


class LifecycleCase(EngineCase):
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

class PlaybackCase(EngineCase):
    def setup_playback(self, feedback_delay=0, extra="", auth_delay=0, feedback_failures=0):
        import http.server
        import threading
        import wave
        import struct
        media = self.root / "fixture.wav"
        with wave.open(str(media), "wb") as writer:
            writer.setparams((2, 2, 44100, 0, "NONE", "not compressed"))
            writer.writeframes(struct.pack("<hh", 3276, 3276) * (44100 * 12))
        self.feedback_events = []
        self.feedback_ids = []
        self.song_count = 0
        owner = self
        class Handler(http.server.BaseHTTPRequestHandler):
            def log_message(self, *args): pass
            def do_POST(self):
                body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
                action = self.path.rsplit("/", 1)[-1]
                status = 200
                if action == "nextsong":
                    owner.song_count += 1
                    result = {"uri": f'annotate:title="Song {owner.song_count}",artist="Test":media:fixture.wav'}
                elif action == "cp": result = {"uri": str(media), "isTemp": False}
                elif action == "auth":
                    time.sleep(auth_delay)
                    result = {"allow": True, "username": "test"}
                else:
                    if action == "feedback":
                        owner.feedback_events.append(json.loads(body))
                        owner.feedback_ids.append(self.headers.get("X-Engine-Event-Id"))
                        if len(owner.feedback_events) <= feedback_failures: status = 503
                        time.sleep(feedback_delay)
                    result = True
                encoded = json.dumps(result).encode()
                self.send_response(status)
                self.send_header("Content-Length", str(len(encoded)))
                self.end_headers()
                try: self.wfile.write(encoded)
                except OSError: pass
        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        process, port, log = self.start(callback_port=server.server_port, extra=extra)
        self.healthy(port, process)
        return process, port, log

    def wait_pcm(self, seconds=0.5, timeout=4):
        target = self.root / "audio.pcm"
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if target.exists() and target.stat().st_size >= int(seconds * 352800): return
            time.sleep(0.01)
        self.fail("PCM did not advance")

    def command(self, port, endpoint, body=None):
        req = urllib.request.Request(f"http://127.0.0.1:{port}{endpoint}", data=json.dumps(body or {}).encode(), headers={"X-Engine-Api-Key":"regression-only","Content-Type":"application/json"}, method="POST")
        with urllib.request.urlopen(req, timeout=2) as response: return json.load(response)

    def test_skip_is_applied_within_an_emission_boundary(self):
        process, port, log = self.setup_playback()
        self.wait_pcm()
        started = time.monotonic()
        self.command(port, "/skip")
        deadline = started + 0.8
        while time.monotonic() < deadline:
            log.seek(0)
            if "skip requested; abandoning" in log.read():
                print(json.dumps({"metric":"skip_application_seconds","value":time.monotonic()-started}))
                return
            time.sleep(0.01)
        self.fail("accepted skip did not apply within 800ms")

    def test_metadata_applies_during_track_body(self):
        process, port, log = self.setup_playback()
        self.wait_pcm()
        started = time.monotonic()
        self.command(port, "/metadata", {"title":"Override"})
        deadline = time.monotonic() + 0.8
        while time.monotonic() < deadline:
            if any(e.get("title") == "Override" for e in self.feedback_events):
                print(json.dumps({"metric":"metadata_callback_seconds","value":time.monotonic()-started}))
                return
            time.sleep(0.01)
        self.fail("metadata override starved during track body")


    def test_skip_receipt_distinguishes_acceptance_from_application(self):
        process, port, log = self.setup_playback()
        self.wait_pcm()
        response = self.command(port, "/skip")
        self.assertTrue(response["accepted"])
        deadline = time.monotonic() + 0.8
        while time.monotonic() < deadline:
            request = urllib.request.Request(f"http://127.0.0.1:{port}/commands/{response['request_id']}", headers={"X-Engine-Api-Key":"regression-only"})
            with urllib.request.urlopen(request, timeout=1) as status:
                if json.load(status)["status"] == "applied": return
            time.sleep(0.01)
        self.fail("skip receipt never applied")

    def test_live_readiness_interrupts_autodj_body(self):
        harbor_port = free_port()
        process, port, log = self.setup_playback(extra=f'''[harbor]
enabled = true
bind_address = "127.0.0.1"
port = {harbor_port}
''')
        self.wait_pcm()
        import base64, struct
        with socket.create_connection(("127.0.0.1", harbor_port), timeout=2) as live:
            credentials = base64.b64encode(b"test:password").decode()
            live.sendall(f"SOURCE / ICE/1.0\r\nAuthorization: Basic {credentials}\r\nContent-Type: audio/wav\r\n\r\n".encode())
            self.assertIn(b"200", live.recv(1024))
            size = 44100 * 4 * 120
            header = b"RIFF"+struct.pack("<I",size+36)+b"WAVEfmt "+struct.pack("<IHHIIHH",16,1,2,44100,176400,4,16)+b"data"+struct.pack("<I",size)
            live.sendall(header + struct.pack("<hh", 5000, 5000) * 44100)
            deadline = time.monotonic() + 1.2
            while time.monotonic() < deadline:
                log.seek(0)
                content = log.read()
                if "live stream is producing decoded audio" in content and "skip requested; abandoning" in content: return
                time.sleep(0.02)
            self.fail("live readiness did not interrupt the current body")

    def test_stalled_feedback_does_not_stop_pcm(self):
        self.setup_playback(feedback_delay=2)
        self.wait_pcm(0.5, timeout=1.2)
        self.assertTrue(self.feedback_events)

    def test_feedback_order_and_dedup_are_preserved(self):
        process, port, log = self.setup_playback(feedback_delay=0.25)
        self.wait_pcm()
        self.command(port, "/metadata", {"title":"First override"})
        time.sleep(0.15)
        self.command(port, "/metadata", {"title":"Second override"})
        deadline = time.monotonic() + 2
        while time.monotonic() < deadline:
            if len(self.feedback_events) >= 3: break
            time.sleep(0.02)
        titles = [e.get("title") for e in self.feedback_events]
        self.assertEqual(titles[:3], ["Song 1", "First override", "Second override"])
        self.command(port, "/metadata", {"title":"Second override"})
        time.sleep(0.4)
        self.assertEqual(len(self.feedback_events), 3)

    def test_feedback_retry_preserves_event_identity(self):
        self.setup_playback(feedback_failures=1)
        deadline=time.monotonic()+2
        while len(self.feedback_events)<2 and time.monotonic()<deadline: time.sleep(0.01)
        self.assertEqual(len(self.feedback_events),2)
        self.assertEqual(self.feedback_events[0],self.feedback_events[1])
        self.assertTrue(self.feedback_ids[0])
        self.assertEqual(self.feedback_ids[0],self.feedback_ids[1])

    def test_prefetched_song_is_retained_across_live_takeover(self):
        import base64,struct
        harbor_port=free_port()
        process,port,log=self.setup_playback(extra=f'''[harbor]
enabled=true
bind_address="127.0.0.1"
port={harbor_port}
''')
        self.wait_pcm()
        self.assertGreaterEqual(self.song_count,2)
        with socket.create_connection(("127.0.0.1",harbor_port),timeout=2) as live:
            credential=base64.b64encode(b"test:password").decode()
            live.sendall(f"SOURCE / ICE/1.0\r\nAuthorization: Basic {credential}\r\nContent-Type: audio/wav\r\n\r\n".encode())
            self.assertIn(b"200",live.recv(1024))
            size=44100*4*120
            header=b"RIFF"+struct.pack("<I",size+36)+b"WAVEfmt "+struct.pack("<IHHIIHH",16,1,2,44100,176400,4,16)+b"data"+struct.pack("<I",size)
            live.sendall(header+struct.pack("<hh",5000,5000)*44100)
            time.sleep(0.5)
        deadline=time.monotonic()+6
        while time.monotonic()<deadline:
            if any(e.get("title")=="Song 2" for e in self.feedback_events): return
            time.sleep(0.02)
        self.fail(f"prefetched Song 2 was lost: {self.feedback_events}")

    def test_metadata_is_serviced_while_live_input_is_stalled(self):
        import base64,struct
        harbor_port=free_port()
        process,port,log=self.setup_playback(extra=f'''[harbor]
enabled=true
bind_address="127.0.0.1"
port={harbor_port}
''')
        self.wait_pcm()
        with socket.create_connection(("127.0.0.1",harbor_port),timeout=2) as live:
            credential=base64.b64encode(b"test:password").decode()
            live.sendall(f"SOURCE / ICE/1.0\r\nAuthorization: Basic {credential}\r\nContent-Type: audio/wav\r\n\r\n".encode())
            self.assertIn(b"200",live.recv(1024))
            size=44100*4*120
            header=b"RIFF"+struct.pack("<I",size+36)+b"WAVEfmt "+struct.pack("<IHHIIHH",16,1,2,44100,176400,4,16)+b"data"+struct.pack("<I",size)
            live.sendall(header+struct.pack("<hh",5000,5000)*44100)
            time.sleep(5)
            self.command(port,"/metadata",{"title":"Live override"})
            deadline=time.monotonic()+0.8
            while time.monotonic()<deadline:
                if any(e.get("title")=="Live override" for e in self.feedback_events): return
                time.sleep(0.01)
            self.fail("metadata starved while live source had no next packet")

class SecurityCase(EngineCase):
    def test_header_without_newline_is_bounded(self):
        harbor_port = free_port()
        process, port, _ = self.start(f'''[harbor]
enabled = true
bind_address = "127.0.0.1"
port = {harbor_port}
''')
        self.healthy(port, process)
        with socket.create_connection(("127.0.0.1", harbor_port), timeout=1) as client:
            client.sendall(b"X" * 9000)
            try:
                self.assertEqual(client.recv(1), b"")
            except ConnectionResetError: pass

    def test_unfinished_handshake_has_deadline(self):
        harbor_port = free_port()
        process, port, _ = self.start(f'''[harbor]
enabled = true
bind_address = "127.0.0.1"
port = {harbor_port}
''')
        self.healthy(port, process)
        with socket.create_connection(("127.0.0.1", harbor_port), timeout=6.5) as client:
            client.sendall(b"SOURCE / ICE/1.0\r\n")
            try: self.assertEqual(client.recv(1), b"")
            except ConnectionResetError: pass

    def test_semantically_invalid_config_is_rejected_without_secret_echo(self):
        config = '''[station]
id=1
name="test"
[control_api]
bind_address="127.0.0.1"
port=0
api_key="test"
[callbacks]
base_url="http://127.0.0.1:9"
station_id=1
api_key="test"
[paths]
log_file="unused"
'''
        variants = [config.replace('api_key="test"', 'api_key=""'), config+'[crossfade]\nfade_seconds=nan\n',
            config+'[[remotes]]\nhost="localhost"\nport=8000\nmount="/"\npassword="DO-NOT-LOG-ME"\nformat="aac"\nbitrate=128\nis_public=false\nprotocol="https"\n']
        for variant in variants:
            result = subprocess.run([str(BINARY),"--check-config","-"],input=variant,text=True,capture_output=True,timeout=2)
            self.assertNotEqual(result.returncode,0)
            self.assertNotIn("DO-NOT-LOG-ME",result.stderr)

    def test_callback_body_is_bounded_and_not_echoed_in_logs(self):
        import http.server, threading, base64
        secret = "CALLBACK-SECRET-MARKER"
        class Handler(http.server.BaseHTTPRequestHandler):
            def log_message(self, *args): pass
            def do_POST(self):
                self.rfile.read(int(self.headers.get("Content-Length",0)))
                payload=(secret + "X"*70000).encode()
                self.send_response(200)
                self.send_header("Content-Length",str(len(payload)))
                self.end_headers()
                try: self.wfile.write(payload)
                except OSError: pass
        server=http.server.ThreadingHTTPServer(("127.0.0.1",0),Handler)
        threading.Thread(target=server.serve_forever,daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        harbor_port=free_port()
        process,port,log=self.start(f'''[harbor]
enabled=true
bind_address="127.0.0.1"
port={harbor_port}
''',callback_port=server.server_port)
        self.healthy(port,process)
        with socket.create_connection(("127.0.0.1",harbor_port),timeout=2) as client:
            credential=base64.b64encode(b"test:password").decode()
            client.sendall(f"SOURCE / ICE/1.0\r\nAuthorization: Basic {credential}\r\n\r\n".encode())
            self.assertIn(b"401",client.recv(1024))
        time.sleep(0.1)
        log.seek(0)
        content=log.read()
        self.assertNotIn(secret,content)
        self.assertIn("exceeds 64KiB",content)

    def test_connection_admission_is_bounded(self):
        harbor_port=free_port()
        process,port,_=self.start(f'''[harbor]
enabled=true
bind_address="127.0.0.1"
port={harbor_port}
''')
        self.healthy(port,process)
        with contextlib.ExitStack() as stack:
            for _ in range(8):
                client=stack.enter_context(socket.create_connection(("127.0.0.1",harbor_port),timeout=1))
                client.sendall(b"SOURCE / ICE/1.0\r\n")
            time.sleep(0.1)
            excess=stack.enter_context(socket.create_connection(("127.0.0.1",harbor_port),timeout=1))
            try: self.assertEqual(excess.recv(1),b"")
            except ConnectionResetError: pass

class SessionAdmissionCase(EngineCase):
    setup_playback = PlaybackCase.setup_playback
    def test_concurrent_authentication_reserves_one_live_session(self):
        import base64
        harbor_port = free_port()
        process, port, _ = self.setup_playback(auth_delay=0.25, extra=f'''[harbor]
enabled=true
bind_address="127.0.0.1"
port={harbor_port}
''')
        with contextlib.ExitStack() as stack:
            clients=[stack.enter_context(socket.create_connection(("127.0.0.1",harbor_port),timeout=2)) for _ in range(2)]
            credential=base64.b64encode(b"test:password").decode()
            for client in clients:
                client.sendall(f"SOURCE / ICE/1.0\r\nAuthorization: Basic {credential}\r\nContent-Type: audio/wav\r\n\r\n".encode())
            statuses=[client.recv(1024).split()[1] for client in clients]
            self.assertEqual(sorted(statuses),[b"200",b"403"])

class DecodeCase(EngineCase):
    def test_native_decoder_counts_for_real_wav_and_truncated_prefix(self):
        import wave, struct
        for rate in [32000, 44100, 48000]:
            for truncated in [False, True]:
                media=self.root / f"input-{rate}-{truncated}.wav"
                frames=4097
                with wave.open(str(media),"wb") as writer:
                    writer.setparams((1,2,rate,0,"NONE","not compressed"))
                    writer.writeframes(struct.pack("<h",3000)*frames)
                if truncated:
                    raw=media.read_bytes()
                    # Remove a whole number of valid PCM frames while retaining
                    # the original RIFF/data length declaration.
                    media.write_bytes(raw[:-1024])
                    frames-=512
                output=self.root / "joined.wav"
                result=subprocess.run([str(BINARY),"--crossfade-test",str(media),str(media),"--duration","0","--mode","disabled","--output",str(output)],capture_output=True,timeout=4)
                self.assertEqual(result.returncode,0,result.stderr.decode())
                raw=output.read_bytes()
                pos=12
                while raw[pos:pos+4]!=b"data":
                    size=struct.unpack_from("<I",raw,pos+4)[0]
                    pos+=8+size+(size%2)
                size=struct.unpack_from("<I",raw,pos+4)[0]
                expected=(frames*44100+rate//2)//rate
                self.assertEqual(size//8,expected*2)

class ChildCleanupCase(EngineCase):
    setup_playback = PlaybackCase.setup_playback
    wait_pcm = PlaybackCase.wait_pcm

    def assert_pid_gone(self,pid,timeout=2):
        deadline=time.monotonic()+timeout
        while time.monotonic()<deadline:
            try: os.kill(pid,0)
            except ProcessLookupError: return
            time.sleep(0.02)
        self.fail(f"child {pid} survived cancellation")

    def test_obsolete_processor_configuration_never_executes_program(self):
        executable=self.root / "stalled-processor"
        pid_file=self.root / "processor.pid"
        executable.write_text(f"#!/bin/sh\necho $$ > {pid_file}\nexec /bin/sleep 300\n")
        executable.chmod(0o755)
        process,port,log=self.setup_playback(extra=f'''[audio_processing]
method="stereo_tool"
stereo_tool_binary={json.dumps(str(executable))}
stereo_tool_preset_path="/dev/null"
''')
        self.wait_pcm(0.5,timeout=1.5)
        log.seek(0)
        self.assertIn('unrecognized audio_processing.method "stereo_tool"',log.read())
        self.assertFalse(pid_file.exists(), "removed processor was executed")
        self.assertIsNone(process.poll())

    def test_shutdown_terminates_stalled_encoder_child(self):
        import threading
        fake_bin=self.root / "bin"
        fake_bin.mkdir()
        pid_file=self.root / "encoder.pid"
        encoder=fake_bin / "ffmpeg"
        encoder.write_text(f"#!/bin/sh\necho $$ > {pid_file}\nexec /bin/sleep 300\n")
        encoder.chmod(0o755)
        listener=socket.socket()
        listener.bind(("127.0.0.1",0))
        listener.listen()
        self.addCleanup(listener.close)
        def accept_source():
            with listener.accept()[0] as source:
                source.settimeout(4)
                data=b""
                try:
                    while not data.endswith(b"\r\n\r\n"):
                        data+=source.recv(1)
                    source.sendall(b"HTTP/1.0 200 OK\r\n\r\n")
                    while source.recv(1024): pass
                except OSError: pass
        threading.Thread(target=accept_source,daemon=True).start()
        process,port,_=self.start(extra=f'''[icecast_output]
host="127.0.0.1"
port={listener.getsockname()[1]}
source_password="test"
[[mounts]]
path="/test.mp3"
format="mp3"
bitrate=128
is_public=false
''',env_extra={"PATH":str(fake_bin)+":"+os.environ.get("PATH","")})
        self.healthy(port,process)
        deadline=time.monotonic()+2
        while not pid_file.exists() and time.monotonic()<deadline: time.sleep(0.01)
        self.assertTrue(pid_file.exists())
        pid=int(pid_file.read_text())
        process.terminate()
        self.assertEqual(process.wait(timeout=4),0)
        self.assert_pid_gone(pid)

    def test_ipv6_encoder_connection_and_cleanup(self):
        import threading
        fake_bin=self.root / "bin"
        fake_bin.mkdir()
        pid_file=self.root / "encoder.pid"
        encoder=fake_bin / "ffmpeg"
        encoder.write_text(f"#!/bin/sh\necho $$ > {pid_file}\nexec /bin/sleep 300\n")
        encoder.chmod(0o755)
        listener=socket.socket(socket.AF_INET6)
        try: listener.bind(("::1",0))
        except OSError as error:
            listener.close()
            self.skipTest(f"IPv6 loopback unavailable: {error}")
        listener.listen()
        self.addCleanup(listener.close)
        def accept_source():
            with listener.accept()[0] as source:
                source.settimeout(4)
                data=b""
                try:
                    while not data.endswith(b"\r\n\r\n"):
                        data+=source.recv(1)
                    source.sendall(b"HTTP/1.0 200 OK\r\n\r\n")
                    while source.recv(1024): pass
                except OSError: pass
        threading.Thread(target=accept_source,daemon=True).start()
        process,port,_=self.start(extra=f'''[icecast_output]
host="::1"
port={listener.getsockname()[1]}
source_password="test"
[[mounts]]
path="/test.mp3"
format="mp3"
bitrate=128
is_public=false
''',env_extra={"PATH":str(fake_bin)+":"+os.environ.get("PATH","")})
        self.healthy(port,process)
        deadline=time.monotonic()+2
        while not pid_file.exists() and time.monotonic()<deadline: time.sleep(0.01)
        self.assertTrue(pid_file.exists())
        pid=int(pid_file.read_text())
        process.terminate()
        self.assertEqual(process.wait(timeout=4),0)
        self.assert_pid_gone(pid)
