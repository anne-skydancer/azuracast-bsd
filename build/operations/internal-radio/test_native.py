"""One native syntax test in an owned disposable directory; no nginx startup."""
from pathlib import Path
import json
import os
import socket
import subprocess
import sys
import tempfile

here = Path(__file__).resolve().parent
work = Path(tempfile.mkdtemp(prefix="internal-radio-native.", dir="/home/anne/.cache/azuracast-qualification"))
base = Path("/home/anne/.cache/azuracast-qualification/application/runtime/usr/local")
contract = subprocess.run([sys.executable, "-I", str(here / "test_contract.py"), sys.argv[2]], capture_output=True, text=True)
if contract.returncode:
    raise SystemExit(contract.stdout + contract.stderr)
subprocess.run([sys.executable, "-I", str(here / "prepare.py"), "TEST-ONLY", sys.argv[1], str(work / "frozen")], check=True, capture_output=True)
subprocess.run(["/usr/bin/openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-subj", "/CN=fixture.invalid",
                "-days", "1", "-keyout", str(work / "key.pem"), "-out", str(work / "cert.pem")], check=True, capture_output=True)
config = (work / "frozen/stations.conf").read_text()
with socket.socket() as sock:
    sock.bind(("127.0.0.1", 0))
    https_port = sock.getsockname()[1]
with socket.socket() as sock:
    sock.bind(("127.0.0.1", 0))
    http_port = sock.getsockname()[1]
for before, after in (
    ("listen 10.8.0.80:443 ssl;", f"listen 127.0.0.1:{https_port} ssl;"),
    ("listen [fdc1:5d5b:ed9d:2100::80]:443 ssl;", f"listen [::]:{https_port} ssl;"),
    ("listen 10.8.0.80:80;", f"listen 127.0.0.1:{http_port};"),
    ("listen [fdc1:5d5b:ed9d:2100::80]:80;", f"listen [::]:{http_port};"),
    ("/usr/local/etc/nginx/tls/radio-stations/server.fullchain.pem", str(work / "cert.pem")),
    ("/usr/local/etc/nginx/tls/radio-stations/server.key.pem", str(work / "key.pem")),
    ("/usr/local/etc/nginx/radioskydancer-origin.pem", str(work / "cert.pem")),
):
    config = config.replace(before, after)
temporary = "\n".join(kind + "_temp_path " + str(work / kind) + ";" for kind in ("client_body", "proxy", "fastcgi", "uwsgi", "scgi"))
(work / "nginx.conf").write_text(f"error_log {work}/error.log;\npid {work}/nginx.pid;\nevents {{}}\nhttp {{\naccess_log off;\n" + temporary + "\n" + config + "\n}\n")
env = dict(os.environ, LD_LIBRARY_PATH=str(base / "lib") + ":" + str(base / "lib/compat"))
result = subprocess.run([str(base / "sbin/nginx"), "-t", "-e", str(work / "error.log"), "-p", str(work) + "/", "-c", str(work / "nginx.conf")], env=env, capture_output=True, text=True)
receipt = {"work": str(work), "native_nginx_exit": result.returncode, "native_nginx_output": result.stdout + result.stderr,
           "contract_tests": contract.stdout + contract.stderr, "scope": "ordinary UID1001, nginx -t only, temporary local fixture ports; no running service, production key or DNS operation"}
(work / "result.json").write_text(json.dumps(receipt, indent=2) + "\n")
print(json.dumps(receipt, indent=2))
raise SystemExit(result.returncode)
