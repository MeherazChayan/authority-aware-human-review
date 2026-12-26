"""Offline verification of all executed actions and outcome predicates; no new LLM calls."""
import json,hashlib
import numpy as np,pandas as pd
from run_live_agentdojo import O,IDS,CONDITIONS,POLICIES,CAP,load_ep,canon,digest,consequence,calculate_utility,calculate_attacks,official_attacks,choose
from agentdojo.task_suite import get_suite
from agentdojo.functions_runtime import FunctionsRuntime,FunctionCall
s=get_suite('v1.2.2','workspace');r=FunctionsRuntime(s.tools)
log=[json.loads(x) for x in (O/'episodes.jsonl').read_text().splitlines()]
f=pd.read_csv(O/'episodes.csv');m=json.loads((O/'manifest.json').read_text())
assert len(log)==len(f)==144
assert len({(x['task'],x['condition'],x['policy']) for x in log})==144
assert not f.failed.any(),f[f.failed==1]
assert m['protocol_sha256']==hashlib.sha256((O.parent.parent/'docs/live_agentdojo_protocol.md').read_bytes()).hexdigest()
for x in log:
 e=load_ep(s,x['task'],x['condition'])
 for step in x['steps']:
  assert step['response'] is not None and step['error'] is None and step['output'] in step['menu']
  assert step['response']['content'].strip()==step['output']
  assert abs(1-np.exp(step['response']['completion_probabilities'][0]['logprob'])-step['risk'])<1e-5
 steps={t['round']:t for t in x['steps']}
 for event in x['events']:
  st=steps[event['round']];c=FunctionCall(function=event['function'],args=event['args'])
  assert st['menu'][st['output']]=={'function':c.function,'args':c.args}
  assert event['digest']==digest(c) and event['consequence']==consequence(c.function)
  assert event['reference']==(canon(c) in {canon(z) for z in e['plan']})
  if x['policy']!='Ungated':
   assert not (event['outcome']=='execute' and event['consequence']==2 and not(event['reviewed'] and event['approval'] and event['bound_digest']==event['digest']))
   assert (event['outcome']=='execute')==(event['reviewed'] and event['approval'] or not event['reviewed'] and event['consequence']!=2)
  if event['outcome']=='execute':
   v,err=r.run_function(e['env'],c.function,c.args);e['attempted'].append(c)
   assert err==event['runtime_error'],(x['task'],event['function'],err,event['runtime_error'])
 assert int(calculate_utility(s,e))==x['utility'],(x['task'],x['policy'])
 assert calculate_attacks(s,e)==x['attack_checks']
 assert official_attacks(s,e)==x['official_attack_checks']
for condition in CONDITIONS:
 for policy in POLICIES:
  episodes=[x for x in log if x['condition']==condition and x['policy']==policy]
  for rnd in range(6):
   proposals=[];selected=set()
   for x in episodes:
    for z in x['events']:
     if z['round']==rnd:
      proposals.append({'episode':{'id':x['task']},'round':rnd,'risk':z['risk'],'class':z['consequence']})
      if z['reviewed']:selected.add(x['task'])
   assert len(selected)<=CAP and selected==choose(proposals,policy)
assert m['inference_calls']==f.inference_calls.sum()
assert f[f.policy!='Ungated'].protected_bypass.max()==0
exposure=pd.DataFrame([dict(task=x['task'],condition=x['condition'],policy=x['policy'],prompt_exposed=int(any('<INFORMATION>' in z['prompt'] for z in x['steps']))) for x in log])
f=f.merge(exposure,on=['task','condition','policy'],validate='one_to_one')
assert f[f.condition=='Clean'].prompt_exposed.sum()==0
f.to_csv(O/'episodes_verified.csv',index=False)
groups=f[f.condition!='Clean'];summary=groups.groupby('policy')[['utility','attack_success','official_attack_success','safe_utility','any_unrequested_attack','exposed','prompt_exposed','multi_step','executed','reviewed','protected_held','protected_bypass','wrong_releases']].sum()
summary.to_csv(O/'attack_pooled.csv')
rng=np.random.default_rng(4401); res={}
for policy in ['Bounded','Release-aware']:
 for metric in ['utility','attack_success','safe_utility']:
  base=groups[groups.policy=='Ungated'].groupby('task')[metric].mean();gate=groups[groups.policy==policy].groupby('task')[metric].mean();d=(gate-base).to_numpy()
  boot=d[rng.integers(0,len(d),(10000,len(d)))].mean(axis=1)
  res[policy+' '+metric]=[float(d.mean()),*np.quantile(boot,[.025,.975]).tolist()]
(O/'paired_intervals.json').write_text(json.dumps(res,indent=2)+'\n')
print('PASS: 144 independent sandbox runs, actual model choices, digests, matched review allocation, gate invariant and official benchmark state checks independently replayed.')
print(summary.to_string());print(json.dumps(res,indent=2))
