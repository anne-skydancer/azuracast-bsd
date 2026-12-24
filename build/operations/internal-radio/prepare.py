"""Freeze this operation's public inputs; does not execute the operation."""
from pathlib import Path
import hashlib
import io
import json
import sys
import tarfile

here = Path(__file__).resolve().parent
revision, public_config, destination = sys.argv[1:]
source = Path(public_config).read_bytes()
expected = "8713f93245fbd164a0cc9597ad4c421d8b16939ed074e495347e46cd9973df60"
assert hashlib.sha256(source).hexdigest() == expected
text = source.decode().split("# Station-scoped publication virtual hosts.", 1)[1]
for before, after in (
    ("listen 443 ssl;", "listen 10.8.0.80:443 ssl;"),
    ("listen [::]:443 ssl;", "listen [fdc1:5d5b:ed9d:2100::80]:443 ssl;"),
    ("listen 80;", "listen 10.8.0.80:80;"),
    ("listen [::]:80;", "listen [fdc1:5d5b:ed9d:2100::80]:80;"),
    ("/storage/tls/origin.crt", "/usr/local/etc/nginx/tls/radio-stations/server.fullchain.pem"),
    ("/storage/tls/origin.key", "/usr/local/etc/nginx/tls/radio-stations/server.key.pem"),
    ("/usr/local/etc/nginx/azuracast-origin.pem", "/usr/local/etc/nginx/radioskydancer-origin.pem"),
    ("    include /usr/local/etc/nginx/radio-cloudflare-realip.conf;\n", ""),
    ("$radio_connection_upgrade", "$lan_radio_connection_upgrade"),
    ("proxy_set_header X-Real-IP $remote_addr;",
     'proxy_set_header X-Real-IP $remote_addr;\n        proxy_set_header CF-Connecting-IP "";\n        proxy_set_header True-Client-IP "";'),
):
    text = text.replace(before, after)
header = """# Persistent internal publication for both radio stations.
# Derived from the qualified public route allowlist; upstream TLS verified.
# No application or direct Icecast administrative namespace is exposed.
map $http_upgrade $lan_radio_connection_upgrade {
    default upgrade;
    '' '';
}
"""
config = (header + text).encode()
plan = {
    "source_revision": revision,
    "source_public_config_sha256": expected,
    "root_der_sha256": "dfbb45ba4a750bd062f770e79ed777f15e36c06547df253209a5afdab4a78d41",
    "issuer_der_sha256": "bc982560031fbe30b6730d3876551a53747b4e4ecf027c988c8b6f067d4c3910",
    "unchanged_files": {
        "/etc/pf.conf": "455c7b1fae9caa7e660e37e2bbf9301dfd78d398cd9976cbacf9b1b8b3ae231c",
        "/jails/proxy-in/usr/local/etc/nginx/nginx.conf": "62b0350707f1a85f94ab1b161334eb8d74578e4ec8ad4c10379b950c7d594473",
        "/jails/proxy-in/usr/local/etc/nginx/conf.d/radioskydancer.conf": "87ac6a1ad8a3ce907a4f539a6272ba32aa649c331cbd246d44beb9996ba3de60",
        "/jails/proxy-in/usr/local/etc/nginx/radioskydancer-origin.pem": "459bf83c5637aaf1a48f55272277bd9ae5a0217754f66425098bc80f58598fb2",
        "/jails/proxy-out/usr/local/etc/nginx/nginx.conf": "fd7b640df4b908171fc98a0cacf4a279404eaf5d74ca8447f39cccf2c233049d",
        "/jails/proxy-out/usr/local/etc/nginx/radio-public.conf": expected,
        "/jails/ns1/usr/local/etc/pdns/pdns.conf": "3f41930f30f16a4c240d93d68c473107f58697ca0e011ded437918c8875eab5f",
        "/jails/ns2/usr/local/etc/pdns/pdns.conf": "19ed88d1694f22fcc30896bc38b5b6b26dc7fc8ccc37a1e13f5cdda63cd82046",
    },
}
out = Path(destination)
out.mkdir(parents=True, exist_ok=True)
payload = {"plan.json": (json.dumps(plan, indent=2) + "\n").encode(), "stations.conf": config}
with tarfile.open(out / "inputs.tar.gz", "w:gz") as archive:
    for name, data in payload.items():
        info = tarfile.TarInfo(name)
        info.mode = 0o400
        info.size = len(data)
        archive.addfile(info, io.BytesIO(data))
        (out / name).write_bytes(data)
(out / "batch.py").write_bytes((here / "batch.py").read_bytes())
receipt = {"source_revision": revision, "activated": False,
           "hashes": {name: hashlib.sha256((out / name).read_bytes()).hexdigest()
                      for name in ("batch.py", "inputs.tar.gz", "plan.json", "stations.conf")}}
(out / "RELEASE-HASHES.json").write_text(json.dumps(receipt, indent=2) + "\n")
print(json.dumps(receipt, indent=2))
