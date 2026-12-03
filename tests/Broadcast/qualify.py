#!/usr/bin/env python3
"""Real native broadcast qualification; callback fixtures are not a PHP application."""
import argparse
import array
import base64
import functools
import hashlib
import http.server
import json
import math
import os
from pathlib import Path
import platform
import signal
import socket
import struct
import subprocess
import threading
import time
import urllib.request
import wave
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[2]
KEY = "isolated-broadcast-fixture"


def port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class Run:
    def __init__(self, cache):
        self.cache = cache.resolve()
        self.folder = self.cache / ("run-" + time.strftime("%Y%m%d-%H%M%S"))
        self.folder.mkdir()
        self.binary = ROOT / "engine/target/release/azuracast-engine"
        self.env = dict(os.environ, PATH=str(self.cache / "bin") + ":" + os.environ["PATH"], RUST_LOG="info")
        self.processes, self.logs, self.servers, self.results, self.events = [], [], [], [], []
        self.started = time.monotonic()
        self.samples, self.monitor_stop = [], threading.Event()
        self.lock = threading.Lock()
        self.tracks = {}
        self.counts = {}
        self.ports = []

    def event(self, kind, **values):
        with self.lock:
            self.events.append(dict(seconds=round(time.monotonic()-self.started, 3), kind=kind, **values))

    def spawn(self, name, args, **kwargs):
        log = (self.folder / (name + ".log")).open("wb")
        self.logs.append(log)
        p = subprocess.Popen([str(x) for x in args], env=self.env, stdout=kwargs.pop("stdout", log), stderr=log, **kwargs)
        self.processes.append((name, p))
        self.event("process_started", name=name, pid=p.pid)
        return p

    def stop(self, p):
        if p.poll() is None:
            p.terminate()
            try: p.wait(timeout=5)
            except subprocess.TimeoutExpired:
                p.kill()
                p.wait(timeout=5)

    def wait(self, predicate, timeout=15):
        until = time.monotonic() + timeout
        while time.monotonic() < until:
            if predicate(): return
            time.sleep(.1)
        raise AssertionError("condition timed out")

    def check(self, name, fn):
        start = time.monotonic()
        try:
            metrics = fn() or {}
            result = dict(name=name, status="passed", seconds=round(time.monotonic()-start, 3), metrics=metrics)
        except Exception as e:
            result = dict(name=name, status="failed", seconds=round(time.monotonic()-start, 3), error=repr(e))
        self.results.append(result)
        print(json.dumps(result), flush=True)
        self.save()

    def get(self, url, key=False):
        req = urllib.request.Request(url, headers={"X-Engine-Api-Key": KEY} if key else {})
        with urllib.request.urlopen(req, timeout=2) as r: return r.read()

    def post(self, ctl, route, payload):
        req = urllib.request.Request(f"http://127.0.0.1:{ctl}/{route}", data=json.dumps(payload).encode(), headers={"X-Engine-Api-Key": KEY, "Content-Type": "application/json"})
        return json.loads(urllib.request.urlopen(req, timeout=3).read())

    def healthy(self, ctl):
        try: return json.loads(self.get(f"http://127.0.0.1:{ctl}/health"))["status"] == "ok"
        except Exception: return False

    def fixture(self, name, frequency, duration=6):
        target = self.folder / (name + ".wav")
        with wave.open(str(target), "wb") as w:
            w.setparams((2, 2, 44100, 0, "NONE", "not compressed"))
            second = b"".join(struct.pack("<hh", *([int(8192*math.sin(2*math.pi*frequency*i/44100))]*2)) for i in range(44100))
            for _ in range(duration): w.writeframesraw(second)
        return target

    def callbacks(self):
        owner = self
        class Handler(http.server.BaseHTTPRequestHandler):
            def log_message(self, *args): pass
            def do_POST(self):
                body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
                parts = self.path.split("/")
                if self.headers.get("X-Engine-Api-Key") != KEY:
                    self.send_error(403); return
                sid, action = int(parts[-3]), parts[-1]
                if action == "nextsong":
                    n = owner.counts.get(sid, 0); owner.counts[sid] = n+1
                    media = owner.tracks[sid][n % len(owner.tracks[sid])]
                    result = {"uri": f'annotate:title="Station {sid} Track {n+1}",artist="Fixture",media_id="{sid}",song_id="{sid}-{n+1}":media:{media.name}'}
                elif action == "cp":
                    name = json.loads(body)["uri"]
                    media = next(x for x in owner.tracks[sid] if x.name == name)
                    result = {"uri": str(media), "isTemp": False}
                elif action == "auth": result = {"allow": True, "username": "fixture", "display_name": "Fixture DJ"}
                else:
                    result = True
                    owner.event("callback", station=sid, action=action, body=json.loads(body or b"{}"))
                data = json.dumps(result).encode()
                self.send_response(200); self.send_header("Content-Length", str(len(data))); self.end_headers()
                try: self.wfile.write(data)
                except OSError: pass
        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.servers.append(server)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        return server.server_port

    def web(self, directory):
        class Handler(http.server.SimpleHTTPRequestHandler):
            def log_message(self, *args): pass
        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Handler, directory=str(directory)))
        self.servers.append(server)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        return server.server_port

    def icecast(self, name, listen_port=None):
        listen_port = listen_port or port()
        directory = self.folder / name
        directory.mkdir(exist_ok=True)
        xml = f'''<icecast><location>Private qualification</location><admin>fixture@example.invalid</admin>
<limits><clients>30</clients><sources>20</sources><queue-size>1048576</queue-size><burst-size>32768</burst-size><source-timeout>10</source-timeout></limits>
<authentication><source-password>{KEY}</source-password><relay-password>{KEY}</relay-password><admin-user>admin</admin-user><admin-password>{KEY}</admin-password></authentication>
<hostname>127.0.0.1</hostname><listen-socket><port>{listen_port}</port><bind-address>127.0.0.1</bind-address></listen-socket>
<fileserve>1</fileserve><paths><basedir>{escape(str(directory))}</basedir><logdir>{escape(str(directory))}</logdir><webroot>{escape(str(self.cache / 'runtime/usr/local/share/icecast/web'))}</webroot><adminroot>{escape(str(self.cache / 'runtime/usr/local/share/icecast/admin'))}</adminroot><pidfile>{escape(str(directory/'icecast.pid'))}</pidfile></paths>
<logging><accesslog>access.log</accesslog><errorlog>error.log</errorlog><loglevel>3</loglevel></logging><security><chroot>0</chroot></security></icecast>'''
        config = directory / "icecast.xml"; config.write_text(xml)
        p = self.spawn(name, [self.cache/"bin/icecast", "-c", config])
        def ready():
            if p.poll() is not None: raise AssertionError("Icecast exited: " + str(p.returncode))
            try:
                with socket.create_connection(("127.0.0.1", listen_port), timeout=.2): return True
            except OSError: return False
        self.wait(ready)
        return p, listen_port

    def stalled_receiver(self):
        listener = socket.socket(); listener.bind(("127.0.0.1", 0)); listener.listen(); listener.settimeout(.3)
        self.stall_sockets = [listener]
        self.stall_stop = threading.Event()
        def run():
            while not self.stall_stop.is_set():
                try: conn, _ = listener.accept()
                except socket.timeout: continue
                except OSError: return
                conn.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 4096)
                self.stall_sockets.append(conn)
                data = b""; conn.settimeout(2)
                try:
                    while b"\r\n\r\n" not in data and len(data) < 8192: data += conn.recv(1)
                    if data.startswith((b"SOURCE ",b"PUT ")):
                        conn.sendall(b"HTTP/1.0 200 OK\r\n\r\n")
                        self.event("nonreading_receiver_connected")
                    else:
                        conn.sendall(b"HTTP/1.0 200 OK\r\nContent-Length: 0\r\n\r\n")
                        conn.close()
                except OSError: pass
                # Intentionally do not consume the encoded stream after the handshake.
        threading.Thread(target=run, daemon=True).start()
        return listener.getsockname()[1]

    def engine(self, sid, cb, ice, mounts, hls=None, stall=None, harbor=False):
        ctl, live = port(), port()
        text = f'''[station]
id={sid}
name="Station {sid}"
[control_api]
bind_address="127.0.0.1"
port={ctl}
api_key="{KEY}"
[callbacks]
base_url="http://127.0.0.1:{cb}"
api_key="{KEY}"
station_id={sid}
[paths]
log_file="unused.log"
[crossfade]
mode="normal"
fade_seconds=0.3
[harbor]
enabled={str(harbor).lower()}
bind_address="127.0.0.1"
port={live}
mount_point="/live"
charset="UTF-8"
[icecast_output]
host="127.0.0.1"
port={ice}
source_password="{KEY}"
'''
        for fmt in mounts:
            text += f'\n[[mounts]]\npath="/s{sid}.{fmt}"\nformat="{fmt}"\nbitrate=128\nis_public=false\n'
        if hls:
            text += f'\n[hls]\nbase_dir={json.dumps(str(hls))}\nsegment_secs=1.0\nsegments_in_playlist=6\nsegments_overhead=2\n[[hls_streams]]\nname="aac"\nbitrate=128\n'
        if stall:
            text += f'\n[[remotes]]\nhost="127.0.0.1"\nport={stall}\nmount="/nonreading"\npassword="{KEY}"\nformat="mp3"\nbitrate=192\nis_public=false\nprotocol="icecast"\n'
        config = self.folder / f"station-{sid}.toml"; config.write_text(text)
        p = self.spawn(f"engine-{sid}", [self.binary, "--config", config])
        self.wait(lambda: self.healthy(ctl))
        return p, ctl, live

    def listener(self, name, url, seconds=24):
        pcm = self.folder / (name + ".pcm")
        p = self.spawn(name, [self.cache/"bin/ffmpeg", "-hide_banner", "-loglevel", "warning", "-y", "-analyzeduration", "1000000", "-probesize", "65536", "-i", url, "-t", seconds, "-vn", "-ac", 1, "-ar", 8000, "-f", "f32le", pcm])
        return p, pcm

    def analyze(self, p, pcm, tones=(), minimum=8, timeout=45, require_all_tones=True):
        rc = p.wait(timeout=timeout)
        if rc != 0: raise AssertionError(f"listener exit {rc}; see {pcm.stem}.log")
        samples = array.array("f"); samples.frombytes(pcm.read_bytes())
        if len(samples) < minimum * 8000: raise AssertionError("insufficient decoded listener audio")
        if not all(math.isfinite(x) for x in samples): raise AssertionError("non-finite decoded audio")
        rms = math.sqrt(sum(x*x for x in samples)/len(samples))
        peak = max(abs(x) for x in samples)
        counts = {str(f): 0 for f in tones}
        max_silence, silence = 0, 0
        tone_sequence = []
        for i in range(4000, len(samples)-800, 800):
            chunk = samples[i:i+800]
            energy = math.sqrt(sum(x*x for x in chunk)/len(chunk))
            if energy < .01: silence += 1; max_silence = max(max_silence, silence)
            else: silence = 0
            crossing = sum(chunk[j-1] < 0 <= chunk[j] for j in range(1,len(chunk))) * 10
            for f in tones:
                if abs(crossing-f) <= 25 and energy > .05:
                    counts[str(f)] += 1
                    if not tone_sequence or tone_sequence[-1] != f: tone_sequence.append(f)
        if rms < .05 or peak > .99: raise AssertionError(f"fixture signal RMS/peak outside expected bounds: {rms}/{peak}")
        if counts and ((require_all_tones and any(n < 5 for n in counts.values())) or (not require_all_tones and max(counts.values()) < 5)):
            raise AssertionError("expected fixture tones absent: " + str(counts))
        if 880 in tones:
            live_index = tone_sequence.index(880)
            if not any(f in (440,660) for f in tone_sequence[:live_index]) or not any(f in (440,660) for f in tone_sequence[live_index+1:]):
                raise AssertionError("listener did not demonstrate AutoDJ -> live -> AutoDJ order")
        if max_silence > 5: raise AssertionError(f"decoded silence exceeds 0.5s fixture allowance: {max_silence/10}s")
        return dict(decoded_seconds=len(samples)/8000, rms=rms, peak=peak, maximum_silent_window_seconds=max_silence/10, tone_windows_100ms=counts, tone_sequence=tone_sequence)

    def status(self, listen_port):
        return json.loads(self.get(f"http://127.0.0.1:{listen_port}/status-json.xsl"))

    def source_present(self, listen_port, mount):
        try: return mount in json.dumps(self.status(listen_port))
        except Exception: return False

    def monitor(self):
        while not self.monitor_stop.wait(1):
            try:
                rows = subprocess.check_output(["ps", "-ax", "-o", "pid=", "-o", "ppid=", "-o", "%cpu=", "-o", "rss=", "-o", "comm="], text=True)
                parsed = [x.split(None,4) for x in rows.splitlines()]
                owned = {p.pid for _,p in self.processes if p.poll() is None}
                for _ in range(3): owned.update(int(x[0]) for x in parsed if len(x)==5 and int(x[1]) in owned)
                data = [dict(pid=int(x[0]), ppid=int(x[1]), cpu_percent=float(x[2]), rss_kib=int(x[3]), command=x[4]) for x in parsed if len(x)==5 and int(x[0]) in owned]
                self.samples.append(dict(seconds=round(time.monotonic()-self.started,3), processes=data))
            except Exception as e: self.event("monitor_error", error=repr(e))

    def save(self):
        (self.folder/"results.json").write_text(json.dumps(self.results,indent=2)+"\n")
        (self.folder/"events.json").write_text(json.dumps(self.events,indent=2)+"\n")
        (self.folder/"resources.json").write_text(json.dumps(self.samples,indent=2)+"\n")

    def close(self):
        self.monitor_stop.set()
        engines = [(name,p) for name,p in self.processes if name.startswith("engine-")]
        for name,p in reversed(self.processes):
            self.stop(p); self.event("process_stopped",name=name,pid=p.pid,returncode=p.returncode)
        for s in self.servers: s.shutdown(); s.server_close()
        if hasattr(self,"stall_stop"):
            self.stall_stop.set()
            for s in self.stall_sockets: s.close()
        for f in self.logs: f.close()
        if engines:
            self.results.append(dict(name="engine_sigterm_shutdown",status="passed" if all(p.returncode==0 for _,p in engines) else "failed",returncodes={name:p.returncode for name,p in engines}))
        self.save()

    def execute(self):
        env = dict(platform=platform.platform(), uid=os.getuid(), revision=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip(), dirty=subprocess.check_output(["git","status","--short"],cwd=ROOT,text=True), binary_sha256=hashlib.sha256(self.binary.read_bytes()).hexdigest(), cargo_lock_sha256=hashlib.sha256((ROOT/"engine/Cargo.lock").read_bytes()).hexdigest(), scope="Real native Rust/FFmpeg/Icecast/HLS clients; fixture HTTP callbacks, not PHP scheduler/authentication")
        (self.folder/"environment.json").write_text(json.dumps(env,indent=2)+"\n")
        threading.Thread(target=self.monitor,daemon=True).start()
        self.tracks={1:[self.fixture("tone440",440),self.fixture("tone660",660)],2:[self.fixture("tone330",330)]}
        live_fixture=self.fixture("live880",880,8)
        cb=self.callbacks(); a,ip=self.icecast("icecast-a"); b,jp=self.icecast("icecast-b")
        hls=self.folder/"hls";hls.mkdir(); web=self.web(hls); stall=self.stalled_receiver()
        first,ctl,live=self.engine(1,cb,ip,["mp3","aac","ogg"],hls,stall,True)
        second,ctl2,_=self.engine(2,cb,jp,["mp3"])
        for fmt in ["mp3","aac","ogg"]: self.wait(lambda fmt=fmt:self.source_present(ip,f"/s1.{fmt}"),25)
        self.wait(lambda:self.source_present(jp,"/s2.mp3"),25)
        self.wait(lambda:(hls/"aac.m3u8").exists(),20)
        clients={f:self.listener("listen-"+f,f"http://127.0.0.1:{ip}/s1.{f}",28) for f in ["mp3","aac","ogg"]}
        clients["hls"]=self.listener("listen-hls",f"http://127.0.0.1:{web}/aac.m3u8",28)
        other=self.listener("listen-station2",f"http://127.0.0.1:{jp}/s2.mp3",28)
        time.sleep(4)
        def metadata():
            receipt=self.post(ctl,"metadata",{"title":"Milestone4 Override","artist":"Fixture"})
            observed = {}
            def each_format():
                sources=self.status(ip).get("icestats",{}).get("source",[])
                if isinstance(sources,dict): sources=[sources]
                for source in sources:
                    for fmt in ("mp3","aac","ogg"):
                        if source.get("listenurl","").endswith("/s1."+fmt) and "Milestone4 Override" in source.get("title",""):
                            observed[fmt]=source["title"]
                return len(observed)==3
            self.wait(each_format,4)
            return dict(receipt=receipt, titles_by_format=observed)
        self.check("metadata_reaches_real_icecast",metadata)
        time.sleep(3)
        live_process=self.spawn("live-source",[self.cache/"bin/ffmpeg","-hide_banner","-loglevel","warning","-re","-i",live_fixture,"-c:a","libmp3lame","-b:a","128k","-content_type","audio/mpeg","-f","mp3",f"icecast://fixture:{KEY}@127.0.0.1:{live}/live"])
        live_process.wait(timeout=15)
        self.event("live_source_finished",returncode=live_process.returncode)
        for fmt,pair in clients.items():
            self.check("decoded_"+fmt+"_autodj_live_fallback",lambda pair=pair:self.analyze(*pair,tones=(440,660,880),minimum=25))
        self.check("second_station_independent_audio",lambda:self.analyze(*other,tones=(330,),minimum=25))
        def live_callbacks():
            actions=[x["action"] for x in self.events if x.get("station")==1 and x.get("kind")=="callback"]
            if "djon" not in actions or "djoff" not in actions: raise AssertionError("live callback lifecycle absent")
            return dict(djon=actions.count("djon"),djoff=actions.count("djoff"),fixture_source_exit=live_process.returncode)
        self.check("live_callback_lifecycle",live_callbacks)
        # A separate listener on a separate server must keep decoding while server A is unavailable.
        healthy=self.listener("fault-independent",f"http://127.0.0.1:{jp}/s2.mp3",16)
        healthy_hls=self.listener("fault-hls",f"http://127.0.0.1:{web}/aac.m3u8",16)
        self.event("icecast_a_stop"); self.stop(a); time.sleep(3)
        a,_=self.icecast("icecast-a-restarted",ip)
        started=time.monotonic()
        self.check("icecast_reconnection",lambda:self.reconnected(ip,started))
        recovery=self.listener("recovered-mp3",f"http://127.0.0.1:{ip}/s1.mp3",8)
        self.check("recovered_listener_audio",lambda:self.analyze(*recovery,tones=(440,660),minimum=7,require_all_tones=False))
        self.check("other_station_survives_icecast_failure",lambda:self.analyze(*healthy,tones=(330,),minimum=15))
        self.check("hls_survives_icecast_failure",lambda:self.analyze(*healthy_hls,minimum=15))
        # Force the HLS directory path to become a regular file, then restore it.
        healthy=self.listener("hls-fault-mp3",f"http://127.0.0.1:{ip}/s1.mp3",16)
        saved=self.folder/"hls-saved";hls.rename(saved);hls.write_text("deliberate HLS filesystem fault\n")
        self.event("hls_storage_fault")
        time.sleep(6)
        hls.unlink();hls.mkdir(); self.event("hls_storage_restored")
        self.check("hls_storage_recovery",lambda:self.hls_recovered(hls))
        self.check("icecast_survives_hls_storage_failure",lambda:self.analyze(*healthy,tones=(440,660),minimum=15))
        # Freeze the distinct 192k native encoder: its PCM pipe must back up,
        # rather than relying on unknown TCP buffer sizes to create a stall.
        def stalled_encoder():
            rows=subprocess.check_output(["ps","-axww","-o","pid=","-o","ppid=","-o","command="],text=True)
            selected=[int(row.split(None,2)[0]) for row in rows.splitlines() if len(row.split(None,2))==3 and int(row.split(None,2)[1])==first.pid and "-b:a 192k" in row]
            if len(selected)!=1: raise AssertionError("distinct nonreading-output encoder not found")
            child=selected[0]
            pair=self.listener("encoder-stall-healthy",f"http://127.0.0.1:{jp}/s2.mp3",12)
            same_station=self.listener("encoder-stall-same-station",f"http://127.0.0.1:{ip}/s1.mp3",12)
            os.kill(child,signal.SIGSTOP);self.event("encoder_frozen",pid=child)
            try:
                time.sleep(6)
                start=time.monotonic()
                receipt=self.post(ctl,"metadata",{"title":"During encoder stall","artist":"Fixture"})
                def applied():
                    data=json.loads(self.get(f"http://127.0.0.1:{ctl}/commands/{receipt['request_id']}",True))
                    return data.get("status")=="applied"
                self.wait(applied,2)
                control_delay=time.monotonic()-start
            finally:
                os.kill(child,signal.SIGCONT);self.event("encoder_resumed",pid=child)
            return dict(same_station=self.analyze(*same_station,minimum=11),other_station=self.analyze(*pair,tones=(330,),minimum=11),control_applied_seconds=control_delay,frozen_seconds=6)
        self.check("frozen_encoder_isolation_and_control",stalled_encoder)
        def nonreading():
            count=sum(x["kind"]=="nonreading_receiver_connected" for x in self.events)
            if count<1 or not self.healthy(ctl) or not self.healthy(ctl2): raise AssertionError("nonreading receiver or engine liveness absent")
            if not any(row["processes"] for row in self.samples): raise AssertionError("native resource sampler returned no processes")
            return dict(connections=count,exposure_seconds=round(time.monotonic()-self.started,2),limit="No claim that all sender/kernel buffers were exhausted")
        self.check("nonreading_output_does_not_stop_healthy_outputs",nonreading)
        return not any(x["status"]=="failed" for x in self.results)

    def reconnected(self,ip,started):
        self.wait(lambda:self.source_present(ip,"/s1.mp3"),18)
        return dict(seconds_until_mount=round(time.monotonic()-started,3))

    def hls_recovered(self,hls):
        self.wait(lambda:(hls/"aac.m3u8").exists(),20)
        pair=self.listener("hls-recovered",f"http://127.0.0.1:{self.servers[1].server_port}/aac.m3u8",7)
        return self.analyze(*pair,minimum=6)


def main():
    p=argparse.ArgumentParser();p.add_argument("cache",type=Path);args=p.parse_args()
    if platform.system()!="FreeBSD" or os.getuid()==0: raise SystemExit("Run unprivileged on native FreeBSD")
    run=Run(args.cache);print("Evidence:",run.folder,flush=True)
    ok=False
    try: ok=run.execute()
    except Exception as e:
        run.results.append(dict(name="harness_execution",status="failed",error=repr(e)));print(repr(e),flush=True)
    finally: run.close()
    ok = ok and not any(x["status"]=="failed" for x in run.results)
    print("RESULT", "PASS" if ok else "FAIL",flush=True)
    raise SystemExit(0 if ok else 1)


if __name__=="__main__": main()
