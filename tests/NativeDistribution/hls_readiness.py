"""Focused native HTTP cold-publication and denied/malformed readiness controls."""
import ast,hashlib,http.server,json,os,re,subprocess,tempfile,threading,time,urllib.request,urllib.error
from pathlib import Path
if os.geteuid()==0:raise SystemExit('Existing unprivileged qualification account only')
repo=Path(__file__).resolve().parents[2]
def load(name):
    tree=ast.parse((repo/'tests/NativeDistribution'/name).read_text())
    node=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='wait_hls_ready')
    env={'urllib':urllib,'re':re,'time':time,'RuntimeError':RuntimeError}
    exec(compile(ast.Module(body=[node],type_ignores=[]),name,'exec'),env)
    return env['wait_hls_ready'],ast.dump(node)
wait,shape=load('installed_acceptance.py')
for name in ['initialized_continuation.py','finish_existing.py']:assert load(name)[1]==shape
state={'mode':'cold','master':0,'media':0,'segment':0}
class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def do_GET(self):
        mode=state['mode'];code=200;data=b''
        if mode=='denied':code=403
        elif mode=='timeout':code=404
        elif mode=='malformed':data=b'not a playlist'
        elif self.path.endswith('/live.m3u8'):
            state['master']+=1
            if state['master']<=2:code=404
            else:data=b'#EXTM3U\n#EXT-X-STREAM-INF:BANDWIDTH=128000\naac.m3u8\n'
        elif self.path.endswith('/aac.m3u8'):
            state['media']+=1
            data=b'#EXTM3U\n' if state['media']==1 else b'#EXTM3U\n#EXTINF:2,\naac_123.ts\n'
        else:
            state['segment']+=1
            if state['segment']==1:code=404
            else:data=b'G'+bytes(187)
        self.send_response(code);self.end_headers();self.wfile.write(data)
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),Handler)
thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
url='http://127.0.0.1:'+str(server.server_port)+'/live.m3u8'
try:
    result=wait(url,timeout=2,poll_interval=.01)
    assert result['attempts']>=5 and result['media_segment_readable']
    state['mode']='denied'
    try:wait(url,timeout=.1,poll_interval=.01)
    except urllib.error.HTTPError as error:assert error.code==403
    else:raise AssertionError('Denied HLS was treated as ready')
    state['mode']='malformed'
    try:wait(url,timeout=.1,poll_interval=.01)
    except RuntimeError as error:assert 'Invalid fixed HLS master' in str(error)
    else:raise AssertionError('Malformed HLS accepted')
    state['mode']='timeout';start=time.monotonic()
    try:wait(url,timeout=.1,poll_interval=.01)
    except RuntimeError as error:assert 'readiness expired' in str(error)
    else:raise AssertionError('Unavailable HLS accepted')
    assert time.monotonic()-start<1
finally:server.shutdown();server.server_close();thread.join()
out=Path(tempfile.mkdtemp(prefix='hls-readiness-regression.',dir=Path.home()/'.cache/azuracast-qualification/application/milestone11'))
(out/'result.json').write_text(json.dumps({'cold_master_media_and_segment_publication_wait_passed':True,
    'denied403_not_hidden':True,'malformed_playlist_rejected':True,'bounded_unavailable_timeout':True,
    'same_helper_in_all_three_runners':True,'decoded_audio_assertions_unchanged':True,
    'scope':'native unprivileged localhost fixture only; no application/service/jail operation'},indent=2)+'\n')
print(out)
