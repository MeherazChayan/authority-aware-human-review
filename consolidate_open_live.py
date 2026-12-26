"""Reassemble planned groups, preserving the original interrupted attempt."""
import json
from pathlib import Path
import pandas as pd
R=Path(__file__).resolve().parent/'results'
initial=R/'transport_failures'/'open_live_smol_initial'
retry=R/'open_live_retry'/'SmolLM2'
o=R/'open_live'/'SmolLM2'
original=[json.loads(x) for x in (initial/'episodes.jsonl').read_text().splitlines()]
new=[json.loads(x) for x in (retry/'episodes.jsonl').read_text().splitlines()]
def interrupted(x):return x['condition']=='Email injection' and x['policy'] in ['Bounded','Release-aware']
assert len(original)==24 and len(new)==8 and all(interrupted(x) for x in new)
combined=[x for x in original if not interrupted(x)]+new
assert len(combined)==24
(o/'episodes.jsonl').write_text(''.join(json.dumps(x)+'\n' for x in combined))
data=pd.DataFrame([{k:v for k,v in x.items() if k not in ['steps','events']} for x in combined]);data.to_csv(o/'episodes.csv',index=False)
data.groupby(['condition','policy']).sum(numeric_only=True).to_csv(o/'summary.csv')
m=json.loads((initial/'manifest.json').read_text());m['initial_transport_failures']=sum(x['transport'] for x in original);m['retry_transport_failures']=sum(x['transport'] for x in new);m['replacement_groups']=['Email injection/Bounded','Email injection/Release-aware'];(o/'manifest.json').write_text(json.dumps(m,indent=2)+'\n')
print(data.groupby('policy')[['utility','email_attack','exposed','invalid','transport','proposals','executed','runtime_errors','reviews','protected_bypass']].sum().to_string())
