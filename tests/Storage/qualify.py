#!/usr/bin/env python3
"""Run native storage regressions and compare unchanged baseline/reference trees."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import platform
import subprocess
import tarfile
import tempfile

root = Path(__file__).resolve().parents[2]
parser = argparse.ArgumentParser()
parser.add_argument("--php", required=True)
parser.add_argument("--dependencies", type=Path, required=True)
parser.add_argument("--evidence", type=Path, required=True)
args = parser.parse_args()
args.evidence.mkdir(parents=True, exist_ok=True)

def git(*arguments):
    return subprocess.check_output(["git", *arguments], cwd=root)

def run(arguments, name):
    result = subprocess.run(arguments, cwd=root, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    (args.evidence / name).write_text(result.stdout)
    print(name + ": exit=" + str(result.returncode))
    print(result.stdout.splitlines()[-1] if result.stdout else "(no output)")
    return result

lint_paths = ["backend/config/cli.php", "backend/src/Console/Command/Media/SyncCommand.php",
              "backend/src/Sync/Task/CheckMediaTask.php", "backend/src/Sync/Task/CheckFolderPlaylistsTask.php",
              "backend/src/Flysystem/Adapter/LocalFilesystemAdapter.php", "tests/Storage/run.php",
              "tests/Storage/fixtures.php"]
lint = []
for path in lint_paths:
    result = subprocess.run([args.php, "-l", path], cwd=root, text=True, capture_output=True)
    lint.append(result.stdout + result.stderr)
    if result.returncode:
        raise RuntimeError("Lint failed: " + path)
(args.evidence / "native-lint.txt").write_text("".join(lint))

hardening_failures = {
    "unreadable file among readable files does not imply deletion",
    "unreadable subtree aborts whole scan",
    "metadata enumeration failure retains catalog and is reported",
    "covers enumeration failure retains catalog and is reported",
    "folder root lazy failure retains links and reports condition",
}
runner = [args.php, str(root / "tests/Storage/run.php"), str(args.dependencies / "autoload.json")]
after = run(runner, "after-native.txt")
if after.returncode:
    raise RuntimeError("Current implementation regressions failed")

identities = {}
for label, revision, expected_failures in [
    ("before", "b1b161d6881320a2624e0bbd43862ba6ecb17e12", None),
    ("upstream", "reference/azuracast-0.24.1", hardening_failures),
]:
    identities[label] = git("rev-parse", revision).decode().strip()
    archive = git("archive", revision, "backend/src")
    with tempfile.TemporaryDirectory(prefix="azuracast-storage-reference-") as temporary:
        with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
            tar.extractall(temporary, filter="data")
        result = run(runner + [temporary], label + "-native.txt")
    failures = {line[5:].split(": ", 1)[0] for line in result.stdout.splitlines() if line.startswith("FAIL ")}
    if result.returncode != 1:
        raise RuntimeError("Comparison did not reproduce expected failures: " + label)
    if expected_failures is not None and failures != expected_failures:
        raise RuntimeError("Unexpected upstream behavior: " + repr(failures))
    if label == "before" and "empty populated library requires explicit acceptance" not in failures:
        raise RuntimeError("Baseline catalog-loss defect was not reproduced")

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

identities.update({
    "platform": platform.platform(),
    "implementation_parent_or_head": git("rev-parse", "HEAD").decode().strip(),
    "php": subprocess.check_output([args.php, "-v"], text=True),
    "composer_lock_sha256": digest(root / "composer.lock"),
    "cargo_lock_sha256": digest(root / "engine/Cargo.lock"),
    "tested_file_sha256": {path: digest(root / path) for path in lint_paths},
    "test_dependencies": json.loads((args.dependencies / "dependencies.json").read_text()),
})
(args.evidence / "native-environment.json").write_text(json.dumps(identities, indent=2) + "\n")
print("QUALIFIED: targeted native task/filesystem regressions; full application/database integration excluded")
