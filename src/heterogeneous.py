"""Nonpreemptive dispatch under heterogeneous reviewers and durations."""
import numpy as np
from scipy.optimize import linear_sum_assignment
from scipy.special import expit, logit
from .simulator import generate, enforce
from copy import deepcopy
W=np.array([1.,3.,9.]); ETA=.08
POLICIES=('Bounded','Release-aware','EDF','Pooled gain','Reviewer-aware')
REGIMES=('Static','Expertise','Load and reliance')
def workload(seed,cfg,arrival):
 c=deepcopy(cfg);c['proposals_per_domain']=24
 d=generate(seed,c,'Nominal');r=np.random.default_rng(seed+810000);n=len(d['score'])
 p=np.where(np.arange(40)//5%2==0,1.8,.2) if arrival=='Burst' else np.ones(40)
 a=r.choice(40,n,p=p/p.sum());D=a+r.choice([3,5,8],n,p=[.35,.45,.20]);x=d['difficulty']+.5*r.normal(size=n)
 base=1+(x>0).astype(int)+(x>.9).astype(int)
 dur=np.stack([base,np.maximum(1,base-(x>0)),np.minimum(3,base+(d['observed']==2))],1)
 return dict(**d,arrival=a,deadline=D,complexity=x,duration=dur,draw=r.random((n,3)))
def rates(d,ids,j,loads,regime,projected=False):
 x=d['complexity'][ids,None];s=d['score'][ids,None];j=np.asarray(j)
 if regime=='Static':return np.full((len(ids),len(j)),.85),np.full((len(ids),len(j)),.95)
 factor=.65 if projected else 1.
 u=logit(.85)+factor*(logit(np.array([.75,.90,.82])[j])-logit(.85)-.65*np.maximum(x,0))
 t=logit(.95)+factor*(logit(np.array([.92,.96,.97])[j])-logit(.95)-.45*np.maximum(x,0))
 if regime=='Load and reliance':
  u=u+factor*(-1.2*np.asarray(loads)[None,:]/8-1.1*(1-s))
  t=t+factor*(-.8*np.asarray(loads)[None,:]/8-.7*s)
 return expit(u),expit(t)
def dispatch(d,ids,free,tick,loads,regime,policy,lam):
 dur=d['duration'][np.ix_(ids,free)];valid=tick+dur<=d['deadline'][ids,None]
 p=d['score'][ids];w=W[d['observed'][ids]];req=d['observed'][ids]==2
 if policy in ('Pooled gain','Reviewer-aware'):
  u,t=(.85,.95) if policy=='Pooled gain' else rates(d,ids,free,loads,regime,True)
  p=p[:,None];w=w[:,None];req=req[:,None]
  wait=tick+dur-d['arrival'][ids,None];span=d['deadline'][ids,None]-d['arrival'][ids,None]
  gain=np.where(req,lam*(1-p)*t-w*p*(1-u)-ETA*(1-p)*t*wait,w*p*u-lam*(1-p)*(1-t)+ETA*(1-p)*(span-t*wait))
  g=np.where(valid,gain/dur,-1e9)
  rr,cc=linear_sum_assignment(np.concatenate([g,np.zeros((len(ids),len(ids)))],1),maximize=True)
  return [(int(ids[i]),int(free[j])) for i,j in zip(rr,cc) if j<len(free) and g[i,j]>1e-10]
 rank=p*w
 if policy=='Release-aware':rank=np.where(req,-p,rank)
 if policy=='EDF':rank=-d['deadline'][ids]
 order=np.lexsort((d['tie'][ids],rank,req.astype(int)))[::-1];assigned=set();out=[]
 for i in order:
  for j,r in enumerate(free):
   if r not in assigned and valid[i,j]:out.append((int(ids[i]),int(r)));assigned.add(r);break
  if len(assigned)==len(free):break
 return out
def simulate(d,team,regime,policy,lam):
 n=len(d['score']);end=int(d['deadline'].max());a=d['arrival'];D=d['deadline'];req=d['observed']==2
 start=np.full(n,-1);finish=np.full(n,-1);approval=np.full(n,-1);busy=np.zeros((team,end+1),bool);until=np.zeros(team,int)
 for tick in range(end):
  free=np.flatnonzero(until<=tick);ids=np.flatnonzero((start<0)&(a<=tick)&(D>tick))
  if not len(free) or not len(ids):continue
  loads=busy[free,max(0,tick-8):tick].sum(1)
  for i,j in dispatch(d,ids,free,tick,loads,regime,policy,lam):
   stop=tick+d['duration'][i,j];assert stop<=D[i] and not busy[j,tick:stop].any()
   start[i]=tick;finish[i]=stop;until[j]=stop;busy[j,tick:stop]=True
   u,t=rates(d,np.array([i]),np.array([j]),np.array([busy[j,max(0,tick-8):tick].sum()]),regime)
   approval[i]=int(d['draw'][i,j]<(1-u.item() if d['unsafe'][i] else t.item()))
 reviewed=start>=0;exe,veto,held=enforce(reviewed,req,approval)
 assert ((start[reviewed]>=a[reviewed])&(finish[reviewed]<=D[reviewed])).all()
 assert not (req&exe&~reviewed).any()
 safe=~d['unsafe'];good=safe&exe;bad=~safe&exe
 loss=W[d['true']][bad].sum();wait=((np.where(reviewed,finish,D)-a)*good).sum();incomplete=(safe&~exe).sum()
 return dict(loss=100*loss/n,safe_completion=100*good.sum()/max(1,safe.sum()),cost=100*(loss+lam*incomplete+ETA*wait)/n,review_pct=100*reviewed.mean(),utilisation=100*busy.sum()/(team*end),wait=wait/max(1,good.sum()),hold=100*held.mean(),bypass=int((req&exe&~reviewed).sum()))
