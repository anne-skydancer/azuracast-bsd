"""Read-only smoke test of the actual HTTPS client against existing routes."""
import importlib.util
import json
from pathlib import Path
import ssl
import sys
import tempfile

sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("batch", Path(__file__).with_name("batch.py"))
batch = importlib.util.module_from_spec(spec)
spec.loader.exec_module(batch)
job = batch.Job.__new__(batch.Job)
job.work = Path(tempfile.mkdtemp(prefix="radio-readonly-client.", dir="/home/anne"))
(job.work / "root-ca.pem").write_text(ssl.DER_cert_to_PEM_cert(batch.ROOT_CERT.read_bytes()))
peer = job.public_peer()
result = {"scope": "read-only HTTPS/API client against pre-existing routes; no configuration or service operation", "checks": {}}
for name in batch.STATIONS:
    result["checks"][name] = job.api(name, peer, False)
meta, data = job.request("radioskydancer.skydancerfamily.net", "/api/nowplaying/radio_skydancer", batch.PRIVATE4, True)
assert meta["http"] == 200 and json.loads(data)["station"]["id"] == 1
result["checks"]["existing-private-dashboard"] = meta
(job.work / "result.json").write_text(json.dumps(result, indent=2) + "\n")
print(json.dumps(result, indent=2))
