"""Prepare reviewed M11 ports inputs without changing administrator-owned ports or building packages."""
import argparse,hashlib,json,os,platform,re,shutil,subprocess
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--ports-tree',type=Path,required=True);p.add_argument('--expected-commit',required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();root=Path(__file__).resolve().parents[2];tree=a.ports_tree.resolve();output=a.output.resolve()
if platform.system()!='FreeBSD'or os.getuid()==0:raise SystemExit('Prepare inputs as the unprivileged native engineer')
if output.exists():raise SystemExit('Output must be a fresh directory')
if not output.is_relative_to(root/'build/ports')or output.is_relative_to(tree):raise SystemExit('Output must stay in the application-owned build/ports tree')
git=['git','-c','safe.directory='+str(tree),'-C',str(tree)];head=subprocess.check_output([*git,'rev-parse','HEAD'],text=True).strip()
if head!=a.expected_commit:raise SystemExit('Administrator ports snapshot differs from the reviewed commit')
make=(tree/'audio/icecast/Makefile').read_text();distinfo=(tree/'audio/icecast/distinfo').read_text()
if not re.search(r'^PORTVERSION=\s*2\.5\.0$',make,re.M)or not re.search(r'^PORTREVISION=\s*1$',make,re.M):raise SystemExit('Review changed Icecast port metadata')
archive_sha='d9aa07c7429aec19d950ff6fd425c371f77158cd34ff220fc191b2c186c67c7a'
if archive_sha not in distinfo:raise SystemExit('Review changed Icecast distfile')
port=output/'audio/icecast-azuracast';inputs={}
for name in subprocess.check_output([*git,'ls-files','audio/icecast'],text=True).splitlines():
 src=tree/name
 if src.is_symlink()or not src.is_file():raise SystemExit('Unexpected upstream port file type')
 dest=port/src.relative_to(tree/'audio/icecast');dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,dest);inputs[name]=hashlib.sha256(src.read_bytes()).hexdigest()
make=make.replace('PORTNAME=\ticecast\n','PORTNAME=\ticecast\nPKGNAMESUFFIX=\t-azuracast\n',1);make=re.sub(r'^PORTREVISION=\s*1$', 'PORTREVISION=\t2',make,flags=re.M);make=make.replace('CONFLICTS_INSTALL=\ticecast-kh','CONFLICTS_INSTALL=\ticecast-[0-9]* icecast-kh');(port/'Makefile').write_text(make)
patch=root/'build/patches/icecast-2.5.0-admin-listener-locks.patch';text=patch.read_text().replace('--- a/src/admin.c','--- src/admin.c.orig').replace('+++ b/src/admin.c','+++ src/admin.c');dest=port/'files/patch-src_admin_listener-locks';dest.write_text(text);shutil.copyfile(tree/'COPYRIGHT',output/'PORTS-COPYRIGHT')
(output/'dependency-origins').write_text('audio/icecast-azuracast\nftp/sftpgo\narchivers/zstd\n')
(output/'README').write_text('M11 dependency inputs, not an installed distribution.\n\nBase ports are pinned by overlay-inputs.json. The custom Icecast package preserves the accepted listener-lock patch and uses a distinct package name/origin. It intentionally conflicts with stock Icecast because both own the same files; it does not conflict with unrelated packages.\n\nSFTPGo is mandatory production capability but remains functionally unqualified. zstd uses the pinned stock 1.6.0 port. Neither native package installation nor service enablement is performed by this input tree. AzuraCast-owned Icecast/SFTPGo instances must use azuractl; do not enable competing standalone rc owners.\n\nUse native Poudriere 3.4.8 and the administrator-controlled dependency batch. No root privileges are granted to the engineering account. No application deployment or actual installed qualification is claimed.\n')
files={str(x.relative_to(output)):hashlib.sha256(x.read_bytes()).hexdigest()for x in sorted(output.rglob('*'))if x.is_file()};record={'base_ports_source':'https://git.FreeBSD.org/ports.git','base_ports_commit':head,'origins':['audio/icecast-azuracast'],'expected_package':'icecast-azuracast-2.5.0_2,1','upstream_input_sha256':inputs,'upstream_archive_sha256':archive_sha,'accepted_patch_sha256':hashlib.sha256(patch.read_bytes()).hexdigest(),'overlay_files':files,'package_build_executed':False,'system_packages_modified':False};(output/'overlay-inputs.json').write_text(json.dumps(record,indent=2)+'\n');print('Prepared',record['expected_package'],'on ports',head)
