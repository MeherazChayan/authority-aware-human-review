from pathlib import Path
import numpy as np,pandas as pd,matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap,BoundaryNorm
from matplotlib.patches import Patch
R=Path(__file__).resolve().parent;O=R/'results';p=pd.read_csv(O/'policy_selection.csv');s=pd.read_csv(O/'heterogeneous_summary.csv')
fixed='Reviewer-aware';s=s[(s.split=='test') & (s.policy==fixed)]
p=p.merge(s[['arrival','team','regime','lambda','cost']],on=['arrival','team','regime','lambda']);p['delta']=p.test_cost-p.cost
reg=['Static','Expertise','Load and reliance'];pen=[.5,2.,5.];names=['Reviewer-aware','Pooled gain','EDF'];codes=['R','P','E'];colors=['#CBE7DF','#D5E2F5','#FFE1B2']
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'pdf.fonttype':42})
fig,axs=plt.subplots(1,4,figsize=(8.0,2.45),sharey=True)
for ax,(arrival,team) in zip(axs,[('Steady',1),('Steady',3),('Burst',1),('Burst',3)]):
 z=p[(p.arrival==arrival)&(p.team==team)].set_index(['regime','lambda'])
 mat=np.array([[names.index(z.loc[(r,l),'selected']) for l in pen] for r in reg]);ax.imshow(mat,cmap=ListedColormap(colors),norm=BoundaryNorm([-.5,.5,1.5,2.5],3),aspect='equal')
 for i,r in enumerate(reg):
  for j,l in enumerate(pen):
   d=z.loc[(r,l),'delta'];ax.text(j,i,f'{codes[mat[i,j]]}\n{d:+.1f}',ha='center',va='center',fontsize=8,color='#18323B')
 ax.set_xticks(range(3),['0.5','2','5']);ax.set_title(f'{arrival}, {team} reviewer'+('s' if team>1 else ''),fontsize=9,pad=8);ax.set_xlabel('Completion penalty')
 ax.set_yticks(range(3),['Static','Expertise','Load/reliance']);ax.tick_params(length=0)
 for spine in ax.spines.values():spine.set_visible(False)
 for v in [.5,1.5]:ax.axhline(v,color='white',lw=1.5);ax.axvline(v,color='white',lw=1.5)
fig.legend(handles=[Patch(facecolor=c,label=f'{code}: {n}') for c,code,n in zip(colors,codes,names)],loc='lower center',bbox_to_anchor=(.52,-.01),ncol=3,frameon=False,fontsize=8)
fig.subplots_adjust(left=.15,right=.99,top=.86,bottom=.26,wspace=.2);fig.savefig(O/'policy_selection.pdf',bbox_inches='tight');plt.close(fig)
