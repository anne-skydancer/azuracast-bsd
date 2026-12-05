from pathlib import Path
import urllib.request,json,hashlib,subprocess
root=Path('/repos/azuracast-bsd');out=Path.home()/'.cache/azuracast-qualification/application/milestone10/kea-reference';out.mkdir(exist_ok=True)
def get(url):
 return urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'Azuracast-BSD-M10-reference-review'}),timeout=30).read()
repos={'kea':('isc-projects/kea','master',['src/bin/keactrl/keactrl.in','src/bin/keactrl/keactrl.conf.in','src/bin/keactrl/tests/keactrl_tests.sh.in','src/lib/util/pid_file.cc','doc/sphinx/arm/keactrl.rst','COPYING']),'ports':('freebsd/freebsd-ports','main',['net/kea/Makefile','net/kea/files/kea.in'])};manifest={}
for label,(repo,branch,files) in repos.items():
 data=json.loads(get('https://api.github.com/repos/'+repo+'/commits/'+branch));rev=data['sha'];entry={'repository':repo,'revision':rev,'commit_time':data['commit']['committer']['date'],'files':{}}
 for file in files:
  target=out/label/file;target.parent.mkdir(parents=True,exist_ok=True);url='https://raw.githubusercontent.com/'+repo+'/'+rev+'/'+file
  try:blob=get(url)
  except Exception as error:entry['files'][file]={'fetch_error':str(error)};continue
  target.write_bytes(blob);entry['files'][file]={'sha256':hashlib.sha256(blob).hexdigest(),'lines':len(blob.splitlines()),'url':'https://github.com/'+repo+'/blob/'+rev+'/'+file};print(label,file,len(blob),flush=True)
 manifest[label]=entry
(out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
print(json.dumps({label:{k:v for k,v in entry.items()if k!='files'} for label,entry in manifest.items()},indent=2))
