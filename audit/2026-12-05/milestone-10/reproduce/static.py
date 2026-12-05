from pathlib import Path
import subprocess,os,json
r=Path('/repos/azuracast-bsd');c=Path.home()/'.cache/azuracast-qualification/application';d=c/'milestone10';v=c/'milestone5e/vendor';php=c/'milestone6/profile/bin/php';paths=['backend/src/Service/Native/ProcessIdentity.php','backend/src/Service/Native/ProcessManager.php'];env=dict(os.environ,COMPOSER_VENDOR_DIR=str(v))
for tool,args in [('phpcbf',paths),('phpcs',['--no-colors',*paths])]:
 with (d/(tool+'-native.txt')).open('w')as log:p=subprocess.run([php,v/'bin'/tool,*args],cwd=r,env=env,stdout=log,stderr=subprocess.STDOUT);print(tool,p.returncode)
config=d/'phpstan.neon';config.write_text('includes:\n    - '+str(r/'phpstan-baseline.neon')+'\nparameters:\n    tmpDir: '+str(d/'phpstan-cache')+'\n    bootstrapFiles:\n        - '+str(v/'autoload.php')+'\n')
with(d/'phpstan-native.txt').open('w')as log:p=subprocess.run([php,v/'bin/phpstan','analyze','-c',config,'--level=6','--no-progress',*paths],cwd=r,env=env,stdout=log,stderr=subprocess.STDOUT);print('phpstan',p.returncode)
for path in [*paths,'backend/bin/native-service-guard',*map(str,(r/'tests/NativeServices').glob('*.php'))]:subprocess.run([php,'-l',path],cwd=r,stdout=subprocess.DEVNULL,check=True)
print('PHP syntax passed')
