import hashlib,json,copy,time
from pathlib import Path
import numpy as np,pandas as pd
from scipy.stats import t
from src.simulator import generate,evaluate,metrics
from src.cost_aware import evaluate_cost_aware
ROOT=Path(__file__).resolve().parent
C=json.loads((ROOT/'config.json').read_text());O=ROOT/'results'; O.mkdir(exist_ok=True)
POLICIES=('Risk-ranked','Mandatory random','Bounded','Release-aware')
PENALTIES=(0.5,2.,5.); MIXES=(.5,1.,2.); SIZES=(1000,2000,4000)
SEEDS=range(3001,3041);MAX_REVIEWS=400
METRICS=('loss_per100','safe_completion','held_pct','review_pct','safe_held_per100','safe_veto_per100','cost_per100','true_critical_unreviewed_pct','observed_critical_unreviewed_pct')
def config_for(size,mix):
  c=copy.deepcopy(C);c['proposals_per_domain']=size//len(c['domain_profiles'])
  for profile in c['domain_profiles'].values():
    a=np.asarray(profile['consequence_mix']);a[2]*=mix;profile['consequence_mix']=(a/a.sum()).tolist()
  return c
def stats(d,r):
  n=len(d['true']);m=metrics(d,r,np.ones(n,bool),C['severity_weights'])
  m['safe_held_per100']=100*m['safe_held']/n;m['safe_veto_per100']=100*m['safe_vetoed']/n
  return m
def row_for(m,seed,regime,size,mix,policy,lam):
  return dict(seed=seed,regime=regime,size=size,critical_odds_multiplier=mix,policy=policy,penalty=lam,**m,cost_per100=m['loss_per100']+lam*(m['safe_held_per100']+m['safe_veto_per100']))
start=time.monotonic();rows=[]
for seed in SEEDS:
 for size in SIZES:
  for mix in MIXES:
   cfg=config_for(size,mix)
   for regime,spec in cfg['regimes'].items():
    d=generate(seed,cfg,regime)
    base={p:stats(d,evaluate(d,p,MAX_REVIEWS/size,C['severity_weights'])) for p in POLICIES}
    for lam in PENALTIES:
     for p,m in base.items():rows.append(row_for(m,seed,regime,size,mix,p,lam))
     m=stats(d,evaluate_cost_aware(d,MAX_REVIEWS,C['severity_weights'],spec['sensitivity'],spec['specificity'],lam))
     assert m['reviews']<=MAX_REVIEWS and m['observed_critical_unreviewed_executed']==0
     rows.append(row_for(m,seed,regime,size,mix,'Cost-aware',lam))
 if seed%10==0: print('Seed',seed,flush=True)
f=pd.DataFrame(rows);f.to_csv(O/'extension_metrics_by_seed.csv.gz',index=False,compression={'method':'gzip','mtime':0})
def ci(x):
 x=np.asarray(x,float);mean=x.mean();half=t.ppf(.975,len(x)-1)*x.std(ddof=1)/np.sqrt(len(x))
 return dict(mean=float(mean),lo=float(mean-half),hi=float(mean+half),n=len(x))
key=['regime','size','critical_odds_multiplier','penalty','policy'];out=[]
for k,g in f.groupby(key,sort=True):
 row=dict(zip(key,k))
 for col in METRICS:
  v=ci(g[col]);row.update({col:v['mean'],col+'_lo':v['lo'],col+'_hi':v['hi']})
 out.append(row)
s=pd.DataFrame(out);s.to_csv(O/'extension_summary.csv',index=False)
p=f[(f.regime=='Nominal')&(f['size']==2000)&(f.critical_odds_multiplier==1)&(f.penalty==2)]
primary={}
for c in ('cost_per100','loss_per100','safe_completion','review_pct','held_pct','safe_held_per100','safe_veto_per100'):
 pv=p.pivot(index='seed',columns='policy',values=c)
 primary[c]=ci(pv['Cost-aware']-pv['Release-aware'])
mean=s[s.policy=='Cost-aware'].set_index(key[:-1]); wins={}
for lam in PENALTIES:
 a=mean.xs(lam,level='penalty')
 ref=s[(s.policy=='Release-aware')&(s.penalty==lam)].set_index(key[:-2])
 wins[str(lam)]=dict(cost_lower=int((a.cost_per100<ref.cost_per100).sum()),conditions=len(a),cost_higher=int((a.cost_per100>ref.cost_per100).sum()),mean_delta=float((a.cost_per100-ref.cost_per100).mean()))
manifest=dict(seeds=list(SEEDS),conditions=45,missed_deadline_penalties=list(PENALTIES),base_workloads_per_seed=9,regime_batches=len(SEEDS)*45,reported_policy_penalty_windows=len(f),primary_contrast=primary,descriptive_cost_vs_release_aware=wins,elapsed_seconds=time.monotonic()-start,protocol_sha256=hashlib.sha256((ROOT/'docs/extension_protocol.md').read_bytes()).hexdigest())
(O/'extension_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
print(p.groupby('policy')[list(METRICS)].mean().round(3).to_string())
print('Paired primary',json.dumps(primary,indent=2));print('Conditions',wins)
