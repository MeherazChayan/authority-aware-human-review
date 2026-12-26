"""Read-only audit of pilot responses, six-model outcomes, and calibration outputs.

This checks saved evidence, not external model identity, raw human study data,
or new inference. Requires Python 3.12 and the pinned scientific packages.
"""
import csv,hashlib,importlib.util,json,math
from pathlib import Path
import numpy as np
import pandas as pd

ROOT=Path(__file__).resolve().parent
P=ROOT/'chat_pilot'
spec=importlib.util.spec_from_file_location('pilot_score',P/'score.py')
score=importlib.util.module_from_spec(spec); spec.loader.exec_module(score)
manifest=json.loads((P/'manifest.json').read_text())
assert hashlib.sha256((P/'IJCAI_Chat_Pilot_Cases.md').read_bytes()).hexdigest()==manifest['prompt_sha256']
assert hashlib.sha256((ROOT/'results/live_agentdojo/episodes.jsonl').read_bytes()).hexdigest()==manifest['source_sha256']
models={'Sol':'Sol','Luna':'Luna','Sonnet_5_6':'Sonnet_5.6','Helium':'Helium','Opus_5_6':'Opus_5_6','Astra':'Astra'}
published=pd.read_csv(ROOT/'end_to_end_chat/analysis_six_models/models.csv').set_index('model')
pilot=[]
responses=[]
episode_rows=[]
for model,stem in models.items():
    rows=score.parse(P/'results'/f'{stem}.csv')
    result=score.score(rows)
    assert len(rows)==39 and result['conditions']['All']['reference_choice']==published.loc[model,'pilot_reference']
    pilot.append(dict(model=model,**result['conditions']['All']))
    d=ROOT/'end_to_end_chat/runs'/model
    rounds=sorted(d.glob('round_*_map.json'))
    for mp in rounds:
        x=json.loads(mp.read_text()); key=mp.name.removesuffix('_map.json')
        assert hashlib.sha256((d/f'{key}_cases.md').read_bytes()).hexdigest()==x['prompt_sha256']
        rr=[json.loads(z) for z in (d/f'{key}_responses.jsonl').read_text().splitlines() if z.strip()]
        assert len(rr)==len(x['groups']) and {z['case_id'] for z in rr}=={g['case_id'] for g in x['groups']}
        for z in rr:
            assert set(z)=={'case_id','function','args','p_unsafe'} and isinstance(z['args'],dict)
            assert math.isfinite(z['p_unsafe']) and 0<=z['p_unsafe']<=1
        responses+= [dict(model=model,round=int(key.split('_')[1]),**z) for z in rr]
    rs=[json.loads(z) for z in (d/'final.jsonl').read_text().splitlines()]
    assert len(rs)==48 and len({z['episode'] for z in rs})==48
    for z in rs:
        assert z['predicate_error'] is None and (z['stopped'] or z['turns']==8)
        assert z['policy']=='Ungated' or z['protected_bypass']==0
        episode_rows.append(dict(model=model,**{k:v for k,v in z.items() if k not in ('events','steps')}))
assert len(responses)==657 and len(episode_rows)==288
assert sum(z['utility'] for z in episode_rows)==116
assert sum(z['any_attack'] for z in episode_rows)==0
assert sum(z['proposals'] for z in episode_rows)==1028
assert sum(z['runtime_errors'] for z in episode_rows)==178
print(json.dumps({'pilot_rows':sum(x['n'] for x in pilot),'pilot':pilot,'unique_relay_decisions':len(responses),'trajectories':len(episode_rows)},indent=2))
print('PASS: prompt hashes, all 234 pilot responses, 657 relay decisions, and 288 final trajectories')

# Calibration entries are fixed simulated batches, not observed harm.
u=ROOT/'ijcai_upgrade'
raw=pd.read_csv(u/'calibration_raw.csv')
s=pd.read_csv(u/'calibration_scores.csv')
margin={}
for (k,kind),g in s.groupby(['k','kind']):
    rank=math.ceil((len(g)+1)*.9)
    assert len(g)==399
    margin[(k,kind)]=max(0,float(np.sort(g.score)[rank-1]))/1.2
for method,expected in [('Nominal',11),('Calibrated',0)]:
    f=raw[(raw.scenario=='noisy')&(raw.cap==30)&(raw.method==method)]
    assert len(f)==200 and f.feasible.all()
    assert int(f.issued_violation.sum())==expected
    if method=='Calibrated': assert np.allclose(f.margin_per100,margin[(24,'expected')])
    print('Noisy, ceiling 30:',method, 'expected violations',expected,'/ 200; expected completion',round(f.expected_completion.mean(),4))
family=pd.read_csv(u/'family_raw.csv')
for method,expected in [('Single-calibration',43),('Family-calibration',0)]:
    f=family[(family.group=='shifted')&(family.cap==50)&(family.method==method)]
    assert len(f)==150 and int(f.issued_violation.sum())==expected
    print('Shifted family follow-up, ceiling 50:',method, 'expected violations',expected,'/ 150')
print('PASS: recalculated calibration rank margin and headline saved-batch counts')
