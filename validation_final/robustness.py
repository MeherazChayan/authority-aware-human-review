import numpy as np,csv,json
from pathlib import Path
from scipy.special import expit,logit
from scipy.stats import t
out=Path(__file__).parent;rng=np.random.default_rng(27012)
R=[]
for rep in range(40):
 n=200;p=rng.beta(1.5,6,n);m=rng.random(n)<.5;w=np.where(m,9,rng.choice([1,3],n));s0=expit(logit(p)+rng.normal(0,.65,n));random_order=rng.permutation(n)
 for score_mode,s in [('noisy',s0),('reversed',1-s0)]:
  for fatigue in (0,.5):
   for cap in (.1,.25,.5,.75):
    k=int(cap*n);g=np.where(m,2*(1-s)*.9-w*s*.2,w*s*.8-2*(1-s)*.1)
    orders={'Random':random_order,'Bounded':np.lexsort((-w*s,~m)),'Release-aware':np.lexsort((np.where(m,s,-w*s),~m)),'Point gain':np.argsort(-g),'Risk only':np.argsort(-w*s)}
    for method,order in orders.items():
     ids=order[:k];ids=ids[g[ids]>0] if method=='Point gain' else ids
     q=np.zeros(n,dtype=bool);q[ids]=True;t0=max(0,.9-fatigue*q.mean());u0=max(0,.8-fatigue*q.mean())
     L=100*np.mean(w*p*np.where(q,1-u0,~m));C=100*np.sum((1-p)*np.where(q,t0,~m))/np.sum(1-p)
     J=L+100*np.mean(2*(1-p)*(1-np.where(q,t0,~m)))
     R.append(dict(seed=rep,score=score_mode,fatigue=fatigue,capacity=cap,policy=method,reviews=len(ids),expected_loss=L,expected_safe_completion=C,cost=J))
assert len(R)==3200
with (out/'robustness_raw.csv').open('w') as f:
 w=csv.DictWriter(f,fieldnames=list(R[0]));w.writeheader();w.writerows(R)
summary=[]
for sc in ['noisy','reversed']:
 for f in (0,.5):
  for c in (.1,.25,.5,.75):
   for method in orders:
    rs=[r for r in R if (r['score'],r['fatigue'],r['capacity'],r['policy'])==(sc,f,c,method)]
    b=[r for r in R if (r['score'],r['fatigue'],r['capacity'],r['policy'])==(sc,f,c,'Bounded')]
    x=np.array([v['cost']-z['cost'] for v,z in zip(rs,b)]);assert len(x)==40
    sem=x.std(ddof=1)/np.sqrt(40);h=t.ppf(.975,39)*sem
    summary.append(dict(score=sc,fatigue=f,capacity=c,policy=method,expected_loss=np.mean([r['expected_loss'] for r in rs]),expected_safe_completion=np.mean([r['expected_safe_completion'] for r in rs]),cost=np.mean([r['cost'] for r in rs]),paired_cost_diff=x.mean(),ci_lo=x.mean()-h,ci_hi=x.mean()+h))
with (out/'robustness_summary.csv').open('w') as f:
 w=csv.DictWriter(f,fieldnames=list(summary[0]));w.writeheader();w.writerows(summary)
print([r for r in summary if r['score']=='noisy' and r['fatigue']==.5 and r['capacity']==.25])
