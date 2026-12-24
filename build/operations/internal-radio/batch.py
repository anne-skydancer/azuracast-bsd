#!/usr/local/bin/python3.12
"""Finite Gatekeeper internal-radio DNS/TLS/nginx transaction.

No package, player, engine, PF, public-proxy or application database changes.
The credential phase stays attached to the administrator's terminal; the
bounded routing transaction then runs detached and publishes safe receipts.
"""
from __future__ import annotations

import array
import concurrent.futures
import hashlib
import http.client
import ipaddress
import json
import os
from pathlib import Path
import pwd
import re
import selectors
import socket
import ssl
import stat
import subprocess
import sys
import tarfile
import time
from urllib.parse import urljoin, urlsplit

ZONE = "skydancerfamily.net"
STATIONS = {"radio.skydancerfamily.net": (1, "radio_skydancer"),
            "entanglementsradio.skydancerfamily.net": (4, "radio_entanglements")}
PRIVATE4 = "10.8.0.80"
PRIVATE6 = "fdc1:5d5b:ed9d:2100::80"
PROXY = Path("/jails/proxy-in/usr/local/etc/nginx")
TARGET = PROXY / "conf.d/zz-radio-stations.conf"
TLS = PROXY / "tls/radio-stations"
CA_DATASET = "gatekeeper/storage/pki"
CA = Path("/storage/pki")
MARKER = Path("/root/azuracast-internal-radio.once")
ROOT_CERT = Path("/storage/pki-public/root.crt")
INTERMEDIATE = Path("/storage/pki-public/infrastructure.crt")
RR_TYPES = ("CNAME", "A", "AAAA")
CERTIFICATE_SUBJECT = "/C=PT/O=AMC202D/CN=radio.skydancerfamily.net"
CERTIFICATE_PROFILE = (
    "[server_cert]\nsubjectKeyIdentifier=hash\nauthorityKeyIdentifier=keyid:always,issuer\n"
    "basicConstraints=critical,CA:false\nkeyUsage=critical,digitalSignature,keyEncipherment\n"
    "extendedKeyUsage=serverAuth\n"
    "subjectAltName=DNS:radio.skydancerfamily.net,DNS:entanglementsradio.skydancerfamily.net\n"
    "crlDistributionPoints=URI:http://pki.skydancerfamily.net/infrastructure.crl\n"
    "authorityInfoAccess=caIssuers;URI:http://pki.skydancerfamily.net/infrastructure.crt\n"
)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def parse_zone(text):
    records = {}
    for line in text.splitlines():
        parts = line.split(None, 4)
        if len(parts) != 5 or parts[2] != "IN" or parts[3] not in RR_TYPES:
            continue
        name, ttl, _, kind, value = parts
        name = name.rstrip(".").lower()
        if name not in STATIONS:
            continue
        rrset = records.setdefault(name, {}).setdefault(kind, {"ttl": int(ttl), "values": []})
        if rrset["ttl"] != int(ttl):
            raise RuntimeError("Mixed TTLs in a target RRset")
        rrset["values"].append(value)
    for name in STATIONS:
        records.setdefault(name, {})
        for rrset in records[name].values():
            rrset["values"].sort()
    return records


def desired_records():
    return {name: {"A": {"ttl": 300, "values": [PRIVATE4]},
                   "AAAA": {"ttl": 300, "values": [PRIVATE6]}}
            for name in STATIONS}


def replace_records(backend, wanted):
    """Change only the two approved names, removing CNAME conflicts first."""
    current = backend.records()
    for name in STATIONS:
        for kind in RR_TYPES:
            if kind in current[name] and current[name].get(kind) != wanted[name].get(kind):
                backend.delete(name, kind)
        for kind in RR_TYPES:
            if kind in wanted[name] and current[name].get(kind) != wanted[name][kind]:
                backend.replace(name, kind, wanted[name][kind])


def hls_url(parent, reference):
    url = urlsplit(urljoin(parent, reference))
    origin = urlsplit(parent)
    if (url.scheme != "https" or url.hostname != origin.hostname or
            url.port not in (None, 443) or url.username or url.password or
            not url.path.startswith("/hls/")):
        raise RuntimeError("HLS reference is outside its station origin")
    return url.path + ("?" + url.query if url.query else "")


class CommandFailure(RuntimeError):
    pass


class Connection(http.client.HTTPSConnection):
    def __init__(self, host, peer, context):
        super().__init__(host, 443, timeout=8, context=context)
        self.peer = peer

    def connect(self):
        raw = socket.create_connection((self.peer, self.port), self.timeout)
        self.sock = self._context.wrap_socket(raw, server_hostname=self.host)


class Job:
    def __init__(self, work):
        self.work = Path(work)
        self.plan = json.loads((self.work / "plan.json").read_text())
        self.counter = 0
        self.secrets = []
        self.state = {"status": "preparing", "phase": "initializing",
                      "job": self.work.name, "root_evidence": str(self.work),
                      "source_revision": self.plan["source_revision"], "checks": {},
                      "started_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                      "player_changed": False, "application_or_media_modified": False,
                      "public_proxy_or_pf_modified": False}
        for jail in ("ns1", "ns2"):
            path = Path("/jails") / jail / "usr/local/etc/pdns/pdns.conf"
            for line in path.read_text().splitlines():
                if "=" in line:
                    key, value = line.split("=", 1)
                    if re.search(r"password|secret|token|key", key, re.I) and len(value.strip()) >= 4:
                        self.secrets.append(value.strip().strip("\"'"))

    def prepare_trust(self):
        # Published CA certificates are DER, while Python's cafile expects PEM.
        for path, digest in ((ROOT_CERT, self.plan["root_der_sha256"]),
                             (INTERMEDIATE, self.plan["issuer_der_sha256"])):
            if sha(path) != digest:
                raise RuntimeError("Published CA certificate identity differs")
        pem = ssl.DER_cert_to_PEM_cert(ROOT_CERT.read_bytes())
        (self.work / "root-ca.pem").write_text(pem)

    def safe(self, message):
        text = str(message)
        for secret in self.secrets:
            text = text.replace(secret, "[redacted]")
        text = re.sub(r"-----BEGIN [^-]+-----.*?-----END [^-]+-----", "[PEM omitted]", text, flags=re.S)
        text = re.sub(r"(password|api[-_]key|secret|token)\s*[=:]\s*\S+", r"\1=[redacted]", text, flags=re.I)
        text = re.sub(r"(://[^\s/:]+:)[^@\s]+@", r"\1[redacted]@", text)
        return text[-2200:]

    def publish(self, phase, **fields):
        self.state.update(phase=phase, **fields)
        self.counter = max(self.counter, self.state.get("publish_sequence", 0)) + 1
        self.state["publish_sequence"] = self.counter
        data = (json.dumps(self.state, indent=2) + "\n").encode()
        (self.work / "status.json").write_bytes(data)
        account = pwd.getpwnam("anne")
        path = Path(account.pw_dir) / f"radio-internal-{self.work.name}-{self.counter:03d}.json"
        fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
            os.fchmod(handle.fileno(), 0o640)
            os.fchown(handle.fileno(), 0, 0)

    def run(self, label, args, data=None, timeout=30, interactive=False, accept=(0,)):
        prefix = self.work / ("command-" + label)
        if interactive:
            # Only the native programs read credentials from the controlling
            # terminal. The parent never reads or stores terminal input.
            with open("/dev/tty", "r+b", buffering=0) as tty:
                p = subprocess.Popen(args, stdin=tty, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                streams = selectors.DefaultSelector()
                streams.register(p.stdout, selectors.EVENT_READ, "out")
                streams.register(p.stderr, selectors.EVENT_READ, "err")
                buffers = {"out": bytearray(), "err": bytearray()}
                deadline = time.monotonic() + timeout
                try:
                    while streams.get_map():
                        if time.monotonic() > deadline:
                            raise subprocess.TimeoutExpired(args, timeout)
                        for item, _ in streams.select(0.2):
                            chunk = os.read(item.fileobj.fileno(), 4096)
                            if not chunk:
                                streams.unregister(item.fileobj)
                                continue
                            buffers[item.data].extend(chunk)
                            # ZFS prompts on stdout; OpenSSL prompts on stderr.
                            # Both are native program output, never terminal input.
                            tty.write(chunk)
                    p.wait(timeout=5)
                except BaseException:
                    if p.poll() is None:
                        p.terminate()
                        try:
                            p.wait(timeout=5)
                        except subprocess.TimeoutExpired:
                            p.kill(); p.wait()
                    raise
                finally:
                    streams.close()
                    p.stdout.close(); p.stderr.close()
                stdout, stderr, code = bytes(buffers["out"]), bytes(buffers["err"]), p.returncode
        else:
            p = subprocess.run(args, input=data, capture_output=True, timeout=timeout)
            stdout, stderr, code = p.stdout, p.stderr, p.returncode
        Path(str(prefix) + ".stdout.PRIVATE").write_bytes(stdout)
        Path(str(prefix) + ".stderr.PRIVATE").write_bytes(stderr)
        if code not in accept:
            raise CommandFailure(f"{label}: exit {code}: {self.safe((stderr or stdout).decode(errors='replace'))}")
        return stdout

    def util(self, *args, jail="ns1"):
        label = "pdns-" + jail + "-" + "-".join(args[:2]) + "-" + str(time.monotonic_ns())
        return self.run(label, ["/usr/sbin/jexec", jail, "/usr/local/bin/pdnsutil",
                               "--config-dir=/usr/local/etc/pdns", *args]).decode()

    def records(self):
        return parse_zone(self.util("zone", "list", ZONE))

    def delete(self, name, kind):
        self.util("rrset", "delete", ZONE, name + ".", kind)

    def replace(self, name, kind, rrset):
        self.util("rrset", "replace", ZONE, name + ".", kind, str(rrset["ttl"]), *rrset["values"])

    def finish_dns(self):
        self.util("zone", "rectify", ZONE)
        self.util("zone", "increase-serial", ZONE)
        self.run("notify-secondary", ["/usr/sbin/jexec", "ns1", "/usr/local/bin/pdns_control",
                                      "--config-dir=/usr/local/etc/pdns", "notify", ZONE])
        for jail in ("ns1", "ns2"):
            for name in STATIONS:
                self.run(f"purge-{jail}-{name}", ["/usr/sbin/jexec", jail, "/usr/local/bin/pdns_control",
                         "--config-dir=/usr/local/etc/pdns", "purge", name])
            self.run("recursor-purge-" + jail, ["/usr/sbin/jexec", jail, "/usr/local/bin/rec_control",
                     "--config-dir=/usr/local/etc/pdns", "wipe-cache", *STATIONS])

    def preflight(self):
        for path, digest in self.plan["unchanged_files"].items():
            if sha(path) != digest:
                raise RuntimeError("Reviewed configuration changed: " + path)
        if TARGET.exists() or TARGET.is_symlink() or TLS.exists() or TLS.is_symlink():
            raise RuntimeError("New station configuration or certificate destination already exists")
        if 'nginx_enable="YES"' not in Path("/jails/proxy-in/etc/rc.conf").read_text():
            raise RuntimeError("Persistent nginx startup is not enabled")
        source = (PROXY / "nginx.conf").read_text()
        if "include /usr/local/etc/nginx/conf.d/*.conf;" not in source:
            raise RuntimeError("Persistent nginx include contract differs")
        for path in (PROXY / "conf.d").glob("*.conf"):
            hosts = re.findall(r"\bserver_name\s+([^;]+);", path.read_text())
            if any(name in line.split() for name in STATIONS for line in hosts):
                raise RuntimeError("An existing station virtual host must be preserved")
        expected = {name: {"CNAME": {"ttl": 300, "values": [ZONE + "."]}} for name in STATIONS}
        before = self.records()
        if before != expected:
            raise RuntimeError("Stored station DNS differs from the reviewed baseline")
        (self.work / "dns-before.json").write_text(json.dumps(before, indent=2) + "\n")
        return before

    def zfs_properties(self):
        raw = self.run("ca-dataset-state-" + str(time.monotonic_ns()), ["/sbin/zfs", "get", "-H", "-o", "property,value",
                       "mounted,keystatus,canmount,mountpoint,keyformat,keylocation", CA_DATASET]).decode()
        return dict(line.split("\t", 1) for line in raw.splitlines())

    def certificate(self, existing_key=None):
        initial = self.zfs_properties()
        expected = {"mounted": "no", "keystatus": "unavailable", "canmount": "noauto",
                    "mountpoint": str(CA), "keyformat": "passphrase", "keylocation": "prompt"}
        if initial != expected or any(CA.iterdir()):
            raise RuntimeError("Offline CA state differs; preserve the existing CA operation")
        loaded = mounted = False
        try:
            self.publish("waiting-for-PKI-unlock", ca_initial_state=initial)
            self.run("unlock-existing-CA", ["/sbin/zfs", "load-key", CA_DATASET], timeout=600, interactive=True)
            loaded = True
            self.run("mount-existing-CA", ["/sbin/zfs", "mount", CA_DATASET])
            mounted = True
            issuer = CA / "infrastructure/certs/infrastructure.cert.pem"
            root = CA / "root/certs/root.cert.pem"
            for path, expected_hash in [(issuer, self.plan["issuer_der_sha256"]), (root, self.plan["root_der_sha256"])]:
                der = self.run("CA-identity-" + path.name, ["/usr/bin/openssl", "x509", "-in", str(path), "-outform", "DER"])
                if hashlib.sha256(der).hexdigest() != expected_hash:
                    raise RuntimeError("Existing CA identity differs")
            deploy = CA / "infrastructure/deployment" / self.work.name
            deploy.mkdir(mode=0o700)
            key, csr, leaf = (deploy / name for name in ("server.key.pem", "server.csr.pem", "server.cert.pem"))
            if existing_key is None:
                self.run("generate-station-key", ["/usr/bin/openssl", "genpkey", "-algorithm", "RSA", "-pkeyopt", "rsa_keygen_bits:3072", "-out", str(key)])
            else:
                key.write_bytes(Path(existing_key).read_bytes())
                key.chmod(0o600)
            self.run("station-CSR", ["/usr/bin/openssl", "req", "-new", "-sha384", "-key", str(key), "-out", str(csr),
                     "-subj", CERTIFICATE_SUBJECT])
            profile = deploy / "server.cnf"
            profile.write_text(CERTIFICATE_PROFILE)
            self.publish("waiting-for-infrastructure-CA-signing", ca_deployment=str(deploy))
            self.run("issue-station-certificate", ["/usr/bin/openssl", "ca", "-batch", "-config", str(CA / "infrastructure/openssl.cnf"),
                     "-extfile", str(profile), "-extensions", "server_cert", "-days", "365", "-md", "sha384", "-notext",
                     "-in", str(csr), "-out", str(leaf)], timeout=600, interactive=True)
            for name in STATIONS:
                self.run("verify-cert-" + name, ["/usr/bin/openssl", "verify", "-x509_strict", "-purpose", "sslserver",
                         "-verify_hostname", name, "-CAfile", str(root), "-untrusted", str(issuer), str(leaf)])
            self.run("check-station-key", ["/usr/bin/openssl", "pkey", "-in", str(key), "-check", "-noout"])
            cert_pub = self.run("certificate-public-key", ["/usr/bin/openssl", "x509", "-in", str(leaf), "-noout", "-pubkey"])
            key_pub = self.run("station-public-key", ["/usr/bin/openssl", "pkey", "-in", str(key), "-pubout"])
            if cert_pub != key_pub:
                raise RuntimeError("Issued certificate and station key do not match")
            (self.work / "server.key.pem").write_bytes(key.read_bytes())
            (self.work / "server.fullchain.pem").write_bytes(leaf.read_bytes().rstrip() + b"\n" + issuer.read_bytes())
            der = self.run("issued-cert-DER", ["/usr/bin/openssl", "x509", "-in", str(leaf), "-outform", "DER"])
            self.state["certificate_sha256"] = hashlib.sha256(der).hexdigest()
            self.state["certificate_metadata"] = self.run("issued-cert-public-metadata", ["/usr/bin/openssl", "x509", "-in", str(leaf),
                "-noout", "-subject", "-issuer", "-dates", "-ext", "subjectAltName"]).decode()
        finally:
            cleanup_errors = []
            if mounted:
                try:
                    self.run("close-CA-mount", ["/sbin/zfs", "unmount", CA_DATASET])
                except Exception as error:
                    cleanup_errors.append(self.safe(error))
            if loaded and self.zfs_properties()["mounted"] == "no":
                try:
                    self.run("unload-CA-key", ["/sbin/zfs", "unload-key", CA_DATASET])
                except Exception as error:
                    cleanup_errors.append(self.safe(error))
            self.state["ca_final_state"] = self.zfs_properties()
            if cleanup_errors:
                raise RuntimeError("CA cleanup needs administrator attention: " + "; ".join(cleanup_errors))
        if self.state["ca_final_state"] != initial:
            raise RuntimeError("Offline CA state was not fully restored")

    def request(self, name, path, peer, private, capture_seconds=0):
        context = ssl.create_default_context(cafile=str(self.work / "root-ca.pem")) if private else ssl.create_default_context()
        connection = Connection(name, peer, context)
        started = time.monotonic()
        try:
            connection.request("GET", path, headers={"User-Agent": "AzuraCast-internal-routing-acceptance", "Connection": "close", "Accept-Encoding": "identity"})
            actual_peer = connection.sock.getpeername()[0]
            peer_cert = hashlib.sha256(connection.sock.getpeercert(binary_form=True)).hexdigest()
            response = connection.getresponse()
            first = time.monotonic() - started
            if capture_seconds and (response.status != 200 or not (response.getheader("Content-Type") or "").startswith("audio/mpeg")):
                raise RuntimeError(f"MP3 response for {name}: HTTP {response.status}, type {response.getheader('Content-Type')}")
            body = bytearray()
            deadline = time.monotonic() + capture_seconds
            while True:
                chunk = response.read1(65536)
                if not chunk:
                    break
                body.extend(chunk)
                if len(body) > 2 * 1024 * 1024:
                    raise RuntimeError("Listener response exceeds the bounded capture")
                if capture_seconds and time.monotonic() >= deadline:
                    break
            metadata = {"http": response.status, "content_type": response.getheader("Content-Type"),
                        "peer": actual_peer, "certificate_sha256": peer_cert,
                        "first_response_seconds": round(first, 4), "bytes": len(body),
                        "capture_seconds": round(time.monotonic() - started, 4), "tls_verified": True}
            if capture_seconds and time.monotonic() < deadline - 0.1:
                raise RuntimeError("Live MP3 stream ended during the bounded listener capture")
            return metadata, bytes(body)
        finally:
            connection.close()

    def public_peer(self):
        addresses = sorted({item[4][0] for item in socket.getaddrinfo(ZONE, 443, socket.AF_INET, socket.SOCK_STREAM)})
        addresses = [s for s in addresses if ipaddress.ip_address(s).is_global]
        if not addresses:
            raise RuntimeError("Public Cloudflare endpoint is unavailable")
        return addresses[0]

    def api(self, name, peer, private):
        ident, station = STATIONS[name]
        meta, body = self.request(name, "/api/nowplaying/" + station, peer, private)
        if meta["http"] != 200 or json.loads(body).get("station", {}).get("id") != ident:
            raise RuntimeError("Station API route does not match: " + name)
        return meta

    def nginx_check(self, label):
        self.run(label, ["/usr/sbin/jexec", "proxy-in", "/usr/local/sbin/nginx", "-t"])
        text = (self.work / ("command-" + label + ".stderr.PRIVATE")).read_text()
        if re.search(r"conflicting server name|duplicate", text, re.I):
            raise RuntimeError("New nginx configuration conflicts with an existing listener")

    def install_route(self):
        TLS.mkdir(mode=0o700)
        for name, mode in [("server.key.pem", 0o600), ("server.fullchain.pem", 0o644)]:
            path = TLS / name
            path.write_bytes((self.work / name).read_bytes())
            path.chmod(mode)
        temporary = PROXY / "conf.d" / (".radio-stations-" + self.work.name)
        temporary.write_bytes((self.work / "stations.conf").read_bytes())
        temporary.chmod(0o644)
        os.replace(temporary, TARGET)

    def wait_private_routes(self):
        deadline = time.monotonic() + 15
        good = 0
        while time.monotonic() < deadline:
            try:
                for name in STATIONS:
                    self.api(name, PRIVATE4, True)
                good += 1
                if good == 2:
                    return
            except Exception:
                good = 0
            time.sleep(0.5)
        raise RuntimeError("New private nginx station routes did not become ready")

    def wait_dns(self):
        deadline = time.monotonic() + 330
        last_publish = time.monotonic()
        last = {}
        while time.monotonic() < deadline:
            good = True
            for resolver in ("10.8.0.53", "10.8.0.54"):
                for name in STATIONS:
                    for kind, address in (("A", PRIVATE4), ("AAAA", PRIVATE6)):
                        try:
                            text = self.run("DNS-answer-" + str(time.monotonic_ns()),
                                ["/usr/bin/drill", "@" + resolver, name, kind],
                                timeout=6, accept=tuple(range(256))).decode()
                        except subprocess.TimeoutExpired:
                            text = ""
                        rows = [line.split() for line in text.splitlines() if not line.startswith(";")]
                        values = [row[4] for row in rows if len(row) >= 5 and row[0].rstrip(".") == name and row[3] == kind]
                        valid = values == [address] and not any(len(r) >= 4 and r[0].rstrip(".") == name and r[3] == "CNAME" for r in rows)
                        last[resolver + "/" + name + "/" + kind] = {"valid": valid, "values": values}
                        good = good and valid
            if good:
                self.state["checks"]["recursive_DNS"] = last
                return
            self.state["DNS_last_answers"] = last
            if time.monotonic() - last_publish >= 30:
                self.publish("waiting-for-existing-DNS-caches")
                last_publish = time.monotonic()
            time.sleep(3)
        raise RuntimeError("Recursive DNS station answers did not converge within the old 300-second TTL")

    def decode(self, label, encoded):
        pcm = self.run("decode-" + label, ["/usr/sbin/jexec", "azuracast-bsd", "/usr/local/bin/ffmpeg",
            "-hide_banner", "-loglevel", "error", "-threads", "1", "-i", "pipe:0", "-t", "8", "-vn",
            "-ac", "1", "-ar", "8000", "-f", "s16le", "pipe:1"], data=encoded, timeout=30)
        samples = array.array("h", pcm)
        peak = max((abs(n) for n in samples), default=0)
        if len(pcm) < 128000 or peak == 0:
            raise RuntimeError("Decoded listener evidence is short or silent: " + label)
        return {"decoded_seconds": len(pcm) / 16000, "pcm_bytes": len(pcm), "peak": peak,
                "pcm_sha256": hashlib.sha256(pcm).hexdigest(), "method": "validated HTTPS capture then native installed decoder"}

    def listener(self, name, peer, private, kind):
        label = ("private-" if private else "public-") + name + "-" + kind
        if kind == "mp3":
            meta, encoded = self.request(name, "/radio.mp3", peer, private, capture_seconds=8)
            if meta["http"] != 200 or not (meta["content_type"] or "").startswith("audio/mpeg"):
                raise RuntimeError("MP3 response is invalid: " + label)
        else:
            path = "/hls/live.m3u8"
            playlist = None
            for _ in range(3):
                meta, body = self.request(name, path, peer, private)
                text = body.decode()
                if meta["http"] != 200 or not text.startswith("#EXTM3U"):
                    raise RuntimeError("HLS playlist is invalid: " + label)
                lines = [s.strip() for s in text.splitlines() if s.strip() and not s.startswith("#")]
                if "#EXT-X-STREAM-INF" in text:
                    path = hls_url("https://" + name + path, lines[0])
                else:
                    playlist = text
                    break
            if playlist is None or not lines:
                raise RuntimeError("HLS media playlist is unavailable: " + label)
            parts = []
            init = re.search(r'#EXT-X-MAP:.*?URI="([^"]+)"', playlist)
            durations = [float(s.split(":", 1)[1].split(",", 1)[0])
                         for s in playlist.splitlines() if s.startswith("#EXTINF:")]
            if len(durations) != len(lines):
                raise RuntimeError("HLS segment duration accounting differs")
            count, elapsed = 0, 0.0
            for duration in reversed(durations):
                count += 1
                elapsed += duration
                if elapsed >= 10:
                    break
            if elapsed < 8 or count > 16:
                raise RuntimeError("HLS media window is insufficient for the listener check")
            refs = ([init[1]] if init else []) + lines[-count:]
            for ref in refs:
                part_path = hls_url("https://" + name + path, ref)
                part_meta, part = self.request(name, part_path, peer, private)
                if part_meta["http"] != 200 or not part:
                    raise RuntimeError("HLS media segment is unavailable: " + label)
                parts.append(part)
            encoded = b"".join(parts)
            meta.update(media_playlist=path, segments=count, advertised_segment_seconds=elapsed)
        (self.work / (label + ".encoded.PRIVATE")).write_bytes(encoded)
        return label, {"transport": meta, "audio": self.decode(label, encoded)}

    def verify_unchanged(self):
        for path, digest in self.plan["unchanged_files"].items():
            if sha(path) != digest:
                raise RuntimeError("Unrelated configuration changed during the operation: " + path)

    def execute(self):
        before = json.loads((self.work / "dns-before.json").read_text())
        route_written = dns_started = False
        try:
            self.publish("installing-private-route", status="running")
            self.preflight()
            route_written = True
            self.install_route()
            self.nginx_check("validate-complete-nginx-config")
            self.run("reload-private-nginx", ["/usr/sbin/jexec", "proxy-in", "/usr/sbin/service", "nginx", "reload"])
            self.wait_private_routes()
            self.publish("checking-private-and-public-listeners")
            peer = self.public_peer()
            checks = {}
            with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
                futures = [pool.submit(self.listener, name, address, private, kind)
                    for name in STATIONS for address, private in ((PRIVATE4, True), (peer, False))
                    for kind in ("mp3", "hls")]
                for future in futures:
                    label, evidence = future.result()
                    checks[label] = evidence
            self.state["checks"]["listeners"] = checks
            for name in STATIONS:
                self.api(name, PRIVATE6, True)
                self.api(name, peer, False)
                for private, address in ((True, PRIVATE4), (False, peer)):
                    for path in ("/admin.html", "/status-json.xsl", "/radio/8000/admin/", "/radio/8010/admin/"):
                        meta, _ = self.request(name, path, address, private)
                        if meta["http"] != 404:
                            raise RuntimeError("Icecast administrative namespace was exposed")
            for port in (8000, 8010):
                self.run("private-Icecast-denial-" + str(port), ["/usr/sbin/jexec", "proxy-out", "/usr/bin/nc", "-z", "-w", "2", "10.8.0.201", str(port)], accept=(1,))
            self.verify_unchanged()
            self.publish("updating-two-persistent-DNS-names")
            if self.records() != before:
                raise RuntimeError("Station DNS changed before its transaction")
            dns_started = True
            replace_records(self, desired_records())
            self.finish_dns()
            self.publish("waiting-for-existing-DNS-caches")
            self.wait_dns()
            for jail in ("ns1", "ns2"):
                actual = parse_zone(self.util("zone", "list", ZONE, jail=jail))
                if actual != desired_records():
                    raise RuntimeError("Persisted station DNS readback differs: " + jail)
            self.state["checks"]["persisted_DNS"] = desired_records()
            for name in STATIONS:
                resolved = {item[4][0] for item in socket.getaddrinfo(name, 443, 0, socket.SOCK_STREAM)}
                if not resolved or not resolved.issubset({PRIVATE4, PRIVATE6}):
                    raise RuntimeError("Host resolver still selects the public station path: " + name)
                self.api(name, name, True)
            self.verify_unchanged()
            self.state["checks"]["private_station_config_sha256"] = sha(TARGET)
            self.state["checks"]["public_proxy_and_PF_unchanged"] = True
            self.state["checks"]["Icecast_admin_denied"] = True
            self.publish("completed", status="passed", finished_utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))
            return 0
        except Exception as error:
            failure = self.safe(error)
            recovery = []
            try:
                if dns_started:
                    current = self.records()
                    for name in STATIONS:
                        for kind, rrset in current[name].items():
                            if rrset not in (before[name].get(kind), desired_records()[name].get(kind)):
                                raise RuntimeError("Target DNS has an unowned concurrent change; automatic rollback stopped")
                    replace_records(self, before)
                    self.finish_dns()
                    recovery.append("original station DNS RRsets restored with a newer SOA serial")
                if route_written and TARGET.exists() and not dns_started:
                    if sha(TARGET) != sha(self.work / "stations.conf"):
                        raise RuntimeError("Station config has an unowned concurrent change; preserve it")
                    os.replace(TARGET, self.work / "disabled-station-config.conf")
                    self.nginx_check("validate-restored-nginx")
                    self.run("reload-restored-nginx", ["/usr/sbin/jexec", "proxy-in", "/usr/sbin/service", "nginx", "reload"])
                    recovery.append("prior nginx configuration restored")
                elif route_written and TARGET.exists():
                    recovery.append("valid private station endpoint retained for clients with cached private DNS answers")
            except Exception as restore_error:
                recovery.append("administrator recovery required: " + self.safe(restore_error))
            self.publish("failed", status="failed", failure=failure, recovery=recovery,
                         finished_utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))
            return 1


def main():
    if os.geteuid() != 0 or os.uname().nodename != "gatekeeper.skydancerfamily.net":
        raise SystemExit("Reviewed Gatekeeper administrator only")
    os.umask(0o077)
    mode, work = sys.argv[1:3]
    root = Path(work)
    if root.parent != Path("/root") or not root.name.startswith("radio-internal-launch.") or root.is_symlink():
        raise SystemExit("Invalid private operation directory")
    if mode == "--prepare":
        bundle = root / "inputs.tar.gz"
        with tarfile.open(bundle, "r:gz") as archive:
            members = archive.getmembers()
            if sorted(m.name for m in members) != ["plan.json", "stations.conf"] or any(not m.isfile() or m.size > 200000 for m in members):
                raise SystemExit("Reviewed input archive differs")
            for member in members:
                destination = root / member.name
                with destination.open("xb") as output:
                    output.write(archive.extractfile(member).read())
        job = Job(root)
        try:
            job.publish("preflight")
            fd = os.open(MARKER, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
            with os.fdopen(fd, "w") as marker:
                json.dump({"work": str(root), "source_revision": job.plan["source_revision"]}, marker)
            job.preflight()
            job.prepare_trust()
            for name in STATIONS:
                job.api(name, job.public_peer(), False)
            job.certificate()
            job.publish("launching-routing-transaction")
            job.run("detach-routing-transaction", ["/usr/sbin/daemon", "-f", "-o", str(root / "launcher.PRIVATE.log"),
                "/usr/bin/env", "-i", "PATH=/sbin:/bin:/usr/sbin:/usr/bin:/usr/local/sbin:/usr/local/bin",
                "HOME=/root", "USER=root", "LOGNAME=root", "LC_ALL=C", "/usr/local/bin/python3.12", "-I", str(root / "batch.py"), "--execute", str(root)])
            print("Detached complete internal-radio transaction: " + str(root), flush=True)
        except Exception as error:
            job.publish("preparation-failed", status="failed", failure=job.safe(error))
            print("Internal-radio preparation failed: " + job.safe(error), file=sys.stderr, flush=True)
            return 1
    elif mode == "--execute":
        job = Job(root)
        job.state = json.loads((root / "status.json").read_text())
        return job.execute()
    else:
        raise SystemExit("Unknown operation mode")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as error:
        # A readable, secret-free capsule even if initialization failed before
        # a Job existed. Do not expose unknown exception text or private logs.
        root = Path(sys.argv[2]) if len(sys.argv) >= 3 else None
        if (os.geteuid() == 0 and root and root.parent == Path("/root") and
                root.name.startswith("radio-internal-launch.") and not root.is_symlink()):
            capsule = {"status": "failed", "phase": "initialization-failed", "job": root.name,
                       "failure_class": type(error).__name__, "root_evidence": str(root),
                       "public_proxy_or_pf_modified": False, "application_or_media_modified": False}
            path = Path(pwd.getpwnam("anne").pw_dir) / ("radio-internal-" + root.name + "-fatal.json")
            fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o640)
            with os.fdopen(fd, "w") as handle:
                json.dump(capsule, handle)
                os.fchmod(handle.fileno(), 0o640)
        print("Internal-radio initialization failed: " + type(error).__name__, file=sys.stderr)
        raise SystemExit(1)
