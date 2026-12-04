#!/usr/bin/env python3
"""Provision user-owned native PostgreSQL/PHP integration tools; never install system packages or start rc services."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import shlex
import subprocess

root = Path(__file__).resolve().parents[2]
parser = argparse.ArgumentParser()
parser.add_argument("cache", type=Path)
args = parser.parse_args()
if platform.system() != "FreeBSD" or os.getuid() == 0:
    raise SystemExit("Native FreeBSD is required")
cache = args.cache.resolve()
if cache == root or cache.is_relative_to(root):
    raise SystemExit("Use a user-owned cache outside the repository")
cache.mkdir(parents=True, exist_ok=True)
env = dict(os.environ, INSTALL_AS_USER="yes")
for folder in ["pkg-db", "pkg-cache", "packages", "runtime", "php-conf", "bin"]:
    (cache / folder).mkdir(exist_ok=True)
pkg = ["pkg", "-o", "PKG_DBDIR=" + str(cache / "pkg-db"), "-o", "PKG_CACHEDIR=" + str(cache / "pkg-cache")]
existing = json.loads((cache / "packages.json").read_text()) if (cache / "packages.json").exists() else None
if existing is None:
    subprocess.run(pkg + ["update"], env=env, check=True)
packages = ["php85", "php85-composer", "php85-ctype", "php85-curl", "php85-ffi", "php85-fileinfo",
            "php85-gd", "php85-gmp", "php85-iconv", "php85-intl", "php85-maxminddb", "php85-mbstring",
            "php85-pecl-redis", "php85-simplexml", "php85-xml", "php85-xmlreader", "php85-xmlwriter",
            "php85-tokenizer", "php85-dom", "php85-pdo_pgsql", "php85-pdo_sqlite", "php85-sqlite3",
            "postgresql18-server", "postgresql18-client", "valkey", "nginx", "py312-supervisor"]
if existing is None:
    subprocess.run(pkg + ["fetch", "-y", "-d", "-o", str(cache / "packages"), *packages], env=env, check=True)
runtime = cache / "runtime"
manifest = {}
identities = []
for archive in sorted((cache / "packages").rglob("*.pkg")):
    # pkg fetched and verified official repository package digests. Extraction
    # executes no install scripts, account creation or service registration.
    checksum = hashlib.sha256(archive.read_bytes()).hexdigest()
    if existing is not None and existing.get(archive.name) != checksum:
        raise SystemExit("Cached package identity changed: " + archive.name)
    subprocess.run(["tar", "-xf", str(archive), "-C", str(runtime), "--no-same-owner", "--exclude", "+*"], check=True)
    manifest[archive.name] = checksum
    metadata = json.loads(subprocess.check_output(["tar", "-xOf", str(archive), "+COMPACT_MANIFEST"]))
    identities.append({"name": metadata["name"], "version": metadata["version"],
                       "archive": archive.name, "sha256": checksum})
if existing is not None and set(existing) != set(manifest):
    raise SystemExit("Cached package set changed")
if not manifest:
    raise SystemExit("No packages extracted")
extension_dirs = list((runtime / "usr/local/lib/php").glob("20*"))
if len(extension_dirs) != 1:
    raise SystemExit("Expected one PHP extension ABI directory")
extensions = sorted(extension_dirs[0].glob("*.so"), key=lambda path: (path.stem != "pdo", path.stem))
ini = "extension_dir=" + str(extension_dirs[0]) + "\n"
ini += "ffi.enable=true\ndate.timezone=UTC\nmemory_limit=1024M\n"
ini += "\n".join("extension=" + str(path) for path in extensions if path.stem != "opcache") + "\n"
(cache / "php.ini").write_text(ini)
libs = ":".join(str(runtime / path) for path in ["usr/local/lib", "usr/local/lib/compat"])
wrapper = "#!/bin/sh\nexec env LD_LIBRARY_PATH=" + shlex.quote(libs) + " PHP_INI_SCAN_DIR=" + shlex.quote(str(cache / "php-conf"))
wrapper += " " + shlex.quote(str(runtime / "usr/local/bin/php")) + " -c " + shlex.quote(str(cache / "php.ini")) + ' "$@"\n'
(cache / "bin/php").write_text(wrapper)
(cache / "bin/php").chmod(0o755)
(cache / "packages.json").write_text(json.dumps(manifest, indent=2) + "\n")
(cache / "package-identities.json").write_text(json.dumps(identities, indent=2) + "\n")
subprocess.run([str(cache / "bin/php"), "-v"], check=True)
subprocess.run([str(cache / "bin/php"), "-m"], check=True)
print("Runtime ready:", cache / "bin/php")

# Cache-only relocation helper through ICU's public API; PostgreSQL is unchanged.
helper = cache / "icu-data-path.c"
helper.write_text('#include <stdlib.h>\n#include <unicode/putil.h>\n__attribute__((constructor)) static void local_data(void) { const char *p=getenv("AZURACAST_TEST_ICU_DATA"); if(p) u_setDataDirectory(p); }\n')
subprocess.run(["cc", "-shared", "-fPIC", "-I"+str(runtime/"usr/local/include"),
                "-L"+str(runtime/"usr/local/lib"), "-o", str(cache/"icu-data-path.so"), str(helper), "-licuuc"], check=True)
