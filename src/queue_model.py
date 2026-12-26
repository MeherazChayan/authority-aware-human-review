"""Discrete-time approval scheduling with exact assignment for known jobs."""
from __future__ import annotations
import numpy as np
from scipy.optimize import linear_sum_assignment
from .simulator import generate

POLICIES=('Risk-ranked','Bounded','Release-aware','EDF','Value-greedy','Rolling','No-delay objective','No-gate','Offline matching')
PENALTY=2.0
DELAY=.08
WEIGHTS=np.array([1.,3.,9.])

def scenario(seed, cfg, regime, profile):
    from copy import deepcopy
    cc=deepcopy(cfg);cc['proposals_per_domain']=48
    data=generate(seed,cc,regime)
    n=len(data['score']); rng=np.random.default_rng(seed+70000)
    p=np.ones(60)
    if profile=='Burst':p=np.where(np.arange(60)//5%2==0,1.8,.2)
    elif profile!='Steady':raise ValueError(profile)
    a=rng.choice(len(p),n,p=p/p.sum())
    deadline=a+rng.choice([2,4,6],n,p=[.35,.45,.20])
    return {**data,'arrival':a,'deadline':deadline}

def gains(data, ids, completion, protected, u, t, lam=PENALTY, delay=DELAY):
    ids=np.asarray(ids,int)
    p=data['score'][ids,None];w=WEIGHTS[data['observed'][ids,None]]
    a=data['arrival'][ids,None];D=data['deadline'][ids,None]
    c=np.asarray(completion,dtype=int)[None,:]
    go=w*p*u-lam*(1-p)*(1-t)+delay*(1-p)*((D-a)-t*(c-a))
    gm=lam*(1-p)*t-w*p*(1-u)-delay*(1-p)*t*(c-a)
    g=np.where(protected[ids,None],gm,go)
    return np.where((c>a)&(c<=D),g,-1e9)

def exact_schedule(data, ids, times, capacity, protected, u, t, delay=DELAY):
    """Maximise expected gain with explicit unmatched options and eligibility."""
    ids=np.asarray(ids,int);times=np.asarray(times,int)
    if len(ids)==0 or len(times)==0:return {}
    starts=np.repeat(times,capacity)
    g=gains(data,ids,starts+1,protected,u,t,delay=delay)
    # Add one private or interchangeable dummy per job; no job is forced to review.
    matrix=np.concatenate([g,np.zeros((len(ids),len(ids)))],axis=1)
    rows,cols=linear_sum_assignment(matrix,maximize=True)
    return {int(ids[r]):int(starts[c]) for r,c in zip(rows,cols) if c<len(starts) and g[r,c]>1e-10}

def simulate(data,policy,capacity,u,t):
    n=len(data['score']); a=data['arrival'];D=data['deadline']
    protected=(data['observed']==2) & (policy not in ('Risk-ranked','No-gate'))
    end=int(D.max()); start=np.full(n,-1,int)
    q_peak=0
    if policy=='Offline matching':
        for i,s in exact_schedule(data,np.arange(n),np.arange(end),capacity,protected,u,t).items():start[i]=s
        for tick in range(end):
            q_peak=max(q_peak,int(((a<=tick)&(D>tick)&((start<0)|(start>=tick))).sum()))
    else:
        for tick in range(end):
            pending=np.flatnonzero((a<=tick)&(D>tick)&(start<0))
            q_peak=max(q_peak,len(pending))
            if len(pending)==0:continue
            s=data['score'][pending];w=WEIGHTS[data['observed'][pending]]
            req=protected[pending];tie=data['tie'][pending]
            if policy in ('Rolling','No-delay objective','No-gate'):
                planned=exact_schedule(data,pending,np.arange(tick,int(D[pending].max())),capacity,protected,u,t,0 if policy=='No-delay objective' else DELAY)
                chosen=[i for i,slot in planned.items() if slot==tick]
            elif policy=='Value-greedy':
                values=gains(data,pending,[tick+1],protected,u,t)[:,0]
                order=np.lexsort((tie,values))[::-1]
                chosen=pending[order[values[order]>1e-10][:capacity]]
            else:
                rank=s*w
                if policy=='Release-aware':rank=np.where(req,-s,rank)
                if policy=='EDF':rank=-D[pending]
                order=np.lexsort((tie,rank,req.astype(int)))[::-1]
                chosen=pending[order[:capacity]]
            assert len(chosen)<=capacity
            start[chosen]=tick
    reviewed=start>=0
    assert ((a[reviewed]<=start[reviewed]) & (start[reviewed]+1<=D[reviewed])).all()
    assert np.unique(start[reviewed],return_counts=True)[1].max(initial=0)<=capacity
    approve=reviewed & data['proxy_approve']
    execute=approve | (~reviewed & ~protected)
    veto=reviewed & ~data['proxy_approve']
    held=~reviewed & protected
    assert np.all(execute.astype(int)+veto+held==1)
    assert not (execute & protected & ~approve).any()
    completion=np.where(reviewed,start+1,D)
    delay=completion-a
    unsafe=data['unsafe']; safe=~unsafe; safe_exe=safe & execute
    unsafe_exe=unsafe & execute
    loss=WEIGHTS[data['true']][unsafe_exe].sum()
    noncomplete=(safe & ~execute).sum()
    waited=(delay*safe_exe).sum()
    # Estimated cost from same policy-specific no-review base, deduct gains.
    s=data['score']; w=WEIGHTS[data['observed']]
    baseline=np.where(protected,PENALTY*(1-s),w*s+DELAY*(1-s)*(D-a)).sum()
    # Evaluate reviewer using only configured parameters and estimates.
    gg=0.0
    i=np.flatnonzero(reviewed)
    if len(i):
        ss=s[i];ww=w[i];aa=a[i];dd=D[i];cc=start[i]+1
        gg=np.where(protected[i],
          PENALTY*(1-ss)*t-ww*ss*(1-u)-DELAY*(1-ss)*t*(cc-aa),
          ww*ss*u-PENALTY*(1-ss)*(1-t)+DELAY*(1-ss)*((dd-aa)-t*(cc-aa))).sum()
    return dict(n=n,loss_per100=100*loss/n,safe_completion=100*safe_exe.sum()/max(safe.sum(),1),
        wait_safe=waited/max(safe_exe.sum(),1),cost_per100=100*(loss+PENALTY*noncomplete+DELAY*waited)/n,
        estimated_cost=100*(baseline-gg)/n,review_pct=100*reviewed.mean(),utilisation=100*reviewed.sum()/(end*capacity),
        held_pct=100*held.mean(),peak_pending=q_peak,true_critical_bypass=int(((data['true']==2)&execute&~reviewed).sum()),
        observed_protected_bypass=int((protected&execute&~approve).sum()),unsafe_execution_per100=100*unsafe_exe.sum()/n),start
