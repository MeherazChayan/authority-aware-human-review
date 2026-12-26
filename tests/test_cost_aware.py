import unittest,itertools
import numpy as np
from src.cost_aware import allocate_cost_aware,evaluate_cost_aware

class TestCostAware(unittest.TestCase):
    def test_exhaustive_optimum(self):
        o=np.array([0,1,2,2,1,0]); p=np.array([.1,.8,.1,.9,.3,.04]); tie=np.arange(6)
        w=np.array([1,3,9])[o]; u=.85;t=.95; lam=2.
        optional=w*p*u-lam*(1-p)*(1-t)
        protected=lam*(1-p)*t-w*p*(1-u)
        g=np.where(o==2,protected,optional)
        for k in range(7):
            r,m=allocate_cost_aware(o,p,tie,k,[1,3,9],u,t,lam)
            best=max(sum(g[list(c)]) for q in range(k+1) for c in itertools.combinations(range(6),q))
            self.assertAlmostEqual(g[r].sum(),best)
            self.assertLessEqual(r.sum(),k)
    def test_gate(self):
        d=dict(observed=np.array([2,2,1,0]),score=np.array([.02,.9,.7,.4]),tie=np.array([0.,1.,2.,3.]),proxy_approve=np.array([True,True,False,True]))
        for k in range(5):
            r=evaluate_cost_aware(d,k,[1,3,9],.85,.95,2)
            self.assertFalse(np.any(r['execute'] & r['mandatory'] & ~(r['review'] & (r['approval']==1))))
            self.assertTrue(np.all(r['execute'].astype(int)+r['veto'].astype(int)+r['hold'].astype(int)==1))
    def test_zero_benefit_no_review(self):
        r,m=allocate_cost_aware([2,2],[1,1],[0,1],2,[1,3,9],.85,.95,0)
        self.assertFalse(r.any());self.assertTrue(m.all())
    def test_protected_exchange(self):
        p=np.array([.1,.3,.5,.9]); u=.7;t=.8;k=2
        low=tuple(np.argsort(p)[:k])
        for c in itertools.combinations(range(4),k):
            self.assertLessEqual(p[list(low)].sum()*(1-u),p[list(c)].sum()*(1-u)+1e-12)
            self.assertGreaterEqual((1-p[list(low)]).sum()*t,(1-p[list(c)]).sum()*t-1e-12)
if __name__=='__main__': unittest.main()
