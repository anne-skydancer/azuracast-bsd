"""Materialize the qualified Icecast repair in an owned, pinned ports overlay."""
import argparse,hashlib,json,os,platform,re,shutil,subprocess
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--ports-tree',type=Path,required=True);p.add_argument('--expected-commit',required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
if platform.system()!='FreeBSD' or os.getuid()==0:raise SystemExit('Generate the overlay as an unprivileged native build user')
root=Path(__file__).resolve().parents[2];tree=a.ports_tree.resolve();output=a.output.resolve();head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=tree,text=True).strip()
if head!=a.expected_commit:raise SystemExit('Ports snapshot does not match the reviewed commit')
if output==root or output.is_relative_to(root) or output==tree or output.is_relative_to(tree) or output.is_relative_to(Path('/usr/ports')):raise SystemExit('Use a separate owned overlay directory; never mutate checkout or system ports')
if output.exists():raise SystemExit('Output exists; choose a fresh owned overlay directory')
source=tree/'audio/icecast';make=(source/'Makefile').read_text();distinfo=(source/'distinfo').read_text();expected='d9aa07c7429aec19d950ff6fd425c371f77158cd34ff220fc191b2c186c67c7a'
if not re.search(r'^PORTVERSION=\s*2\.5\.0$',make,re.M) or expected not in distinfo:raise SystemExit('Review a changed upstream version before generating a new overlay')
revision=re.search(r'^PORTREVISION=\s*(\d+)\s*$',make,re.M)
if not revision:raise SystemExit('Expected explicit upstream PORTREVISION')
old=int(revision[1]);make=make[:revision.start()]+f'PORTREVISION=\t{old+1}\n'+make[revision.end():]
paths=subprocess.check_output(['git','ls-files','audio/icecast'],cwd=tree,text=True).splitlines();output.mkdir(parents=True,mode=0o700);port=output/'audio/icecast';inputs={}
for name in paths:
 src=tree/name
 if src.is_symlink() or not src.is_file():raise SystemExit('Unexpected upstream port file type')
 dest=output/name;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,dest);inputs[name]=hashlib.sha256(src.read_bytes()).hexdigest()
(port/'Makefile').write_text(make);patch=root/'build/patches/icecast-2.5.0-admin-listener-locks.patch';text=patch.read_text().replace('--- a/src/admin.c','--- src/admin.c.orig').replace('+++ b/src/admin.c','+++ src/admin.c');dest=port/'files/patch-src_admin_listener-locks';dest.parent.mkdir(exist_ok=True);dest.write_text(text)
record={'ports_source':'https://git.FreeBSD.org/ports.git','ports_commit':head,'origin':'audio/icecast','source_archive_sha256':expected,'portrevision_before':old,'portrevision_after':old+1,'qualified_patch_sha256':hashlib.sha256(patch.read_bytes()).hexdigest(),'generated_patch_sha256':hashlib.sha256(dest.read_bytes()).hexdigest(),'upstream_inputs':inputs,'package_build_executed':False,'system_packages_modified':False};(output/'overlay-inputs.json').write_text(json.dumps(record,indent=2)+'\n');print(port)
