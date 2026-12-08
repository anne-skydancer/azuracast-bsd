"""Installed fresh-service readiness and first-run page, no accounts or station fixtures."""
import argparse,hashlib,json,os,pwd,subprocess,time,urllib.request
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('inputs',type=Path);a=p.parse_args();plan=json.loads((a.inputs/'plan.json').read_text())
if os.geteuid()!=0 or os.uname().nodename!=plan['hostname']:raise SystemExit('Reviewed fresh jail administrator only')
account=pwd.getpwnam('azuracast')
if account.pw_uid==0:raise RuntimeError('Application must be unprivileged')
env={'PATH':'/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin','HOME':'/var/db/azuracast',
 'AZURACAST_DATA_DIR':'/var/db/azuracast','AZURACAST_ENV_FILE':'/var/db/azuracast/config/application.env'}
readiness=None
for _ in range(90):
 result=subprocess.run(['/usr/bin/su','-m','azuracast','-c','exec /usr/local/bin/azuractl status --readiness --json'],env=env,capture_output=True,text=True,timeout=20)
 (a.inputs/'readiness.PRIVATE.log').write_text(result.stdout+result.stderr)
 if result.returncode==0:
  readiness=json.loads(result.stdout)
  required={'php_fpm','nginx','php_worker','php_nowplaying','sftpgo','centrifugo'}
  if readiness['readiness']['owned_http_ready'] and all(readiness['readiness']['dependencies'].values()) and required.issubset(readiness['components']) and all(readiness['components'][n]['phase']=='alive' for n in required):break
 time.sleep(1)
else:raise RuntimeError('Native application readiness failed; preserve private logs')
for name,item in readiness['components'].items():
 if item['phase']=='alive' and item.get('owner_pid'):
  uid=int(subprocess.check_output(['/bin/ps','-p',str(item['owner_pid']),'-o','uid='],text=True).strip())
  if uid!=account.pw_uid:raise RuntimeError('Unexpected process owner')
with urllib.request.urlopen('http://127.0.0.1:'+str(plan['http_port'])+'/setup',timeout=10) as response:
 if response.status!=200 or '/setup/register' not in response.url:raise RuntimeError('Fresh administrator registration unavailable')
assets=Path('/usr/local/share/azuracast/web/static/vite_dist');manifest=json.loads((assets/'.vite/manifest.json').read_text())
asset=next(item['file'] for item in manifest.values() if item['file'].endswith('.js'))
if Path(asset).is_absolute() or '..' in Path(asset).parts:raise RuntimeError('Unsafe asset path')
with urllib.request.urlopen('http://127.0.0.1:'+str(plan['http_port'])+'/static/vite_dist/'+asset,timeout=10) as response:
 if hashlib.sha256(response.read()).hexdigest()!=hashlib.sha256((assets/asset).read_bytes()).hexdigest():raise RuntimeError('Installed web asset mismatch')
print(json.dumps({'status':'passed','native_services_ready':True,'unprivileged_process_owners':True,'first_run_registration_ready':True,
 'packaged_asset_verified':True,'setup_url':'https://'+plan['hostname']+':'+str(plan['https_port'])+'/setup',
 'application_account_created':False,'station_created':False,'audible_broadcast_not_yet_tested_in_this_fresh_jail':True}))
