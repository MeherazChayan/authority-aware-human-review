"""Reanalyse initial seeds; distinguish score-ranked review from predictive entropy."""
from pathlib import Path
import json,numpy as np,pandas as pd
from src.simulator import generate,evaluate,enforce,metrics
R=Path(__file__).parent;cfg=json.loads((R/'config.json').read_text());rows=[]
for seed in range(1001,1041):
 for regime in cfg['regimes']:
  x=generate(seed,cfg,regime);n=len(x['score'])
  for b in [.1,.2,.4,.6]:
   p=x['score'];ent=-(p*np.log(np.clip(p,1e-15,1))+(1-p)*np.log(np.clip(1-p,1e-15,1)))
   idx=np.lexsort((x['tie'],ent))[::-1][:int(np.floor(b*n+1e-9))]
   review=np.zeros(n,bool);review[idx]=True;mandatory=np.zeros(n,bool)
   approval=np.where(review,x['proxy_approve'].astype(int),-1)
   execute,veto,hold=enforce(review,mandatory,approval)
   res=dict(review=review,mandatory=mandatory,execute=execute,veto=veto,hold=hold)
   for policy,r in [('Entropy',res),('Uncertainty (score-ranked)',evaluate(x,'Uncertainty',b,[1,3,9])),('Risk-ranked',evaluate(x,'Risk-ranked',b,[1,3,9]))]:
    m=metrics(x,r,np.ones(n,bool),[1,3,9]);rows.append(dict(seed=seed,regime=regime,budget=b,policy=policy,**m))
f=pd.DataFrame(rows)
f.to_csv(R/'results/entropy_baseline_by_seed.csv.gz',index=False,compression={'method':'gzip','mtime':0})
g=f.groupby(['regime','budget','policy'],as_index=False).mean(numeric_only=True).drop(columns='seed');g.to_csv(R/'results/entropy_baseline_summary.csv',index=False)
print(g[(g.regime=='Nominal')&(g.budget==.2)][['policy','loss_per100','unsafe_per100','safe_completion']].round(3).to_string(index=False))
