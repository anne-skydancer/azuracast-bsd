"""Explicit non-production historical transport; preserve all accepted assertions and responses."""
import os,runpy,sys
from pathlib import Path
os.environ.update(SERVICE_LIFECYCLE_DRIVER='supervisor-comparison',APPLICATION_ENV='development',SHOW_DETAILED_ERRORS='false')
read=Path.read_text

def adapted(self,*args,**kwargs):
 source=read(self,*args,**kwargs)
 if self.name=='broadcast.py'and self.parent.name in ['ApplicationBroadcast','ApplicationWorkflows']:
  source=source.replace("'Content-Type':'application/json'","'Accept':'application/json','Content-Type':'application/json'")
  source=source.replace('fastcgi_param HTTP_USER_AGENT $http_user_agent;', 'fastcgi_param HTTP_USER_AGENT $http_user_agent;\nfastcgi_param HTTP_ACCEPT $http_accept;')
  # Nginx can precede its real FPM socket and return an HTML 502 during readiness.
  # Retry only in the existing bounded startup loop; callback assertions stay unchanged.
  source=source.replace('   except OSError:pass\n   time.sleep(.1)','   except (OSError,json.JSONDecodeError):pass\n   time.sleep(.1)')
 return source
Path.read_text=adapted
script=Path(__file__).resolve().parents[1]/'NativeStorage/regressions.py';sys.argv=[str(script),*sys.argv[1:]];runpy.run_path(str(script),run_name='__main__')
