"""Run at project root: python -m prototype.server. Local-only sandbox demo."""
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
import json
from .gate import Gateway
G=Gateway(2)
# Intentionally fake contents and identifiers.
for name,target,risk,ttl in [('send_message','Demo team',.08,4),('delete_note','N1',.75,4),('read_note','N2',.15,3),('create_draft','Demo draft',.2,5),('archive_note','N2',.38,4)]:
    G.submit(name,target,content='Synthetic workspace record',risk=risk,ttl=ttl)
class Handler(BaseHTTPRequestHandler):
 def send(self,status,obj):
    data=json.dumps(obj).encode()
    self.send_response(status);self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data)
 def do_GET(self):
    if self.path=='/':
        data=(Path(__file__).parent/'index.html').read_bytes()
        self.send_response(200);self.send_header('Content-Type','text/html; charset=utf-8');self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data)
    elif self.path=='/api/state':self.send(200,G.snapshot())
    else:self.send(404,{'error':'not found'})
 def do_POST(self):
    try:
        payload=json.loads(self.rfile.read(int(self.headers.get('Content-Length','0'))))
        if not isinstance(payload,dict):raise ValueError('JSON object required')
        if self.path=='/api/schedule':G.schedule(**payload)
        elif self.path=='/api/decide':G.decide(**payload)
        elif self.path=='/api/advance':G.advance(**payload)
        elif self.path=='/api/submit':G.submit(**payload)
        else:return self.send(404,{'error':'not found'})
        self.send(200,G.snapshot())
    except (ValueError,KeyError,TypeError) as exc:self.send(400,{'error':str(exc)})
if __name__=='__main__':
 print('Local simulated workspace: http://127.0.0.1:17881',flush=True)
 ThreadingHTTPServer(('127.0.0.1',17881),Handler).serve_forever()
