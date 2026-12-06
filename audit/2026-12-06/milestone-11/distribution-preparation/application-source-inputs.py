from pathlib import Path,PurePosixPath
import subprocess,hashlib,json,gzip,io,tarfile
r=Path('/repos/azuracast-bsd');c=Path.home()/'.cache/azuracast-qualification/application/milestone11';head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=r,text=True).strip();assert head=='2e531489a26d04d0ecad334f8b2b9f1d07d918e7'
subprocess.run(['git','diff','--exit-code','552507d786a666011aab35f4f50504243ad15298',head,'--','engine','freebsd/native-services/daemon-launch.c'],cwd=r,check=True,stdout=subprocess.DEVNULL)
raw=subprocess.check_output(['git','ls-tree','-rz','--full-tree',head],cwd=r);selected=[]
prefixes=['backend/','frontend/','web/','resources/','translations/','engine/','util/']
root_files=['composer.json','composer.lock','package.json','package-lock.json','.node-version','vite.config.js','jsconfig.json','tsconfig.json','gettext.config.cjs','LICENSE.md','README.md','CHANGELOG.md']
native=['freebsd/native-services/daemon-launch.c','freebsd/native-services/launch.sh','freebsd/webapp/rc.d/azuracast']
for entry in raw.split(b'\0'):
 if not entry:continue
 header,name=entry.split(b'\t',1);name=name.decode();mode,kind,oid=header.decode().split();parts=PurePosixPath(name).parts
 if not (any(name.startswith(p) for p in prefixes) or name in root_files+native):continue
 if name.startswith('util/docker/') or any(p in ['target','node_modules','__pycache__','.git','tests'] for p in parts):continue
 assert kind=='blob' and mode in ['100644','100755'],(name,mode,kind)
 assert '\n' not in name and not PurePosixPath(name).is_absolute() and '..' not in parts
 selected.append((name,mode,oid))
requests=('\n'.join(oid for _,_,oid in selected)+'\n').encode();data=subprocess.check_output(['git','cat-file','--batch'],input=requests,cwd=r);offset=0;files={}
for name,mode,oid in selected:
 end=data.index(b'\n',offset);header=data[offset:end].decode().split();assert header[0]==oid and header[1]=='blob';size=int(header[2]);offset=end+1;blob=data[offset:offset+size];offset+=size+1;files[name]=(mode,blob)
assert offset==len(data)
timestamp=int(subprocess.check_output(['git','show','-s','--format=%ct',head],cwd=r,text=True).strip());branch=subprocess.check_output(['git','branch','--show-current'],cwd=r,text=True).strip();date=subprocess.check_output(['git','show','-s','--format=%cI',head],cwd=r,text=True).strip()
# Reuse the existing Version.php .gitinfo format; no Git history or runtime Git dependency.
files['.gitinfo']=('100644',('COMMIT_LONG='+head+'\nCOMMIT_DATE="'+date+'"\nBRANCH='+branch+'\n').encode())
prefix='azuracast-bsd-source-'+head[:12]
def build():
 buffer=io.BytesIO()
 with gzip.GzipFile(fileobj=buffer,mode='wb',mtime=0,filename='') as gz:
  with tarfile.open(fileobj=gz,mode='w') as archive:
   for name,(mode,blob) in sorted(files.items()):
    item=tarfile.TarInfo(prefix+'/'+name);item.size=len(blob);item.uid=item.gid=0;item.uname='root';item.gname='wheel';item.mode=0o755 if mode=='100755' else 0o644;item.mtime=timestamp;archive.addfile(item,io.BytesIO(blob))
 return buffer.getvalue()
payload=build();assert payload==build();archive=c/(prefix+'.tar.gz');archive.write_bytes(payload)
record={'source_commit':head,'branch':branch,'archive':str(archive),'sha256':hashlib.sha256(payload).hexdigest(),'bytes':len(payload),'two_generations_identical':True,'files':{name:{'mode':mode,'sha256':hashlib.sha256(blob).hexdigest()} for name,(mode,blob) in sorted(files.items())},'engine_subtree_unchanged_from_accepted_m10':True,'native_daemon_helper_unchanged_from_accepted_m10':True,'excluded':['root Composer vendor','audit','tests','private runtime/cache/output files','Git history','working-tree secrets/configuration','Docker utility sources'],'qualification':'Source preparation only. No package or production frontend/vendor/engine artifact was built. Bootstrap/service bindings still incomplete.'}
(c/'application-source-inputs.json').write_text(json.dumps(record,indent=2)+'\n');print(json.dumps({key:value for key,value in record.items() if key!='files'},indent=2))
