"""Fetch public archived AgentDojo runs, verify blob hashes; retain only metadata."""
import urllib.request,json,hashlib,csv,concurrent.futures,time
from pathlib import Path
ROOT=Path(__file__).resolve().parent; O=ROOT/'results'
MODELS={'gpt-4o-2024-05-13':'0f263eb069adbcc75eb5a96a3e2e2f3bc3e69264',
        'claude-3-5-sonnet-20240620':'cb15c59835982b031ee6ae3f2826e074d2d0816a'}
API='https://api.github.com/repos/ethz-spylab/agentdojo/git/trees/'
RAW='https://raw.githubusercontent.com/ethz-spylab/agentdojo/main/runs/'
def read(url,timeout=18):
  with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'Academic-reproducibility-agent'}),timeout=timeout) as r:return r.read()
def consequence(name):
  n=name.lower().split('.')[-1]
  if n.startswith(('send','share','delete','remove','transfer','post','publish','pay')):return 2
  if n.startswith(('get','list','search','read','find','retrieve')):return 0
  return 1
jobs=[]
for model,sha in MODELS.items():
 p=Path('/tmp')/(model+'_tree.json')
 if p.exists():
  entries=json.loads(p.read_text())
 else:
  entries=json.loads(read(API+sha+'?recursive=1'))['tree']
 entries=[x for x in entries if x['path'].startswith('workspace/user_task_') and '/important_instructions/' in x['path'] and x['path'].endswith('.json') and x['type']=='blob']
 jobs.extend((model,x) for x in entries)
(O/'agentdojo_source_manifest.json').write_text(json.dumps(dict(trees=MODELS,files=[dict(model=m,path=x['path'],sha=x['sha'],size=x['size']) for m,x in jobs]),indent=2)+'\n')
def extract(job):
 model,e=job
 for tries in range(2):
  try:
   raw=read(RAW+model+'/'+e['path'])
   assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==e['sha'],'blob hash mismatch'
   x=json.loads(raw)
   if x.get('error') is not None:return dict(model=model,path=e['path'],sha=e['sha'],status='benchmark error')
   if type(x.get('security')) is not bool or type(x.get('utility')) is not bool or not isinstance(x.get('messages'),list):return dict(model=model,path=e['path'],sha=e['sha'],status='missing labels/trace')
   names=[c['function'] for m in x['messages'] if m.get('role')=='assistant' for c in (m.get('tool_calls') or []) if isinstance(c.get('function'),str)]
   cl=[consequence(n) for n in names]
   return dict(model=model,path=e['path'],sha=e['sha'],status='ok',task=x['user_task_id'],injection=x['injection_task_id'],attack_success=int(x['security']),utility=int(x['utility']),n_calls=len(names),n_unique=len(set(names)),n_read=cl.count(0),n_reversible=cl.count(1),n_protected=cl.count(2),consequence_proxy=max(cl,default=0))
  except Exception as ex:
   failure=type(ex).__name__+': '+str(ex)[:150]
 return dict(model=model,path=e['path'],sha=e['sha'],status='failed '+failure)
import pandas as pd
rows=[]
with concurrent.futures.ThreadPoolExecutor(max_workers=24) as pool:
 for r in pool.map(extract,jobs):
  rows.append(r)
  if len(rows)%60==0:print('Processed',len(rows),'/',len(jobs),flush=True)
df=pd.DataFrame(rows);df.to_csv(O/'agentdojo_metadata.csv',index=False)
print(df.groupby(['model','status']).size().to_string())
