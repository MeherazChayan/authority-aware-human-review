from pathlib import Path
import hashlib,json
import numpy as np,pandas as pd
from scipy.stats import t
R=Path(__file__).resolve().parent;O=R/'results'
h=pd.read_csv(O/'heterogeneous_by_seed.csv.gz');m=json.loads((O/'heterogeneous_manifest.json').read_text())
assert len(h)==10800 and len(h[h.split=='test'])==7200 and h.bypass.max()==0
assert not set(h[h.split=='test'].seed)&set(h[h.split=='development'].seed)
assert hashlib.sha256((R/'docs/heterogeneous_protocol.md').read_bytes()).hexdigest()==m['protocol_sha256']
assert h[['loss','safe_completion','cost','wait']].notna().all().all()
c=h[(h.split=='test')&(h.arrival=='Burst')&(h.team==3)&(h.regime=='Load and reliance')&(h['lambda']==2)]
a=c[c.policy=='Reviewer-aware'].set_index('seed');b=c[c.policy=='Pooled gain'].set_index('seed')
for field,ci in m['primary_differences'].items():
 x=a[field]-b[field];q=t.ppf(.975,39)*x.std(ddof=1)/np.sqrt(40)
 assert np.allclose(ci,[x.mean(),x.mean()-q,x.mean()+q])
keys=['arrival','team','regime','lambda'];dev=h[h.split=='development'];test=h[h.split=='test']
expected=dev.groupby(keys+['policy']).cost.mean().reset_index().sort_values(['cost','policy']).drop_duplicates(keys)
actual=pd.read_csv(O/'policy_selection.csv')
assert (expected.merge(actual,on=keys).policy==expected.merge(actual,on=keys).selected).all()
p=pd.read_csv(O/'prefix_predictions.csv');old=pd.read_csv(O/'agentdojo_metadata.csv')
assert len(p)==480 and (p.prefix_status=='ok').all() and p.sha.tolist()==old.sha.tolist()
assert p.prefix_score.between(0,1).all()
cal=pd.read_csv(O/'calibration_predictions.csv')
assert len(cal)==200 and cal.record.nunique()==10 and cal.calibrated.between(0,1).all()
for col,exp in [('raw',.4985),('calibrated',.2105),('prevalence',.2229)]:
 assert np.isclose(((cal[col]-cal.error)**2).mean(),exp,atol=.0001)
print('PASS: 2,160 new development/test scenarios, 10,800 policy runs, paired intervals and protected gate invariant verified.')
print('PASS: configuration selector trained only on the 20 development seeds and evaluated on 40 test seeds.')
print('PASS: 480 first-tool records match original archive hashes; 200 grouped calibration predictions verified.')
