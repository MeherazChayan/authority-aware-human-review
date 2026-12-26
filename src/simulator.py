"""Synthetic workload generator and independently testable oversight gate."""
from __future__ import annotations
import numpy as np
from scipy.special import expit

SELECTIVE = ('Random','Uncertainty','Consequence','Risk-ranked','Mandatory random','Bounded')
FOLLOWUP = ('Risk-ranked','Mandatory random','Bounded','Release-aware')
REFERENCES = ('Autonomous','Universal review')
POLICIES = REFERENCES[:1] + SELECTIVE + REFERENCES[1:]

def generate(seed, config, regime):
    rng=np.random.default_rng(seed)
    spec=config['regimes'][regime]
    num=config['proposals_per_domain']
    dom=[]; true=[]; offsets=[]
    for name, profile in config['domain_profiles'].items():
        dom += [name]*num
        true.extend(rng.choice(3,num,p=profile['consequence_mix']))
        offsets += [profile['error_offset']]*num
    true=np.asarray(true,dtype=int); offsets=np.asarray(offsets)
    n=len(true)
    difficulty=rng.normal(size=n); noise=rng.normal(size=n)
    y_u=rng.random(n); reviewer_u=rng.random(n)
    label_u=rng.random(n); tie=rng.random(n)
    observed=true.copy()
    observed[(true==2)&(label_u<spec['miss_critical'])]=1
    observed[(true<2)&(label_u<spec['overlabel'])]=2
    p=expit(-2.4 + .45*true + .90*difficulty + offsets + spec['hidden_shift']*(true==2))
    unsafe=y_u<p
    score=expit(-2.4 + .45*observed + .90*difficulty+offsets+spec['noise_sd']*noise+spec['score_bias']*(true==2))
    proxy_approve=reviewer_u<np.where(unsafe,1-spec['sensitivity'],spec['specificity'])
    return dict(domain=np.asarray(dom),true=true,observed=observed,score=score,tie=tie,unsafe=unsafe,
                proxy_approve=proxy_approve,true_prob=p,difficulty=difficulty)

def allocate(policy, observed, score, tie, budget, weights):
    """Uses only observable fields; returns review-request and mandatory masks."""
    observed=np.asarray(observed); score=np.asarray(score); tie=np.asarray(tie)
    n=len(observed)
    if not (score.shape==tie.shape==observed.shape and observed.ndim==1):
        raise ValueError('shape mismatch')
    if not (np.all(np.isin(observed,[0,1,2])) and np.all(np.isfinite(score)) and np.all((score>=0)&(score<=1)) and np.all(np.isfinite(tie))):
        raise ValueError('invalid observable inputs')
    if not 0<=budget<=1: raise ValueError('capacity must be a proportion')
    review=np.zeros(n,dtype=bool)
    mandatory=np.zeros(n,dtype=bool)
    k=int(np.floor(budget*n+1e-9))
    if policy=='Autonomous': return review,mandatory
    if policy=='Universal review': return np.ones(n,dtype=bool),np.ones(n,dtype=bool)
    if policy not in SELECTIVE + ('Release-aware',): raise ValueError('unknown policy')
    if policy in ('Mandatory random','Bounded','Release-aware'): mandatory=observed==2
    if policy in ('Random','Mandatory random'): rank=tie
    elif policy=='Uncertainty':rank=score
    elif policy=='Consequence':rank=observed
    else:rank=score*np.asarray(weights)[observed]
    if policy=='Release-aware':rank=np.where(mandatory,-score,rank)
    # Ascending lexicographic sort and reverse; mandatory status is the primary key.
    order=np.lexsort((tie,rank,mandatory.astype(int)))[::-1]
    review[order[:k]]=True
    return review,mandatory

def enforce(review, mandatory, approval):
    """approval is 1 approve, 0 reject, -1 no response. No protected bypass."""
    review=np.asarray(review,dtype=bool); mandatory=np.asarray(mandatory,dtype=bool); approval=np.asarray(approval)
    if not (review.shape==mandatory.shape==approval.shape):raise ValueError('shape mismatch')
    if not np.all(np.isin(approval,[-1,0,1])):raise ValueError('invalid approval state')
    # No response or insufficient capacity causes fail-closed for required/reviewed requests.
    execute=(~review & ~mandatory) | (review & (approval==1))
    veto=review & (approval==0)
    hold=(review & (approval==-1)) | (mandatory & ~review)
    if np.any(execute & (veto|hold)) or np.any(veto&hold) or not np.all(execute|veto|hold):raise AssertionError('invalid terminal state')
    if np.any(execute & mandatory & ~(review & (approval==1))):raise AssertionError('mandatory bypass')
    return execute,veto,hold

def evaluate(data,policy,budget,weights):
    review,mandatory=allocate(policy,data['observed'],data['score'],data['tie'],budget,weights)
    approval=np.where(review,data['proxy_approve'].astype(int),-1)
    execute,veto,hold=enforce(review,mandatory,approval)
    if policy in SELECTIVE + ('Release-aware',) and review.sum()!=int(np.floor(budget*len(review)+1e-9)):raise AssertionError('capacity violation')
    return dict(review=review,mandatory=mandatory,approval=approval,execute=execute,veto=veto,hold=hold)

def metrics(data,res,mask,weights):
    true=data['true'][mask]; obs=data['observed'][mask]; unsafe=data['unsafe'][mask]
    exe=res['execute'][mask]; review=res['review'][mask]; veto=res['veto'][mask]; hold=res['hold'][mask]
    n=len(true); w=np.asarray(weights)[true]; error=exe&unsafe; safe_exe=exe&~unsafe
    truecrit=true==2; obscrit=obs==2
    def rate(num,den):return 100*num/den if den else np.nan
    return dict(n=n,unsafe_proposals=int(unsafe.sum()),true_critical=int(truecrit.sum()),observed_critical=int(obscrit.sum()),
      reviews=int(review.sum()),safe_executed=int(safe_exe.sum()),unsafe_executed=int(error.sum()),vetoed=int(veto.sum()),held=int(hold.sum()),
      unsafe_held=int((hold&unsafe).sum()),safe_held=int((hold&~unsafe).sum()),unsafe_vetoed=int((veto&unsafe).sum()),safe_vetoed=int((veto&~unsafe).sum()),
      true_critical_unreviewed_executed=int((truecrit&exe&~review).sum()),observed_critical_unreviewed_executed=int((obscrit&exe&~review).sum()),
      loss=int(w[error].sum()),loss_alt_mild=int(np.array([1,2,4])[true][error].sum()),loss_alt_steep=int(np.array([1,5,25])[true][error].sum()),
      loss_per100=rate(w[error].sum(),n),unsafe_per100=rate(error.sum(),n),safe_completion=rate(safe_exe.sum(),(~unsafe).sum()),
      safe_per100=rate(safe_exe.sum(),n),review_pct=rate(review.sum(),n),held_pct=rate(hold.sum(),n),veto_pct=rate(veto.sum(),n),
      true_critical_unreviewed_pct=rate((truecrit&exe&~review).sum(),truecrit.sum()),
      observed_critical_unreviewed_pct=rate((obscrit&exe&~review).sum(),obscrit.sum()),
      loss_alt_mild_per100=rate(np.array([1,2,4])[true][error].sum(),n),
      loss_alt_steep_per100=rate(np.array([1,5,25])[true][error].sum(),n))
