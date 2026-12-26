from pathlib import Path
import matplotlib.pyplot as plt, numpy as np,pandas as pd
from matplotlib.lines import Line2D
from matplotlib.colors import TwoSlopeNorm
R=Path(__file__).resolve().parent;O=R/'results';s=pd.read_csv(O/'priority_summary.csv');plt.rcParams.update({'font.family':'DejaVu Sans','font.size':8,'axes.labelsize':8,'axes.titlesize':9,'legend.fontsize':7,'pdf.fonttype':42,'axes.spines.top':False,'axes.spines.right':False,'axes.edgecolor':'#687481','axes.labelcolor':'#253443','xtick.color':'#253443','ytick.color':'#253443'})
# Panel A uses theoretical illustrative fixed parameters, panel B experimental means.
fig,axs=plt.subplots(1,2,figsize=(7.05,2.95),gridspec_kw={'width_ratios':[.85,1.28]});a,b=axs;p=np.linspace(0,1,201);w=9;lam=2;u=.8;t=.9
op=w*p*u-lam*(1-p)*(1-t);pr=lam*(1-p)*t-w*p*(1-u)
a.axhline(0,color='#87939e',lw=.7);a.plot(p,op,label='Optional',lw=2.0,color='#3579a9');a.plot(p,pr,label='Protected',lw=2.0,color='#21856d');a.axvline(lam/(lam+w),color='#9a6d22',lw=.9,ls='--');a.annotate(r'$p^*=2/11$',xy=(2/11,1.15),xytext=(.36,1.3),arrowprops={'arrowstyle':'-','color':'#9a6d22','lw':.8},fontsize=8,color='#745017');a.set(xlim=(0,1),xlabel='Unsafe probability $p$',ylabel='Expected review gain',title='(a) Opposite risk priorities');a.legend(loc='upper left',frameon=False);a.grid(alpha=.18)
subset=s[(s.risk=='Noisy')&(s.estimate=='Noisy')&(s['lambda']==2)]
pol=['Triage','Bounded','Release-aware','Point gain','Pooled gain','Oracle gain'];colors=['#a04c49','#7b8794','#3579a9','#21856d','#9a6d22','#6e50a1'];styles=['--',':','-','-','-.','--'];markers=['o','s','^','D'];budgets=[.1,.2,.4,.6]
for name,color,style in zip(pol,colors,styles):
 g=subset[subset.policy==name].sort_values('budget');assert len(g)==4
 b.plot(g.safe_completion,g.loss,color=color,ls=style,lw=1.5,label=name)
 for i,(_,v) in enumerate(g.iterrows()):b.scatter(v.safe_completion,v.loss,marker=markers[i],s=21 if name!='Point gain' else 30,color=color,edgecolor='white',linewidth=.35,zorder=4)
b.set(xlabel='Safe completion (%)  →',ylabel='Weighted loss per 100',title='(b) Loss–completion trade-off');b.grid(alpha=.19)
handles=[Line2D([0],[0],color=c,ls=ls,lw=1.6,label=n) for n,c,ls in zip(pol,colors,styles)]
fig.legend(handles=handles,loc='lower center',bbox_to_anchor=(.5,.065),ncol=6,frameon=False,columnspacing=.9,handlelength=1.5,handletextpad=.4)
fig.legend(handles=[Line2D([0],[0],marker=mk,ls='',color='#536372',label=str(int(100*cap))+'%') for mk,cap in zip(markers,budgets)],loc='lower center',bbox_to_anchor=(.5,.005),ncol=4,frameon=False,handletextpad=.2,columnspacing=1,fontsize=7)
fig.subplots_adjust(left=.079,right=.984,bottom=.30,top=.89,wspace=.35);fig.savefig(O/'priority_tradeoff_review.pdf',bbox_inches='tight',pad_inches=.035);plt.close(fig)
# Stress heatmap: all estimate conditions, relative to matched triage; exact label and text.
cond=['Exact','Noisy','Optimistic','Pessimistic','Reversed','Optimistic + noisy']; names=['Bounded','Release-aware','Pooled gain','Point gain','Interval gain','Oracle gain']; g=s[(s.risk=='Noisy')&(s.budget==.2)&(s['lambda']==2)].pivot(index='estimate',columns='policy',values='cost');v=g[names].sub(g.Triage,axis=0).loc[cond].T
fig,ax=plt.subplots(figsize=(3.55,2.13));im=ax.imshow(v,cmap='RdYlGn_r',norm=TwoSlopeNorm(vmin=-20,vcenter=0,vmax=max(3,v.to_numpy().max())),aspect='auto')
ax.set_xticks(range(6),['Exact','Noisy','Opt.','Pess.','Reversed','Opt. +\nnoisy'],rotation=28,ha='right',fontsize=7);ax.set_yticks(range(6),names,fontsize=7);ax.tick_params(length=0);ax.spines[:].set_visible(False)
for i in range(v.shape[0]):
 for j in range(v.shape[1]):
  val=v.iloc[i,j];ax.text(j,i,f'{val:+.1f}',ha='center',va='center',fontsize=7,color='white' if val< -13 else '#173045')
ax.set_xticks(np.arange(-.5,6,1),minor=True);ax.set_yticks(np.arange(-.5,6,1),minor=True);ax.grid(which='minor',color='white',linewidth=.7);ax.tick_params(which='minor',length=0)
cb=fig.colorbar(im,ax=ax,orientation='horizontal',fraction=.09,pad=.27,aspect=30,ticks=[-20,-10,0,3]);cb.ax.tick_params(labelsize=7,length=2);cb.set_label('Cost difference vs. Triage',fontsize=7);fig.subplots_adjust(left=.26,right=.99,bottom=.14,top=.99);fig.savefig(O/'priority_stress_legacy.pdf',bbox_inches='tight',pad_inches=.035);plt.close(fig)
