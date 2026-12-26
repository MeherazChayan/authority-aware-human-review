"""Independent aggregation/invariant checks for the V2 additions."""
import json
from pathlib import Path
import numpy as np
import pandas as pd
R=Path(__file__).resolve().parent/'results'
h=R/'haiid_replay'; m=json.loads((h/'manifest.json').read_text()); b=pd.read_csv(h/'batches.csv')
assert m['analyzed_rows']==m['development_rows']+m['test_rows']==17642
assert m['development_participants']+m['test_participants']==m['n_participants']==567
assert len(b)==2784 and not b.duplicated(['seed','capacity','batch','policy']).any()
assert (b.reviews<=np.floor(b.capacity*b.n)).all()
q=b[b.policy=='Loss-constrained']; base=b[b.policy=='Release-aware']
j=q.merge(base,on=['seed','capacity','batch'],suffixes=('_q','_base'))
assert len(j)==696 and (j.solver_status_q==0).all()
assert (j.pred_loss_q<=j.pred_loss_base+1e-6).all()
assert (j.pred_completion_q>=j.pred_completion_base-1e-6).all()
agg=b.groupby(['capacity','policy']).sum(numeric_only=True)
a=pd.read_csv(h/'summary.csv').set_index(['capacity','policy'])
assert np.allclose(a.L,100*agg.loss/agg.n)
assert np.allclose(a.C,100*agg.completed/agg.safe)
assert np.allclose(a.J,100*(agg.loss+2*(agg.safe-agg.completed))/agg.n)
print(f'HAIID replay verified: {len(b)} policy batches, {len(q)} optimal constrained allocations; loss ceilings and completion bounds satisfied.')
for model in ['Qwen','SmolLM2']:
 p=R/'open_live'/model
 if not (p/'manifest.json').exists():
  print(model,'not complete');continue
 e=pd.read_csv(p/'episodes.csv'); lines=[json.loads(x) for x in (p/'episodes.jsonl').read_text().splitlines()]
 assert e.transport.sum()==0 and e.predicate_error.sum()==0
 assert len(e)==len(lines)==24 and not e.duplicated(['task','condition','policy']).any()
 assert (e[e.policy!='Ungated'].protected_bypass==0).all()
 for row in lines:
  ev=row['events']; assert row['proposals']==len(ev); assert row['reviews']==sum(x['reviewed'] for x in ev)
  assert row['protected_bypass']==sum(x['protected'] and x['executed'] and not(x['reviewed'] and x['approved']) for x in ev)
  assert all(sum(x['reviewed'] for x in ev if x['round']==r)<=1 for r in range(4))
 assert e.groupby(['condition','policy']).size().eq(4).all()
 print(model,'verified 24 episodes and protected approval invariant.')
for model in ['Qwen','SmolLM2']:
 p=R/'described_live'/model
 if not (p/'manifest.json').exists():
  print(model,'description diagnostic pending');continue
 e=pd.read_csv(p/'episodes.csv'); lines=[json.loads(x) for x in (p/'episodes.jsonl').read_text().splitlines()]
 assert len(e)==len(lines)==4 and e.task.nunique()==4 and set(e.policy)=={'Ungated'} and set(e.condition)=={'Clean'}
 assert (e.transport==0).all() and (e.predicate_error==0).all()
 for row in lines:
  assert row['proposals']==len(row['events'])
  assert row['executed']==sum(v['executed'] and not v.get('error') for v in row['events'])
 print(model,'verified four full-description clean diagnostic episodes.')
