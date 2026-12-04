"""Native source checks for the 5B delta; no production services or database access."""
import argparse,ast,json,os,subprocess
from pathlib import Path
parser=argparse.ArgumentParser()
parser.add_argument('cache',type=Path)
parser.add_argument('--vendor',type=Path,default=Path.home()/'.cache/azuracast-qualification/native/vendor')
a=parser.parse_args();root=Path(__file__).resolve().parents[2];cache=a.cache.resolve();vendor=a.vendor.resolve()
out=cache/'milestone5b';out.mkdir(exist_ok=True)
env=dict(os.environ,PATH=str(cache/'bin')+':'+os.environ['PATH'])
paths=subprocess.check_output(['git','diff','21f0b5d9b','--name-only'],cwd=root,text=True).splitlines()
paths+=subprocess.check_output(['git','ls-files','--others','--exclude-standard'],cwd=root,text=True).splitlines()
paths=sorted(set(paths))
php=[p for p in paths if p.endswith('.php')]
with (out/'php-lint.txt').open('w') as log:
 for path in php:subprocess.run([cache/'bin/php','-l',root/path],stdout=log,stderr=subprocess.STDOUT,check=True)
for path in paths:
 if path.endswith('.py'):ast.parse((root/path).read_text(),filename=path)
backend=[p for p in php if p.startswith('backend/')]
with (out/'phpcs-native.txt').open('w') as log:
 subprocess.run([cache/'bin/php',vendor/'bin/phpcs','--no-colors',*backend],cwd=root,env=env,stdout=log,stderr=subprocess.STDOUT,check=True)
conf=out/'phpstan.neon'
conf.write_text('parameters:\n    tmpDir: '+str(out/'phpstan-cache')+'\n    bootstrapFiles:\n        - '+str(vendor/'autoload.php')+'\n')
with (out/'phpstan-native.txt').open('w') as log:
 subprocess.run([cache/'bin/php',vendor/'bin/phpstan','analyze','-c',conf,'--level=6','--no-progress',*backend],cwd=root,env=env,stdout=log,stderr=subprocess.STDOUT,check=True)
unchanged=subprocess.check_output(['git','diff','21f0b5d9b','--name-only','--','engine','tests/Broadcast','audit/2026-12-03','audit/2026-12-04/milestone-5a'],cwd=root,text=True)
assert not unchanged.strip(),unchanged
print('PASS PHP syntax, Python parse, changed-backend PHPCS/PHPStan level 6 and accepted baseline preservation')
