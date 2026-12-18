"""Run one complete episode with no training to verify end-to-end code path."""
from __future__ import annotations
import json
import torch
from .scenario import synthetic_trace
from .policy import GraphActorCritic
from .evaluate import play
from .env import ATPLaserEnv


def main():
    torch.manual_seed(123)
    torch.set_num_threads(1)
    trace=synthetic_trace(num_satellites=6,horizon=8,seed=42)
    print('Synthetic trace:',trace.label,'N_terminals=',trace.num_terminals,'E=',trace.num_edges)
    model=GraphActorCritic(hidden=16,layers=1)
    summary={}
    for name in ['greedy','persistence','exact_mwm','graph_ppo']:
        row,_=play(trace,name,model=model if name=='graph_ppo' else None,seed=42)
        summary[name]={k:row[k] for k in ['delivered_gbit','starts','served_demand_ratio']}
    print(json.dumps(summary,indent=2))
    print('SMOKE OK; random/untrained model scores are NOT research results')

if __name__=='__main__':main()
