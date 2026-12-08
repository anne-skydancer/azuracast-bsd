"""Prepare reviewed fresh-jail files; never install/build/start anything."""
import argparse,hashlib,io,ipaddress,json,os,platform,re,subprocess,tarfile,tempfile
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--jail',required=True);p.add_argument('--hostname',required=True);p.add_argument('--ipv4',required=True);a=p.parse_args()
if not re.fullmatch('[a-zA-Z][a-zA-Z0-9_-]{0,62}',a.jail) or a.jail in ['build-bsd','azuracast-test']:p.error('A distinct fresh jail name is required')
if not re.fullmatch('[A-Za-z0-9][A-Za-z0-9.-]{0,252}',a.hostname):p.error('Invalid hostname')
ipaddress.IPv4Address(a.ipv4)
if platform.system()!='FreeBSD' or os.getuid()!=1001:raise SystemExit('Prepare using the ordinary authoritative FreeBSD build account')
r=Path(__file__).resolve().parents[3];src=Path(__file__).parent
cache=Path.home()/'.cache/azuracast-qualification/application/milestone11'
out=Path(tempfile.mkdtemp(prefix='fresh-install-review.',dir=cache));stage=out/'payload';stage.mkdir()
sha=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()
qual=subprocess.check_output(['git','rev-parse','HEAD'],cwd=r,text=True).strip()
source_bindings={}
for path in [*src.iterdir(),r/'build/qualification/m11-installed/install.sh',r/'build/qualification/m11-installed/license-snapshot.awk',r/'build/qualification/m11-package-transactions/runtime-order.tsv',r/'build/qualification/m11-package-transactions/verify_app_payload.py']:
 if not path.is_file():continue
 relative=path.relative_to(r).as_posix();data=path.read_bytes()
 if data!=subprocess.check_output(['git','show',qual+':'+relative],cwd=r):raise RuntimeError('Uncommitted installation input: '+relative)
 source_bindings[relative]=hashlib.sha256(data).hexdigest()
base={'name':'azuracast-bsd','version':'0.11.0.1796688636.g31616223bdb5','filename':'azuracast-bsd-0.11.0.1796688636.g31616223bdb5.pkg','sha256':'1a12e7f1e51f4041e52b10ed642a708793de0c70dbaeae53537b97776945aa90'}
runtime=r/'build/qualification/m11-package-transactions/runtime-order.tsv'
order=runtime.read_text()+ '\t'.join(base.values())+'\n'
(stage/'install-order.tsv').write_text(order)
# Preserve the proven license/build-metadata/payload verification body exactly.
original=(r/'build/qualification/m11-installed/install.sh').read_text()
body=original[original.index('mkdir "$inputs/empty-repositories"'):]
header=(src/'install-prefix.sh.in').read_text().replace('__HOSTNAME__',a.hostname)
(stage/'install.sh').write_text(header+'\n'+body)
(stage/'license-snapshot.awk').write_bytes((r/'build/qualification/m11-installed/license-snapshot.awk').read_bytes())
(stage/'finish.py').write_bytes((src/'finish.py').read_bytes())
validator=(r/'build/qualification/m11-package-transactions/verify_app_payload.py').read_text()
validator=validator.replace('azuracast-test.skydancerfamily.net',a.hostname).replace('m11-transactions-inputs.','azuracast-fresh-inputs.')
(stage/'verify_app_payload.py').write_text(validator)
pkg=Path('/usr/local/poudriere/data/packages/freebsd151-amd64-default-m11deps/All/pkg-2.9.4.pkg')
expected='f90cb66a1a6b6130b37425d351274da53a45944228402238837f770f874fcf6d'
if sha(pkg)!=expected:raise RuntimeError('Pinned package manager archive differs')
(stage/'pkg-2.9.4.pkg').write_bytes(pkg.read_bytes())
source_root='/jails/azuracast-test/var/db/m11-transactions-inputs.VRh8kKAC/packages'
archives={}
for line in order.splitlines():
 name,version,filename,h=line.split('\t');archives[filename]={'source':source_root+'/'+filename,'sha256':h}
assert len(archives)==111
plan={'jail_name':a.jail,'hostname':a.hostname,'host_root':'/jails/'+a.jail,'ipv4':a.ipv4,'userland':'15.1-RELEASE-p8','architecture':'amd64','http_port':8080,'https_port':9443,'sftp_port':2022,'station_port_min':8000,'station_port_max':8499,'archives':archives,'qualification_revision':qual,'runtime_revision':'31616223bdb5602f47707e071496674cac176d2e','packaging_revision':'23cb9b08d25b979279d1b47776ad3a8818676c89','built_package_sha256':base['sha256'],'installation_only':True,'upgrade_rollback':False,'source_bindings':source_bindings}
(stage/'plan.json').write_text(json.dumps(plan,indent=2)+'\n')
ledger={x.name:sha(x) for x in stage.iterdir()};(stage/'files.json').write_text(json.dumps(ledger,indent=2)+'\n')
bundle=out/'fresh-install.tar.gz'
with tarfile.open(bundle,'w:gz') as t:
 for x in sorted(stage.iterdir()):t.add(x,arcname=x.name,recursive=False)
host=(src/'host-template.py.in').read_text().replace('__BUNDLE__',repr('/jails/build-bsd'+str(bundle))).replace('__SHA__',repr(sha(bundle))).replace('__SIZE__',str(bundle.stat().st_size)).replace('__PLAN__',repr(plan)).replace('__FILES__',repr(ledger))
compile(host,'host.py','exec');(out/'host.py').write_text(host)
record={'native_review_directory':str(out),'bundle_sha256':sha(bundle),'bundle_bytes':bundle.stat().st_size,'host_sha256':sha(out/'host.py'),'plan':plan,'ledger':ledger,'executed':False,'approval_required':True}
(out/'RELEASE-HASHES.json').write_text(json.dumps(record,indent=2)+'\n')
handoff=r'''# One fresh-jail installation — REVIEW ONLY / NOT EXECUTED

Target: __JAIL__ / __HOSTNAME__ / __IPV4__. FreeBSD15.1-RELEASE-p8/amd64. No upgrade/rollback, constructor, bootstrap replay, existing jail restart or infrastructure changes. Distinct empty target and isolated IPC are mandatory. Existing initialized azuracast-test remains untouched; its package staging is read-only source material only.

Read README.md and RELEASE-HASHES.json. Base package SHA2561a12e7f1e51f4041e52b10ed642a708793de0c70dbaeae53537b97776945aa90. Host SHA __HOSTSHA__. Bundle SHA __BUNDLESHA__. The exact target/files/archives are hash-bound. This preparation does not authorize execution.

ONLY after review and explicit administrator approval, run this complete zsh-compatible block once on Gatekeeper (one password prompt):

```zsh
doas /bin/sh -s <<'AZURACAST_REVIEWED_FRESH_INSTALL'
set -eu
PATH=/sbin:/bin:/usr/sbin:/usr/bin:/usr/local/sbin:/usr/local/bin
export PATH
umask 077
[ "$(hostname)" = gatekeeper.skydancerfamily.net ]
[ "$(sysctl -n security.jail.jailed)" = 0 ]
[ ! -e /root/azuracast-fresh-__JAIL__.once ]
source=__HOSTSOURCE__
work=$(mktemp -d /root/azuracast-fresh-install.XXXXXXXX)
install -o root -g wheel -m 0400 "$source" "$work/host.py"
[ "$(sha256 -q "$work/host.py")" = __HOSTSHA__ ]
/usr/sbin/daemon -f -o "$work/launcher.PRIVATE.log" /usr/bin/env -i PATH="$PATH" HOME=/root USER=root LOGNAME=root LC_ALL=C /usr/local/bin/python3.12 -I "$work/host.py"
printf 'Detached reviewed fresh installation: %s\n' "$work"
AZURACAST_REVIEWED_FRESH_INSTALL
```

The agent monitors the exact nonce via existing anne access to build-bsd `/repos/azuracast-fresh-<nonce>-*`. No user log copying is needed. Failure preserves partial state/logs and does not retry/reset. Root private diagnostics are not exported indiscriminately.

After passed, open https://__HOSTNAME__:9443/setup from the trusted administration network, register your administrator, create the station, set the site URL, upload your music (web or application-managed SFTP2022), enable a sequential general playlist and start broadcasting. Use the dashboard's actual listen links and verify several audible transitions/now-playing. The installer does not create synthetic users/stations or claim music playback from an empty library. Default fallback TLS is self-signed; public trusted TLS and routing remain explicit administrator choices. See README.md for ports, recovery, ownership and retained release limits.
'''
for token,value in {'__HOSTSOURCE__':'/jails/build-bsd'+str(out/'host.py'),'__HOSTSHA__':record['host_sha256'],'__BUNDLESHA__':record['bundle_sha256'],'__HOSTNAME__':a.hostname,'__IPV4__':a.ipv4,'__JAIL__':a.jail}.items():handoff=handoff.replace(token,value)
(out/'ADMINISTRATOR-HANDOFF-NOT-EXECUTED.md').write_text(handoff)
(out/'README.md').write_bytes((src/'README.md').read_bytes())
print(json.dumps({k:v for k,v in record.items() if k not in ['plan','ledger']},indent=2))
