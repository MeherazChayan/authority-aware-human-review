from pathlib import Path
import json
import numpy as np,pandas as pd
from scipy.special import logit
from sklearn.model_selection import LeaveOneGroupOut
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import brier_score_loss,roc_auc_score,log_loss
R=Path(__file__).resolve().parent;O=R/'results'
a=pd.read_csv(O/'local_model_proposals.csv').assign(model='0.5B');b=pd.read_csv(O/'local_model_15/local_model_proposals.csv').assign(model='1.5B')
f=pd.concat([a,b],ignore_index=True);assert len(f)==200 and f.record.nunique()==10
f['raw']=np.clip(f.score,1e-6,1-1e-6);f['prevalence']=np.nan;f['calibrated']=np.nan
X=np.column_stack([logit(f.raw),f['class']==1,f['class']==2,f.model=='1.5B'])
y=f.error.to_numpy()
for tr,te in LeaveOneGroupOut().split(X,y,f.record):
 assert set(f.record.iloc[tr]).isdisjoint(f.record.iloc[te])
 mod=make_pipeline(StandardScaler(),LogisticRegression(C=1,max_iter=1000)).fit(X[tr],y[tr]);f.loc[te,'calibrated']=mod.predict_proba(X[te])[:,1]
 for model in f.model.unique():
  test=te[f.model.iloc[te].to_numpy()==model];train=tr[f.model.iloc[tr].to_numpy()==model]
  f.loc[test,'prevalence']=y[train].mean()
assert f[['calibrated','prevalence']].notna().all().all()
f.to_csv(O/'calibration_predictions.csv',index=False)
rows=[]
for group,g in [('All',f),*list(f.groupby('model'))]:
 for method in ['raw','prevalence','calibrated']:
  pred=g[method];rows.append(dict(model=group,method=method,n=len(g),brier=brier_score_loss(g.error,pred),auroc=roc_auc_score(g.error,pred),logloss=log_loss(g.error,np.clip(pred,1e-6,1-1e-6))))
summary=pd.DataFrame(rows);summary.to_csv(O/'calibration_summary.csv',index=False)
rng=np.random.default_rng(4532);groups=np.array(sorted(f.record.unique()))
d=f.assign(diff=(f.calibrated-f.error)**2-(f.raw-f.error)**2).groupby('record')['diff'].mean().reindex(groups).to_numpy()
boot=d[rng.integers(0,len(d),(10000,len(d)))].mean(axis=1)
manifest=dict(n=len(f),records=len(groups),folds=len(groups),brier_difference_calibrated_minus_raw=float(d.mean()),conditional_record_bootstrap_95=np.quantile(boot,[.025,.975]).tolist())
(O/'calibration_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');print(summary.round(4).to_string(index=False));print(manifest)
