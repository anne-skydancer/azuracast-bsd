from pathlib import Path
import urllib.request,json,hashlib,concurrent.futures,datetime
r=Path('/repos/azuracast-bsd/audit/2026-12-05/milestone-11');d=Path.home()/'.cache/azuracast-qualification/application/milestone11';pins={};records=[]
def fetch(url):
 request=urllib.request.Request(url,headers={'User-Agent':'AzuraCast-BSD-distribution-audit'})
 with urllib.request.urlopen(request,timeout=40)as response:return response.read()
for name,repo in [('sftpgo','drakkan/sftpgo'),('centrifugo','centrifugal/centrifugo')]:
 release=json.loads((r/'upstream'/f'{name}-release.json').read_text());tag=release['tag_name'];reference=json.loads(fetch(f'https://api.github.com/repos/{repo}/git/ref/tags/{tag}'));obj=reference['object']
 if obj['type']=='tag':obj=json.loads(fetch(obj['url']))['object']
 assert obj['type']=='commit';commit=obj['sha'];files={}
 for source in ['go.mod','LICENSE']:
  url=f'https://raw.githubusercontent.com/{repo}/{commit}/{source}';data=fetch(url);target=d/'source-reference'/name/source;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(data);files[source]={'url':url,'sha256':hashlib.sha256(data).hexdigest()}
 pins[name]={'repository':f'https://github.com/{repo}','tag':tag,'commit':commit,'published':release['published_at'],'files':files,'qualification':'candidate only, not qualified'}
 for advisory in json.loads((r/'upstream'/f'{name}-advisories.json').read_text()):
  records.append({'component':name,'ghsa_id':advisory['ghsa_id'],'url':advisory['html_url'],'summary':advisory['summary'],'severity':advisory['severity'],'published':advisory.get('published_at'),'withdrawn':advisory.get('withdrawn_at'),'vulnerabilities':advisory.get('vulnerabilities',[]),'disposition':'Pending exact-version applicability and native enabled-feature review; no clean-parity claim.'})
(r/'component-source-pins.json').write_text(json.dumps(pins,indent=2)+'\n');(r/'upstream-advisory-ledger.json').write_text(json.dumps(records,indent=2)+'\n')
data=fetch('https://go.dev/dl/?mode=json');catalog=json.loads(data);go=next(item for item in catalog if item['stable']);archive=next(item for item in go['files']if item['os']=='freebsd'and item['arch']=='amd64'and item['kind']=='archive');(d/'go-toolchain-candidate.json').write_text(json.dumps({'version':go['version'],'archive':archive,'catalog_sha256':hashlib.sha256(data).hexdigest()},indent=2)+'\n');print({k:v['tag']+' '+v['commit']for k,v in pins.items()});print('toolchain candidate',go['version'],archive['filename']);print('ledger records',len(records))
