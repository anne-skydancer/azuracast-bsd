from pathlib import Path
import subprocess,os,json,ast
r=Path('/repos/azuracast-bsd');c=Path.home()/'.cache/azuracast-qualification/application';d=c/'milestone9';v=c/'milestone5e/vendor';php=c/'milestone6/profile/bin/php';paths=subprocess.check_output(['git','diff','be0dbeb03','--name-only','--','backend'],cwd=r,text=True).splitlines();paths+=subprocess.check_output(['git','ls-files','--others','--exclude-standard','--','backend'],cwd=r,text=True).splitlines();paths=sorted(set(paths));env=dict(os.environ,COMPOSER_VENDOR_DIR=str(v),COMPOSER_HOME=str(d/'composer-home'))
for tool,args in [('phpcbf',paths),('phpcs',['--no-colors',*paths])]:
 with (d/(tool+'-native.txt')).open('w') as log:
  result=subprocess.run([php,v/'bin'/tool,*args],cwd=r,env=env,stdout=log,stderr=subprocess.STDOUT);print(tool,result.returncode)
config=d/'phpstan.neon';config.write_text('includes:\n    - '+str(r/'phpstan-baseline.neon')+'\nparameters:\n    scanFiles:\n        - '+str(v/'gettext/translator/src/functions.php')+'\n    tmpDir: '+str(d/'phpstan-cache')+'\n    bootstrapFiles:\n        - '+str(v/'autoload.php')+'\n')
with (d/'phpstan-native.txt').open('w') as log:
 result=subprocess.run([php,v/'bin/phpstan','analyze','-c',config,'--level=6','--no-progress',*paths],cwd=r,env=env,stdout=log,stderr=subprocess.STDOUT);print('phpstan',result.returncode)
with (d/'lint-native.txt').open('w') as log:
 for path in [*paths,*map(str,(r/'tests/AudioTiming').glob('*.php')),*map(str,(r/'tests/NativeStorage').glob('*.php'))]:subprocess.run([php,'-l',path],cwd=r,stdout=log,stderr=subprocess.STDOUT,check=True)
print('PHP syntax passed')


