"""Validate the bounded 5E source delta and its current dependency profile."""
from pathlib import Path
import ast,json,os,subprocess,re,hashlib,tarfile,tempfile
r=Path(__file__).resolve().parents[2];c=Path(__import__('sys').argv[1]).resolve();d=c/'milestone5e';vendor=d/'vendor';env=dict(os.environ,PATH=str(c/'bin')+':'+os.environ['PATH'],COMPOSER_VENDOR_DIR=str(vendor),COMPOSER_HOME=str(d/'security/composer-home'),COMPOSER_CACHE_DIR=str(d/'security/composer-cache'))
paths=subprocess.check_output(['git','diff','1d481dbaf','--name-only'],cwd=r,text=True).splitlines()+subprocess.check_output(['git','ls-files','--others','--exclude-standard'],cwd=r,text=True).splitlines()
with (d/'php-lint.txt').open('w') as log:
 for name in sorted(set(paths)):
  if name.endswith('.php'):subprocess.run([c/'bin/php','-l',r/name],check=True,stdout=log,stderr=subprocess.STDOUT)
  if name.endswith('.py'):ast.parse((r/name).read_text(),filename=name)
backend=['backend/src/Controller/Api/Admin/ApiKeysController.php']
for tool,args in [('phpcs',['--no-colors',*backend]),('phpstan',['analyze','-c',str(d/'phpstan.neon'),'--level=6','--no-progress',*backend])]:
 if tool=='phpstan':(d/'phpstan.neon').write_text('includes:\n    - '+str(r/'phpstan-baseline.neon')+'\nparameters:\n    scanFiles:\n        - '+str(vendor/'gettext/translator/src/functions.php')+'\n    tmpDir: '+str(d/'phpstan-cache')+'\n    bootstrapFiles:\n        - '+str(vendor/'autoload.php')+'\n')
 with (d/(tool+'-native.txt')).open('w') as log:subprocess.run([c/'bin/php',vendor/'bin'/tool,*args],cwd=r,env=env,stdout=log,stderr=subprocess.STDOUT,check=True)
for name,args in [('composer-validate',['validate','--no-check-publish','--no-plugins']),('composer-platform',['check-platform-reqs','--lock','--no-plugins'])]:
 with (d/(name+'.txt')).open('w') as log:subprocess.run([c/'bin/php',c/'runtime/usr/local/bin/composer.phar',*args],cwd=r,env=env,stdout=log,stderr=subprocess.STDOUT,check=True)
protected=['engine/src','engine/Cargo.toml','composer.json','tests/Application','tests/ApplicationBroadcast','tests/ApplicationWorkflows','tests/ApplicationLifecycle','audit/2026-12-03','audit/2026-12-04/milestone-5a','audit/2026-12-04/milestone-5b','audit/2026-12-04/milestone-5c','audit/2026-12-04/milestone-5d']
assert not subprocess.check_output(['git','diff','1d481dbaf','--',*protected],cwd=r,text=True)
assert not subprocess.check_output(['git','diff','--ignore-space-at-eol','1d481dbaf','--','tests/Broadcast'],cwd=r,text=True)
old=subprocess.check_output(['git','show','1d481dbaf:tests/Unit/StationPlaylistTest.php'],cwd=r,text=True);new=(r/'tests/Unit/StationPlaylistTest.php').read_text();assert re.findall(r'self::assert[^;]+;',old)==re.findall(r'self::assert[^;]+;',new)
assert hashlib.sha256((r/'engine/target/release/azuracast-engine').read_bytes()).hexdigest()=='f458d3941b76fd083dd568992b807afd3c85962ff006dc35f37715ef6832b224'
assert hashlib.sha256((c/'milestone5d/engine-target/release/azuracast-engine').read_bytes()).hexdigest()=='4c0f3d0066cd660845f4f090047305ddcd8fb6c54c494b80a845c53eecb49970'
print('PASS bounded source changes, unchanged accepted assertions/baselines, PHP style/static/platform and original binaries')
