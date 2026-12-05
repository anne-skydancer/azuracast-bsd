"""Private S3-compatible wire fixture serving only one disposable station media tree."""
import http.server,threading,urllib.parse,email.utils,json,re
from pathlib import Path
class LibraryServer:
 def __init__(self,cache):
  owner=self;self.media=None;self.events=[];self.mode=cache/'library-fault-mode.txt';self.mode.write_text('normal')
  class Handler(http.server.BaseHTTPRequestHandler):
   def do_HEAD(self):self.respond(True)
   def do_GET(self):self.respond(False)
   def respond(self,head):
    raw=urllib.parse.unquote(urllib.parse.urlsplit(self.path).path);mode=owner.mode.read_text();record={'method':self.command,'path':raw,'mode':mode};owner.events.append(record)
    if not raw.startswith('/fixture/'):self.send_response(404);self.end_headers();return
    path=Path('/'+raw[len('/fixture/'):]).resolve();pattern=r'^/home/anne/\.cache/azuracast-qualification/application/milestone6/profile/lifecycle-runs/lifecycle-[^/]+/stations/a/media/'
    if not re.match(pattern,str(path)) or not path.is_file():self.send_response(404);self.end_headers();return
    if owner.media is None:owner.media=path.parent
    if path.parent!=owner.media:self.send_response(403);self.end_headers();return
    if mode=='unavailable':self.send_response(503);self.end_headers();return
    data=path.read_bytes();self.send_response(200);self.send_header('Content-Length',str(len(data)));self.send_header('Content-Type','audio/wav');self.send_header('Last-Modified',email.utils.formatdate(path.stat().st_mtime,usegmt=True));self.send_header('ETag','"fixture-only"');self.end_headers()
    if not head:
     try:self.wfile.write(data[:len(data)//2] if mode=='short' else data);self.wfile.flush()
     except OSError:pass
     if mode=='short':self.close_connection=True
   def log_message(self,*args):pass
  self.server=http.server.ThreadingHTTPServer(('127.0.0.1',0),Handler);self.thread=threading.Thread(target=self.server.serve_forever,daemon=True)
 def start(self):self.thread.start()
 def close(self):
  self.server.shutdown();self.server.server_close();self.thread.join()
  if self.media is not None:(self.media.parents[2]/'library-wire-events.json').write_text(json.dumps(self.events,indent=2)+'\n')
