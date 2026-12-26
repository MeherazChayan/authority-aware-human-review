"""Recalculate figure cluster geometry from the original mean-loss tables."""
from pathlib import Path
import json
import numpy as np
import pandas as pd
from scipy.cluster.hierarchy import linkage, leaves_list
R=Path(__file__).parent/'results'
audit=json.loads((R/'clustering_audit.json').read_text())
for i, entry in enumerate(audit):
    f=pd.read_csv(R/('summary.csv' if i==0 else 'followup_summary.csv'))
    if i==0: f=f[f.domain=='All']
    f=f[np.isclose(f.budget,.2)]
    matrix=f.pivot(index='regime',columns='policy',values='loss_per100').loc[entry['rows'],entry['columns']]
    assert np.allclose(matrix.to_numpy(),entry['values'])
    z=linkage(matrix.to_numpy(),method='average',metric='euclidean')
    heights=z[:,2]/z[-1,2]
    assert np.allclose(heights,entry['normalised_recomputed_branch_heights'])
    assert np.max(np.abs(heights-entry['normalised_pdf_branch_heights']))<.0002
    print(entry['figure'], 'PASS: loss matrix and normalised dendrogram heights match')
