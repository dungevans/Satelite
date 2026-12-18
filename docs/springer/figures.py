import matplotlib.pyplot as p, json
from matplotlib.patches import FancyBboxPatch
from pathlib import Path
p.rcParams.update({'font.size':8,'pdf.fonttype':42,'axes.spines.top':False,'axes.spines.right':False})
navy='#193653'; teal='#00796b'; amber='#aa4c13'
f,a=p.subplots(figsize=(4.8,1.98));a.set(xlim=(0,12),ylim=(0,5));a.axis('off')
def box(x,y,w,h,t,c):
 a.add_patch(FancyBboxPatch((x,y),w,h,boxstyle="round,pad=0.02,rounding_size=.09",fc=c,ec='none'))
 a.text(x+w/2,y+h/2,t,ha='center',va='center',color='white',fontsize=8)
def arrow(x,y,X,Y):a.annotate('',(X,Y),(x,y),arrowprops=dict(arrowstyle='->',color=navy,lw=1))
for i,(t,c) in enumerate([('Graph actor\n+ edge mask',navy),('Terminal pairs\n+ ATP state',amber),('Ready links\n+ routing LP',teal)]):box(.15+4.15*i,3.57,3.4,1.19,t,c)
for x in [3.56,7.71]:arrow(x,4.16,x+.7,4.16)
a.plot([10.18,10.18,1.84],[3.55,2.87,2.87],c=navy,lw=.9);arrow(1.84,2.85,1.84,3.57)
a.text(6,2.87,' Prices and loads for the next slot ',ha='center',va='center',color=navy,bbox=dict(fc='white',ec='none',pad=1))
for i,t in enumerate(['Start','Hold','Ready','Release','Restart']):
 x=.15+i*2.36
 a.text(x+1.12,2.05,'Slot '+str(i),ha='center',va='center')
 box(x,.38,2.24,1.27,t+'\n'+('Payload' if i==2 else '0 Gbit'),[amber,amber,teal,'#556574',amber][i])
f.subplots_adjust(0,0,1,1);f.savefig('schedule.pdf');p.close()
root=Path('../../results/paper_v04/sweeps')
for name in ['atp','scale']:
 data=json.load(open(root/(name+'_sweep.json')))
 f,a=p.subplots(figsize=(4.8,2.18));x=list(map(int,data))
 for i,(m,label,c,sty) in enumerate([('graph_ppo','Graph PPO',teal,'o-'),('mlp_ppo','Local MLP',navy,'s--'),('plus_grid','Grid heuristic',amber,'^:'),('rolling_milp','RH-MILP','#7c517d','D-.'),('exact_mwm','MRate','#62666a','x--'),('ldm','Duration','#506e14','v:')]):
  if name=='atp' and i>3:continue
  if name=='scale' and i in [2,3]:continue
  y=[data[k][m]['mean_gbit']/1000 if name=='atp' else data[k][m]['dec_ms'] for k in data]
  a.plot(x,y,sty,c=c,label=label,lw=1.3,ms=4,mfc='white')
 a.set_xticks([0,10,20,30,40,50] if name=='atp' else x)
 a.set_xlabel('Acquisition delay (s)' if name=='atp' else 'Number of satellites')
 a.set_ylabel('Delivered volume (Tbit)' if name=='atp' else 'Decision time (ms)')
 a.grid(axis='y',color='#dddddd',lw=.55);a.legend(loc='lower center',bbox_to_anchor=(.49,1),ncol=4,fontsize=7.6,columnspacing=.9,handlelength=1.7,frameon=False)
 f.subplots_adjust(.13,.235,.97,.84);f.savefig(name+'.pdf');p.close()
