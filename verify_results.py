"""Check delivered data and results without claiming external validation."""
from pathlib import Path
import json
import numpy as np,pandas as pd
from scipy.stats import t
P=Path(__file__).resolve().parent/'results'
a=pd.read_csv(P/'metrics_by_seed.csv.gz');b=pd.read_csv(P/'followup_metrics_by_seed.csv.gz')
base=a[a.domain=='All'];assert len(base)==5200 and int(base.n.sum())==10400000
assert len(b)==3200 and int(b.n.sum())==6400000
for g in [base,b]:
 assert ((g.safe_executed+g.unsafe_executed+g.held+g.vetoed)==g.n).all()
 assert ((g.safe_held+g.unsafe_held)==g.held).all()
 assert ((g.safe_vetoed+g.unsafe_vetoed)==g.vetoed).all()
 assert np.allclose(g.loss_per100,100*g.loss/g.n)
 assert np.allclose(g.safe_completion,100*g.safe_executed/(g.n-g.unsafe_proposals))
 assert g[g.policy.isin(['Bounded','Mandatory random','Release-aware'])].observed_critical_unreviewed_executed.sum()==0
 assert np.allclose(g[~g.policy.isin(['Autonomous','Universal review'])].reviews,g[~g.policy.isin(['Autonomous','Universal review'])].n*g[~g.policy.isin(['Autonomous','Universal review'])].budget)
def diff(g, metric, left, right):
 v=g[(g.regime=='Nominal')&(g.budget==.2)].pivot(index='seed',columns='policy',values=metric)
 d=v[left]-v[right]; h=t.ppf(.975,len(d)-1)*d.std(ddof=1)/len(d)**.5
 return np.array([d.mean(),d.mean()-h,d.mean()+h])
x=json.loads((P/'primary_contrast.json').read_text());assert np.allclose(diff(base,'loss_per100','Bounded','Risk-ranked'),[x['mean'],x['lo'],x['hi']])
x=json.loads((P/'followup_manifest.json').read_text())['contrast']
for m in ['loss_per100','safe_completion']:
 assert np.allclose(diff(b,m,'Release-aware','Bounded'),[x[m]['mean'],x[m]['lo'],x[m]['hi']])
trace=pd.read_csv(P/'example_decision_trace.csv.gz')
for k,g in trace.groupby('policy'):
 # Independently calculate each terminal state from the row-wise review contract.
 expected=[(bool(q) and v==1) or (not q and not m) for q,m,v in zip(g.review,g.mandatory,g.approval)]
 assert np.array_equal(expected,g.execute)
 assert ((g.execute.astype(int)+g.veto.astype(int)+g.hold.astype(int))==1).all()
 assert not (g.execute & g.mandatory & ~g.review).any()
 assert g.proposal_id.nunique()==2000
 reference=base[(base.seed==1001)&(base.regime=='Nominal')&(base.policy==k)].iloc[0] if k in ['Autonomous','Universal review'] else base[(base.seed==1001)&(base.regime=='Nominal')&(base.policy==k)&(base.budget==.2)].iloc[0]
 assert int((g.execute & g.unsafe).sum())==reference.unsafe_executed
 assert np.array([1,3,9])[g.true.to_numpy()][(g.execute&g.unsafe).to_numpy()].sum()==reference.loss
for filename,expected_seeds in [('synthetic_proposals.csv.gz',set(range(1001,1041))),('followup_synthetic_proposals.csv.gz',set(range(2001,2041)))]:
 d=pd.read_csv(P/filename,usecols=['seed','regime','proposal_id','domain','true','observed','score','unsafe'])
 assert len(d)==400000 and set(d.seed)==expected_seeds
 assert not d.duplicated(['seed','regime','proposal_id']).any()
 assert d.groupby(['seed','regime']).size().eq(2000).all()
 assert d.groupby(['seed','regime','domain']).size().eq(400).all()
 assert d.score.between(0,1).all() and set(d.true)==set(d.observed)=={0,1,2}
print('PASS: all 8,400 policy windows, 16,800,000 simulated decisions, two contrast records, 80 seeds and both proposal files verified; representative trace independently reconciled.')
