from pathlib import Path
import subprocess,os,json,hashlib
r=Path('/repos/azuracast-bsd');c=Path.home()/'.cache/azuracast-qualification/application';d=c/'milestone9';rt=c/'milestone7/frontend-runtime';project=c/'milestone7/frontend-project'
env=dict(os.environ,PATH=str(rt/'usr/local/bin')+':'+os.environ['PATH'],LD_LIBRARY_PATH=str(rt/'usr/local/lib'),LD_PRELOAD=str(c/'milestone6/profile/icu-data-path.so'),AZURACAST_TEST_ICU_DATA=str(next((rt/'usr/local/share/icu').iterdir())))
with (d/'frontend-native.txt').open('w') as log:p=subprocess.run([rt/'usr/local/bin/node',project/'node_modules/vue-tsc/bin/vue-tsc.js','--noEmit'],cwd=project,env=env,stdout=log,stderr=subprocess.STDOUT)
print('FRONTEND TYPES',p.returncode)
raise SystemExit(p.returncode)
