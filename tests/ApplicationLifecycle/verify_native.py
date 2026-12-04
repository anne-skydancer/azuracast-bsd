"""Native checks for the 5D delta and preservation of accepted control sources."""
import argparse,ast,hashlib,os,subprocess
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('cache',type=Path);p.add_argument('--vendor',type=Path,default=Path.home()/'.cache/azuracast-qualification/native/vendor');a=p.parse_args();root=Path(__file__).resolve().parents[2];cache=a.cache.resolve();vendor=a.vendor.resolve();out=cache/'milestone5d';out.mkdir(exist_ok=True)
paths=subprocess.check_output(['git','diff','e1b0db8bf','--name-only'],cwd=root,text=True).splitlines()+subprocess.check_output(['git','ls-files','--others','--exclude-standard'],cwd=root,text=True).splitlines();paths=sorted(set(paths));php=[x for x in paths if x.endswith('.php')];backend=[x for x in php if x.startswith('backend/')]
with (out/'php-lint.txt').open('w') as log:
 for name in php:subprocess.run([cache/'bin/php','-l',root/name],stdout=log,stderr=subprocess.STDOUT,check=True)
for name in paths:
 if name.endswith('.py'):ast.parse((root/name).read_text(),filename=name)
env=dict(os.environ,PATH=str(cache/'bin')+':'+os.environ['PATH'])
with (out/'phpcs-native.txt').open('w') as log:subprocess.run([cache/'bin/php',vendor/'bin/phpcs','--no-colors',*backend],cwd=root,env=env,stdout=log,stderr=subprocess.STDOUT,check=True)
config=out/'phpstan.neon';config.write_text('includes:\n    - '+str(root/'phpstan-baseline.neon')+'\nparameters:\n    scanFiles:\n        - '+str(vendor/'gettext/translator/src/functions.php')+'\n    tmpDir: '+str(out/'phpstan-cache')+'\n    bootstrapFiles:\n        - '+str(vendor/'autoload.php')+'\n')
with (out/'phpstan-native.txt').open('w') as log:subprocess.run([cache/'bin/php',vendor/'bin/phpstan','analyze','-c',config,'--level=6','--no-progress',*backend],cwd=root,env=env,stdout=log,stderr=subprocess.STDOUT,check=True)
assert subprocess.check_output(['git','diff','e1b0db8bf','--','tests/ApplicationBroadcast','tests/ApplicationWorkflows','audit/2026-12-03','audit/2026-12-04/milestone-5a','audit/2026-12-04/milestone-5b','audit/2026-12-04/milestone-5c','composer.lock','engine/Cargo.lock','engine/Cargo.toml'],cwd=root,text=True)==''
assert subprocess.check_output(['git','diff','--ignore-space-at-eol','e1b0db8bf','--','tests/Broadcast'],cwd=root,text=True)==''
allowed={'callbacks.rs','config.rs','feedback.rs','feedback_store.rs','hls.rs','main.rs'}
assert all(Path(x).name in allowed for x in subprocess.check_output(['git','diff','e1b0db8bf','--name-only','--','engine'],cwd=root,text=True).splitlines())
assert hashlib.sha256((root/'engine/target/release/azuracast-engine').read_bytes()).hexdigest()=='f458d3941b76fd083dd568992b807afd3c85962ff006dc35f37715ef6832b224'
print('PASS native PHP syntax, Python parse, changed-backend PHPCS/PHPStan level 6 and accepted baseline/control preservation')
