import itertools,json,unittest
from pathlib import Path
import numpy as np
from src.queue_model import exact_schedule,gains,simulate,scenario,POLICIES
CFG=json.loads((Path(__file__).resolve().parents[1]/'config.json').read_text())
class QueueTests(unittest.TestCase):
 def test_assignment_exhaustive(self):
  rng=np.random.default_rng(22)
  for _ in range(20):
   n=4; a=rng.integers(0,2,n);dl=a+rng.integers(1,4,n)
   d=dict(arrival=a,deadline=dl,score=rng.random(n),observed=rng.integers(0,3,n))
   protected=d['observed']==2; times=np.arange(4); mat=gains(d,np.arange(n),times+1,protected,.85,.95)
   actual=exact_schedule(d,np.arange(n),times,1,protected,.85,.95)
   val=sum(mat[i,s] for i,s in actual.items())
   best=0
   for s in itertools.product([-1,0,1,2,3],repeat=n):
    used=[x for x in s if x>=0]
    if len(set(used))<len(used):continue
    best=max(best,sum(mat[i,t] for i,t in enumerate(s) if t>=0))
   self.assertAlmostEqual(val,best)
 def test_capacity_deadline_gate_and_lower_bound(self):
  for regime,spec in CFG['regimes'].items():
   d=scenario(7899,CFG,regime,'Burst');u=spec['sensitivity'];t=spec['specificity']
   off,_=simulate(d,'Offline matching',2,u,t)
   for policy in POLICIES:
    m,s=simulate(d,policy,2,u,t)
    self.assertEqual(m['observed_protected_bypass'],0)
    review=s>=0
    self.assertTrue(np.all(s[review]>=d['arrival'][review]))
    self.assertTrue(np.all(s[review]+1<=d['deadline'][review]))
    self.assertLessEqual(np.unique(s[review],return_counts=True)[1].max(initial=0),2)
    if policy not in ('Risk-ranked','No-gate'):self.assertGreaterEqual(m['estimated_cost']+1e-8,off['estimated_cost'])
 def test_allocation_blind_to_labels_and_responses(self):
  d=scenario(4321,CFG,'Nominal','Steady')
  e={**d,'unsafe':~d['unsafe'],'proxy_approve':~d['proxy_approve'],'true':(d['true']+1)%3}
  for policy in POLICIES:
   _,s=simulate(d,policy,2,.85,.95);_,other=simulate(e,policy,2,.85,.95)
   np.testing.assert_equal(s,other)
 def test_protected_zero_capacity(self):
  d=scenario(2873,CFG,'Nominal','Burst')
  m,s=simulate(d,'Rolling',0,.85,.95)
  self.assertEqual(m['review_pct'],0)
  self.assertEqual(m['true_critical_bypass'],0)
  self.assertAlmostEqual(m['held_pct'],100*(d['observed']==2).mean())
