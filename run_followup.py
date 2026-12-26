import json, time, hashlib
from pathlib import Path
import numpy as np,pandas as pd
from scipy.stats import t
from src.simulator import *
ROOT=Path(__file__).resolve().parent; O=ROOT/'results'; C=json.loads((ROOT/'config.json').read_text())
rows=[]; raw=[];start=time.monotonic()
for seed in range(2001,2041):
    for regime in C['regimes']:
        d=generate(seed,C,regime);n=len(d['true']);f=pd.DataFrame(d);f.insert(0,'proposal_id',np.arange(n));f.insert(0,'regime',regime);f.insert(0,'seed',seed);raw.append(f)
        for budget in C['budgets']:
            for policy in FOLLOWUP:
                r=evaluate(d,policy,budget,C['severity_weights'])
                m=metrics(d,r,np.ones(n,bool),C['severity_weights'])
                rows.append(dict(seed=seed,regime=regime,policy=policy,budget=budget,domain='All',**m))
        if seed==2001: print('Follow-up regime:',regime,flush=True)
    if seed%10==0:print('Follow-up through seed',seed,flush=True)
f=pd.DataFrame(rows);f.to_csv(O/'followup_metrics_by_seed.csv.gz',index=False,compression={'method':'gzip','mtime':0});pd.concat(raw,ignore_index=True).to_csv(O/'followup_synthetic_proposals.csv.gz',index=False,compression={'method':'gzip','mtime':0},float_format='%.10g')
cols=['loss_per100','unsafe_per100','safe_completion','held_pct','veto_pct','review_pct','true_critical_unreviewed_pct','observed_critical_unreviewed_pct']
out=[]
for (regime,p,b),g in f.groupby(['regime','policy','budget'],sort=False):
    r=dict(regime=regime,policy=p,budget=b,seeds=len(g))
    for col in cols:
        x=g[col].to_numpy();m=x.mean();h=t.ppf(.975,len(x)-1)*x.std(ddof=1)/np.sqrt(len(x))
        r.update({col:m,col+'_lo':m-h,col+'_hi':m+h})
    out.append(r)
s=pd.DataFrame(out);s.to_csv(O/'followup_summary.csv',index=False)
contrasts={}
for col in ['loss_per100','safe_completion']:
    x=f[(f.regime=='Nominal')&(f.budget==.2)].pivot(index='seed',columns='policy',values=col)
    dif=x['Release-aware']-x['Bounded']; h=t.ppf(.975,len(dif)-1)*dif.std(ddof=1)/np.sqrt(len(dif));contrasts[col]=dict(mean=float(dif.mean()),lo=float(dif.mean()-h),hi=float(dif.mean()+h),n=len(dif))
assert f[f.policy.isin(['Bounded','Mandatory random','Release-aware'])].observed_critical_unreviewed_executed.sum()==0
assert ((f.safe_executed+f.unsafe_executed+f.vetoed+f.held)==f.n).all()
(O/'followup_manifest.json').write_text(json.dumps(dict(seed_start=2001,seed_count=40,base_proposals=80000,regime_proposal_rows=400000,policy_batches=len(f),policy_proposal_decisions=int(f.n.sum()),contrast=contrasts,elapsed_seconds=round(time.monotonic()-start,3)),indent=2)+'\n')
print(s[(s.regime=='Nominal')&(s.budget==.2)][['policy','loss_per100','safe_completion','held_pct','unsafe_per100']].to_string(index=False));print(contrasts)
