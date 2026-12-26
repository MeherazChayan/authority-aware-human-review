from pathlib import Path
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch,FancyArrowPatch
R=Path(__file__).resolve().parent
plt.rcParams.update({'font.family':'DejaVu Sans','pdf.fonttype':42})
fig,ax=plt.subplots(figsize=(7.05,1.95));ax.set_xlim(0,10);ax.set_ylim(0,3);ax.axis('off')
def box(x,y,w,h,title,sub='',fc='#ecf5f2',tc='#173e36',ec='none'):
 ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=.04,rounding_size=.12',fc=fc,ec=ec,lw=.8))
 ax.text(x+w/2,y+h*.63,title,ha='center',va='center',fontsize=9.3,weight='bold',color=tc)
 if sub:ax.text(x+w/2,y+h*.29,sub,ha='center',va='center',fontsize=7.3,color=tc)
def arrow(pts,label='',lp=None,color='#37766b'):
 for i in range(len(pts)-1):
  a,b=pts[i],pts[i+1]
  ax.add_patch(FancyArrowPatch(a,b,arrowstyle='-|>' if i==len(pts)-2 else '-',mutation_scale=9,lw=1.05,color=color,shrinkA=0,shrinkB=0))
 if label:ax.text(*lp,label,ha='center',va='center',fontsize=7.6,color=color,backgroundcolor='white')
box(.15,1.04,1.65,.82,'Proposal','Score + class')
box(2.13,1.04,1.68,.82,'Allocation','Within capacity')
box(4.37,2.02,1.84,.73,'Review proxy','Approve / reject')
box(6.50,1.04,1.62,.82,'Execution gate','Approval rule',fc='#164b42',tc='white')
box(8.58,2.06,1.2,.58,'Veto','',fc='#fbe7e8',tc='#a83244')
box(8.58,1.16,1.2,.58,'Execute','',fc='#e0f2e6',tc='#137757')
box(8.58,.26,1.2,.58,'Hold','',fc='#fff0da',tc='#99591f')
arrow([(1.8,1.45),(2.13,1.45)])
arrow([(3.81,1.62),(4.02,1.62),(4.02,2.38),(4.37,2.38)],'Selected',(3.95,2.59))
arrow([(3.81,1.26),(6.50,1.26)],'Not selected',(5.10,1.10))
arrow([(6.21,2.37),(7.31,2.37),(7.31,1.86)],'Response',(6.89,2.60))
arrow([(8.12,1.64),(8.33,1.64),(8.33,2.35),(8.58,2.35)],'',color='#a83244')
arrow([(8.12,1.45),(8.58,1.45)],'',color='#137757')
arrow([(8.12,1.25),(8.33,1.25),(8.33,.55),(8.58,.55)],'',color='#99591f')
ax.text(5.05,.32,'Registered protected actions require approval before execution.',ha='center',va='center',fontsize=8.2,color='#285950',weight='medium')
fig.subplots_adjust(left=.01,right=.99,top=.98,bottom=.04);fig.savefig(R/'results/gate_review.pdf',bbox_inches='tight',pad_inches=.045)
