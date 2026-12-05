from pathlib import Path
import urllib.request,json,hashlib,concurrent.futures
c=Path.home()/'.cache/azuracast-qualification/application/milestone11';out=Path('/repos/azuracast-bsd/audit/2026-12-05/milestone-11/upstream');out.mkdir(parents=True,exist_ok=True)
urls={'sftpgo-release.json':'https://api.github.com/repos/drakkan/sftpgo/releases/latest','sftpgo-advisories.json':'https://api.github.com/repos/drakkan/sftpgo/security-advisories?per_page=100','centrifugo-release.json':'https://api.github.com/repos/centrifugal/centrifugo/releases/latest','centrifugo-advisories.json':'https://api.github.com/repos/centrifugal/centrifugo/security-advisories?per_page=100'}
def get(item):
 name,url=item;req=urllib.request.Request(url,headers={'User-Agent':'AzuraCast-BSD-native-distribution-audit','Accept':'application/vnd.github+json'})
 try:
  with urllib.request.urlopen(req,timeout=30)as res:data=res.read()
  (out/name).write_bytes(data);return name,{'url':url,'sha256':hashlib.sha256(data).hexdigest(),'bytes':len(data),'status':'fetched'}
 except Exception as error:return name,{'url':url,'status':'unavailable','error':str(error)}
with concurrent.futures.ThreadPoolExecutor(4)as pool:manifest=dict(pool.map(get,urls.items()))
(out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
for name in ['sftpgo','centrifugo']:
 p=out/(name+'-release.json')
 if p.exists():
  d=json.loads(p.read_text());print(name,'latest',d['tag_name'],'published',d['published_at'])
 p=out/(name+'-advisories.json')
 if p.exists():print(name,'advisory records',len(json.loads(p.read_text())))
