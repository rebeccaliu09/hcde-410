"""Generate exact standalone figures from exploration-results.json."""
from pathlib import Path
import os,json,textwrap
ROOT=Path(__file__).resolve().parent
os.environ['MPLCONFIGDIR']=str(ROOT/'plot-cache')
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
import numpy as np
D=json.loads((ROOT/'exploration-results.json').read_text());OUT=ROOT/'figures';OUT.mkdir(exist_ok=True)
BG='#111219';FG='#f1f2f4';MUTED='#b2b7c1';RED='#ee2349';GRID='#343640'
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':11,'text.color':FG,'axes.labelcolor':FG,'xtick.color':MUTED,'ytick.color':FG,'figure.facecolor':BG,'axes.facecolor':BG,'savefig.facecolor':BG})
CMAP=LinearSegmentedColormap.from_list('radio',['#242630','#83434f','#ed6478'])
def save(fig,name):
 fig.savefig(OUT/(name+'.png'),dpi=160,bbox_inches='tight',pad_inches=.3)
 fig.savefig(OUT/(name+'.svg'),bbox_inches='tight',pad_inches=.3)
 plt.close(fig)
fig=plt.figure(figsize=(13,9));gs=fig.add_gridspec(2,1,height_ratios=[2.3,1.4],hspace=.48);ax=fig.add_subplot(gs[0])
keys=list(D['subtype_codebook']['subtypes']);stages=D['stages'];matrix=np.array([[s['subtypes'][k]/s['strategy_candidates'] for s in stages] for k in keys]);ax.imshow(matrix,cmap=CMAP,vmin=0,vmax=1,aspect='auto')
ax.set_yticks(range(len(keys)),[D['subtype_codebook']['subtypes'][k]['label'] for k in keys]);ax.set_xticks(range(3),[s['stage'].title()+f"\n{s['strategy_candidates']} candidates · {s['unique_drivers']} driver(s)" for s in stages]);ax.xaxis.tick_top();ax.tick_params(length=0,pad=12)
for i,k in enumerate(keys):
 for j,s in enumerate(stages):
  n=s['subtypes'][k];den=s['strategy_candidates'];ax.text(j,i,f'{n} / {den}\n{n/den:.1%}',ha='center',va='center',fontsize=15,fontweight='bold')
for sp in ax.spines.values():sp.set_visible(False)
fig.suptitle("What does ‘strategy’ refer to?",x=.02,y=1.02,ha='left',fontsize=26,fontweight='bold');fig.text(.02,.965,'MONACO 2023 · 18 existing strategy-labelled ASR snippets · exploratory subtypes, not audio verified',color=MUTED,fontsize=11)
ax2=fig.add_subplot(gs[1]);ax2.axis('off')
examples=[('EARLY · SAI','box to overtake Ocon','Pit timing linked to position'),('MIDDLE · VER','If we pit now, we fall behind Fernando.','A conditional position trade-off'),('LATE · MAG',"We're gonna box for full wets",'A wet-tyre pit instruction')]
for i,(label,quote,reading) in enumerate(examples):
 x=i/3;ax2.text(x,.95,label,transform=ax2.transAxes,color=RED,fontsize=11,fontweight='bold');ax2.text(x,.68,'“'+textwrap.fill(quote,28)+'”',transform=ax2.transAxes,fontsize=14,va='top');ax2.text(x,.16,textwrap.fill(reading,30),transform=ax2.transAxes,color=MUTED,fontsize=11,va='top')
fig.text(.02,-.015,'Multi-label subtypes: cells need not sum to 100%. Shared color scale: 0–100% within each strategy-candidate stage.',color=MUTED,fontsize=10)
fig.text(.02,-.043,'Selected excerpts illustrate categories, not a linked exchange. Driver association does not establish who spoke.',color=MUTED,fontsize=10)
save(fig,'strategy-stage-detail')
fig,ax=plt.subplots(figsize=(14,8));topics=list(D['topic_codebook']);teams=D['teams'];arr=np.array([[t['topic_shares'][k] for k in topics] for t in teams]);ax.imshow(arr,cmap=CMAP,vmin=0,vmax=1,aspect='auto')
ax.set_xticks(range(6),['Car / tyre\nstate','Weather /\ntrack','Strategy /\npits','Traffic /\npace','Incidents /\nrules','Other /\nunclear']);ax.xaxis.tick_top();ax.set_yticks(range(len(teams)),[t['team']+f"  (n={t['nonempty_transcripts']})" for t in teams]);ax.tick_params(length=0,pad=10)
for i,t in enumerate(teams):
 for j,k in enumerate(topics):
  n=t['topic_counts'][k];den=t['nonempty_transcripts'];ax.text(j,i,f'{n/den:.1%} · {n}/{den}',ha='center',va='center',fontsize=9,fontweight='bold' if k=='strategy' else 'normal')
for sp in ax.spines.values():sp.set_visible(False)
colors={'Mercedes':'#27F4D2','McLaren':'#FF8000','Ferrari':'#E8002D','Red Bull Racing':'#5b9be3'}
for lab,t in zip(ax.get_yticklabels(),teams):
 if t['team'] in colors:lab.set_color(colors[t['team']])
ax.axhline(3.5,color=MUTED,lw=1)
fig.suptitle('Same race. Different available conversations.',x=.02,y=1.06,ha='left',fontsize=25,fontweight='bold');fig.text(.02,1.005,'MONACO 2023 · 149 nonempty transcripts · top four overview teams first; all other teams retained below',color=MUTED,fontsize=11)
fig.text(.02,-.015,'Each cell: percentage and matching clips / nonempty transcripts within that team. Shared color scale: 0–100%.',color=MUTED,fontsize=10)
fig.text(.02,-.043,'AI-assisted draft labels; audio review pending. Topics overlap. Zero observed labels do not establish absent communication.',color=MUTED,fontsize=10)
fig.text(.02,-.071,'These denominators belong to Monaco only, not the two-season team totals. Small samples limit comparisons.',color=MUTED,fontsize=10)
save(fig,'team-topic-comparison')
print('Rendered standalone PNG and SVG figures for strategy subtypes and team-topic composition.')
