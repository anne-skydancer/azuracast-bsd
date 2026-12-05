"""Own loopback-only witnesses for the real external-HTTP transport control."""
import argparse,http.server,threading,subprocess,json,platform,os
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('php',type=Path);p.add_argument('vendor',type=Path);p.add_argument('output',type=Path);a=p.parse_args();assert platform.system()=='FreeBSD' and os.getuid()!=0
seen=[]
class Handler(http.server.BaseHTTPRequestHandler):
 def do_GET(self):
  seen.append(self.path);self.send_response(302 if self.path=='/redirect' else 200)
  if self.path=='/redirect':self.send_header('Location','/secret')
  self.end_headers();self.wfile.write(b'private transport witness')
 def log_message(self,*args):pass
with http.server.ThreadingHTTPServer(('127.0.0.1',0),Handler) as server:
 thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
 try:r=subprocess.run([a.php,Path(__file__).with_name('external.php'),a.vendor,a.output,'http://127.0.0.1:'+str(server.server_port)],check=True)
 finally:server.shutdown();thread.join()
assert seen==['/ok','/redirect'],seen
(a.output.parent/'external-witness.json').write_text(json.dumps({'requests':seen,'unauthorized_requests':0,'redirect_target_requests':0},indent=2)+'\n');print('PASS actual witness: no denied destination or redirect-target request')
