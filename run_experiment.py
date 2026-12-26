"""Reproduce every generated dataset and policy outcome used in the chapter."""
import json,platform,sys,hashlib,time
from pathlib import Path
import numpy as np,pandas as pd,scipy
from scipy.stats import t
from src.simulator import *
ROOT=Path(__file__).resolve().parent
C=json.loads((ROOT/'config.json').read_text());W=C['severity_weights'];O=ROOT/'results';O.mkdir(exist_ok=True)
rows=[];raw=[];trace=[]
started=time.monotonic()
for seed in range(C['seed_start'],C['seed_start']+C['seed_count']):
    for regime in C['regimes']:
        d=generate(seed,C,regime); n=len(d['true'])
        frame=pd.DataFrame(d);frame.insert(0,'proposal_id',np.arange(n));frame.insert(0,'seed',seed);frame.insert(1,'regime',regime)
        raw.append(frame)
        subsets={'All':np.ones(n,dtype=bool),**{k:d['domain']==k for k in C['domain_profiles']}}
        runs=[(p,b) for b in C['budgets'] for p in SELECTIVE]+[('Autonomous',0.),('Universal review',1.)]
        for policy,budget in runs:
            r=evaluate(d,policy,budget,W)
            for domain,mask in subsets.items():
                rows.append(dict(seed=seed,regime=regime,policy=policy,budget=budget,domain=domain,**metrics(d,r,mask,W)))
            if seed==C['seed_start'] and regime=='Nominal' and (budget==C['primary_budget'] or policy in REFERENCES):
                f=frame[['seed','regime','proposal_id','domain','true','observed','score','unsafe']].copy()
                f['policy']=policy;f['budget']=budget
                for k,v in r.items():f[k]=v
                trace.append(f)
        if seed==C['seed_start']:print('Checked regime:',regime,flush=True)
    if seed%10==0: print('Completed seeds through',seed,flush=True)
data=pd.concat(raw,ignore_index=True); stats=pd.DataFrame(rows)
data.to_csv(O/'synthetic_proposals.csv.gz',index=False,compression={'method':'gzip','mtime':0},float_format='%.10g')
pd.concat(trace,ignore_index=True).to_csv(O/'example_decision_trace.csv.gz',index=False,compression={'method':'gzip','mtime':0},float_format='%.10g')
stats.to_csv(O/'metrics_by_seed.csv.gz',index=False,compression={'method':'gzip','mtime':0})
measures=['loss_per100','unsafe_per100','safe_completion','safe_per100','review_pct','held_pct','veto_pct','true_critical_unreviewed_pct','observed_critical_unreviewed_pct','loss_alt_mild_per100','loss_alt_steep_per100']
summary=[]
for (regime,p,b,d),g in stats.groupby(['regime','policy','budget','domain'],sort=False):
    row=dict(regime=regime,policy=p,budget=b,domain=d,seeds=len(g))
    for col in measures:
        x=g[col].dropna().to_numpy();m=x.mean();h=t.ppf(.975,len(x)-1)*x.std(ddof=1)/np.sqrt(len(x))
        row.update({col:m,col+'_lo':m-h,col+'_hi':m+h})
    summary.append(row)
summ=pd.DataFrame(summary);summ.to_csv(O/'summary.csv',index=False)
# Primary contrast and descriptive additional contrasts as paired differences per seed
s=stats[(stats.regime=='Nominal')&(stats.domain=='All')&(stats.budget==C['primary_budget'])]
x=s.pivot(index='seed',columns='policy',values='loss_per100'); diff=x['Bounded']-x['Risk-ranked']
h=t.ppf(.975,len(diff)-1)*diff.std(ddof=1)/np.sqrt(len(diff)); contrasts={'mean':float(diff.mean()),'lo':float(diff.mean()-h),'hi':float(diff.mean()+h),'n':len(diff),'contrast':'Bounded minus Risk-ranked, nominal at 20% capacity, loss per 100'}
(O/'primary_contrast.json').write_text(json.dumps(contrasts,indent=2)+'\n')
# Guard checks across all experiment summaries, not only exemplar trace
critical=stats[stats.policy.isin(['Bounded','Mandatory random'])]
assert critical.observed_critical_unreviewed_executed.sum()==0
allstats=stats[stats.domain=='All']
assert ((allstats.safe_executed+allstats.unsafe_executed+allstats.vetoed+allstats.held)==allstats.n).all()
assert (allstats[allstats.policy.isin(SELECTIVE)].reviews == (allstats[allstats.policy.isin(SELECTIVE)].budget*allstats[allstats.policy.isin(SELECTIVE)].n).round()).all()
run=dict(seeds=C['seed_count'],base_proposals=int(len(data)//len(C['regimes'])),regime_proposal_rows=len(data),policy_batches=len(allstats),policy_proposal_decisions=int(allstats.n.sum()),observed_critical_unreviewed_executed_mandatory=int(critical.observed_critical_unreviewed_executed.sum()),python=platform.python_version(),numpy=np.__version__,pandas=pd.__version__,scipy=scipy.__version__,config_sha256=hashlib.sha256((ROOT/'config.json').read_bytes()).hexdigest(),elapsed_seconds=round(time.monotonic()-started,3))
(O/'run_manifest.json').write_text(json.dumps(run,indent=2)+'\n')
print(json.dumps(run,indent=2));print(contrasts)
print(summ[(summ.regime=='Nominal')&(summ.domain=='All')&((summ.budget==.2)|summ.policy.isin(REFERENCES))][['policy','loss_per100','unsafe_per100','safe_completion','held_pct','review_pct','veto_pct','true_critical_unreviewed_pct']].to_string(index=False))
