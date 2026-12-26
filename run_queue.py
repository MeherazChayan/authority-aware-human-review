from pathlib import Path
import json,hashlib,time
import numpy as np,pandas as pd
from scipy.stats import t
from src.queue_model import scenario,simulate,POLICIES
R=Path(__file__).parent;O=R/'results';cfg=json.loads((R/'config.json').read_text())
start=time.monotonic()
rows=[]
for seed in range(7001,7041):
 for regime,spec in cfg['regimes'].items():
  for profile in ['Steady','Burst']:
   d=scenario(seed,cfg,regime,profile)
   for cap in [1,2,4]:
    res=[]
    for policy in POLICIES:
     m,_=simulate(d,policy,cap,spec['sensitivity'],spec['specificity'])
     res.append(dict(seed=seed,regime=regime,arrival_profile=profile,reviewers=cap,policy=policy,**m))
    oracle=res[-1]['estimated_cost']
    for r in res:
     # Same gate for comparison of expected costs.
     if r['policy'] not in ('Risk-ranked','No-gate'):
      r['estimated_gap']=r['estimated_cost']-oracle
      assert r['estimated_gap']>=-1e-7,(r,oracle)
     else:r['estimated_gap']=float('nan')
     assert r['observed_protected_bypass']==0
    rows.extend(res)
 if seed%5==0:print('Seed',seed,'rows',len(rows),'seconds',round(time.monotonic()-start,1),flush=True)
f=pd.DataFrame(rows)
f.to_csv(O/'queue_by_seed.csv.gz',index=False,compression={'method':'gzip','mtime':0})
key=['regime','arrival_profile','reviewers','policy']
s=f.groupby(key,as_index=False).mean(numeric_only=True).drop(columns='seed')
s.to_csv(O/'queue_summary.csv',index=False)
prim=f[(f.regime=='Nominal')&(f.arrival_profile=='Burst')&(f.reviewers==2)]
cols=['cost_per100','estimated_cost','estimated_gap','loss_per100','safe_completion','wait_safe','review_pct','held_pct']
def ci(d):
 d=np.asarray(d);m=d.mean();h=t.ppf(.975,len(d)-1)*d.std(ddof=1)/np.sqrt(len(d))
 return dict(mean=float(m),lo=float(m-h),hi=float(m+h),n=len(d))
contrasts={}
for other in ['Value-greedy','Release-aware','Bounded','EDF','No-delay objective','Offline matching']:
 contrasts[other]={}
 for c in cols:
  g=prim.pivot(index='seed',columns='policy',values=c)
  contrasts[other][c]=ci(g['Rolling']-g[other])
manifest=dict(seeds=list(range(7001,7041)),scenarios=1200,policies=len(POLICIES),rows=len(f),proposals_per_scenario=240,policy_proposal_evaluations=int(f.n.sum()),primary_contrast=contrasts,elapsed_seconds=time.monotonic()-start,protocol_sha256=hashlib.sha256((R/'docs/queue_protocol.md').read_bytes()).hexdigest())
(O/'queue_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
print(prim.groupby('policy')[cols].mean().round(4).to_string()); print(json.dumps(contrasts['Value-greedy'],indent=2))
