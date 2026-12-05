from pathlib import Path
import shutil,subprocess,hashlib,json
c=Path.home()/'.cache/azuracast-qualification/application';d=c/'milestone6';b=Path.home()/'.cache/azuracast-qualification/broadcast';out=d/'broadcast-profile';out.mkdir(exist_ok=True)
for name in ['runtime','bin']:
 if not (out/name).exists():shutil.copytree(b/name,out/name,symlinks=True)
newlib=d/'profile/runtime/usr/local/lib';oldlib=out/'runtime/usr/local/lib'
for name in ['libzstd.so.1.6.0','libzstd.a']:shutil.copy2(newlib/name,oldlib/name)
for name,target in [('libzstd.so.1','libzstd.so.1.6.0'),('libzstd.so','libzstd.so.1')]:
 p=oldlib/name
 if p.exists() or p.is_symlink():p.unlink()
 p.symlink_to(target)
for p in (out/'bin').iterdir():
 if p.is_file():
  try:text=p.read_text()
  except UnicodeDecodeError:continue
  if text.startswith('#!'):p.write_text(text.replace(str(b),str(out)));p.chmod(0o755)
root=Path('/repos/azuracast-bsd');private=d/'qualification-source';subprocess.run(['git','worktree','add','--detach',private,'0cc86f726'],cwd=root,check=True)
changed={}
for path in (private/'tests').rglob('*.py'):
 text=path.read_text();new=text.replace('.cache/azuracast-qualification/broadcast','.cache/azuracast-qualification/application/milestone6/broadcast-profile')
 if new!=text:
  path.write_text(new);changed[str(path.relative_to(private))]={'original_sha256':hashlib.sha256(text.encode()).hexdigest(),'private_sha256':hashlib.sha256(new.encode()).hexdigest()}
(d/'private-control-adaptation.json').write_text(json.dumps({'source_revision':'0cc86f726','only_transformation':'Private qualification cache path substitution; assertions unchanged apart from the same cache-path substitution. Authoritative accepted controls remain untouched.','files':changed},indent=2)+'\n')
print('Prepared corrected broadcast runtime and isolated control-source copy',len(changed))
