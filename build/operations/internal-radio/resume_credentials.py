"""Resume only the interrupted credential phase of the exact prepared job."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import stat
import subprocess
import sys

ROOT = Path("/root/radio-internal-launch.CYCsbMxc")
SOURCE = "b67ef872075c021222a910a8386f355155c53155"
BATCH_SHA = "20ff89a536192dd7b09839ef244a7f557b416f7cd9856eca3989417774ad2e16"
INPUT_SHA = "e63d8f6a7a11cc7960d592fcffbdb3692d7ffb4811144a1aac535b5eb2b8ae64"


def main():
    assert os.geteuid() == 0 and os.uname().nodename == "gatekeeper.skydancerfamily.net"
    os.umask(0o077)
    sys.dont_write_bytecode = True
    st = ROOT.lstat()
    assert stat.S_ISDIR(st.st_mode) and st.st_uid == st.st_gid == 0 and stat.S_IMODE(st.st_mode) == 0o700
    for name, digest in (("batch.py", BATCH_SHA), ("inputs.tar.gz", INPUT_SHA)):
        path = ROOT / name
        st = path.lstat()
        assert stat.S_ISREG(st.st_mode) and st.st_uid == st.st_gid == 0 and st.st_nlink == 1
        assert hashlib.sha256(path.read_bytes()).hexdigest() == digest
    marker = json.loads(Path("/root/azuracast-internal-radio.once").read_text())
    assert marker == {"work": str(ROOT), "source_revision": SOURCE}
    state = json.loads((ROOT / "status.json").read_text())
    assert state["phase"] == "waiting-for-PKI-unlock" and state["publish_sequence"] == 2
    processes = subprocess.check_output(["/bin/ps", "-axo", "args="], text=True)
    assert str(ROOT / "batch.py") not in processes, "The original credential process is still active; do not duplicate it"
    assert not (ROOT / "server.key.pem").exists() and not (ROOT / "server.fullchain.pem").exists()
    spec = importlib.util.spec_from_file_location("frozen_radio", ROOT / "batch.py")
    frozen = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(frozen)
    job = frozen.Job(ROOT)
    job.state = state
    try:
        job.preflight()
        assert job.zfs_properties()["mounted"] == "no" and job.zfs_properties()["keystatus"] == "unavailable"
        fd = os.open(ROOT / "credentials-resumed.once", os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
        os.close(fd)
        job.publish("reattached-credential-phase", credential_continuation="same frozen job; original SSH terminal unavailable")
        job.certificate()
        job.publish("launching-routing-transaction")
        job.run("detach-routing-transaction", ["/usr/sbin/daemon", "-f", "-o", str(ROOT / "launcher.PRIVATE.log"),
            "/usr/bin/env", "-i", "PATH=/sbin:/bin:/usr/sbin:/usr/bin:/usr/local/sbin:/usr/local/bin",
            "HOME=/root", "USER=root", "LOGNAME=root", "LC_ALL=C", "/usr/local/bin/python3.12", "-I", str(ROOT / "batch.py"), "--execute", str(ROOT)])
        print("Detached existing internal-radio job: " + str(ROOT), flush=True)
        return 0
    except Exception as error:
        job.publish("credential-continuation-failed", status="failed", failure=job.safe(error))
        print("Credential continuation failed: " + job.safe(error), file=sys.stderr, flush=True)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
