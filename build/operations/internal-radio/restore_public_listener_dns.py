"""One reviewed recovery: restore trusted public station TLS delivery.

This is containment of the reported mobile TLS regression, not completion of
private publication. No HSTS/trust bypass, PKI unlock, app or media changes.
"""
import hashlib
import http.client
import importlib.util
import ipaddress
import json
import os
from pathlib import Path
import pwd
import re
import socket
import ssl
import sys
import time

ORIGINAL = Path("/root/radio-internal-launch.CYCsbMxc")
BATCH_SHA = "20ff89a536192dd7b09839ef244a7f557b416f7cd9856eca3989417774ad2e16"
RESULT_SHA = "bd44908ba2c2b1538e0227c7478540c220aaf839246880619e63de8435e1ec8b"


def main():
    assert os.geteuid() == 0 and os.uname().nodename == "gatekeeper.skydancerfamily.net"
    os.umask(0o077)
    sys.dont_write_bytecode = True
    work = Path(sys.argv[1])
    revision = sys.argv[2]
    assert work.parent == Path("/root") and work.name.startswith("radio-tls-recovery.") and not work.is_symlink()
    assert re.fullmatch(r"[0-9a-f]{40}", revision)
    for path, digest in ((ORIGINAL / "batch.py", BATCH_SHA), (ORIGINAL / "status.json", RESULT_SHA)):
        assert not path.is_symlink() and hashlib.sha256(path.read_bytes()).hexdigest() == digest
    (work / "plan.json").write_bytes((ORIGINAL / "plan.json").read_bytes())
    spec = importlib.util.spec_from_file_location("frozen_radio", ORIGINAL / "batch.py")
    frozen = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(frozen)
    job = frozen.Job(work)
    job.state.update(source_revision=revision,operation="restore-public-station-DNS-after-reported-mobile-HSTS-failure",
                     operation_helper_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                     original_job=str(ORIGINAL),private_publication_complete=False)
    changed = False
    before = None
    try:
        job.publish("recovery-preflight")
        before = job.records()
        if before != frozen.desired_records():
            raise RuntimeError("Station DNS differs from the owned private mapping; preserve concurrent changes")
        previous = json.loads((ORIGINAL / "dns-before.json").read_text())
        expected = {name:{"CNAME":{"ttl":300,"values":[frozen.ZONE+"."]}} for name in frozen.STATIONS}
        if previous != expected:
            raise RuntimeError("Original station DNS recovery data differs")
        fd = os.open("/root/radio-stations-public-tls-recovery.once", os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
        with os.fdopen(fd,"w") as handle:
            json.dump({"work":str(work),"source_revision":revision},handle)
        (work / "DNS-before.json").write_text(json.dumps(before,indent=2)+"\n")
        job.publish("restoring-two-public-station-aliases",status="running")
        changed = True
        frozen.replace_records(job,previous)
        job.finish_dns()
        public_context = ssl.create_default_context(cafile=str(work / "public-ca-roots.pem"))
        deadline = time.monotonic()+330
        while time.monotonic()<deadline:
            persisted = all(frozen.parse_zone(job.util("zone","list",frozen.ZONE,jail=jail))==previous for jail in ("ns1","ns2"))
            valid = persisted
            checks = {}
            recursive = {}
            for resolver in ("10.8.0.53","10.8.0.54"):
                for name in frozen.STATIONS:
                    text=job.run("public-DNS-"+str(time.monotonic_ns()),["/usr/bin/drill","@"+resolver,name,"A"],timeout=6,accept=tuple(range(256))).decode()
                    rows=[line.split() for line in text.splitlines() if not line.startswith(";")]
                    aliases=[row[4] for row in rows if len(row)>=5 and row[0].rstrip(".")==name and row[3]=="CNAME"]
                    addresses=[row[4] for row in rows if len(row)>=5 and row[3]=="A"]
                    good=aliases==[frozen.ZONE+"."] and bool(addresses) and all(ipaddress.ip_address(address).is_global for address in addresses)
                    recursive[resolver+"/"+name]={"valid":good,"aliases":aliases,"addresses":addresses}
                    valid=valid and good
            job.state["checks"]["recursive_DNS"]=recursive
            for name,(ident,station) in frozen.STATIONS.items():
                try:
                    addresses={item[4][0] for item in socket.getaddrinfo(name,443,0,socket.SOCK_STREAM)}
                    if not addresses or any(address in (frozen.PRIVATE4,frozen.PRIVATE6) for address in addresses):
                        raise RuntimeError("Existing private DNS cache has not expired")
                    conn=http.client.HTTPSConnection(name,timeout=8,context=public_context)
                    try:
                        conn.request("GET","/api/nowplaying/"+station,headers={"Connection":"close"})
                        peer=conn.sock.getpeername()[0]
                        certificate_sha=hashlib.sha256(conn.sock.getpeercert(binary_form=True)).hexdigest()
                        response=conn.getresponse()
                        data=json.loads(response.read(100000))
                        if response.status!=200 or data.get("station",{}).get("id")!=ident:
                            raise RuntimeError("Public station identity check failed")
                        checks[name]={"peer":peer,"http":response.status,"public_CA_TLS_verified":True,"certificate_sha256":certificate_sha,"station_id":ident}
                    finally:
                        conn.close()
                except Exception as error:
                    valid=False
                    checks[name]={"waiting":job.safe(error)}
            job.state["checks"]["public_station_TLS"]=checks
            if valid:
                job.state["checks"]["persisted_DNS"]=previous
                job.publish("public-TLS-path-restored",status="recovered-public-path",remaining="Private publication needs an appropriate publicly trusted certificate; browser MP3 startup defect remains separate")
                return 0
            job.publish("waiting-for-DNS-and-public-TLS")
            time.sleep(10)
        raise RuntimeError("Public station TLS did not converge within the existing DNS TTL")
    except Exception as error:
        recovery=[]
        if changed:
            try:
                current=job.records()
                for name in frozen.STATIONS:
                    for kind,rrset in current[name].items():
                        if rrset not in (before[name].get(kind),previous[name].get(kind)):
                            raise RuntimeError("Concurrent target DNS change; preserve it")
                frozen.replace_records(job,before)
                job.finish_dns()
                recovery.append("Pre-recovery DNS restored; the mobile certificate problem remains unresolved")
            except Exception as restore_error:
                recovery.append(job.safe(restore_error))
        job.publish("recovery-failed",status="failed",failure=job.safe(error),recovery=recovery)
        return 1


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as error:
        # Detached initialization failures must also be readable without
        # another privileged diagnostic command. Unknown text stays private.
        work=Path(sys.argv[1]) if len(sys.argv)>1 else None
        if os.geteuid()==0 and work and work.parent==Path("/root") and work.name.startswith("radio-tls-recovery."):
            data={"status":"failed","phase":"recovery-initialization","failure_class":type(error).__name__,"root_evidence":str(work),"configuration_mutation_started":False}
            target=Path(pwd.getpwnam("anne").pw_dir)/("radio-internal-"+work.name+"-fatal.json")
            fd=os.open(target,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o640)
            with os.fdopen(fd,"w") as handle:
                json.dump(data,handle)
                os.fchmod(handle.fileno(),0o640)
        raise
