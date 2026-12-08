"""Freeze a single reviewed host job; no construction, installation or activation."""
from pathlib import Path
import ast,re,argparse,hashlib,json,shutil,tarfile,tempfile,subprocess
p=argparse.ArgumentParser();p.add_argument('--package-inputs',type=Path,required=True);p.add_argument('--package-module',type=Path,required=True);p.add_argument('--package-inputs-sha256',required=True);p.add_argument('--package-module-sha256',required=True);p.add_argument('--revision',required=True);p.add_argument('--output-base',type=Path,required=True);a=p.parse_args()
r=Path('/repos/azuracast-bsd');src=r/'build/operations/public-radio';out=Path(tempfile.mkdtemp(prefix='radio-combined-review.',dir=a.output_base));files={}
for name in ['nginx.candidate.conf','pf.candidate.conf','radio-public.conf','radio-cloudflare-realip.conf','azuracast-origin.pem','proxy-origin-leaf.pem','cloudflare-origin-rsa.pem','app-public-origin.php']:
 shutil.copyfile(src/name,out/name)
for name,source in [('package-inputs.tar.gz',a.package_inputs),('package-update.py',a.package_module)]:shutil.copyfile(source,out/name)
for item in out.iterdir():files[item.name]=hashlib.sha256(item.read_bytes()).hexdigest()
if files['package-inputs.tar.gz']!=a.package_inputs_sha256 or files['package-update.py']!=a.package_module_sha256:raise RuntimeError('Reviewed package component changed before freeze')
bundle=out/'radio-update.tar.gz'
with tarfile.open(bundle,'w:gz')as t:
 for name in sorted(files):t.add(out/name,arcname=name,recursive=False)
sha=hashlib.sha256(bundle.read_bytes()).hexdigest()
code=(src/'host-template.py.in').read_text().replace('__BUNDLE__',repr('/jails/build-bsd'+str(bundle))).replace('__BUNDLE_SHA__',repr(sha)).replace('__FILES__',repr(files)).replace('__HOTFIX_SOURCE__',repr(a.revision)).replace('__HOTFIX_PATHS__','2')
errors=set()
for item in [out/'package-update.py',src/'host-template.py.in']:
 for node in ast.walk(ast.parse(item.read_text())):
  if isinstance(node,ast.Raise) and isinstance(node.exc,ast.Call) and node.exc.args and isinstance(node.exc.args[0],ast.Constant) and isinstance(node.exc.args[0].value,str):errors.add(node.exc.args[0].value)
cli=set()
for item in [r/'backend/bin/azuractl',r/'backend/src/Service/Native/CertificateImport.php']:
 cli.update(re.findall(r"throw new RuntimeException\('([^'\n]+)'\)",item.read_text()))
code=code.replace('__PUBLIC_ERRORS__',repr(sorted(errors))).replace('__PUBLIC_CLI_ERRORS__',repr(sorted(cli)))
compile(code,'host.py','exec');(out/'host.py').write_text(code)
receipt={'native_directory':str(out),'source_revision':a.revision,'orchestration_revision':subprocess.check_output(['git','rev-parse','HEAD'],cwd=r,text=True).strip(),'bundle':str(bundle),'bundle_sha256':sha,'bundle_bytes':bundle.stat().st_size,'host':str(out/'host.py'),'host_sha256':hashlib.sha256(code.encode()).hexdigest(),'files':files,'executed':False,'certificate_source':['/storage/proxy-out/tls/origin.crt','/storage/proxy-out/tls/origin.key'],'private_key_in_bundle':False}
(out/'RELEASE-HASHES.json').write_text(json.dumps(receipt,indent=2)+'\n')
print(json.dumps(receipt,indent=2))
