"""Cross-check summary, prespecified intervals and comparisons from stored seed rows."""
from pathlib import Path
import hashlib,json
import numpy as np,pandas as pd
from scipy.stats import t
R=Path(__file__).resolve().parent;O=R/'results';f=pd.read_csv(O/'authority_stress_by_seed.csv.gz');s=pd.read_csv(O/'authority_stress_summary.csv');m=json.loads((O/'authority_stress_manifest.json').read_text())
cols=['label','reviewer','estimate','cost_profile','gate','budget','policy']
assert len(f)==23040 and len(s)==576 and len(f.seed.unique())==40
assert not f.duplicated(['seed']+cols).any() and f.observed_bypass.max()==0
assert f.groupby(cols).size().eq(40).all()
assert (f.review_pct<=100*f.budget+1e-9).all()
assert set(m['dev_seeds']).isdisjoint(f.seed)
assert m['protocol_sha256']==hashlib.sha256((R/'docs/authority_stress_protocol.md').read_bytes()).hexdigest()
a=f.groupby(cols,as_index=False).mean(numeric_only=True).drop(columns='seed')
pd.testing.assert_frame_equal(a,s,check_exact=False,atol=1e-10,rtol=1e-10)
g=f[(f.label=='Noisy')&(f.reviewer=='Correlated')&(f.estimate=='Noisy')&(f.cost_profile=='Critical costly')&(f.budget==.2)]
for key,value in m['primary'].items():
 lhs,rhs=key.split(' minus ');pa,ga=lhs.rsplit(' ',1);pb,gb=rhs.rsplit(' ',1)
 a=g[(g.policy==pa)&(g.gate==ga)].set_index('seed');b=g[(g.policy==pb)&(g.gate==gb)].set_index('seed')
 for k,v in value.items():
  d=a[k]-b[k];mean=d.mean();h=t.ppf(.975,39)*d.std(ddof=1)/np.sqrt(40);assert np.allclose(v,[mean,mean-h,mean+h])
p=s.pivot(index=cols[:-1],columns='policy',values='cost')
assert (p['Point gain']<p['Release-aware']).sum()==72
assert (p['Pooled gain']<p['Release-aware']).sum()==66
assert (p['Learned gain']<p['Release-aware']).sum()==91
assert (p['Learned gain']<p['Point gain']).sum()==67
print('PASS: 23,040 seed-policy windows; 96 configurations; all paired intervals, mean summaries, capacity and registered-protected bypass checks.')
