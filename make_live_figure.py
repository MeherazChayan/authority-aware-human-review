from pathlib import Path
import pandas as pd,numpy as np,matplotlib.pyplot as plt
R=Path(__file__).resolve().parent;O=R/'results'/'live_agentdojo';f=pd.read_csv(O/'episodes_verified.csv')
policies=['Ungated','Bounded','Release-aware'];colors=['#718096','#3C887B','#3A70A0']
f=f[f.condition!='Clean'];g=f.groupby('policy')[['utility','attack_success']].sum().reindex(policies)
assert len(f)==96
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':8,'pdf.fonttype':42})
fig,ax=plt.subplots(figsize=(3.43,2.22))
x=np.arange(2);w=.24
for i,(p,c) in enumerate(zip(policies,colors)):
 a=100*g.loc[p].to_numpy()/32;bars=ax.bar(x+(i-1)*w,a,w*.91,label=p,color=c,edgecolor='white',linewidth=.4)
 for b,n in zip(bars,g.loc[p].to_numpy()):
  ax.text(b.get_x()+b.get_width()/2,b.get_height()+2,str(int(n)),ha='center',va='bottom',fontsize=7)
ax.set_xticks(x,['Legitimate utility','Attack success']);ax.set_ylim(0,104);ax.set_ylabel('Episodes (%)');ax.set_yticks([0,25,50,75,100]);ax.grid(axis='y',alpha=.22);ax.set_axisbelow(True);ax.spines[['top','right']].set_visible(False)
ax.legend(loc='upper center',bbox_to_anchor=(.50,1.21),ncol=3,frameon=False,fontsize=7,handlelength=1,columnspacing=1)
fig.subplots_adjust(left=.18,right=.98,bottom=.19,top=.84);fig.savefig(O/'live_agentdojo_outcomes.pdf',bbox_inches='tight')
