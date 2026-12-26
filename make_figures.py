from pathlib import Path
import pandas as pd,numpy as np,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
R=Path(__file__).resolve().parent; M=R/'manuscript'; M.mkdir(exist_ok=True)
s=pd.read_csv(R/'results/summary.csv'); f=pd.read_csv(R/'results/followup_summary.csv')
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'axes.labelsize':9,'axes.titlesize':10,'legend.fontsize':8,'axes.spines.top':False,'axes.spines.right':False,'pdf.fonttype':42,'figure.dpi':160,'savefig.bbox':'tight','savefig.pad_inches':.06})
colors={'Random':'#64748B','Uncertainty':'#7251C8','Consequence':'#DC5137','Risk-ranked':'#2563C7','Mandatory random':'#C67A06','Bounded':'#007F85','Release-aware':'#B83280','Autonomous':'#334155','Universal review':'#94A3B8'}
styles={'Risk-ranked':'--','Mandatory random':':','Bounded':'-.','Release-aware':'-','Uncertainty':'--','Consequence':':','Random':':'}
def line(ax,data,policies,col):
    for k in policies:
        z=data[data.policy==k].sort_values('budget');x=z.budget.to_numpy()*100
        ax.plot(x,z[col],label=k,color=colors[k],ls=styles.get(k,'-'),marker={'Risk-ranked':'s','Mandatory random':'^','Bounded':'D','Release-aware':'o'}.get(k,'o'),ms=4,lw=1.55)
        if col+'_lo' in z:ax.fill_between(x,z[col+'_lo'],z[col+'_hi'],color=colors[k],alpha=.13,linewidth=0)
    ax.set_xticks([10,20,40,60]);ax.set_xlabel('Review capacity (%)');ax.grid(axis='y',lw=.45,alpha=.32)
a=s[(s.regime=='Nominal')&(s.domain=='All')]
fig,axs=plt.subplots(1,2,figsize=(6.7,2.75),gridspec_kw={'wspace':.35})
pol=['Uncertainty','Consequence','Risk-ranked','Mandatory random','Bounded']
line(axs[0],a,pol,'loss_per100');axs[0].set_ylabel('Weighted unsafe loss / 100');axs[0].set_title('(a) Unsafe-execution loss',loc='left')
line(axs[1],a,pol,'safe_completion');axs[1].set_ylabel('Safe completion (%)');axs[1].set_title('(b) Safe completion',loc='left');axs[1].set_ylim(78,101)
h,l=axs[0].get_legend_handles_labels();fig.legend(h,l,loc='upper center',bbox_to_anchor=(.5,-.035),ncol=3,frameon=False)
fig.savefig(M/'capacity.pdf');plt.close(fig)
a=f[f.regime=='Nominal'];fig,axs=plt.subplots(1,2,figsize=(6.7,2.75),gridspec_kw={'wspace':.35})
pol=['Mandatory random','Bounded','Release-aware']
line(axs[0],a,pol,'loss_per100');axs[0].set_title('(a) Unsafe-execution loss',loc='left');axs[0].set_ylabel('Weighted unsafe loss / 100')
line(axs[1],a,pol,'safe_completion');axs[1].set_title('(b) Safe completion',loc='left');axs[1].set_ylabel('Safe completion (%)');axs[1].set_ylim(78,101)
h,l=axs[0].get_legend_handles_labels();fig.legend(h,l,loc='upper center',bbox_to_anchor=(.5,-.035),ncol=3,frameon=False)
fig.savefig(M/'followup.pdf');plt.close(fig)
# Gate diagram, from proposal to terminal states; arrows show actual forward direction.
fig,ax=plt.subplots(figsize=(8.0,3.05));ax.set_xlim(0,10);ax.set_ylim(0,4.1);ax.axis('off')
def box(x,y,w,h,txt,fc='#F0F5F2',ec='#37634D',fs=9):
    b=FancyBboxPatch((x,y),w,h,boxstyle='round,pad=0.02,rounding_size=0.06',fc=fc,ec=ec,lw=1.05);ax.add_patch(b);ax.text(x+w/2,y+h/2,txt,ha='center',va='center',fontsize=fs);return (x,y,w,h)
def arrow(x,y,x2,y2,label=None,ly=.09):
    ax.annotate('',(x2,y2),(x,y),arrowprops={'arrowstyle':'-|>','lw':1,'color':'#496157','shrinkA':1,'shrinkB':1})
    if label:ax.text((x+x2)/2,(y+y2)/2+ly,label,ha='center',va='bottom',fontsize=7.5,color='#33483C',bbox=dict(fc='white',ec='none',pad=.4))
box(.1,1.75,1.75,.65,'Agent proposal\nscore + class')
box(2.32,1.75,2.0,.65,'Priority allocation\nmandatory first')
box(5.04,2.89,1.75,.65,'Review proxy\napprove / reject')
box(5.04,1.70,1.75,.65,'Execution gate')
box(8.1,2.87,1.75,.65,'Veto',fc='#F7ECE8',ec='#A35743')
box(8.1,1.70,1.75,.65,'Execute',fc='#E4F4E8')
box(8.1,.33,1.75,.65,'Hold',fc='#F3F0E5',ec='#8D7643')
arrow(1.85,2.075,2.32,2.075)
arrow(4.32,2.27,5.04,3.22,'Review')
arrow(4.32,1.94,5.04,2.03,'No slot',ly=-.24)
arrow(5.91,2.89,5.91,2.35,'Decision',ly=.03)
arrow(6.79,2.22,8.1,3.2,'Reject')
arrow(6.79,2.03,8.1,2.03,'Allowed')
arrow(6.79,1.82,8.1,.65,'Required, no approval',ly=-.12)
ax.text(5.91,.10,'Protected actions cannot bypass the gate',ha='center',fontsize=8,color='#42634D')
fig.savefig(M/'gate_schematic_generated.pdf');plt.close(fig)
# Tables from outputs (no hand transcription)
def rowstr(r,cols):return ' & '.join(f'{r[c]:.2f}' for c in cols)
a=s[(s.regime=='Nominal')&(s.domain=='All')]
main=a[(a.budget==.2)|a.policy.isin(['Autonomous','Universal review'])].set_index('policy')
order=['Autonomous','Random','Uncertainty','Consequence','Risk-ranked','Mandatory random','Bounded','Universal review']
with (M/'table_main.tex').open('w') as o:
 for k in order:
    r=main.loc[k];o.write(k+' & '+rowstr(r,['review_pct','loss_per100','unsafe_per100','safe_completion','held_pct','true_critical_unreviewed_pct'])+r' \\'+'\n')
with (M/'table_stress.tex').open('w') as o:
 for reg in ['Nominal','Hidden risk','Weak reviewer','Combined','Label noise']:
    z=s[(s.regime==reg)&(s.domain=='All')&(s.budget==.2)].set_index('policy');z2=f[(f.regime==reg)&(f.budget==.2)].set_index('policy')
    o.write(reg+' & '+' & '.join(f'{z.loc[k,"loss_per100"]:.2f}' for k in ['Uncertainty','Consequence','Risk-ranked','Mandatory random','Bounded'])+r' \\'+'\n')
with (M/'table_followup.tex').open('w') as o:
 for reg in ['Nominal','Hidden risk','Weak reviewer','Combined','Label noise']:
    z=f[(f.regime==reg)&(f.budget==.2)].set_index('policy')
    o.write(reg+' & '+' & '.join(f'{z.loc[k,"loss_per100"]:.2f}' for k in ['Risk-ranked','Mandatory random','Bounded','Release-aware'])+' & '+f'{z.loc["Release-aware","safe_completion"]:.2f}'+' & '+f'{z.loc["Release-aware","true_critical_unreviewed_pct"]:.2f}'+r' \\'+'\n')

# Compact annotated comparisons from the same seed-level summaries.
from matplotlib.colors import Normalize, LinearSegmentedColormap
from matplotlib.cm import ScalarMappable
regimes=['Nominal','Hidden risk','Weak reviewer','Combined','Label noise']
loss_norm=Normalize(vmin=0,vmax=100)
loss_cmap=LinearSegmentedColormap.from_list('loss',[
    (0.00,'#08718B'),(0.25,'#21B6AD'),(0.43,'#B9F3DA'),
    (0.57,'#FFE995'),(0.75,'#FF9B39'),(1.00,'#CB254F')
])
def cell_ink(value):
    # Choose the higher contrast foreground against the actual rendered fill.
    rgb=np.asarray(loss_cmap(loss_norm(value))[:3])
    lin=np.where(rgb<=.04045,rgb/12.92,((rgb+.055)/1.055)**2.4)
    luminance=float(np.dot(lin,[.2126,.7152,.0722]))
    return '#FFFFFF' if (1.05/(luminance+.05))>((luminance+.05)/.05) else '#111827'
short={'Uncertainty':'Uncertainty','Consequence':'Consequence','Risk-ranked':'Risk-ranked','Mandatory random':'Mandatory\nrandom','Bounded':'Bounded','Release-aware':'Release-aware'}
def loss_matrix(ax,frame,policies,show_y=True):
    data=frame.pivot(index='regime',columns='policy',values='loss_per100').reindex(index=regimes,columns=policies).to_numpy()
    ax.imshow(data,aspect='auto',norm=loss_norm,cmap=loss_cmap)
    ax.set_xticks(range(len(policies)),[short[p] for p in policies],fontsize=9)
    ax.xaxis.tick_top()
    ax.set_yticks(range(len(regimes)),regimes if show_y else ['']*len(regimes),fontsize=10)
    for i in range(len(regimes)):
        for j in range(len(policies)):
            value=data[i,j]
            color=cell_ink(value)
            ax.text(j,i,f'{value:.2f}',ha='center',va='center',fontsize=10,color=color,fontweight='medium')
    ax.set_xticks(np.arange(-.5,len(policies),1),minor=True)
    ax.set_yticks(np.arange(-.5,len(regimes),1),minor=True)
    ax.grid(which='minor',color='white',lw=1.3)
    ax.tick_params(which='both',length=0,pad=4)
    for sp in ax.spines.values():sp.set_visible(False)
    return data
def add_scale(fig,ax):
    cb=fig.colorbar(ScalarMappable(norm=loss_norm,cmap=loss_cmap),cax=ax,orientation='horizontal',ticks=[0,25,50,75,100])
    cb.outline.set_visible(False)
    cb.ax.tick_params(labelsize=9,length=2,pad=1)
    cb.set_label('Weighted loss per 100 proposals',fontsize=9,labelpad=2)
fig=plt.figure(figsize=(6.8,2.05))
ax=fig.add_axes([.23,.22,.76,.63])
z=s[(s.domain=='All')&(s.budget==.2)]
loss_matrix(ax,z,['Uncertainty','Consequence','Risk-ranked','Mandatory random','Bounded'])
add_scale(fig,fig.add_axes([.46,.09,.39,.045]))
fig.savefig(M/'stress_heatmap.pdf',bbox_inches='tight',pad_inches=.045);plt.close(fig)
fig=plt.figure(figsize=(6.8,2.05))
ax=fig.add_axes([.23,.22,.53,.63])
z=f[f.budget==.2]
loss_matrix(ax,z,['Risk-ranked','Mandatory random','Bounded','Release-aware'])
# Separate neutral columns avoid applying the loss colour scale to percentages.
ax2=fig.add_axes([.78,.22,.22,.63])
vals=z[z.policy=='Release-aware'].set_index('regime').reindex(regimes)[['safe_completion','true_critical_unreviewed_pct']].to_numpy()
ax2.imshow(np.full((5,2),0.5),cmap=LinearSegmentedColormap.from_list('neutral',['#E8F1FD','#E8F1FD']),aspect='auto',vmin=0,vmax=1)
ax2.set_xticks([0,1],['Safe\n(%)','Bypass\n(%)'],fontsize=9)
ax2.xaxis.tick_top();ax2.set_yticks([])
for i in range(5):
    for j in range(2):
        ax2.text(j,i,f'{vals[i,j]:.2f}',ha='center',va='center',fontsize=10,color='#173760',fontweight='medium')
ax2.set_xticks([-.5,.5,1.5],minor=True);ax2.set_yticks(np.arange(-.5,5,1),minor=True)
ax2.grid(which='minor',color='white',lw=1.3);ax2.tick_params(which='both',length=0,pad=4)
for sp in ax2.spines.values():sp.set_visible(False)
add_scale(fig,fig.add_axes([.33,.09,.33,.045]))
fig.savefig(M/'followup_heatmap.pdf',bbox_inches='tight',pad_inches=.045);plt.close(fig)
