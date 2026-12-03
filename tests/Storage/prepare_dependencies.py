#!/usr/bin/env python3
"""Prepare isolated test dependencies from composer.lock; never alter app vendor or lockfiles."""
import hashlib
import io
import json
from pathlib import Path
import sys
import urllib.request
import zipfile

root = Path(__file__).resolve().parents[2]
cache = Path(sys.argv[1]).resolve()
cache.mkdir(parents=True, exist_ok=True)
names = {"brick/math", "league/flysystem", "league/flysystem-local",
         "league/mime-type-detection", "symfony/filesystem"}
packages = json.loads((root / "composer.lock").read_text())["packages"]
manifest = {}
autoload = {}
for package in packages:
    if package["name"] not in names:
        continue
    dist = package["dist"]
    destination = cache / (package["name"].replace("/", "-") + "-" + dist["reference"])
    archive = destination.with_suffix(".zip")
    if not archive.exists():
        request = urllib.request.Request(dist["url"], headers={"User-Agent": "AzuraCast-BSD-storage-tests"})
        archive.write_bytes(urllib.request.urlopen(request, timeout=60).read())
    data = archive.read_bytes()
    if dist.get("shasum") and hashlib.sha1(data).hexdigest() != dist["shasum"]:
        raise RuntimeError("Dist checksum mismatch: " + package["name"])
    with zipfile.ZipFile(io.BytesIO(data)) as zipped:
        # GitHub dist archives have one root. Reject paths escaping the disposable cache.
        for entry in zipped.infolist():
            target = (destination / entry.filename).resolve()
            if not target.is_relative_to(destination):
                raise RuntimeError("Unsafe archive path")
        zipped.extractall(destination)
        top = zipped.namelist()[0].split("/")[0]
    for prefix, relative in package["autoload"]["psr-4"].items():
        autoload[prefix] = str(destination / top / relative) + "/"
    manifest[package["name"]] = {"version": package["version"], "reference": dist["reference"],
                                 "archive_sha256": hashlib.sha256(data).hexdigest()}
if set(manifest) != names:
    raise RuntimeError("Missing locked test dependency")
(cache / "autoload.json").write_text(json.dumps(autoload, indent=2) + "\n")
(cache / "dependencies.json").write_text(json.dumps(manifest, indent=2) + "\n")
print(json.dumps(manifest, indent=2))
