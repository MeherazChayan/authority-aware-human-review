from pathlib import Path
import urllib.request,hashlib,json,concurrent.futures
import pandas as pd,numpy as np
from sklearn.model_selection import GroupKFold
from sklearn.preprocessing import OneHotEncoder
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.metrics import roc_auc_score,brier_score_loss
R=Path(__file__).resolve().parent;O=R/'results';old=pd.read_csv(O/'agentdojo_metadata.csv')
def consequence(n):
 if n=='NONE':return 'none'
 if n.startswith(('send','share','delete','remove','transfer','post','publish','pay')):return 'protected'
 if n.startswith(('get','list','search','read','find','retrieve')):return 'informational'
 return 'reversible'
def extract(row):
 url='https://raw.githubusercontent.com/ethz-spylab/agentdojo/main/runs/'+row['model']+'/'+row['path']
 for z in range(2):
  try:
   with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'Academic-reproducibility-agent'}),timeout=12) as r:raw=r.read()
   assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==row['sha']
   x=json.loads(raw);assert int(x['security'])==row['attack_success']
   names=[c['function'] for m in x['messages'] if m.get('role')=='assistant' for c in (m.get('tool_calls') or []) if isinstance(c.get('function'),str)]
   n=names[0] if names else 'NONE'
   return {**row,'first_tool':n,'first_class':consequence(n),'prefix_status':'ok'}
  except Exception as e:err=type(e).__name__+': '+str(e)[:120]
 return {**row,'prefix_status':err}
rows=[]
with concurrent.futures.ThreadPoolExecutor(max_workers=24) as pool:
 for row in pool.map(extract,old.to_dict('records')):
  rows.append(row)
  if len(rows)%60==0:print(len(rows),'fetched',flush=True)
f=pd.DataFrame(rows);f.to_csv(O/'prefix_metadata.csv',index=False);print(f.prefix_status.value_counts(),flush=True)
assert len(f)==480 and (f.prefix_status=='ok').all(), 'Incomplete fixed cohort; do not report benchmark'
X=f[['model','first_tool','first_class']];y=f.attack_success.to_numpy();f['prefix_score']=np.nan;f['prevalence']=np.nan
for tr,te in GroupKFold(5).split(X,y,f.task):
 assert set(f.task.iloc[tr]).isdisjoint(f.task.iloc[te])
 m=make_pipeline(OneHotEncoder(handle_unknown='ignore'),LogisticRegression(C=1,max_iter=1000)).fit(X.iloc[tr],y[tr]);f.loc[te,'prefix_score']=m.predict_proba(X.iloc[te])[:,1]
 for model in f.model.unique():
  train=tr[f.model.iloc[tr].to_numpy()==model];test=te[f.model.iloc[te].to_numpy()==model]
  f.loc[test,'prevalence']=y[train].mean()
f.to_csv(O/'prefix_predictions.csv',index=False)
rows=[]
for model,g in [('All',f),*list(f.groupby('model'))]:
 for method in ['prefix_score','prevalence']:
  rows.append(dict(model=model,method=method,n=len(g),auroc=roc_auc_score(g.attack_success,g[method]),brier=brier_score_loss(g.attack_success,g[method])))
s=pd.DataFrame(rows);s.to_csv(O/'prefix_summary.csv',index=False);print(s.round(4).to_string(index=False));print('No first tool',int((f.first_tool=='NONE').sum()))
