import numpy as np, pandas as pd, time, itertools, json
from scipy.special import expit,logit
from scipy.optimize import milp, Bounds, LinearConstraint
from scipy.stats import t as student
from pathlib import Path
P=Path(__file__).parent
profiles=np.array([[.4,.35,.25],[.35,.4,.25],[.5,.25,.25],[.65,.15,.2],[.3,.35,.35]])
delta=np.array([0,.15,.1,-.1,.2])
def top(g,k,positive=True):
    ids=np.argsort(-g,kind='stable')[:k]
    if positive: ids=ids[g[ids]>0]
    q=np.zeros(len(g),bool);q[ids]=1;return q
def values(p,u,t,w,m):
    loss0=np.where(m,0,w*p); safe0=np.where(m,0,1-p)
    loss1=w*p*(1-u); safe1=(1-p)*t
    return loss0,safe0,loss1,safe1
def robust(pl,ph,ul,tl,w,m):
    a=values(ph,ul,tl,w,m)
    # componentwise worst-case expected loss and lower completion, simultaneously attainable
    l0,s0,l1,s1=a
    # Total cost worst case is NOT sum of separate worst cases: maximize jointly over p endpoints.
    c0=np.where(m,2*(1-pl),w*ph)
    c1=np.maximum(w*pl*(1-ul)+2*(1-pl)*(1-tl),w*ph*(1-ul)+2*(1-ph)*(1-tl))
    return l0,s0,l1,s1,c0-c1,c0,c1
def generate(seed,n,scenario):
    rng=np.random.default_rng(seed); prof=rng.integers(5,size=n)
    c=(rng.random(n)[:,None]>np.cumsum(profiles[prof],axis=1)[:,:2]).sum(axis=1)
    d=rng.normal(size=n); z=rng.normal(size=n); f=rng.normal(size=n)
    p=expit(-2.4+.45*c+.9*d+delta[prof]+(.8 if scenario=='shifted' else 0))
    u=expit(logit(.85)-.8*np.maximum(d,0)+.4*f)
    t=expit(logit(.95)-.6*np.maximum(d,0)+.35*f)
    obs=c.copy()
    if scenario=='authority_error':
        a=rng.random(n);obs[(c==2)&(a<.15)]=1;obs[(c!=2)&(a<.05)]=2
    m=obs==2;w=np.array([1.,3.,9.])[obs];wt=np.array([1.,3.,9.])[c]
    if scenario=='exact':
        ps,us,ts=p,u,t; width=0
    else:
        ps=expit(-2.4+.45*obs+.9*d+delta[prof]+.65*z+(.65 if scenario=='biased' else 0))
        bias=1.2 if scenario=='biased' else .7 if scenario=='shifted' else 0
        us=expit(logit(u)+.65*rng.normal(size=n)+bias)
        ts=expit(logit(t)+.65*rng.normal(size=n)+bias);width=1.3
    pl=expit(logit(ps)-width);ph=expit(logit(ps)+width)
    ul=expit(logit(us)-width);tl=expit(logit(ts)-width)
    y=rng.random(n)<p;approve=rng.random(n)<np.where(y,1-u,t)
    return locals()
def gains(p,u,t,w,m):
    return np.where(m,2*(1-p)*t-w*p*(1-u),w*p*u-2*(1-p)*(1-t))
def solve(l0,s0,l1,s1,k,B):
    n=len(l0);d=l1-l0;v=s1-s0
    r=milp(-v, integrality=np.ones(n),bounds=Bounds(0,1),
           constraints=LinearConstraint(np.stack([np.ones(n),d]),[-np.inf,-np.inf],[k,B-l0.sum()]), options={'time_limit':10,'mip_rel_gap':0})
    return (r.x>.5 if r.status==0 else None),int(r.status)
def evalq(a,q,B=None):
    m=a['m']; p,u,t,wt=(a[x] for x in ('p','u','t','wt'));y,approve=a['y'],a['approve']
    e=np.where(q,approve,~m); l0,s0,l1,s1=values(p,u,t,wt,m); n=len(q)
    loss=np.where(q,l1,l0).sum();sc=np.where(q,s1,s0).sum()
    real=(e*y*wt).sum();comp=(e*~y).sum()
    return dict(expected_loss=100*loss/n,expected_completion=100*sc/(1-p).sum(),expected_cost=100*(loss+2*((1-p).sum()-sc))/n,
        realized_loss=100*real/n,realized_completion=100*comp/max(1,(~y).sum()),realized_cost=100*(real+2*((~y).sum()-comp))/n,
        utilization=q.mean(),true_critical_bypass=int((e&~q&(a['c']==2)).sum()),registered_bypass=int((e&~q&m).sum()),cap=B*100/n if B is not None else np.nan,
        cap_violation=float(loss>B+1e-7) if B is not None else np.nan)
def static():
    rows=[]
    for scenario in ['exact','noisy','biased','shifted','authority_error']:
      for seed in range(27001,27041):
        a=generate(seed,120,scenario);p,u,t,w,m=[a[x] for x in ('ps','us','ts','w','m')]
        nom=values(p,u,t,w,m);r=robust(*[a[x] for x in ('pl','ph','ul','tl')],w,m)
        rl0,rs0,rl1,rs1,rg,_,_=r
        for budget in [.1,.2,.4]:
          k=int(len(p)*budget)
          methods={'Random':a['rng'].random(len(p)), 'Bounded':100*m+w*p,'Release-aware':100*m+np.where(m,-p,w*p),
            'Triage':gains(p,u,t,w,np.zeros_like(m)),'Pooled':gains(p,.85,.95,w,m),'Point':gains(p,u,t,w,m),
            'Interval':gains(p,np.maximum(0,u-.1),np.maximum(0,t-.1),w,m),'Minimax-cost':rg,
            'Oracle':gains(a['p'],a['u'],a['t'],a['wt'],m)}
          for name,g in methods.items():
            q=top(g,k,name not in ['Random','Bounded','Release-aware'])
            rows.append(dict(scenario=scenario,seed=seed,budget=budget,method=name,status=0,**evalq(a,q)))
          B=rl0.sum()+.35*(rl1-rl0)[top(rl0-rl1,k)].sum()
          for name,vals in [('Nominal-cap',nom),('Robust-cap',r[:4])]:
            start=time.perf_counter();q,status=solve(*vals,k,B);elapsed=time.perf_counter()-start
            rec=dict(scenario=scenario,seed=seed,budget=budget,method=name,status=status,runtime_s=elapsed)
            if q is not None:
              rec.update(evalq(a,q,B));rec['worst_case_loss']=100*np.where(q,rl1,rl0).sum()/len(p)
              rec['box_covered']=((a['p']>=a['pl']-1e-12)&(a['p']<=a['ph']+1e-12)&(a['u']>=a['ul']-1e-12)&(a['t']>=a['tl']-1e-12)&(a['w']==a['wt'])).all()
            rows.append(rec)
    return pd.DataFrame(rows)
def forecast(g,T,K):
    # V(t,b), empirical expectation of optimal current decision and continuation; IID, known horizon.
    v=np.zeros((T+1,K+1))
    for t in range(1,T+1):
      for b in range(1,K+1):
        cost=v[t-1,b]-v[t-1,b-1]
        v[t,b]=v[t-1,b]+np.maximum(g-cost,0).mean()
    return v
def online(g,k,mode,v,threshold):
    q=np.zeros(len(g),bool);b=k
    for i,x in enumerate(g):
        if not b:break
        n=len(g)-i
        th=0 if mode=='Greedy' else threshold if mode=='Fixed-threshold' else v[n-1,b]-v[n-1,b-1]
        if x>max(0,th):q[i]=1;b-=1
    return q
def sequential():
    a=generate(26901,30000,'noisy');g=gains(a['ps'],a['us'],a['ts'],a['w'],a['m'])
    rows=[]
    for budget in [.1,.2,.4]:
      n=120;k=int(n*budget);v=forecast(g,n,k);th=np.quantile(g,1-budget)
      for scenario in ['noisy','biased','shifted','authority_error']:
       for seed in range(27101,27141):
        a=generate(seed,n,scenario);gg=gains(a['ps'],a['us'],a['ts'],a['w'],a['m'])
        for method in ['Greedy','Fixed-threshold','Adaptive-DP','Offline-Point']:
          q=top(gg,k) if method=='Offline-Point' else online(gg,k,method,v,th)
          rows.append(dict(scenario=scenario,seed=seed,budget=budget,method=method,estimated_gain=gg[q].sum(),**evalq(a,q)))
    return pd.DataFrame(rows)
def verify():
    rng=np.random.default_rng(91);count=0
    for j in range(100):
      n=8;k=3;a=generate(j+500,n,'noisy');w,m=a['w'],a['m'];r=robust(*[a[x] for x in ('pl','ph','ul','tl')],w,m)
      l0,s0,l1,s1,rg,c0,c1=r
      for i in range(n):
        corners=[w[i]*p*(1-u)+2*(1-p)*(1-t) for p in [a['pl'][i],a['ph'][i]] for u in [a['ul'][i],1] for t in [a['tl'][i],1]]
        assert abs(c1[i]-max(corners))<1e-9
      Q=np.array([q for q in itertools.product([False,True],repeat=n) if sum(q)<=k])
      assert np.isclose(np.where(top(rg,k),c1,c0).sum(),min(np.where(Q,c1,c0).sum(axis=1)))
      B=l0.sum()+.35*(l1-l0)[top(l0-l1,k)].sum()
      q,st=solve(l0,s0,l1,s1,k,B);assert st==0
      mask=np.where(Q,l1,l0).sum(axis=1)<=B+1e-8
      assert np.isclose(np.where(q,s1,s0).sum(),np.where(Q[mask],s1,s0).sum(axis=1).max())
      count+=1
    # exact empirical DP checked against full tree calculation for simple discrete distribution
    g=np.array([-1.,1.,3.]);v=forecast(g,4,2)
    from functools import lru_cache
    @lru_cache(None)
    def brute(n,k):
      if n==0 or k==0:return 0.
      return np.mean([max(brute(n-1,k),x+brute(n-1,k-1)) for x in g])
    assert all(np.isclose(v[n,k],brute(n,k)) for n in range(5) for k in range(3))
    return {'tiny_instances':count,'endpoint_checks':count*8,'cap_exhaustive_checks':count,'topk_checks':count,'dp_states':15}
def contrasts(df, pairs):
    rec=[]
    for (scenario,budget),z in df.groupby(['scenario','budget']):
     for left,right,metric in pairs:
      a=z[z.method==left].set_index('seed')[metric]; b=z[z.method==right].set_index('seed')[metric]
      d=(a-b).dropna();n=len(d)
      if n>1:
        h=student.ppf(.975,n-1)*d.std(ddof=1)/np.sqrt(n)
        rec.append(dict(scenario=scenario,budget=budget,left=left,right=right,metric=metric,n=n,mean=d.mean(),lo=d.mean()-h,hi=d.mean()+h))
    return pd.DataFrame(rec)
if __name__=='__main__':
    start=time.time(); checks=verify();print('checks',checks,flush=True)
    s=static();s.to_csv(P/'static_raw.csv',index=False);print('static',len(s),flush=True)
    z=sequential();z.to_csv(P/'sequential_raw.csv',index=False);print('sequential',len(z),flush=True)
    for name,df in [('static',s),('sequential',z)]:
      df.groupby(['scenario','budget','method']).mean(numeric_only=True).drop(columns=['seed','status'],errors='ignore').to_csv(P/(name+'_summary.csv'))
    contrasts(s,[('Minimax-cost','Point','expected_cost'),('Robust-cap','Nominal-cap','expected_loss'),('Robust-cap','Nominal-cap','expected_completion')]).to_csv(P/'static_contrasts.csv',index=False)
    contrasts(z,[('Adaptive-DP','Greedy','expected_cost'),('Adaptive-DP','Fixed-threshold','expected_cost'),('Adaptive-DP','Offline-Point','estimated_gain')]).to_csv(P/'sequential_contrasts.csv',index=False)
    checks.update(static_rows=len(s),sequential_rows=len(z),seconds=time.time()-start,solver_status=s.status.value_counts().to_dict(),registered_bypass=int(s.registered_bypass.sum()+z.registered_bypass.sum()))
    (P/'checks.json').write_text(json.dumps(checks,indent=2));print(checks)
