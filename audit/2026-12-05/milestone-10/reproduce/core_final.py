from pathlib import Path
import subprocess,os,json,hashlib,time
r=Path('/repos/azuracast-bsd');c=Path.home()/'.cache/azuracast-qualification/application';d=c/'milestone10';v=c/'milestone5e/vendor';php=c/'milestone6/profile/bin/php';run=d/('core-final-'+str(int(time.time())));run.mkdir(mode=0o700);env=dict(os.environ,COMPOSER_VENDOR_DIR=str(v));results={}
for name in ['identity','manager','manager_edges']:
 root=run/name
 command=[str(php),str(r/'tests/NativeServices'/f'{name}.php'),str(v/'autoload.php'),str(root),str(php),str(d/'bin/daemon-launch')]
 if name=='identity':command=[str(php),str(r/'tests/NativeServices/identity.php'),str(v/'autoload.php'),str(run/'identity-results.json')]
 with (run/(name+'.log')).open('w')as log:p=subprocess.run(command,cwd=r,env=env,stdout=log,stderr=subprocess.STDOUT,timeout=120)
 results[name]={'command':command,'exit':p.returncode};print(name,p.returncode,flush=True)
 if p.returncode:print((run/(name+'.log')).read_text(),flush=True)
(run/'commands.json').write_text(json.dumps(results,indent=2)+'\n');(d/'core-final-path').write_text(str(run)+'\n')
raise SystemExit(any(x['exit']for x in results.values()))
