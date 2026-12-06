from pathlib import Path,PurePosixPath
import urllib.request,hashlib,json,zipfile,datetime
c=Path.home()/'.cache/azuracast-qualification/application/milestone11';r=Path('/repos/azuracast-bsd');pin=json.loads((r/'audit/2026-12-05/milestone-11/component-source-pins.json').read_text())['centrifugo'];version=pin['tag'];folder=c/'centrifugo-port-distfiles';folder.mkdir(exist_ok=True)
files={}
for suffix in ['mod','zip']:
 url='https://proxy.golang.org/github.com/centrifugal/centrifugo/v6/@v/'+version+'.'+suffix;target=folder/(version+'.'+suffix)
 if not target.exists():
  request=urllib.request.Request(url,headers={'User-Agent':'AzuraCast-BSD-source-input-preparation'})
  with urllib.request.urlopen(request,timeout=30) as response,target.with_suffix(target.suffix+'.part').open('wb') as out:
   while data:=response.read(1024*1024):out.write(data)
  target.with_suffix(target.suffix+'.part').rename(target)
 files[target.name]={'url':url,'sha256':hashlib.sha256(target.read_bytes()).hexdigest(),'size':target.stat().st_size}
assert files[version+'.mod']['sha256']==pin['files']['go.mod']['sha256']
count=0
with zipfile.ZipFile(folder/(version+'.zip')) as archive:
 for info in archive.infolist():
  if info.is_dir():continue
  prefix='github.com/centrifugal/centrifugo/v6@'+version+'/'
  assert info.filename.startswith(prefix)
  relative=PurePosixPath(info.filename[len(prefix):]);assert '..' not in relative.parts and not relative.is_absolute()
  source=c/'build-centrifugo'/str(relative)
  assert source.is_file() and source.read_bytes()==archive.read(info),str(relative)
  count+=1
record={'pinned_source_commit':pin['commit'],'tag':version,'files':files,'all_module_zip_files_match_preserved_commit_archive':count,'go_mod_sha256':pin['files']['go.mod']['sha256'],'release_epoch':int(datetime.datetime.fromisoformat(pin['published'].replace('Z','+00:00')).timestamp()),'package_build_executed':False}
(c/'centrifugo-port-source-inputs.json').write_text(json.dumps(record,indent=2)+'\n');print(json.dumps(record,indent=2))
