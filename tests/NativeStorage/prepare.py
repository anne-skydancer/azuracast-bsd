"""Prepare immutable accepted source probes; no service or production access."""
from pathlib import Path
import subprocess,hashlib,json
root=Path(__file__).resolve().parents[2];cache=Path.home()/'.cache/azuracast-qualification/application/milestone9/baseline';cache.mkdir(parents=True,exist_ok=True)
revision=subprocess.check_output(['git','rev-parse','be0dbeb03e4c05e93adc8b7a0466d605491552cd'],cwd=root,text=True).strip();manifest={}
for name in ['CheckMediaTask','MoveBroadcastsTask']:
 path='backend/src/Sync/Task/'+name+'.php';source=subprocess.check_output(['git','show',revision+':'+path],cwd=root,text=True)
 assert source.count('class '+name+' ')==1
 (cache/(name+'.php')).write_text(source.replace('class '+name+' ','class Accepted'+name+' '))
 manifest[path]={'accepted_sha256':hashlib.sha256(source.encode()).hexdigest(),'probe_class':'Accepted'+name}
(cache/'StorageLocation.php').write_bytes(subprocess.check_output(['git','show',revision+':backend/src/Entity/StorageLocation.php'],cwd=root))
(cache/'manifest.json').write_text(json.dumps({'revision':revision,'sources':manifest},indent=2)+'\n')
print('Prepared accepted probes at',revision)
