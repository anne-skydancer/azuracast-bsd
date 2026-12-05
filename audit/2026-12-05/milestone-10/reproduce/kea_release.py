from pathlib import Path
import urllib.request,json,hashlib,subprocess
out=Path.home()/'.cache/azuracast-qualification/application/milestone10/kea-reference';m=json.loads((out/'manifest.json').read_text());get=lambda url:urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'Azuracast-BSD-M10-reference-review'}),timeout=30).read();data=json.loads(get('https://api.github.com/repos/isc-projects/kea/commits/Kea-3.2.1'));rev=data['sha'];entry={'repository':'isc-projects/kea','tag':'Kea-3.2.1','revision':rev,'commit_time':data['commit']['committer']['date'],'files':{}}
for file in m['kea']['files']:
 target=out/'kea-release'/file;target.parent.mkdir(parents=True,exist_ok=True);blob=get('https://raw.githubusercontent.com/isc-projects/kea/'+rev+'/'+file);target.write_bytes(blob);entry['files'][file]={'sha256':hashlib.sha256(blob).hexdigest(),'lines':len(blob.splitlines()),'url':'https://github.com/isc-projects/kea/blob/'+rev+'/'+file}
m['kea-release']=entry;(out/'manifest.json').write_text(json.dumps(m,indent=2)+'\n');print('Kea-3.2.1',rev)
for file in ['src/bin/keactrl/keactrl.in','src/bin/keactrl/keactrl.conf.in','src/lib/util/pid_file.cc']:
 p=subprocess.run(['/usr/bin/diff','-u',out/'kea-release'/file,out/'kea'/file],capture_output=True,text=True);(out/(Path(file).name+'.release-master.diff')).write_text(p.stdout);print(file,'same'if p.returncode==0 else 'DIFF')
