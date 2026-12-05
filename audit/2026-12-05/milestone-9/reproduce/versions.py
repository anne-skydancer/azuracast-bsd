from pathlib import Path
import os,subprocess
r=Path('/repos/azuracast-bsd');c=Path.home()/'.cache/azuracast-qualification/application';out=r/'audit/2026-12-05/milestone-9'
env=dict(os.environ,LD_LIBRARY_PATH=str(c/'milestone6/profile/runtime/usr/local/lib'),LD_PRELOAD=str(c/'milestone6/profile/icu-data-path.so'),AZURACAST_TEST_ICU_DATA=str(next((c/'milestone6/profile/runtime/usr/local/share/icu').iterdir())),PYTHONPATH=str(c/'milestone6/profile/runtime/usr/local/lib/python3.12/site-packages'))
commands=[['uname','-r'],['uname','-m'],[str(c/'milestone6/profile/bin/php'),'-v'],[str(c/'milestone6/profile/runtime/usr/local/bin/postgres'),'--version'],[str(c/'milestone6/profile/runtime/usr/local/bin/valkey-server'),'--version'],[str(c/'milestone6/profile/runtime/usr/local/sbin/nginx'),'-v'],[str(c/'milestone6/profile/runtime/usr/local/bin/python3.12'),'--version'],['/usr/local/bin/python3.12','--version'],['/usr/local/bin/python3.12','-m','supervisor.supervisord','--version'],[str(c/'milestone6/broadcast-profile/bin/ffmpeg'),'-version'],[str(c/'milestone5d/icecast-source/icecast-2.5.0/src/icecast'),'-v'],[str(c/'milestone6/profile/runtime/usr/local/bin/zstd'),'--version'],['/usr/local/bin/rustc','-Vv'],['/usr/local/bin/cargo','-V']]
with (out/'dependency-versions.txt').open('w') as log:
 for command in commands:
  p=subprocess.run(command,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True);log.write('COMMAND '+' '.join(command)+'\n'+p.stdout+'EXIT '+str(p.returncode)+'\n\n');assert p.returncode==0,command


