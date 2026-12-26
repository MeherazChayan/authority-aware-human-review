from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
R=Path(__file__).resolve().parent; O=R/'results'/'haiid_replay'
df=pd.read_csv(O/'rates.csv'); d=df[(df.split=='dev')&(df.task!='all')].copy(); t=df[(df.split=='test')&(df.task!='all')].set_index('task').loc[d.task].reset_index()
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':8,'axes.spines.top':False,'axes.spines.right':False,'pdf.fonttype':42})
fig,axs=plt.subplots(1,2,figsize=(7.0,2.3),layout='constrained',sharey=True)
y=np.arange(len(d))
for ax,col,title in zip(axs,['u','t'],['(a) Rejection of incorrect advice','(b) Acceptance of correct advice']):
 ax.scatter(d[col]*100,y-.12,color='#28796b',s=35,label='Development',zorder=4,marker='o')
 ax.scatter(t[col]*100,y+.12,color='#b74f78',s=35,label='Held-out',zorder=4,marker='D')
 for i in range(len(d)):ax.plot([d[col].iloc[i]*100,t[col].iloc[i]*100],[i-.12,i+.12],color='#b6b6b6',lw=.8,zorder=2)
 ax.set_yticks(y,[f'{x.capitalize()} ({n})' for x,n in zip(t.task,t.participants)]);ax.set_xlim(0,105);ax.set_xticks([0,25,50,75,100]);ax.set_xlabel('Observed rate (%)');ax.set_title(title,fontsize=9,loc='left',weight='bold');ax.grid(axis='x',alpha=.25)
axs[0].invert_yaxis();axs[1].legend(loc='lower left',frameon=False,fontsize=7)
fig.savefig(O/'haiid_rates.pdf',bbox_inches='tight')
