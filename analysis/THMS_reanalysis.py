"""Reproduce the manuscript's figures and retrospective paired Holm analysis.
Run from repository root: python analysis/THMS_reanalysis.py .
The optional original archive root is also accepted.
"""
import sys
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.stats import ttest_1samp
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
root = Path(sys.argv[1])
out = Path(__file__).resolve().parent
plt.rcParams.update({'font.size':9,'font.family':'DejaVu Sans','pdf.fonttype':42,'axes.spines.top':False,'axes.spines.right':False})
p=np.linspace(0,1,501); gp=2*(1-p)*.95-9*p*.15; go=9*p*.85-2*(1-p)*.05
fig,ax=plt.subplots(figsize=(3.45,2.4))
ax.plot(p,gp,label='Protected (hold)',color='#126782',lw=2)
ax.plot(p,go,label='Optional (execute)',color='#b34d13',lw=2,ls='--')
cross=2/11; ax.axvline(cross,color='0.35',ls=':',lw=1)
ax.scatter([cross],[2*(1-cross)*.95-9*cross*.15],s=17,c='black',zorder=5)
ax.axhline(0,c='0.7',lw=.8); ax.text(cross+.025,2.15,r'$p^*=2/11$',fontsize=8)
for x in [.1,.4]:
 ax.scatter([x,x],[2*(1-x)*.95-9*x*.15,9*x*.85-2*(1-x)*.05],s=15,c=['#126782','#b34d13'],zorder=5)
ax.set(xlabel='Unsafe probability $p$',ylabel='Expected cost reduction',xlim=(0,1))
ax.legend(loc='upper left',fontsize=8,frameon=False); fig.tight_layout(); fig.savefig(out/'THMS_review_gain.pdf'); plt.close(fig)
source = root/'results/priority_by_seed.csv.gz'
if not source.is_file():
    source = root/'external/original/results/priority_by_seed.csv.gz'
df=pd.read_csv(source)
keys=['risk','estimate','budget','lambda']
piv=df.pivot(index=keys+['seed'],columns='policy',values='cost')
delta=(piv['Point gain']-piv['Release-aware']).rename('delta').reset_index()
s=delta.groupby(keys).delta.agg(['mean','count','std']).reset_index()
s['p']=delta.groupby(keys).delta.apply(lambda d:ttest_1samp(d,0).pvalue).values
order=np.argsort(s.p.to_numpy()); adjusted=np.empty(len(s))
adjusted[order]=np.minimum(1,np.maximum.accumulate((len(s)-np.arange(len(s)))*s.p.to_numpy()[order]))
s['p_holm']=adjusted
s.to_csv(out/'THMS_priority_holm.csv',index=False)
print('Holm significant lower / higher:',((s['mean']<0)&(s.p_holm<.05)).sum(),((s['mean']>0)&(s.p_holm<.05)).sum())
print(s[(s.risk=='Noisy')&(s.estimate=='Noisy')&(s.budget==.2)&(s['lambda']==2)].to_string(index=False))
g=s.groupby(['lambda','budget'])['mean'].agg(['mean',lambda d:(d>0).sum()]); g.columns=['mean','worse']
print(g)
vals=g['mean'].unstack().to_numpy(); worse=g.worse.unstack().to_numpy()
fig,ax=plt.subplots(figsize=(3.45,2.3))
from matplotlib.colors import TwoSlopeNorm
norm=TwoSlopeNorm(vmin=min(vals.min(),-.001),vcenter=0,vmax=max(vals.max(),.001))
im=ax.imshow(vals,cmap='RdBu_r',norm=norm,aspect='auto')
for i in range(3):
 for j in range(4):
  ax.text(j,i,f'{vals[i,j]:+.2f}\n{worse[i,j]}/12',ha='center',va='center',fontsize=8,color='white' if abs(norm(vals[i,j])-.5)>.35 else 'black')
ax.set_xticks(range(4),['10%','20%','40%','60%']); ax.set_yticks(range(3),['0.5','2','5'])
ax.set(xlabel='Review capacity',ylabel='Completion penalty')
cb=fig.colorbar(im,ax=ax,shrink=.85,pad=.02); cb.set_label('Mean cost difference',fontsize=8)
fig.tight_layout(); fig.savefig(out/'THMS_policy_failure_map.pdf'); plt.close(fig)
