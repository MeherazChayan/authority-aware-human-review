"""Authority-dependent marginal review value; no outcome labels in allocation."""
import numpy as np

def gains(score, w, u, t, lam, protected):
    p=np.asarray(score,float); w=np.asarray(w,float); u=np.asarray(u,float); t=np.asarray(t,float)
    opt=w*p*u-lam*(1-p)*(1-t)
    prot=lam*(1-p)*t-w*p*(1-u)
    return np.where(protected,prot,opt)

def choose(g, tie, k):
    g=np.asarray(g); order=np.lexsort((tie,g))[::-1]; mask=np.zeros(len(g),bool)
    mask[order[g[order]>0][:k]]=True
    return mask

def interval_gain(p,w,u,t,lam,m,delta=.10):
    return gains(p,w,np.clip(u-delta,0,1),np.clip(t-delta,0,1),lam,m)
