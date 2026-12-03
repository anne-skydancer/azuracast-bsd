#!/usr/bin/env python3
"""Fetch and extract pinned native broadcast test packages without installation."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import shlex
import subprocess

p = argparse.ArgumentParser()
p.add_argument("cache", type=Path)
args = p.parse_args()
if platform.system() != "FreeBSD" or os.getuid() == 0:
    raise SystemExit("Use the unprivileged native FreeBSD build account")
cache = args.cache.resolve()
root = Path(__file__).resolve().parents[2]
if cache == root or cache.is_relative_to(root):
    raise SystemExit("Cache must be outside the checkout")
for name in ["pkg-db", "pkg-cache", "packages", "runtime", "bin"]:
    (cache / name).mkdir(parents=True, exist_ok=True)
env = dict(os.environ, INSTALL_AS_USER="yes")
pkg = ["pkg", "-o", f"PKG_DBDIR={cache / 'pkg-db'}", "-o", f"PKG_CACHEDIR={cache / 'pkg-cache'}"]
pin = cache / "packages.json"
old = json.loads(pin.read_text()) if pin.exists() else None
if old is None:
    subprocess.run(pkg + ["update"], env=env, check=True)
    subprocess.run(pkg + ["fetch", "-y", "-d", "-o", str(cache / "packages"), "ffmpeg", "icecast"], env=env, check=True)
manifest, identities = {}, []
for archive in sorted((cache / "packages").rglob("*.pkg")):
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    if old is not None and old.get(archive.name) != digest:
        raise SystemExit("Cached package changed: " + archive.name)
    subprocess.run(["tar", "-xf", str(archive), "-C", str(cache / "runtime"), "--no-same-owner", "--exclude", "+*"], check=True)
    meta = json.loads(subprocess.check_output(["tar", "-xOf", str(archive), "+COMPACT_MANIFEST"]))
    manifest[archive.name] = digest
    identities.append({"name": meta["name"], "version": meta["version"], "archive": archive.name, "sha256": digest})
if not manifest or (old is not None and set(old) != set(manifest)):
    raise SystemExit("Missing or changed package set")
pin.write_text(json.dumps(manifest, indent=2) + "\n")
(cache / "package-identities.json").write_text(json.dumps(identities, indent=2) + "\n")
libs = ":".join(str(cache / "runtime" / x) for x in ["usr/local/lib", "usr/local/lib/compat", "usr/local/lib/pulseaudio"])
for name, path in [("ffmpeg", "usr/local/bin/ffmpeg"), ("ffprobe", "usr/local/bin/ffprobe"), ("icecast", "usr/local/bin/icecast")]:
    binary = cache / "runtime" / path
    if not binary.exists():
        raise SystemExit("Package executable absent: " + str(binary))
    wrapper = cache / "bin" / name
    wrapper.write_text("#!/bin/sh\nexec env LD_LIBRARY_PATH=" + shlex.quote(libs) + " " + shlex.quote(str(binary)) + ' "$@"\n')
    wrapper.chmod(0o755)
    subprocess.run([str(wrapper), "-version" if name != "icecast" else "-v"], check=True)
print("Private native broadcast tools:", cache / "bin")
