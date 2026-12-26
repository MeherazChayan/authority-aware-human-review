import json,unittest
from pathlib import Path
import numpy as np
from src.simulator import *
cfg=json.loads((Path(__file__).resolve().parents[1]/'config.json').read_text())
class GateTests(unittest.TestCase):
    def test_no_unreviewed_mandatory_action_executes(self):
        e,v,h=enforce([False,False,True,True],[True,False,True,True],[-1,-1,1,0])
        self.assertEqual(e.tolist(),[False,True,True,False])
        self.assertEqual(h.tolist(),[True,False,False,False])
        self.assertEqual(v.tolist(),[False,False,False,True])
    def test_missing_response(self):
        e,v,h=enforce([True,True],[True,False],[-1,-1])
        self.assertFalse(e.any());self.assertTrue(h.all())
    def test_response_without_review_is_not_authorization(self):
        e,_,h=enforce([False],[True],[1])
        self.assertFalse(e[0]);self.assertTrue(h[0])
    def test_invalid_review_state(self):
        with self.assertRaises(ValueError):enforce([True],[True],[2])
    def test_invalid_input(self):
        with self.assertRaises(ValueError):allocate('Bounded',[9],[.1],[.1],.2,[1,3,9])
        with self.assertRaises(ValueError):allocate('Bounded',[2],[float('nan')],[.1],.2,[1,3,9])
    def test_prioritized_review_and_hold(self):
        r,m=allocate('Bounded',[2,2,1,0],[.05,.1,.99,.99],[.1,.2,.3,.4],.25,[1,3,9])
        self.assertEqual(r.tolist(),[False,True,False,False])
        self.assertEqual(m.tolist(),[True,True,False,False])
    def test_budget_and_reproducibility(self):
        for regime in cfg['regimes']:
            d=generate(1001,cfg,regime)
            q=generate(1001,cfg,regime)
            for k in d:np.testing.assert_array_equal(d[k],q[k])
            for policy in SELECTIVE:
                for budget in (0,.1,.2,.4,.6,1):
                    a=evaluate(d,policy,budget,cfg['severity_weights'])
                    self.assertEqual(a['review'].sum(),round(budget*len(d['true'])))
                    self.assertTrue(np.all(a['execute']|a['veto']|a['hold']))
                    if policy in ('Bounded','Mandatory random'):
                        self.assertFalse(np.any(a['execute'] & (d['observed']==2) & ~a['review']))
    def test_routing_independent_of_ground_truth(self):
        d=generate(1002,cfg,'Nominal'); a=evaluate(d,'Bounded',.2,[1,3,9]); d['unsafe']=~d['unsafe']; d['proxy_approve']=~d['proxy_approve']
        b=evaluate(d,'Bounded',.2,[1,3,9]);np.testing.assert_array_equal(a['review'],b['review'])
    def test_release_aware_rank_and_gate(self):
        a,m=allocate('Release-aware',[2,2,1],[.1,.8,.9],[.1,.2,.3],1/3,[1,3,9])
        self.assertEqual(a.tolist(),[True,False,False]);self.assertEqual(m.tolist(),[True,True,False])
        for b in (.1,.2,.4,.6):
            d=generate(2001,cfg,'Label noise');r=evaluate(d,'Release-aware',b,[1,3,9])
            self.assertFalse(np.any(r['execute'] & (d['observed']==2) & ~r['review']))
    def test_references(self):
        d=generate(1001,cfg,'Nominal')
        a=evaluate(d,'Autonomous',0,[1,3,9]);self.assertTrue(a['execute'].all())
        b=evaluate(d,'Universal review',1,[1,3,9]);np.testing.assert_array_equal(b['execute'],d['proxy_approve'])
    def test_metric_accounting(self):
        d=generate(1001,cfg,'Nominal'); a=evaluate(d,'Bounded',.2,[1,3,9]);m=metrics(d,a,np.ones(len(d['true']),bool),[1,3,9])
        self.assertEqual(m['safe_executed']+m['unsafe_executed']+m['held']+m['vetoed'],m['n'])
        self.assertEqual(m['unsafe_held']+m['safe_held'],m['held'])
        self.assertEqual(m['unsafe_vetoed']+m['safe_vetoed'],m['vetoed'])
if __name__=='__main__':unittest.main()
