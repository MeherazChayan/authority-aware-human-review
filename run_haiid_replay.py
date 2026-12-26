import argparse,hashlib,json,itertools
from pathlib import Path
import numpy as np,pandas as pd
from scipy.optimize import milp,Bounds,LinearConstraint
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss, roc_auc_score
ROOT=Path(__file__).resolve().parent; O=ROOT/'results'/'haiid_replay'; O.mkdir(exist_ok=True,parents=True)
SHA='be9223b6bf34f996cdace9b1c0d43876df0e480bcb9322e6a7f774de0f2f0eed'
REV='24881cc7586180a9c9742a7dd838aea97d008235'
def rates(d):
 return [float((~d.loc[d.bad,'accept']).mean()),float(d.loc[~d.bad,'accept'].mean())]
def top(g,k):
 x=np.zeros(len(g),bool); i=np.argsort(-g,kind='stable')[:k]; x[i[g[i]>0]]=True;return x
def terms(p,u,t,w,m):
 d=np.where(m,w*p*(1-u),-w*p*u)
 v=np.where(m,(1-p)*t,-(1-p)*(1-t))
 return d,v
def solve(d,v,k,B):
 r=milp(-v,integrality=np.ones(len(d)),bounds=Bounds(0,1),constraints=LinearConstraint(np.vstack([d,np.ones(len(d))]),[-np.inf,-np.inf],[B+1e-8,k]),options={'time_limit':3.,'mip_rel_gap':1e-8})
 if r.x is None: raise RuntimeError(str(r))
 q=r.x>.5
 assert d@q<=B+1e-6 and q.sum()<=k
 return q,r.status,float(r.mip_gap)
def check():
 rng=np.random.default_rng(11); n=10
 for _ in range(30):
  p=rng.uniform(0,1,n); w=rng.choice([1,3,9],n); m=w==9
  d,v=terms(p,rng.uniform(.4,.9,n),rng.uniform(.5,.99,n),w,m); k=3; B=max(0.,float(d@top(2*v-d,k)))
  feasible=[x for x in map(np.array,itertools.product([0,1],repeat=n)) if x.sum()<=k and d@x<=B+1e-8]
  q,s,g=solve(d,v,k,B); assert s==0 and abs(v@q-max(v@x for x in feasible))<1e-6
  for mu in [0.,.2,1.,5.]:assert v@q<=mu*B+np.maximum(np.sort(v-mu*d)[-k:],0).sum()+1e-6
 print('30 exact enumeration and 120 upper bound checks passed',flush=True)
def main():
 a=argparse.ArgumentParser();a.add_argument('csv',type=Path);args=a.parse_args(); assert hashlib.sha256(args.csv.read_bytes()).hexdigest()==SHA
 x=pd.read_csv(args.csv,low_memory=False); nraw=len(x); ai=x[x.advice_source.eq('ai')].copy(); neutral=int((ai.response_2==0).sum()); x=ai[(ai.advice!=0)&(ai.response_2!=0)].copy()
 x['bad']=x.advice<0;x['accept']=np.sign(x.response_2)==np.sign(x.advice)
 x['dev']=x.participant_id.map(lambda a:int(hashlib.sha256(a.encode()).hexdigest()[:8],16)%10<7)
 f=pd.get_dummies(x[['task_name','perceived_accuracy']].astype(str),dtype=float);f['confidence']=x.advice.abs()
 tr=x.dev.to_numpy(); z=x[~x.dev].reset_index(drop=True); ft=f.loc[~x.dev]
 fit=lambda y,mask:LogisticRegression(max_iter=1000).fit(f.loc[mask],y.loc[mask].astype(int)).predict_proba(ft)[:,1]
 p=fit(x.bad,x.dev);u=fit(~x.accept,x.dev&x.bad);t=fit(x.accept,x.dev&~x.bad)
 u0,t0=rates(x[x.dev]); rows=[]; rng=np.random.default_rng(1843)
 metrics=[]
 for label,truth,prob,pooled in [('Advice risk',z.bad.to_numpy(),p,float(x.loc[x.dev,'bad'].mean())),('Reject incorrect',~z.loc[z.bad,'accept'].to_numpy(),u[z.bad.to_numpy()],u0),('Accept correct',z.loc[~z.bad,'accept'].to_numpy(),t[~z.bad.to_numpy()],t0)]:
  metrics.append(dict(target=label,n=len(truth),brier_fitted=brier_score_loss(truth,prob),brier_pooled=brier_score_loss(truth,np.full(len(truth),pooled)),auc_fitted=roc_auc_score(truth,prob)))
 pd.DataFrame(metrics).to_csv(O/'heldout_model_metrics.csv',index=False)
 for name,df in [('dev',x[x.dev]),('test',z)]:
  g=df.assign(bad_reject=df.bad&~df.accept,safe_accept=~df.bad&df.accept,safe=~df.bad).groupby('participant_id')[['bad_reject','bad','safe_accept','safe']].sum().to_numpy(); arr=np.array([g[rng.integers(0,len(g),len(g))].sum(axis=0) for _ in range(2000)]); ci=np.quantile(np.column_stack([arr[:,0]/arr[:,1],arr[:,2]/arr[:,3]]),[.025,.975],axis=0)
  for task,h in [('all',df),*df.groupby('task_name')]:
   ur,ts=rates(h);rows.append(dict(split=name,task=task,n=len(h),participants=h.participant_id.nunique(),unsafe=int(h.bad.sum()),u=ur,t=ts,u_lo=ci[0,0] if task=='all' else None,u_hi=ci[1,0] if task=='all' else None,t_lo=ci[0,1] if task=='all' else None,t_hi=ci[1,1] if task=='all' else None))
 pd.DataFrame(rows).to_csv(O/'rates.csv',index=False);print(pd.DataFrame(rows).to_string(index=False),flush=True)
 check()
 out=[];bad=z.bad.to_numpy();accept=z.accept.to_numpy()
 for seed in range(24001,24013):
  rng=np.random.default_rng(seed); c=rng.choice(3,len(z),p=[.4,.35,.25]);order=rng.permutation(len(z))
  for cap in [.2,.4]:
   for start in range(0,len(z),200):
    i=order[start:start+200];k=int(cap*len(i));w=np.array([1,3,9])[c[i]];m=c[i]==2; pp=p[i];uu=u[i];tt=t[i]
    d,v=terms(pp,uu,tt,w,m);d0,v0=terms(pp,u0,t0,w,m)
    release=np.zeros(len(i),bool);release[np.lexsort((np.where(m,pp,-w*pp),~m))[:k]]=True
    B=float(d@release);q,s,gap=solve(d,v,k,B)
    pol={'Release-aware':release,'Pooled gain':top(2*v0-d0,k),'Fitted gain':top(2*v-d,k),'Loss-constrained':q}
    for label,review in pol.items():
     exe=np.where(review,accept[i],~m);loss=float((exe*bad[i]*w).sum());completed=int((exe&~bad[i]).sum());safe=int((~bad[i]).sum())
     out.append(dict(seed=seed,capacity=cap,batch=start,policy=label,n=len(i),loss=loss,completed=completed,safe=safe,reviews=int(review.sum()),pred_loss=float((~m*w*pp).sum()+d@review),pred_completion=float((~m*(1-pp)).sum()+v@review),solver_status=s if label=='Loss-constrained' else None,solver_gap=gap if label=='Loss-constrained' else None))
  print('seed',seed,flush=True)
 raw=pd.DataFrame(out);raw.to_csv(O/'batches.csv',index=False); agg=raw.groupby(['capacity','policy']).sum(numeric_only=True);agg['L']=100*agg.loss/agg.n;agg['C']=100*agg.completed/agg.safe;agg['J']=100*(agg.loss+2*(agg.safe-agg.completed))/agg.n;agg['pred_L']=100*agg.pred_loss/agg.n;agg['pred_C']=100*agg.pred_completion/agg.n;agg.to_csv(O/'summary.csv'); print(agg[['L','C','J','pred_L','pred_C']].to_string(),flush=True)
 (O/'manifest.json').write_text(json.dumps(dict(dataset_revision=REV,sha256=SHA,all_rows=nraw,ai_rows=len(ai),excluded_zero_response=neutral,analyzed_rows=len(x),n_participants=x.participant_id.nunique(),test_rows=len(z),test_participants=z.participant_id.nunique(),development_rows=int(tr.sum()),development_participants=x[x.dev].participant_id.nunique(),solver_status=raw[raw.policy.eq('Loss-constrained')].solver_status.value_counts().to_dict()),indent=2)+'\n')
if __name__=='__main__':main()
