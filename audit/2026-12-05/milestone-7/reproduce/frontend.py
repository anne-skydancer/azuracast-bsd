from pathlib import Path
import subprocess,os,shutil,json,hashlib
r=Path('/repos/azuracast-bsd');c=Path.home()/'.cache/azuracast-qualification/application/milestone7';rt=c/'frontend-runtime';rt.mkdir(exist_ok=True)
for p in (c/'frontend-packages').glob('*.pkg'):
 if '~' not in p.name:subprocess.run(['tar','-xf',p,'-C',rt],check=True)
bin=rt/'usr/local/bin';env=dict(os.environ,PATH=str(bin)+':'+os.environ['PATH'],LD_LIBRARY_PATH=str(rt/'usr/local/lib'),npm_config_cache=str(c/'npm-cache'),LD_PRELOAD=str(c.parent/'milestone6/profile/icu-data-path.so'),AZURACAST_TEST_ICU_DATA=str(next((rt/'usr/local/share/icu').iterdir())))
project=c/'frontend-project';project.mkdir(exist_ok=True)
for name in ['package.json','package-lock.json','tsconfig.json','vite.config.ts','biome.json','biome.jsonc']:
 if (r/name).exists():shutil.copy2(r/name,project/name)
for name in ['frontend','public','backend']:
 if not (project/name).exists() and not (project/name).is_symlink():(project/name).symlink_to(r/name,target_is_directory=True)
with (c/'frontend-native.txt').open('w') as log:
 for args in [[bin/'node','--version'],[bin/'node',bin/'npm','ci','--ignore-scripts','--no-audit','--no-fund'],[bin/'node',project/'node_modules/vue-tsc/bin/vue-tsc.js','--noEmit']]:
  p=subprocess.run(args,cwd=project,env=env,stdout=log,stderr=subprocess.STDOUT);log.flush();print('FRONTEND',p.returncode,flush=True)
  if p.returncode:raise SystemExit(p.returncode)
(c/'frontend-package-hashes.json').write_text(json.dumps({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (c/'frontend-packages').glob('*.pkg') if '~' not in p.name},indent=2)+'\n')
