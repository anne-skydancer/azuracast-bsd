#!/usr/bin/env python3
"""Run actual PHP/Doctrine storage integration against a new, socket-only MariaDB instance."""
import argparse
import io
import hashlib
import platform
import tarfile
import json
import os
from pathlib import Path
import subprocess
import tempfile
import time

root = Path(__file__).resolve().parents[2]
if os.geteuid() == 0:
    raise SystemExit("Run as an unprivileged user so permission faults are real")
p = argparse.ArgumentParser()
p.add_argument("native", type=Path)
p.add_argument("--baseline", action="store_true", help="Reproduce the original task/adapter defect against the same real database harness")
p.add_argument("--evidence", type=Path, required=True)
a = p.parse_args()
a.native = a.native.resolve()
a.evidence.mkdir(parents=True, exist_ok=True)
if (root / "azuracast.env").exists():
    raise SystemExit("Refusing application bootstrap with a deployment azuracast.env present")
runtime = a.native / "runtime/usr/local"
env = dict(os.environ)
env["LD_LIBRARY_PATH"] = ":".join(str(runtime / path) for path in ["lib", "lib/mysql", "lib/compat"])
env["PATH"] = str(a.native / "bin") + ":" + str(runtime / "bin") + ":" + env["PATH"]
(a.native / "runs").mkdir(exist_ok=True)
run = Path(tempfile.mkdtemp(prefix="storage-", dir=a.native / "runs"))
run.chmod(0o700)
if a.baseline:
    revision = "b1b161d6881320a2624e0bbd43862ba6ecb17e12"
    paths = ["backend/src/Sync/Task/CheckMediaTask.php", "backend/src/Sync/Task/CheckFolderPlaylistsTask.php",
             "backend/src/Flysystem/Adapter/LocalFilesystemAdapter.php"]
    archive = subprocess.check_output(["git", "archive", revision, *paths], cwd=root)
    source = run / "baseline-source"
    source.mkdir()
    with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
        tar.extractall(source, filter="data")
    env["STORAGE_BASELINE_SOURCE"] = str(source)
else:
    env.pop("STORAGE_BASELINE_SOURCE", None)
def tested_digest(path):
    actual = path
    if a.baseline and path.is_relative_to(root / "backend"):
        actual = Path(env["STORAGE_BASELINE_SOURCE"]) / path.relative_to(root)
    return hashlib.sha256(actual.read_bytes()).hexdigest()

database = run / "database"
socket = run / "db.sock"
if len(str(socket)) > 100:
    raise SystemExit("Unix socket path too long")
initialize = [str(runtime / "bin/mariadb-install-db"), "--no-defaults", "--basedir=" + str(runtime),
              "--datadir=" + str(database), "--auth-root-authentication-method=normal", "--skip-test-db"]
with (a.evidence / "database-init.txt").open("w") as log:
    subprocess.run(initialize, env=env, stdout=log, stderr=subprocess.STDOUT, check=True)
server = subprocess.Popen([str(runtime / "libexec/mariadbd"), "--no-defaults", "--basedir=" + str(runtime),
    "--datadir=" + str(database), "--socket=" + str(socket), "--skip-networking",
    "--pid-file=" + str(run / "db.pid"), "--log-error=" + str(run / "database.log"),
    "--plugin-dir=" + str(runtime / "lib/mysql/plugin")], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
try:
    for _ in range(300):
        if server.poll() is not None:
            raise RuntimeError("Private DB exited: " + (run / "database.log").read_text())
        if socket.exists():
            ping = subprocess.run([str(runtime / "bin/mariadb-admin"), "--no-defaults", "--socket=" + str(socket),
                                   "-u", "root", "ping"], env=env, capture_output=True)
            if ping.returncode == 0:
                break
        time.sleep(0.1)
    else:
        raise RuntimeError("Private DB startup timed out")
    subprocess.run([str(runtime / "bin/mariadb"), "--no-defaults", "--socket=" + str(socket), "-u", "root"],
                   input=b"CREATE DATABASE storage_qualification CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci;\n", env=env, check=True)
    result = subprocess.run([str(a.native / "bin/php"), str(root / "tests/Storage/integration.php"),
                             str(a.native / "vendor/autoload.php"), str(socket), str(run)],
                            cwd=root, env=env, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    (a.evidence / "integration-native.txt").write_text(result.stdout)
    print(result.stdout)
    if a.baseline:
        if result.returncode == 0 or "Mount loss removed real catalog or playlist relationships" not in result.stdout:
            raise RuntimeError("Expected baseline catalog loss was not reproduced")
        print("REPRODUCED: pre-repair tasks/adapter deleted real persisted relationships; this is failed baseline evidence")
    elif result.returncode:
        raise RuntimeError("Integration failed")
finally:
    server.terminate()
    try:
        server.wait(timeout=20)
    except subprocess.TimeoutExpired:
        server.kill()
        server.wait()
    (a.evidence / "database-server.txt").write_text((run / "database.log").read_text())
    (a.evidence / "integration-runtime.json").write_text(json.dumps({
        "run_directory": str(run), "baseline_components": a.baseline, "component_source_revision": "b1b161d6881320a2624e0bbd43862ba6ecb17e12" if a.baseline else "HEAD", "networking": False, "server_exit": server.returncode,
        "platform": platform.platform(),
        "php": subprocess.check_output([str(a.native / "bin/php"), "-v"], text=True),
        "composer_lock_sha256": hashlib.sha256((root / "composer.lock").read_bytes()).hexdigest(),
        "tested_file_sha256": {str(path.relative_to(root)): tested_digest(path)
            for path in [root / "tests/Storage/integration.php", root / "tests/Storage/run_integration.py",
                         root / "backend/src/Sync/Task/CheckMediaTask.php",
                         root / "backend/src/Sync/Task/CheckFolderPlaylistsTask.php",
                         root / "backend/src/Flysystem/Adapter/LocalFilesystemAdapter.php"]},
        "implementation_head": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip(),
    }, indent=2) + "\n")
