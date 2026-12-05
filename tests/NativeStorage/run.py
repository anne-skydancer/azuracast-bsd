"""M9 reuses the accepted private lifecycle bootstrap and transport observations."""
from pathlib import Path
import sys
root=Path(__file__).resolve().parents[2];driver=root/'tests/DurableFeedback/run.py';source=driver.read_text()
import os
os.environ['M9_STORAGE_CASE']=sys.argv[sys.argv.index('--checks')+1] if '--checks' in sys.argv else 'catalogue'
source=source.replace("['checks','protocol','recovery','lifecycle']","['catalogue','storage_audio','mounts','mount_recovery','nfs']")
source=source.replace("('tests/DurableFeedback/setup.php' if a.checks in ['checks','protocol'] else 'tests/DurableFeedback/recovery_setup.php')","'tests/NativeStorage/setup.php'")
source=source.replace("'tests/DurableFeedback/','build/patches/'","'tests/DurableFeedback/','tests/NativeStorage/','build/patches/'")
server=None
if '--remote-library' in sys.argv:
 sys.argv.remove('--remote-library');sys.path.insert(0,str(root/'tests/NativeStorage'))
 from library_server import LibraryServer
 server=LibraryServer(Path.home()/'.cache/azuracast-qualification/application/milestone9');server.start();os.environ['M9_S3_PORT']=str(server.server.server_port)
try:
 exec(compile(source,str(driver),'exec'),{'__file__':str(Path(__file__)),'__name__':'__main__'})

finally:
 if server:server.close()
