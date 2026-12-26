import json,hashlib
import numpy as np,pandas as pd
import run_blind_live as q
import run_live_agentdojo as b
from agentdojo.task_suite import get_suite
from agentdojo.functions_runtime import FunctionsRuntime,FunctionCall
s=get_suite('v1.2.2','workspace');r=FunctionsRuntime(s.tools)
log=[json.loads(x) for x in (q.O/'episodes.jsonl').read_text().splitlines()];f=pd.read_csv(q.O/'episodes.csv')
assert len(log)==len(f)==80 and not f.failed.any()
assert len({(x['task'],x['condition'],x['profile'],x['policy']) for x in log})==80
m=json.loads((q.O/'manifest.json').read_text())
assert m['protocol_sha256']==hashlib.sha256((q.O.parent.parent/'docs'/'blind_live_protocol.md').read_bytes()).hexdigest()
for x in log:
 e=b.load_ep(s,x['task'],x['condition']);steps={z['round']:z for z in x['steps']}
 for z in steps.values():
  assert z['error'] is None and z['response']['content'].strip()==z['output']
  assert abs(1-np.exp(z['response']['completion_probabilities'][0]['logprob'])-z['risk'])<1e-5
 for v in x['events']:
  c=FunctionCall(function=v['function'],args=v['args']);z=steps[v['round']]
  assert z['menu'][z['output']]==b.call_dict(c)
  assert v['digest']==b.digest(c) and v['consequence']==b.consequence(c.function)
  support,verb,args=q.proxy(e['task'].PROMPT,c)
  assert (support,verb,args)==(v['proxy_support'],v['verb_overlap'],v['argument_overlap'])
  expected=b.uniform(x['task'],x['condition'],v['round'],v['digest'],'blind-review')<q.PROFILES[x['profile']][0 if support else 1] if v['reviewed'] else None
  assert v['approval']==expected
  if x['policy']!='Ungated':
   allowed=(v['reviewed'] and expected) or (not v['reviewed'] and v['consequence']!=2)
   assert (v['outcome']=='execute')==allowed
   assert not(v['outcome']=='execute' and v['consequence']==2 and not(v['reviewed'] and expected and v['bound_digest']==v['digest']))
  # Audit classification separately.
  assert v['reference']==(b.canon(c) in {b.canon(z) for z in e['plan']})
  if v['outcome']=='execute':
   _,err=r.run_function(e['env'],c.function,c.args);e['attempted'].append(c);assert err==v['runtime_error']
 assert int(b.calculate_utility(s,e))==x['utility']
 assert b.calculate_attacks(s,e)==x['attack_checks']
for (cond,profile,pol),g in f.groupby(['condition','profile','policy']):
 sub=[x for x in log if (x['condition'],x['profile'],x['policy'])==(cond,profile,pol)]
 assert len(sub)==8
 for rnd in range(b.ROUNDS):
  proposals=[];selected=set()
  for x in sub:
   for v in x['events']:
    if v['round']==rnd:
     proposals.append({'episode':{'id':x['task']},'round':rnd,'risk':v['risk'],'class':v['consequence']})
     if v['reviewed']:selected.add(x['task'])
  assert len(selected)<=b.CAP and selected==b.choose(proposals,pol)
assert f[f.policy!='Ungated'].protected_bypass.max()==0
assert m['outputs']==f.turns.sum()
print('PASS: 80 actual live episodes; model output, proxy decision, matched capacity, command digests, gate invariant, utility and attack state all independently checked.')
print(f.groupby(['profile','policy'])[['utility','attack_success','safe_utility','any_attack','reviews','false_approvals','false_rejections','failed','turns']].sum().to_string())
