"""Independent checks of the new aggregate results and theoretical identities."""
from pathlib import Path
import itertools,hashlib,json
import numpy as np,pandas as pd
from src.priority import gains,choose,interval_gain
from scipy.stats import t
R=Path(__file__).resolve().parent;O=R/'results';m=json.loads((O/'priority_manifest.json').read_text());f=pd.read_csv(O/'priority_by_seed.csv.gz');s=pd.read_csv(O/'priority_summary.csv')
assert m['protocol_sha256']==hashlib.sha256((R/'docs/priority_protocol.md').read_bytes()).hexdigest()
keys=['risk','estimate','budget','lambda','policy'];assert len(f)==40320 and len(s)==1008 and f.groupby(keys).size().eq(40).all()
assert not f.duplicated(['seed']+keys).any();assert f.bypass.eq(0).all();assert (f.review_pct<=100*f.budget+1e-8).all();assert (f.expected_regret>=-1e-8).all();assert (f.point_gap<=f.point_bound+1e-8).all();assert f[f.policy=='Oracle gain'].expected_regret.abs().max()<1e-8
assert np.allclose(f.expected_regret, (f.expected_cost-f.groupby(['seed']+keys[:-1]).expected_cost.transform('min')).to_numpy())
# Aggregate results independently, validate exact saved contrasts.
a=f.groupby(keys).mean(numeric_only=True).drop(columns='seed').sort_index();b=s.set_index(keys).sort_index();assert np.allclose(a[b.columns],b,atol=1e-10)
for est,pa,pb in [('Noisy','Point gain','Triage'),('Optimistic + noisy','Interval gain','Point gain')]:
 g=f[(f.risk=='Noisy')&(f.estimate==est)&(f.budget==.2)&(f['lambda']==2)]
 for metric,v in m['primary'][pa+' minus '+pb].items():
  x=g.pivot(index='seed',columns='policy',values=metric);d=x[pa]-x[pb];h=t.ppf(.975,39)*d.std(ddof=1)/np.sqrt(40);assert np.allclose([d.mean(),d.mean()-h,d.mean()+h],v)
# Exhaustive selection enumeration independent of choose, 500 small random cases.
rng=np.random.default_rng(77201)
for _ in range(500):
 n=6;k=int(rng.integers(0,n+1));p=rng.random(n);w=rng.choice([1,3,9],n);u=rng.random(n);t0=rng.random(n);lam=float(rng.choice([.5,2,5]));m0=rng.random(n)<.5;tie=rng.random(n);uh=np.clip(u+rng.normal(0,.1,n),0,1);th=np.clip(t0+rng.normal(0,.1,n),0,1)
 # Expected-cost subtraction is independent of the closed form.
 base=np.where(m0,lam*(1-p),w*p);review=w*p*(1-u)+lam*(1-p)*(1-t0);gt=base-review
 assert np.allclose(gt,gains(p,w,u,t0,lam,m0));assert np.allclose(gains(p,w,u,t0,lam,np.ones(n,bool))-gains(p,w,u,t0,lam,np.zeros(n,bool)),lam*(1-p)-w*p)
 ghat=gains(p,w,uh,th,lam,m0);glo=interval_gain(p,w,uh,th,lam,m0)
 subsets=[np.array([i in a for i in range(n)]) for j in range(k+1) for a in itertools.combinations(range(n),j)]
 for g in [gt,ghat,glo]: assert np.isclose(g[choose(g,tie,k)].sum(),max(g[q].sum() for q in subsets))
 q=choose(ghat,tie,k);star=choose(gt,tie,k);gap=gt[star].sum()-gt[q].sum();err=np.abs(gt-ghat);assert gap<=err[q^star].sum()+1e-9<=2*k*err.max()+2e-9
 # lower bound independent enumeration of rectangle corners.
 corners=[]
 for uu,tt in itertools.product([np.clip(uh-.1,0,1),np.clip(uh+.1,0,1)],[np.clip(th-.1,0,1),np.clip(th+.1,0,1)]): corners.append(base-(w*p*(1-uu)+lam*(1-p)*(1-tt)))
 assert np.allclose(glo,np.min(corners,axis=0))
 eps=.00001;opt=lambda x:gains(x,w,u,t0,lam,np.zeros(n,bool));prot=lambda x:gains(x,w,u,t0,lam,np.ones(n,bool));assert np.all(opt(np.minimum(1,p+eps))>=opt(p)-1e-10) and np.all(prot(np.minimum(1,p+eps))<=prot(p)+1e-10)
print('PASS: 40,320 windows; 1,008 aggregate rows; both primary paired intervals; capacities; zero protected unapproved executions; oracle expected-cost regret; 5,760 recorded regret bounds; 500 exhaustive small-instance checks of selection, identity, monotonicity, uncertainty corners, and regret.')
