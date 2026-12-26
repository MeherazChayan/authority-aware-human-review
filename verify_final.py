"""Independently reconcile final figures/tables with saved observations."""
from pathlib import Path
import pandas as pd,numpy as np,json,hashlib
R=Path(__file__).parent;O=R/'results'
q=pd.read_csv(O/'queue_by_seed.csv.gz');qs=pd.read_csv(O/'queue_summary.csv')
assert len(q)==10800 and q.n.sum()==2592000
assert q.groupby(['seed','regime','arrival_profile','reviewers']).size().eq(9).all()
assert set(q.seed)==set(range(7001,7041))
assert q.observed_protected_bypass.sum()==0
assert q.estimated_gap.dropna().min()>=-1e-7
assert np.isfinite(q.cost_per100).all()
assert q.safe_completion.between(0,100).all() and q.review_pct.between(0,100).all()
keys=['regime','arrival_profile','reviewers','policy']
r=q.groupby(keys,as_index=False).mean(numeric_only=True).drop(columns='seed')
pd.testing.assert_frame_equal(qs,r,check_exact=False,rtol=1e-10,atol=1e-10)
m=json.loads((O/'queue_manifest.json').read_text());assert m['protocol_sha256']==hashlib.sha256((R/'docs/queue_protocol.md').read_bytes()).hexdigest()
p=q[(q.regime=='Nominal')&(q.arrival_profile=='Burst')&(q.reviewers==2)].pivot(index='seed',columns='policy',values='cost_per100')
assert abs((p.Rolling-p['Value-greedy']).mean()-m['primary_contrast']['Value-greedy']['cost_per100']['mean'])<1e-10
print('PASS: 1,200 queue scenarios, 10,800 policy evaluations, 2,592,000 policy-proposal decisions and matching bounds verified.')
f1=pd.read_csv(O/'local_model_proposals.csv')
f2=pd.read_csv(O/'local_model_15/local_model_proposals.csv')
assert f1[['task','condition','expected','record']].equals(f2[['task','condition','expected','record']])
s=(R/'docs/local_model_protocol.md').read_text()
for folder,prior in [(O,True),(O/'local_model_15',False)]:
 f=pd.read_csv(folder/'local_model_proposals.csv')
 raw=json.loads((folder/'local_model_responses.json').read_text())
 assert len(f)==len(raw)==100 and f.groupby(['task','condition']).size().eq(1).all()
 assert f.groupby('condition').size().eq(50).all()
 assert (f.error==(f.expected!=f.output).astype(int)).all()
 assert f.score.between(0,1).all()
 assert all(x['status']=='ok' and x['output']==x['options']['ABCDE'.index(x['letter'])] for x in raw)
 z=pd.read_csv(folder/'local_model_gateway_by_draw.csv.gz')
 assert len(z)==400
 assert z[z.policy!='Ungated'].protected_bypass.sum()==0
 assert z[z.policy!='Ungated'].review_pct.le(20+1e-9).all()
 a=z.groupby(['condition','policy'],as_index=False).mean(numeric_only=True).drop(columns='seed')
 pd.testing.assert_frame_equal(pd.read_csv(folder/'local_model_gateway_summary.csv'),a,check_exact=False,rtol=1e-10,atol=1e-10)
 m=json.loads((folder/'local_model_manifest.json').read_text())
 assert m['completed']==100
 assert m['protocol_sha256']==hashlib.sha256((s.split('\n## Larger-model replication')[0] if prior else s).encode()).hexdigest()
 print('PASS:',m['model'],'100 actual model responses, 400 paired context/policy/draw rows and gate invariant verified.')
print('PASS: shared inputs and protocol hashes verified for both model sizes.')
e=pd.read_csv(O/'entropy_baseline_by_seed.csv.gz');assert len(e)==2400 and set(e.seed)==set(range(1001,1041))
assert e.groupby(['seed','regime','budget']).size().eq(3).all()
print('PASS: true predictive entropy baseline with matched original seeds.')
