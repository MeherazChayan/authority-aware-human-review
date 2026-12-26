from pathlib import Path
import numpy as np,pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import TwoSlopeNorm
ROOT=Path(__file__).resolve().parent; O=ROOT/'results'
piv=pd.read_csv(O/'extension_summary.csv').pivot(index=['regime','size','critical_odds_multiplier','penalty'],columns='policy',values='cost_per100')
v=(piv['Cost-aware']-piv['Release-aware']).rename('difference').reset_index()
s=v.groupby(['penalty','size','critical_odds_multiplier']).difference.mean().reset_index()
s.to_csv(O/'extension_figure_data.csv',index=False)
plt.rcParams.update({'font.size':10,'font.family':'DejaVu Sans','pdf.fonttype':42})
fig,axs=plt.subplots(1,3,figsize=(10.0,3.15),layout='constrained')
norm=TwoSlopeNorm(vmin=-22,vcenter=0,vmax=22)
for i,lam in enumerate([.5,2,5]):
 a=s[s.penalty==lam].pivot(index='size',columns='critical_odds_multiplier',values='difference').loc[[1000,2000,4000],[.5,1.,2.]].values
 ax=axs[i]; im=ax.imshow(a,cmap='RdBu_r',norm=norm,aspect='auto')
 for rr in range(3):
  for cc in range(3):
   val=a[rr,cc];ax.text(cc,rr,f'{val:+.1f}',ha='center',va='center',color='white' if abs(val)>12 else '#202020',fontsize=10)
 ax.set_title(r'$\lambda$ = '+str(lam),fontweight='bold')
 ax.set_xticks([0,1,2],['0.5×','1×','2×'])
 ax.set_yticks([0,1,2],['1,000','2,000','4,000'] if i==0 else [])
 ax.set_xlabel('Critical odds multiplier')
 if i==0: ax.set_ylabel('Proposals per batch')
 ax.set_xticks(np.arange(-.5,3,.99999),minor=True);ax.set_yticks(np.arange(-.5,3,.99999),minor=True)
 ax.grid(which='minor',color='white',linewidth=1.3);ax.tick_params(which='minor',bottom=False,left=False)
 for spine in ax.spines.values():spine.set_visible(False)
cb=fig.colorbar(im,ax=axs,shrink=.80,pad=.02);cb.set_label('Cost difference per 100')
fig.savefig(O/'deadline_cost.pdf',bbox_inches='tight')
