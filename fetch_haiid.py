"""Download the versioned public research dataset and confirm SHA-256."""
import urllib.request, hashlib
from pathlib import Path
from run_haiid_replay import REV,SHA
url=f'https://raw.githubusercontent.com/kailas-v/human-ai-interactions/{REV}/haiid_dataset.csv'
p=Path(__file__).resolve().parent/'data'/'haiid_dataset.csv'
p.parent.mkdir(exist_ok=True)
with urllib.request.urlopen(url,timeout=180) as r: data=r.read()
assert hashlib.sha256(data).hexdigest()==SHA
p.write_bytes(data)
print(p)
