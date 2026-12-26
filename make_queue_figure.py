from pathlib import Path
import pandas as pd,numpy as np,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
R=Path(__file__).parent;O=R/'results'
f=pd.read_csv(O/'queue_summary.csv')
policies=['Bounded','Release-aware','Value-greedy','Rolling','Offline matching']
colors=['#A65E36','#826BB3','#167B7B','#235BAC','#44535B'];markers=['s','^','o','D','x']
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'axes.labelsize':9,'axes.titlesize':10,'legend.fontsize':8,'axes.spines.top':False,'axes.spines.right':False,'pdf.fonttype':42})
fig,axs=plt.subplots(2,2,figsize=(7.1,3.8),sharex=True,gridspec_kw={'wspace':.30,'hspace':.27})
for j,profile in enumerate(['Steady','Burst']):
 for i,metric in enumerate(['cost_per100','estimated_gap']):
  ax=axs[i,j];z=f[f.arrival_profile==profile].groupby(['policy','reviewers'],as_index=False)[metric].mean()
  for p,col,mark in zip(policies,colors,markers):
   a=z[z.policy==p];ax.plot(a.reviewers,a[metric],label=p,color=col,marker=mark,lw=1.4,ms=4,ls='--' if p=='Offline matching' else '-')
  ax.set_xticks([1,2,4]);ax.grid(axis='y',alpha=.23)
  if j==0:ax.set_ylabel('Combined cost / 100' if i==0 else 'Expected cost gap / 100')
  if i==0:ax.set_title(profile+' arrivals',loc='left')
  else:ax.set_xlabel('Parallel review slots')
  if i==1:ax.set_ylim(bottom=-.2)
h,l=axs[0,0].get_legend_handles_labels();fig.legend(h,l,loc='upper center',bbox_to_anchor=(.5,.015),ncol=3,frameon=False)
fig.savefig(O/'queue_results.pdf',bbox_inches='tight',pad_inches=.07)
