"""Gatekeeper, 2026-12-28. Restore the four displaced nginx temp owners in azuracast-bsd.
No recursion, chmod, service signal, live artwork write, or package changes.
"""
import os
import socket
import stat
import subprocess

JAIL = "azuracast-bsd"
ROOT = "/jails/" + JAIL
UID = 1001
FLAGS = os.O_DIRECTORY | os.O_RDONLY | os.O_NOFOLLOW
TEMPS = {"client": 62143, "proxy": 62145, "uwsgi": 62146, "scgi": 62147}

# Only the service account reads the nginx configuration or invokes the parser.
CONFIGURE = r'''
import hashlib, os, pathlib, stat, subprocess, tempfile
if (os.geteuid(), os.getegid()) != (1001, 1001):
    raise SystemExit("Incorrect jail identity")
os.umask(0o077)
prefix = pathlib.Path("/var/db/azuracast/nginx")
config = prefix / "nginx.conf"
before = "5b09348d1af1586d3bf6cf8d28e06db0c88b10dcf1fa9bc8a96a7db637ab34da"
after = "984cc73c4e04074a4785f59fa6953d29b21445efb1f72f083c13d2f8c24888c8"
def digest(data):
    return hashlib.sha256(data).hexdigest()
def read_config():
    s = config.lstat()
    if (prefix.is_symlink() or not stat.S_ISREG(s.st_mode) or s.st_nlink != 1
            or (s.st_uid, s.st_gid, stat.S_IMODE(s.st_mode)) != (1001, 1001, 0o600)):
        raise SystemExit("Unexpected nginx configuration attributes")
    return config.read_bytes()
def validate(path):
    subprocess.run(["/usr/local/sbin/nginx", "-t", "-e", str(prefix / "error.log"),
                    "-p", str(prefix) + "/", "-c", str(path)], check=True, timeout=10)
old = read_config()
if digest(old) == after:
    validate(config)
elif digest(old) == before:
    data = old.replace(b"\n\nworker_processes auto;", b"\nuser azuracast azuracast;\nworker_processes auto;", 1)
    if digest(data) != after:
        raise SystemExit("Incorrect candidate")
    # Relative station includes need the original configuration directory.
    with tempfile.NamedTemporaryFile(dir=prefix, prefix=".nginx-owner-", delete=False) as f:
        candidate = pathlib.Path(f.name)
    try:
        candidate.write_bytes(data)
        validate(candidate)
        if read_config() != old or digest(candidate.read_bytes()) != after:
            raise SystemExit("Configuration changed during validation")
        backup = prefix / "nginx.conf.before-upload-owner"
        if not backup.exists():
            with backup.open("xb") as f:
                f.write(old)
                f.flush()
                os.fsync(f.fileno())
        if backup.is_symlink() or backup.read_bytes() != old:
            raise SystemExit("Unexpected prior backup")
        os.replace(candidate, config)
    finally:
        candidate.unlink(missing_ok=True)
else:
    raise SystemExit("Configuration changed, preserved current file")
if digest(read_config()) != after:
    raise SystemExit("Configuration verification failed")
print("Installed nginx configuration", after, flush=True)
'''

def private_dir(parent, name, inode, allowed):
    fd = os.open(name, FLAGS, dir_fd=parent)
    s = os.fstat(fd)
    if (s.st_dev != os.fstat(parent).st_dev or s.st_ino != inode or s.st_uid not in allowed
            or s.st_gid != UID or stat.S_IMODE(s.st_mode) != 0o700):
        raise SystemExit("Unexpected private directory: " + name)
    return fd

def main():
    if os.geteuid() != 0 or socket.gethostname() != "gatekeeper.skydancerfamily.net":
        raise SystemExit("Run as administrator on Gatekeeper")
    identity = subprocess.check_output(["/usr/sbin/jls", "-j", JAIL, "name", "path"], text=True).split()
    if identity != [JAIL, ROOT]:
        raise SystemExit("Unexpected jail")
    parent = os.open("/", FLAGS)
    for name in ("jails", JAIL, "var", "db"):
        parent = os.open(name, FLAGS, dir_fd=parent)
        s = os.fstat(parent)
        if s.st_uid or s.st_mode & 0o022:
            raise SystemExit("Unexpected parent: " + name)
    data = private_dir(parent, "azuracast", 60188, {UID})
    temp = private_dir(data, "www_tmp", 62135, {UID})
    targets = {name: private_dir(temp, "nginx_" + name, inode, {80, UID}) for name, inode in TEMPS.items()}
    for name, fd in targets.items():
        if os.fstat(fd).st_uid == 80:
            os.fchown(fd, UID, -1)
        if os.fstat(fd).st_uid != UID:
            raise SystemExit("Cannot restore nginx_" + name)
        print("nginx_" + name, "owner verified", UID, flush=True)
    subprocess.run(["/usr/sbin/jexec", "-U", "azuracast", JAIL, "/usr/local/bin/python3.12",
                    "-I", "-c", CONFIGURE], check=True, timeout=25)
    print("Upload directory repair complete. No restart required.")

if __name__ == "__main__":
    main()
