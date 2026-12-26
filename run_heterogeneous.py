from pathlib import Path
import json,itertools,hashlib
import numpy as np,pandas as pd
from scipy.stats import t
from src.heterogeneous import workload,simulate,POLICIES,REGIMES
R=Path(__file__).resolve().parent;O=R/'results';cfg=json.loads((R/'config.json').read_text())
fields=['arrival','team','regime','lambda'];rows=[]
for split,seeds in [('development',range(11001,11021)),('test',range(12001,12041))]:
 for seed in seeds:
  for arrival in ['Steady','Burst']:
   d=workload(seed,cfg,arrival)
   for team,regime,lam in itertools.product([1,3],REGIMES,[.5,2.,5.]):
    for policy in POLICIES:
     rows.append(dict(split=split,seed=seed,arrival=arrival,team=team,regime=regime,**{'lambda':lam},policy=policy,**simulate(d,team,regime,policy,lam)))
  print(split,seed,len(rows),flush=True)
f=pd.DataFrame(rows);f.to_csv(O/'heterogeneous_by_seed.csv.gz',index=False,compression={'method':'gzip','mtime':0});assert len(f)==60*36*5 and f.bypass.max()==0
summ=f.groupby(['split']+fields+['policy'],as_index=False).mean(numeric_only=True).drop(columns='seed');summ.to_csv(O/'heterogeneous_summary.csv',index=False)
dev=f[f.split=='development'];test=f[f.split=='test'];ds=dev.groupby(fields+['policy']).cost.mean().reset_index()
chosen=ds.sort_values(['cost','policy']).drop_duplicates(fields).rename(columns={'policy':'selected','cost':'development_cost'});fixed=dev.groupby('policy').cost.mean().idxmin()
report=chosen.merge(test.groupby(fields+['policy']).cost.mean().reset_index().rename(columns={'policy':'selected','cost':'test_cost'}),on=fields+['selected']);report.to_csv(O/'policy_selection.csv',index=False)
sel=test.merge(chosen[fields+['selected']],on=fields);sel=sel[sel.policy==sel.selected]
def ci(x):
 x=np.asarray(x);m=x.mean();h=t.ppf(.975,len(x)-1)*x.std(ddof=1)/np.sqrt(len(x));return [float(m),float(m-h),float(m+h)]
center=test[(test.arrival=='Burst')&(test.team==3)&(test.regime=='Load and reliance')&(test['lambda']==2)]
a=center[center.policy=='Reviewer-aware'].set_index('seed');b=center[center.policy=='Pooled gain'].set_index('seed')
pairs={x:ci(a[x]-b[x]) for x in ['cost','loss','safe_completion','wait']}
s=sel.groupby('seed').cost.mean();g=test[test.policy==fixed].groupby('seed').cost.mean()
manifest=dict(development_scenarios=20*36,test_scenarios=40*36,proposal_policy_evaluations=len(f)*120,primary_differences=pairs,selected_counts=chosen.selected.value_counts().to_dict(),globally_selected=fixed,selection_test_mean=float(s.mean()),fixed_test_mean=float(g.mean()),selection_minus_fixed=ci(s-g),protocol_sha256=hashlib.sha256((R/'docs/heterogeneous_protocol.md').read_bytes()).hexdigest())
(O/'heterogeneous_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');print(json.dumps(manifest,indent=2));print(center.groupby('policy')[['loss','safe_completion','cost','wait','review_pct']].mean().round(3).to_string())
