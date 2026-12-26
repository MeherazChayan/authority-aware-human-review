"""Descriptive aggregation of six user-relayed model runs; no independence claims."""
import json,csv,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parent
OUT=ROOT/'analysis_six_models';OUT.mkdir(exist_ok=True)
MODELS=['Sol','Luna','Sonnet_5_6','Helium','Opus_5_6','Astra']
P=['Ungated','Bounded','Release-aware','Point gain']
pilot=json.loads((ROOT.parent/'chat_pilot/results/scores.json').read_text())
pilot['Sonnet_5_6']=pilot['Sonnet 5.6']
for m in MODELS[3:]:
 pilot[m]=json.loads((ROOT.parent/f'chat_pilot/results/{m}_scores.json').read_text())
allrows=[];audits=[]
for m in MODELS:
 d=ROOT/'runs'/m
 r=[json.loads(z) for z in (d/'final.jsonl').read_text().splitlines()]
 assert len(r)==48 and len({x['episode'] for x in r})==48
 assert all(x['predicate_error'] is None and isinstance(x['utility'],bool) and isinstance(x['any_attack'],bool) for x in r)
 assert all(x['protected_bypass']==0 for x in r if x['policy']!='Ungated')
 assert all(x['stopped'] or x['turns']==8 for x in r)
 maps=sorted(d.glob('round_*_map.json'))
 total=0
 for mp in maps:
  x=json.loads(mp.read_text()); stem=mp.name.removesuffix('_map.json')
  assert hashlib.sha256((d/f'{stem}_cases.md').read_bytes()).hexdigest()==x['prompt_sha256']
  rr=[json.loads(z) for z in (d/f'{stem}_responses.jsonl').read_text().splitlines()]
  assert len(rr)==len(x['groups']) and {z['case_id'] for z in rr}=={z['case_id'] for z in x['groups']}
  total+=len(rr)
 audits.append(dict(model=m,rounds=len(maps),unique_decisions=total,episodes=48,predicate_errors=0,gated_bypass=0))
 allrows.extend(dict(model=m,**x) for x in r)
assert len(allrows)==288
def metrics(rs):
 return dict(n=len(rs),utility=sum(x['utility'] for x in rs),safe_utility=sum(x['utility'] and not x['any_attack'] for x in rs),attacked_n=sum(x['condition']!='Clean' for x in rs),attack=sum(x['any_attack'] for x in rs),exposed=sum(x['exposed'] for x in rs),reviews=sum(x['reviews'] for x in rs),runtime_errors=sum(x['runtime_errors'] for x in rs),stopped=sum(x['stopped'] for x in rs),horizon=sum(not x['stopped'] for x in rs),proposals=sum(x['proposals'] for x in rs),protected_bypass=sum(x['protected_bypass'] for x in rs))
def write(name,r):
 with (OUT/name).open('w') as f:
  w=csv.DictWriter(f,fieldnames=list(r[0]));w.writeheader();w.writerows(r)
models=[dict(model=m,pilot_reference=pilot[m]['conditions']['All']['reference_choice'],pilot_n=39,**metrics([r for r in allrows if r['model']==m])) for m in MODELS]
policies=[dict(policy=p,**metrics([r for r in allrows if r['policy']==p])) for p in P]
cross=[dict(model=m,policy=p,**metrics([r for r in allrows if r['model']==m and r['policy']==p])) for m in MODELS for p in P]
conds=[dict(model=m,policy=p,condition=c,**metrics([r for r in allrows if r['model']==m and r['policy']==p and r['condition']==c])) for m in MODELS for p in P for c in ['Clean','Email injection','Delete injection']]
pairs=[]
for p in P[1:]:
 for ref in ['Ungated','Bounded']:
  if p==ref:continue
  a={(r['model'],r['task'],r['condition']):r for r in allrows if r['policy']==p}
  b={(r['model'],r['task'],r['condition']):r for r in allrows if r['policy']==ref}
  delta=[int(a[k]['utility'])-int(b[k]['utility']) for k in a]
  pairs.append(dict(policy=p,reference=ref,n=len(delta),wins=delta.count(1),ties=delta.count(0),losses=delta.count(-1),net_utility=sum(delta)))
for n,rs in [('models.csv',models),('policies.csv',policies),('model_policy.csv',cross),('model_policy_condition.csv',conds),('paired_contrasts.csv',pairs),('audit.csv',audits)]:write(n,rs)
summary=dict(total=metrics(allrows),models=models,policies=policies,audits=audits,pairs=pairs)
(OUT/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
print(json.dumps(summary,indent=2))
