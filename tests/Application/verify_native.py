"""Native static checks and staged configuration; no privileged script execution."""
from pathlib import Path
import json,os,subprocess,tempfile
root=Path(__file__).resolve().parents[2]
cache=Path(__import__('sys').argv[1]).resolve()
php=cache/'bin/php'
old=Path.home()/'.cache/azuracast-qualification/native/vendor'
env=dict(os.environ,PATH=str(cache/'bin')+':'+os.environ['PATH'],PYTHONDONTWRITEBYTECODE='1')
changed=subprocess.check_output(['git','diff','--name-only'],cwd=root,text=True).splitlines()
new=subprocess.check_output(['git','ls-files','--others','--exclude-standard'],cwd=root,text=True).splitlines()
paths=sorted(set(changed+new))
for name in paths:
 if name.endswith('.php'):subprocess.run([php,'-l',root/name],check=True)
 if name.endswith('.sh') or name=='freebsd/webapp/rc.d/azuracast':subprocess.run(['/bin/sh','-n',root/name],check=True)
subprocess.run([php,cache/'runtime/usr/local/bin/composer.phar','validate','--no-check-publish','--no-plugins'],cwd=root,env=env,check=True)
subprocess.run([php,cache/'runtime/usr/local/bin/composer.phar','check-platform-reqs','--lock','--no-dev','--no-plugins'],cwd=root,env=env,check=True)
with tempfile.TemporaryDirectory(prefix='az-pg-config-',dir=cache) as temp:
 stage=Path(temp)
 stageenv=dict(env,DESTDIR=temp,APP_OWNER=os.environ['USER'],APP_GROUP=os.environ['USER'],PG_OWNER=os.environ['USER'],PG_GROUP=os.environ['USER'])
 subprocess.run(['/bin/sh',root/'freebsd/integrated/05-local-storage.sh'],env=stageenv,check=True)
 assert (stage/'var/db/postgres').is_dir() and not (stage/'var/db/mysql').exists()
 print('PASS staged jail-local PostgreSQL storage, no MariaDB directory')
 app=stage/'app';app.mkdir();(app/'vendor').symlink_to(old,target_is_directory=True)
 (app/'azuracast.env').write_text('KEEP="existing value"\nMYSQL_HOST="old.invalid"\n')
 password='  spaces # quote " dollar $ amp & backslash \\ single \' test'
 content='127.0.0.1\n5432\nqualification\nqualification\n'+password+'\n'
 subprocess.run([php,root/'freebsd/webapp/write-db-env.php'],input=content,text=True,env=dict(env,AZURACAST_PATH=str(app)),check=True)
 data=json.loads(subprocess.check_output([php,'-r',"require $argv[1]; echo json_encode(Dotenv\\Dotenv::parse(file_get_contents($argv[2])));",old/'autoload.php',app/'azuracast.env'],env=env,text=True))
 assert data['KEEP']=='existing value' and data['POSTGRES_PASSWORD']==password and 'MYSQL_HOST' not in data
 assert (app/'azuracast.env').stat().st_mode & 0o777==0o600
 print('PASS configuration preserves unrelated keys, quotes credentials and restricts permissions')
for name in ['freebsd/mariadb/00-install.sh','freebsd/mariadb/10-provision-db.sh']:
 result=subprocess.run(['/bin/sh',root/name],capture_output=True,text=True)
 assert result.returncode!=0 and 'Retired' in result.stderr
result=subprocess.run(['/bin/sh',root/'freebsd/install.sh','--mode','distributed'],capture_output=True,text=True)
assert result.returncode!=0 and 'PostgreSQL' in result.stderr
print('PASS unsupported MariaDB/distributed setup fails before mutation')
assert not subprocess.check_output(['git','diff','2024cbdb7','--name-only','--','engine','audit/2026-12-03/milestone-4'],cwd=root,text=True).strip()
print('PASS accepted engine source and Milestone 4 evidence unchanged')

subprocess.run(['/usr/local/bin/python3.12', '-m', 'unittest', 'discover', '-s', 'tests/Storage', '-p', 'test_local_defaults.py', '-v'], cwd=root, env=dict(env,AZURACAST_TEST_VENDOR=str(old)), check=True)
