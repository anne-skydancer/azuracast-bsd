from pathlib import Path
import subprocess,os,json
r=Path('/repos/azuracast-bsd');c=Path.home()/'.cache/azuracast-qualification/application';d=c/'milestone10';env=dict(os.environ,COMPOSER_HOME=str(d/'composer-home'),COMPOSER_CACHE_DIR=str(d/'composer-cache'),COMPOSER_VENDOR_DIR=str(d/'production-vendor'));command=[str(c/'milestone6/profile/bin/php'),str(c/'milestone6/profile/runtime/usr/local/bin/composer'),'install','--no-dev','--no-scripts','--no-plugins','--prefer-dist','--no-interaction'];(d/'production-composer-command.json').write_text(json.dumps(command)+'\n')
with(d/'production-composer-install.log').open('w')as log:p=subprocess.run(command,cwd=r,env=env,stdout=log,stderr=subprocess.STDOUT)
print('production composer install',p.returncode)
if p.returncode:print((d/'production-composer-install.log').read_text()[-6000:])
raise SystemExit(p.returncode)
