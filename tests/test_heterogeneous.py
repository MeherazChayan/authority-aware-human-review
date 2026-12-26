import unittest,json
from pathlib import Path
import numpy as np
from src.heterogeneous import workload,rates,dispatch,simulate,REGIMES,POLICIES
class Heterogeneous(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.cfg=json.loads((Path(__file__).resolve().parents[1]/'config.json').read_text())
 def test_deterministic_policy_outcomes(self):
  a=workload(12001,self.cfg,'Burst');b=workload(12001,self.cfg,'Burst')
  for regime in REGIMES:
   for policy in POLICIES:
    x=simulate(a,3,regime,policy,2);y=simulate(b,3,regime,policy,2)
    self.assertEqual(x,y);self.assertEqual(x['bypass'],0)
 def test_dispatch_label_independence(self):
  d=workload(12003,self.cfg,'Burst');tick=10;ids=np.flatnonzero((d['arrival']<=tick)&(d['deadline']>tick));free=np.array([0,1,2])
  for policy in POLICIES:
   a=dispatch(d,ids,free,tick,np.array([1,6,3]),'Load and reliance',policy,2)
   v={**d,'unsafe':~d['unsafe'],'true':2-d['true'],'draw':1-d['draw']}
   b=dispatch(v,ids,free,tick,np.array([1,6,3]),'Load and reliance',policy,2)
   self.assertEqual(a,b);self.assertEqual(len(a),len(set(i for i,j in a)));self.assertEqual(len(a),len(set(j for i,j in a)))
   self.assertTrue(all(tick+d['duration'][i,j]<=d['deadline'][i] for i,j in a))
 def test_load_rate(self):
  d=workload(12004,self.cfg,'Steady');ids=np.arange(5);j=np.array([0])
  lo=rates(d,ids,j,[0],'Load and reliance');hi=rates(d,ids,j,[8],'Load and reliance')
  self.assertTrue(np.all(lo[0]>hi[0]));self.assertTrue(np.all(lo[1]>hi[1]))
if __name__=='__main__':unittest.main()
