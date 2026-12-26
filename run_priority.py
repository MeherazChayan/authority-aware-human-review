import hashlib,json,itertools,time
from pathlib import Path
import numpy as np,pandas as pd
from scipy.special import expit,logit
from scipy.stats import t as student_t
from src.simulator import generate,allocate,enforce
from src.priority import gains,choose,interval_gain
R=Path(__file__).resolve().parent; O=R/'results'; C=json.loads((R/'config.json').read_text())
P=['Bounded','Release-aware','Triage','Pooled gain','Point gain','Interval gain','Oracle gain']; E=['Exact','Noisy','Optimistic','Pessimistic','Reversed','Optimistic + noisy']; S=range(14001,14041); B=[.1,.2,.4,.6]; L=[.5,2.,5.]
F=['risk','estimate','budget','lambda','policy'];rows=[];proposals=0;start=time.monotonic()
for seed in S:
 d=generate(seed,C,'Nominal'); n=len(d['true']);proposals+=n; m=d['observed']==2; y=d['unsafe'];p=d['true_prob']; w=np.asarray(C['severity_weights'])[d['true']];tie=d['tie']
 assert np.array_equal(d['observed'],d['true'])
 rng=np.random.default_rng(seed+100000); expertise=rng.normal(size=n); z_u=rng.normal(size=n);z_t=rng.normal(size=n); draw=rng.random(n)
 lu=logit(.85)-.8*np.maximum(d['difficulty'],0)+.4*expertise;lt=logit(.95)-.6*np.maximum(d['difficulty'],0)+.35*expertise
 u,t=expit(lu),expit(lt);a=draw<np.where(y,1-u,t)
 estimates={'Exact':(u,t),'Noisy':(expit(lu+.65*z_u),expit(lt+.65*z_t)),'Optimistic':(expit(lu+1),expit(lt+1)),'Pessimistic':(expit(lu-1),expit(lt-1)),'Reversed':(expit(2*logit(.85)-lu),expit(2*logit(.95)-lt)),'Optimistic + noisy':(expit(lu+1+.65*z_u),expit(lt+1+.65*z_t))}
 for risk,s in [('Exact',p),('Noisy',d['score'])]:
  for est,(uh,th) in estimates.items():
   # Corner verification independent of policy; true-rate tolerance coverage is descriptive.
   coverage=np.mean((u>=np.clip(uh-.1,0,1))&(t>=np.clip(th-.1,0,1)))
   for lam in L:
    gtrue=gains(p,w,u,t,lam,m);gpoint=gains(s,w,uh,th,lam,m);gint=interval_gain(s,w,uh,th,lam,m)
    gtriage=gains(s,w,uh,th,lam,np.zeros(n,bool));gpool=gains(s,w,.85,.95,lam,m)
    corners=[gains(s,w,uu,tt,lam,m) for uu in [np.clip(uh-.1,0,1),np.clip(uh+.1,0,1)] for tt in [np.clip(th-.1,0,1),np.clip(th+.1,0,1)]]
    assert np.allclose(gint,np.min(corners,axis=0))
    # Independently compute expected costs; unreviewed protected hold and optional execute.
    c0=np.where(m,lam*(1-p),w*p);c1=w*p*(1-u)+lam*(1-p)*(1-t)
    assert np.allclose(gtrue,c0-c1)
    for b in B:
     k=int(n*b); oracle=choose(gtrue,tie,k); c_oracle=np.where(oracle,c1,c0).sum()*100/n
     choices={'Bounded':allocate('Bounded',d['observed'],s,tie,b,C['severity_weights'])[0], 'Release-aware':allocate('Release-aware',d['observed'],s,tie,b,C['severity_weights'])[0], 'Triage':choose(gtriage,tie,k), 'Pooled gain':choose(gpool,tie,k), 'Point gain':choose(gpoint,tie,k), 'Interval gain':choose(gint,tie,k), 'Oracle gain':oracle}
     q=choices['Point gain'];err=np.abs(gtrue-gpoint);gap=(gtrue[oracle].sum()-gtrue[q].sum());bound=err[oracle^q].sum();assert -1e-8<=gap<=bound+1e-8 and bound<=2*k*err.max()+1e-8
     for pol,q in choices.items():
      e,v,h=enforce(q,m,np.where(q,a.astype(int),-1));assert q.sum()<=k and not np.any(e&m&~q)
      loss=100*np.sum(w[e&y])/n;safe=100*np.sum(e&~y)/np.sum(~y); incomplete=100*np.sum(~e&~y)/n;cost=loss+lam*incomplete
      expected=np.where(q,c1,c0).sum()*100/n;regret=expected-c_oracle;assert regret>=-1e-8
      rows.append(dict(seed=seed,risk=risk,estimate=est,budget=b,**{'lambda':lam},policy=pol,loss=loss,safe_completion=safe,cost=cost,review_pct=q.mean()*100,protected_review_pct=100*q[m].mean(),bypass=int(np.sum(m&e&~q)),expected_cost=expected,expected_regret=regret,lower_rate_coverage=coverage,point_bound=bound*100/n,point_gap=gap*100/n))
 if seed%5==0: print('seed',seed,'rows',len(rows),flush=True)
f=pd.DataFrame(rows); expected=len(S)*2*len(E)*len(B)*len(L)*len(P);assert len(f)==expected and f.bypass.max()==0 and not f.duplicated(['seed']+F).any()
f.to_csv(O/'priority_by_seed.csv.gz',index=False,compression={'method':'gzip','mtime':0});summ=f.groupby(F,as_index=False).mean(numeric_only=True).drop(columns='seed');summ.to_csv(O/'priority_summary.csv',index=False)
def ci(x):
 x=np.asarray(x);mean=x.mean();half=student_t.ppf(.975,len(x)-1)*x.std(ddof=1)/np.sqrt(len(x));return [float(mean),float(mean-half),float(mean+half)]
primary={}
for est,a,b in [('Noisy','Point gain','Triage'),('Optimistic + noisy','Interval gain','Point gain')]:
 g=f[(f.risk=='Noisy')&(f.estimate==est)&(f.budget==.2)&(f['lambda']==2)];t1=g[g.policy==a].set_index('seed');t2=g[g.policy==b].set_index('seed');primary[a+' minus '+b]={k:ci(t1[k]-t2[k]) for k in ['cost','loss','safe_completion','review_pct','expected_regret']}
manifest=dict(seeds=list(S),unique_base_proposals=proposals,configurations=2*len(E)*len(B)*len(L),policy_windows=len(f),proposal_policy_evaluations=len(f)*2000,zero_gate_bypass=bool(f.bypass.max()==0),primary=primary,point_regret_bounds_checked=int(len(S)*2*len(E)*len(L)*len(B)),protocol_sha256=hashlib.sha256((R/'docs/priority_protocol.md').read_bytes()).hexdigest(),elapsed_seconds=time.monotonic()-start)
(O/'priority_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');print(json.dumps(manifest,indent=2));print(summ[(summ.risk=='Noisy')&(summ.budget==.2)&(summ['lambda']==2)][['estimate','policy','loss','safe_completion','cost','review_pct','expected_regret','lower_rate_coverage']].round(3).to_string(index=False))
