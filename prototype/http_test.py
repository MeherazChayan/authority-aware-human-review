from pathlib import Path
import json,sys,time,subprocess,urllib.request,urllib.error
R=Path(__file__).resolve().parents[1]
p=subprocess.Popen([sys.executable,'-m','prototype.server'],cwd=R,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
op=urllib.request.build_opener(urllib.request.ProxyHandler({}))
def request(path,data=None):
 req=urllib.request.Request('http://127.0.0.1:17881'+path,data=None if data is None else json.dumps(data).encode(),headers={'Content-Type':'application/json'})
 try:
  with op.open(req,timeout=3) as res:return res.status,res.read()
 except urllib.error.HTTPError as exc:return exc.code,exc.read()
try:
 time.sleep(.6)
 status,body=request('/');assert status==200 and b'Agent oversight workspace' in body and b'/api/schedule' in body
 status,body=request('/api/state');x=json.loads(body);assert status==200 and len(x['queue'])==5
 status,body=request('/api/schedule',{'policy':'Rolling'});x=json.loads(body);assert status==200
 active=[e for e in x['queue'] if e['state']=='in_review'];assert 1<=len(active)<=2
 a=active[0];d=dict(id=a['id'],token='invalid',digest=a['digest'],decision='approve');assert request('/api/decide',d)[0]==400
 d['token']=a['review_token'];status,body=request('/api/decide',d);assert status==200 and any(e['id']==a['id'] for e in json.loads(body)['actions'])
 assert request('/api/decide',d)[0]==400
 if len(active)>1:
  a=active[1];d=dict(id=a['id'],token=a['review_token'],digest=a['digest'],decision='reject')
  status,body=request('/api/decide',d);assert status==200 and any(e['id']==a['id'] and e['state']=='vetoed' for e in json.loads(body)['queue'])
 status,body=request('/api/advance',{'ticks':6});assert status==200
 x=json.loads(body);assert not any(e['state'] in ('pending','in_review') for e in x['queue'])
 print('PASS: HTTP interface served; state, allocation, invalid token, approval, execution, replay rejection, rejection and expiry verified.')
finally:
 p.terminate();p.wait()
