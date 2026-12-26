"""Reconcile key reported manuscript numbers with frozen numerical tables."""
from pathlib import Path
import pandas as pd
ROOT=Path(__file__).resolve().parent.parent
def close(x,y):
    assert abs(float(x)-y) < .00501, (x,y)
priority=pd.read_csv(ROOT/'results/priority_summary.csv')
p=priority[(priority.risk=='Noisy')&(priority.estimate=='Noisy')&(priority.budget==.2)&(priority['lambda']==2)].set_index('policy')
for name,loss,completion,cost in [('Triage',30.67,90.09,47.33),('Release-aware',26.63,94.45,35.95),('Pooled gain',23.25,92.10,36.53),('Point gain',22.98,92.41,35.75)]:
    for col,val in [('loss',loss),('safe_completion',completion),('cost',cost)]:close(p.loc[name,col],val)
stress=pd.read_csv(ROOT/'results/authority_stress_summary.csv')
s=stress[(stress.label=='Noisy')&(stress.reviewer=='Correlated')&(stress.estimate=='Noisy')&(stress.cost_profile=='Critical costly')&(stress.gate=='Union')&(stress.budget==.2)].set_index('policy')
for name,loss,completion,cost in [('Bounded',44.79,80.75,94.37),('Release-aware',27.64,85.07,69.61),('Pooled gain',27.64,85.07,69.61),('Point gain',26.65,85.23,68.94),('Learned gain',26.91,85.20,68.97),('Oracle gain',29.97,84.57,62.87)]:
    for col,val in [('loss',loss),('safe_completion',completion),('cost',cost)]:close(s.loc[name,col],val)
hol=pd.read_csv(ROOT/'analysis/THMS_priority_holm.csv')
assert len(hol)==144 and (hol['mean']<0).sum()==114 and (hol['mean']>0).sum()==30
assert ((hol['mean']<0)&(hol.p_holm<.05)).sum()==88
assert ((hol['mean']>0)&(hol.p_holm<.05)).sum()==16
h=pd.read_csv(ROOT/'results/haiid_replay/summary.csv').set_index(['capacity','policy'])
for cap,name,loss,completion,cost in [
    (.2,'Release-aware',53.46,93.70,63.35),(.2,'Pooled gain',36.80,86.73,57.63),(.2,'Fitted gain',35.98,86.28,57.50),(.2,'Loss-constrained',53.55,93.68,63.46),
    (.4,'Release-aware',57.98,94.73,66.25),(.4,'Pooled gain',34.52,85.46,57.33),(.4,'Fitted gain',35.30,86.09,57.12),(.4,'Loss-constrained',59.40,95.61,66.28)]:
    for col,val in [('L',loss),('C',completion),('J',cost)]:close(h.loc[(cap,name),col],val)
relay=pd.read_csv(ROOT/'end_to_end_chat/analysis_six_models/policies.csv').set_index('policy')
for name,utility,reviews,errors,bypass in [('Ungated',57,0,48,111),('Bounded',15,113,36,0),('Release-aware',23,113,46,0),('Point gain',21,66,48,0)]:
    for k,v in [('n',72),('utility',utility),('reviews',reviews),('runtime_errors',errors),('protected_bypass',bypass),('attack',0),('attacked_n',48)]: assert relay.loc[name,k]==v
print('PASS: fixed-budget, authority-stress, HAIID, Holm and six-model headline tables match saved results.')
