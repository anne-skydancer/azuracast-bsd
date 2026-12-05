from pathlib import Path
import subprocess,json,time
r=Path('/repos/azuracast-bsd');c=Path.home()/'.cache/azuracast-qualification/application';d=c/'milestone9';php=c/'milestone6/profile/bin/php';vendor=c/'milestone5e/vendor/autoload.php';engine=d/'engine-target/release/azuracast-engine';commands=[]
commands += [('storage',[''+str(php),'tests/Storage/run.php',str(c/'milestone5e/storage-deps/autoload.json')])]
for name in ['staging','local_atomic','nested']:
 commands += [(name,[str(php),'tests/NativeStorage/'+name+'.php',str(c/'milestone5e/storage-deps/autoload.json') if name=='nested' else str(vendor),str(r) if name=='nested' else str(d/(name+'-final-'+str(int(time.time()))))])]
commands += [('providers',[str(php),'tests/NativeStorage/providers.php',str(vendor),str(d/'provider-results.json')]),('offline',['python3.12','tests/AudioTiming/offline.py',str(engine),str(d/'offline')]),('legacy-unit',['python3.12','tests/Consolidated/run_codeception.py',str(c/'milestone6/profile'),'--engine',str(engine),'--vendor',str(vendor),'--suite','unit'])]
results=[]
for name,args in commands:
 print('RUN',name,flush=True);at=time.time()
 with (d/(name+'-final-native.txt')).open('w') as log:p=subprocess.run(args,cwd=r,stdout=log,stderr=subprocess.STDOUT)
 results.append({'name':name,'command':args,'exit':p.returncode,'seconds':time.time()-at});(d/'focused-commands.json').write_text(json.dumps(results,indent=2)+'\n');print('RESULT',name,p.returncode,flush=True)
 if p.returncode:raise SystemExit(p.returncode)

