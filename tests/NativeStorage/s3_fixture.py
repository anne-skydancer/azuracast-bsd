"""Controlled loopback S3 protocol fixture, not a production S3/Dropbox/SFTP service qualification."""
import http.server,threading,urllib.parse,json,email.utils,time
from pathlib import Path
class Server:
 def __init__(self,run,source):
  owner=self;self.run=run;self.source=source;self.events=[]
  class Handler(http.server.BaseHTTPRequestHandler):
   def do_HEAD(self):self.respond(True)
   def do_GET(self):self.respond(False)
   def respond(self,head):
    uri=urllib.parse.urlsplit(self.path);query=urllib.parse.parse_qs(uri.query);mode=(run/'s3-fault-mode.txt').read_text() if (run/'s3-fault-mode.txt').exists() else 'normal';record={'method':self.command,'path':uri.path,'query':query,'mode':mode,'time':time.time()};owner.events.append(record)
    if query.get('list-type')==['2']:
     body=b'<?xml version="1.0"?><ListBucketResult xmlns="http://s3.amazonaws.com/doc/2006-03-01/"><Name>fixture</Name><Prefix/><MaxKeys>1</MaxKeys><KeyCount>0</KeyCount><IsTruncated>false</IsTruncated></ListBucketResult>';self.send_response(200);self.send_header('Content-Length',str(len(body)));self.end_headers();self.wfile.write(body);return
    if urllib.parse.unquote(uri.path)!='/fixture/input/remote.wav':self.send_response(404);self.end_headers();return
    raw=source.read_bytes();self.send_response(200);self.send_header('Content-Type','audio/wav');self.send_header('Content-Length',str(len(raw)));self.send_header('Last-Modified',email.utils.formatdate(source.stat().st_mtime,usegmt=True));self.send_header('ETag','"fixture-only"');self.end_headers()
    if not head:
     self.wfile.write(raw[:len(raw)//2] if mode=='short' else raw);self.wfile.flush()
     if mode=='short':self.close_connection=True
   def log_message(self,*args):pass
  self.server=http.server.ThreadingHTTPServer(('127.0.0.1',0),Handler);self.thread=threading.Thread(target=self.server.serve_forever,daemon=True)
 def __enter__(self):self.thread.start();return self
 def __exit__(self,*args):self.server.shutdown();self.server.server_close();self.thread.join();(self.run/'s3-wire-events.json').write_text(json.dumps(self.events,indent=2)+'\n')
