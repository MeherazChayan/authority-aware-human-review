"""Independent algebra/oracle checks, and descriptive re-analysis of frozen traces."""
import itertools as it,json,csv
from pathlib import Path
import numpy as np
from scipy.stats import binomtest
ROOT=Path(__file__).resolve().parents[1]; OUT=Path(__file__).resolve().parent
rng=np.random.default_rng(27122026)
def subsets(n,k):
 return np.array([[(i in s)*1 for i in range(n)] for j in range(k+1) for s in it.combinations(range(n),j)])
def top(x,k):
 q=np.zeros(len(x)); ix=np.argsort(-x)[:k];q[ix[x[ix]>0]]=1;return q
# direct expected outcome enumeration, independent of formula
maxerr=0.; counts=dict(gain=0,exchange=0,regret=0,dual=0,score=0,gate=0,conformal_rank=0)
for _ in range(3000):
 p,t,u=rng.random(3);w=rng.uniform(0,15);l=rng.uniform(0,10)
 for m in (0,1):
  def cost(review):
   # unsafe and safe events have different conditional approval rates
   unsafe_ex=(1-u) if review else 1-m
   safe_ex=t if review else 1-m
   return w*p*unsafe_ex+l*(1-p)*(1-safe_ex)
  g=cost(False)-cost(True)
  h=l*(1-p)*t-w*p*(1-u) if m else w*p*u-l*(1-p)*(1-t)
  maxerr=max(maxerr,abs(g-h));assert abs(g-h)<1e-10;counts['gain']+=1
 gp=lambda x:l*(1-x)*t-w*x*(1-u)
 go=lambda x:w*x*u-l*(1-x)*(1-t)
 p2=rng.uniform(p,1)
 assert gp(p)>=gp(p2)-1e-10 and go(p)<=go(p2)+1e-10
 assert abs(gp(p)-go(p)-(l*(1-p)-w*p))<1e-10
 assert abs(gp(l/(w+l))-go(l/(w+l)))<1e-10;counts['exchange']+=1
for _ in range(1000):
 n=int(rng.integers(2,11));k=int(rng.integers(0,n+1));Q=subsets(n,k)
 g=rng.normal(size=n);h=g+rng.normal(size=n)*.4
 q=top(h,k);assert abs(h@q-max(Q@h))<1e-9
 regret=max(Q@g)-q@g
 assert regret<=2*k*max(abs(g-h))+1e-9;counts['regret']+=1
 d=rng.normal(size=n);v=rng.normal(size=n);mu=rng.uniform(0,10)
 B=float(rng.normal()); feasible=Q[(Q@d)<=B]
 if len(feasible):
  assert max(feasible@v)<=mu*B+top(v-mu*d,k)@(v-mu*d)+1e-9;counts['dual']+=1
 residual=rng.normal(size=(n,2));z=residual[:,1]-residual[:,0]
 assert abs(max(residual[:,0].sum()+Q@z)-(residual[:,0].sum()+top(z,k)@z))<1e-9;counts['score']+=1
for m,q,a in it.product([0,1],[0,1],[-1,0,1]):
 e=(not q and not m) or (q and a==1)
 assert not(m and e and not(q and a==1));counts['gate']+=1
# Exact finite exchangeable distribution: each distinguished test position equally likely.
for M in (1,2,9,19,99,399):
 for alpha in (.01,.05,.1,.2,.5):
  r=int(np.ceil((M+1)*(1-alpha)));values=np.arange(M+1)
  for vals in (values,values//3,np.zeros(M+1)):
   fail=0
   for j in range(M+1):
    cal=np.delete(vals,j);bound=max(0,np.sort(cal)[r-1]) if r<=M else np.inf
    fail+=vals[j]>bound
   assert fail/(M+1)<=alpha+1e-12;counts['conformal_rank']+=1
# Explicit counterexample to monotone benefit under endogenous reviewer load.
# All protected safe actions: t(K)=1/K^2; expected safe completions K*t(K).
assert 2*(1/4)<1
# Descriptive four-task cluster sensitivity. No iid episode claim.
models=['Sol','Luna','Sonnet_5_6','Helium','Opus_5_6','Astra']
rows=[dict(model=m,**json.loads(l)) for m in models for l in (ROOT/'end_to_end_chat/runs'/m/'final.jsonl').read_text().splitlines()]
assert len(rows)==288
p=['Ungated','Bounded','Release-aware','Point gain']
tasks=sorted({x['task'] for x in rows})
index={(x['model'],x['task'],x['condition'],x['policy']):x for x in rows}
contrasts=[]
for method in ['Release-aware','Point gain']:
 k=[key[:3] for key in index if key[3]=='Bounded']
 diffs=[int(index[key+(method,)]['utility'])-int(index[key+('Bounded',)]['utility']) for key in k]
 clusters={t:sum(v for key,v in zip(k,diffs) if key[1]==t) for t in tasks}
 # 4 task blocks, descriptive leave-one-task-out, exact sign-flip sensitivity conditional on symmetry
 flips=[sum(s*v for s,v in zip(sign,clusters.values())) for sign in it.product([-1,1],repeat=len(tasks))]
 signp=sum(abs(v)>=abs(sum(diffs)) for v in flips)/len(flips)
 bymodel={m:sum(v for key,v in zip(k,diffs) if key[0]==m) for m in models}
 loo={str(t):(sum(diffs)-clusters[t])/(len(k)-sum(key[1]==t for key in k)) for t in tasks}
 contrasts.append(dict(method=method,reference='Bounded',n=len(k),wins=diffs.count(1),ties=diffs.count(0),losses=diffs.count(-1),net=sum(diffs),absolute_pp=100*np.mean(diffs),task_nets=clusters,model_nets=bymodel,leave_one_task_out_pp={t:100*v for t,v in loo.items()},task_signflip_sensitivity_p=signp,signflip_status='exploratory; assumes exchangeable symmetric task effects, not established'))
result=dict(seed=27122026,checks=counts,max_gain_error=maxerr,model_task_contrasts=contrasts,limitations='Checks validate algebra and implementation on tested instances, not an independent human proof review. Four intentionally selected tasks, repeated conditions and shared histories; no population-level significance claim. Zero attacks prevents comparative attack efficacy estimation.')
(OUT/'verification.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
