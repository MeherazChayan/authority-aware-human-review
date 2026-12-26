from pathlib import Path
import pandas as pd,numpy as np,matplotlib.pyplot as plt
from matplotlib.colors import TwoSlopeNorm
R=Path(__file__).resolve().parent;O=R/'results'
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':8,'pdf.fonttype':42,'axes.spines.top':False,'axes.spines.right':False,'axes.edgecolor':'#758391','axes.labelcolor':'#253443','xtick.color':'#253443','ytick.color':'#253443'})
s=pd.read_csv(O/'priority_summary.csv');cond=['Exact','Noisy','Optimistic','Pessimistic','Reversed','Optimistic + noisy'];names=['Bounded','Pooled gain','Point gain','Interval gain','Oracle gain']
p=s[(s.risk=='Noisy')&(s.budget==.2)&(s['lambda']==2)].pivot(index='estimate',columns='policy',values='cost');v=p[names].sub(p['Release-aware'],axis=0).loc[cond].T
fig,ax=plt.subplots(figsize=(3.45,2.20));lim=max(abs(v.to_numpy()).max(),1);im=ax.imshow(v,cmap='RdBu_r',norm=TwoSlopeNorm(vmin=-lim,vcenter=0,vmax=lim),aspect='auto')
ax.set_xticks(range(6),['Exact','Noisy','Opt.','Pess.','Reversed','Opt. +\nnoisy'],rotation=25,ha='right',fontsize=7);ax.set_yticks(range(len(names)),names,fontsize=7);ax.tick_params(length=0);ax.spines[:].set_visible(False)
for i in range(len(names)):
 for j in range(6):
  val=v.iloc[i,j];ax.text(j,i,f'{val:+.2f}',ha='center',va='center',fontsize=6.5,color='white' if abs(val)>.62*lim else '#152736')
ax.set_xticks(np.arange(-.5,6,1),minor=True);ax.set_yticks(np.arange(-.5,len(names),1),minor=True);ax.grid(which='minor',color='white',linewidth=.7);ax.tick_params(which='minor',length=0)
cb=fig.colorbar(im,ax=ax,orientation='horizontal',fraction=.08,pad=.25,aspect=25);cb.set_label('Combined cost difference vs. Release-aware');cb.ax.tick_params(labelsize=7)
fig.subplots_adjust(left=.26,right=.99,bottom=.13,top=.99);fig.savefig(O/'release_relative.pdf',bbox_inches='tight',pad_inches=.035);plt.close(fig)
s=pd.read_csv(O/'authority_stress_summary.csv')
x=s[(s.label=='Noisy')&(s.reviewer=='Correlated')&(s.estimate=='Noisy')&(s.budget==.2)]
fig,axes=plt.subplots(1,2,figsize=(7.0,2.65),gridspec_kw={'width_ratios':[1.3,1]})
pol=['Release-aware','Pooled gain','Point gain','Learned gain']; lab=['Release-aware','Pooled','Point','Learned']; col=['#4274ae','#858e9e','#158878','#8d5ea7']; groups=['Equal','Critical costly','Optional costly']
for k,(p,l,c) in enumerate(zip(pol,lab,col)):
 g=x[(x.gate=='Union')&(x.policy==p)].set_index('cost_profile').loc[groups];axes[0].bar(np.arange(3)+(.19*(k-1.5)),g.cost,width=.18,color=c,label=l)
axes[0].set_xticks(range(3),['Equal','Critical costly','Optional costly']);axes[0].set_ylabel('Combined cost per 100');axes[0].set_title('(a) Class-specific completion costs');axes[0].grid(axis='y',alpha=.2);axes[0].set_ylim(0,86);axes[0].legend(ncol=2,frameon=False,fontsize=7,loc='upper right')
g=x[(x.cost_profile=='Critical costly')&(x.policy=='Point gain')].set_index('gate').loc[['Observed','Union']]
metrics=['bypass','noncritical_hold']; ticks=['True critical\nbypass','Noncritical\nhold'];a=axes[1];p=np.arange(2)
for j,(gate,c) in enumerate(zip(g.index,['#dc8b48','#249787'])):
 values=g.loc[gate,metrics].values;bars=a.bar(p+(.31*(j-.5)),values,width=.30,color=c,label=gate)
 for bar,val in zip(bars,values):a.text(bar.get_x()+bar.get_width()/2,val+.35,f'{val:.1f}',ha='center',fontsize=7)
a.set_xticks(p,ticks);a.set_ylim(0,17);a.set_ylabel('Within-class percentage');a.set_title('(b) Gate sensitivity');a.legend(frameon=False,fontsize=7);a.grid(axis='y',alpha=.2)
fig.subplots_adjust(wspace=.36,bottom=.22,left=.08,right=.98,top=.88);fig.savefig(O/'authority_stress.pdf',bbox_inches='tight',pad_inches=.04)
