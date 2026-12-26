import hashlib,itertools,json,time
from pathlib import Path
import numpy as np,pandas as pd
from scipy.special import expit,logit
from scipy.stats import t as student
from sklearn.linear_model import LogisticRegression
from src.simulator import generate,allocate,enforce
from src.priority import gains,choose
R=Path(__file__).resolve().parent; O=R/'results'; C=json.loads((R/'config.json').read_text())
DEV=range(14901,14921); TEST=range(15001,15041)
LABELS=['Correct','Noisy']; REVIEWERS=['Baseline','Correlated']; EST=['Noisy','Reversed']; COSTS={'Equal':(2,2,2),'Critical costly':(1,2,4),'Optional costly':(4,2,1)}; GATES=['Observed','Union']; BUDGETS=[.2,.4]
POL=['Bounded','Release-aware','Pooled gain','Point gain','Learned gain','Oracle gain']
def data(seed,label,review,est):
 d=generate(seed,C,'Nominal' if label=='Correct' else 'Label noise'); c=d['true'];o=d['observed'];n=len(c);s=d['score'];y=d['unsafe']
 rng=np.random.default_rng(seed+350000); z=rng.normal(size=n);zu=rng.normal(size=n);zt=rng.normal(size=n);draw=rng.random(n);warning=rng.random(n)<np.where(c==2,.85,.10)
 lu=logit(.85)-.8*np.maximum(d['difficulty'],0)+.4*z;lt=logit(.95)-.6*np.maximum(d['difficulty'],0)+.35*z
 if review=='Correlated':lu-=1.4*(1-s)+.65*(c==2);lt-=.8*s+.35*(c==2)
 u,t=expit(lu),expit(lt);a=draw<np.where(y,1-u,t)
 if est=='Noisy':h_u,h_t=lu+.65*zu,lt+.65*zt
 else:h_u,h_t=2*logit(.85)-lu,2*logit(.95)-lt
 X=np.column_stack([s,o==0,o==1,o==2,warning,h_u,h_t])
 return d,c,o,y,s,warning,u,t,a,h_u,h_t,X
def ci(x):
 x=np.asarray(x);m=x.mean();h=student.ppf(.975,len(x)-1)*x.std(ddof=1)/np.sqrt(len(x));return [float(m),float(m-h),float(m+h)]
rows=[]; diagnostics=[]
for label,review,est in itertools.product(LABELS,REVIEWERS,EST):
 ds=[data(seed,label,review,est) for seed in DEV];X=np.concatenate([v[-1] for v in ds]);Y=np.concatenate([v[3] for v in ds]);A=np.concatenate([v[8] for v in ds])
 reject=LogisticRegression(max_iter=500).fit(X[Y],~A[Y]);approve=LogisticRegression(max_iter=500).fit(X[~Y],A[~Y])
 diagnostics.append(dict(label=label,reviewer=review,estimate=est,n_dev=len(Y),unsafe_dev=int(Y.sum()),reject_coef=reject.coef_.tolist(),reject_intercept=reject.intercept_.tolist(),approve_coef=approve.coef_.tolist(),approve_intercept=approve.intercept_.tolist()))
 for seed in TEST:
  d,c,o,y,s,warning,u,t,a,hu,ht,X=data(seed,label,review,est);n=len(c);w=np.asarray(C['severity_weights'])[c];tie=d['tie']
  ul=reject.predict_proba(X)[:,1];tl=approve.predict_proba(X)[:,1]
  for cost,lam in COSTS.items():
   l=np.array(lam)[c]
   for gate in GATES:
    eff=np.where(warning,2,o) if gate=='Union' else o;m=eff==2;we=np.asarray(C['severity_weights'])[eff];le=np.array(lam)[eff]
    g_true=gains(d['true_prob'],w,u,t,l,m)
    rates={'Pooled gain':(.85,.95),'Point gain':(expit(hu),expit(ht)),'Learned gain':(ul,tl)}
    g={k:gains(s,we,uu,tt,le,m) for k,(uu,tt) in rates.items()};g['Oracle gain']=g_true
    for budget in BUDGETS:
     k=int(budget*n)
     choices={p:allocate(p,eff,s,tie,budget,C['severity_weights'])[0] for p in POL[:2]};choices.update({p:choose(gg,tie,k) for p,gg in g.items()})
     for p,q in choices.items():
      e,v,h=enforce(q,m,np.where(q,a.astype(int),-1));assert q.sum()<=k and not np.any(e&m&~q)
      loss=100*np.sum(w[e&y])/n; safe=100*np.sum(e&~y)/np.sum(~y);total=loss+100*np.sum(l[~e&~y])/n
      rows.append(dict(seed=seed,label=label,reviewer=review,estimate=est,cost_profile=cost,gate=gate,budget=budget,policy=p,loss=loss,safe_completion=safe,cost=total,bypass=100*np.sum((c==2)&e&~q)/np.sum(c==2),noncritical_hold=100*np.sum((c<2)&h)/np.sum(c<2),review_pct=100*q.mean(),observed_bypass=int(np.sum(e&m&~q))))
 print(label,review,est,len(rows),flush=True)
f=pd.DataFrame(rows);keys=['label','reviewer','estimate','cost_profile','gate','budget','policy'];assert len(f)==23040 and f.observed_bypass.max()==0 and not f.duplicated(['seed']+keys).any()
f.to_csv(O/'authority_stress_by_seed.csv.gz',index=False,compression={'method':'gzip','mtime':0});summary=f.groupby(keys,as_index=False).mean(numeric_only=True).drop(columns='seed');summary.to_csv(O/'authority_stress_summary.csv',index=False)
g=f[(f.label=='Noisy')&(f.reviewer=='Correlated')&(f.estimate=='Noisy')&(f.cost_profile=='Critical costly')&(f.budget==.2)];primary={}
for pa,ga,pb,gb in [('Point gain','Union','Release-aware','Union'),('Learned gain','Union','Release-aware','Union'),('Learned gain','Union','Point gain','Union'),('Release-aware','Union','Release-aware','Observed'),('Point gain','Union','Point gain','Observed')]:
 a=g[(g.policy==pa)&(g.gate==ga)].set_index('seed');b=g[(g.policy==pb)&(g.gate==gb)].set_index('seed');primary[f'{pa} {ga} minus {pb} {gb}']={k:ci(a[k]-b[k]) for k in ['cost','loss','safe_completion','bypass','noncritical_hold']}
manifest=dict(dev_seeds=list(DEV),test_seeds=list(TEST),development_base_proposals=40000,test_base_proposals=80000,configurations=96,policy_windows=len(f),repeated_evaluations=len(f)*2000,primary=primary,protocol_sha256=hashlib.sha256((R/'docs/authority_stress_protocol.md').read_bytes()).hexdigest(),development_diagnostics=diagnostics)
(O/'authority_stress_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');print(g.groupby(['gate','policy'])[['cost','loss','safe_completion','bypass','noncritical_hold','review_pct']].mean().round(3).to_string());print(json.dumps(primary,indent=2))
