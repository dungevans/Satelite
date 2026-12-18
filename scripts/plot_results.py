"""Plot per-trace data; bars are paired by trace (not per-snapshot samples)."""
from pathlib import Path
import argparse,csv
import numpy as np
import matplotlib.pyplot as plt

p=argparse.ArgumentParser()
p.add_argument('--csv',default='results/evaluation/per_trace.csv')
p.add_argument('--out',default='results/evaluation/throughput.png')
a=p.parse_args()
rows=list(csv.DictReader(open(a.csv,encoding='utf-8')))
methods=list(dict.fromkeys(x['method'] for x in rows))
values=[np.array([float(x['delivered_gbit']) for x in rows if x['method']==m]) for m in methods]
means=[v.mean() for v in values]
stds=[v.std(ddof=1) if len(v)>1 else 0 for v in values]
fig,ax=plt.subplots(figsize=(8,4.2))
ax.bar(methods,means,yerr=stds,capsize=3)
ax.set(ylabel='Delivered data (Gbit / episode)',title='Synthetic trace comparison (not Starlink results)')
ax.tick_params(axis='x',rotation=25)
fig.tight_layout()
Path(a.out).parent.mkdir(parents=True,exist_ok=True)
fig.savefig(a.out,dpi=170)
print('Saved',a.out)
