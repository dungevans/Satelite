"""Reference baselines evaluated on EXACTLY the same physical ATP+LP environment.

Includes:
- Classical & peer-reviewed baselines: ``greedy``, ``exact_mwm`` (MRate, IEEE TCOM'25),
  ``plus_grid`` (+Grid, ACM CoNEXT'19), ``ldm`` (Longest-Duration Matching, IEEE TWC'21),
  ``persistence``, ``lookahead_persistence``, ``dual_greedy``, ``random``
- ``dujo`` (and ``dujo_last``): faithful port of ``leo-sat-flow`` snapshot Lagrangian
  relaxation + common causal ATP replay
- ``myopic_milp``: exact 1-slot Joint Matching + Multi-Commodity Flow MILP (HiGHS)
- ``rolling_milp``: causal receding-horizon ATP-aware Joint Matching + MCF MILP (HiGHS)
- ``clairvoyant_rolling_milp``: offline receding-horizon MILP upper-bound reference
"""
from __future__ import annotations
import numpy as np
import networkx as nx
from .env import ATPLaserEnv


def _greedy_matching(edges,visible,weights,preferred=None):
    chosen=np.zeros(len(edges),dtype=np.int8)
    used=set()
    ordered=[]
    if preferred is not None:
        ordered += [int(e) for e in np.flatnonzero(preferred & visible)]
    ordered += [int(e) for e in np.argsort(-weights,kind='stable')]
    for e in ordered:
        if not visible[e] or chosen[e]:continue
        if weights[e] <= 0 and (preferred is None or not preferred[e]):continue
        u,v=map(int,edges[e])
        if u in used or v in used:continue
        chosen[e]=1;used.update([u,v])
    return chosen


def choose(env:ATPLaserEnv, method:str='persistence',rng:np.random.Generator|None=None):
    tr=env.trace
    t=env.t
    if t>=tr.horizon:raise RuntimeError('Episode complete')
    visible=tr.visible[t].astype(bool)
    rates=tr.capacity_gbps[t]
    if method=='greedy':
        return _greedy_matching(tr.edge_terminals,visible,rates)
    if method=='persistence':
        return _greedy_matching(tr.edge_terminals,visible,rates,
                                preferred=env.state.previous.astype(bool))
    if method=='lookahead_persistence':
        held=env.state.previous.astype(bool)
        end=min(tr.horizon,t+max(1,int(env.preview_slots)))
        rem_vis=np.cumprod(tr.visible[t:end]>0,axis=0).sum(axis=0).astype(float)
        rem_d=np.where(held,np.maximum(0,tr.delay_slots-env.state.age),tr.delay_slots)
        usable_slots=np.maximum(0.0,rem_vis-rem_d)
        keep=held & (usable_slots>=1.0)
        score=rates*usable_slots/(1.0+rem_d)
        return _greedy_matching(tr.edge_terminals,visible,score,preferred=keep)
    if method=='dual_greedy':
        # Held links mid-ATP or actively carrying flow are preserved to prevent
        # acquisition thrashing; idle ready links can be released so candidate
        # links with high projected dual potential & lookahead visibility take over.
        held=env.state.previous.astype(bool)
        ready_prev=env.price_observed>0
        keep=held & ((~ready_prev) | (env.edge_load>1e-3))
        end=min(tr.horizon,t+max(1,int(env.preview_slots)))
        vis_frac=tr.visible[t:end].mean(axis=0)
        rem_d=np.where(held,np.maximum(0,tr.delay_slots-env.state.age),tr.delay_slots)
        signal=np.where(ready_prev,env.price,env.potential)
        score=rates*(1.0 + signal)*(0.5 + 0.5*vis_frac)/(1.0 + rem_d)
        return _greedy_matching(tr.edge_terminals,visible,score,preferred=keep)
    if method=='random':
        rng=np.random.default_rng() if rng is None else rng
        return _greedy_matching(tr.edge_terminals,visible,rng.uniform(0.01,1.,len(visible)))
    if method=='exact_mwm':
        graph=nx.Graph()
        for e,(u,v) in enumerate(tr.edge_terminals):
            if visible[e] and rates[e]>0:
                graph.add_edge(int(u),int(v),weight=float(rates[e]),index=e)
        matching=nx.algorithms.matching.max_weight_matching(graph,maxcardinality=False,weight='weight')
        selection=np.zeros(tr.num_edges,dtype=np.int8)
        for u,v in matching:
            selection[graph[u][v]['index']]=1
        return selection
    if method=='plus_grid':
        end=min(tr.horizon,t+max(1,int(env.preview_slots)))
        vis_frac=tr.visible[t:end].mean(axis=0)
        s=tr.num_satellites
        p=max(2,s//2)
        su=tr.terminal_satellite[tr.edge_terminals[:,0]]
        sv=tr.terminal_satellite[tr.edge_terminals[:,1]]
        same_plane=(su//p)==(sv//p)
        diff=np.abs(su-sv)
        plane_size=np.where(su<p,p,s-p)
        is_grid_adj=same_plane & ((diff==1) | (diff==plane_size-1))
        score=(1.0*is_grid_adj.astype(float))+vis_frac+1e-4*rates
        preferred=env.state.previous.astype(bool)
        return _greedy_matching(tr.edge_terminals,visible,score,preferred=preferred)
    if method=='ldm':
        end=min(tr.horizon,t+max(1,int(env.preview_slots)))
        rem_vis=np.cumprod(tr.visible[t:end]>0,axis=0).sum(axis=0).astype(float)
        graph=nx.Graph()
        for e,(u,v) in enumerate(tr.edge_terminals):
            if visible[e] and rates[e]>0:
                w=float(rem_vis[e])+1e-3*float(rates[e])
                graph.add_edge(int(u),int(v),weight=w,index=e)
        matching=nx.algorithms.matching.max_weight_matching(graph,maxcardinality=False,weight='weight')
        selection=np.zeros(tr.num_edges,dtype=np.int8)
        for u,v in matching:
            selection[graph[u][v]['index']]=1
        return selection
    if method in ('dujo', 'dujo_best'):
        from .dujo import choose_dujo
        return choose_dujo(env, eval_mode='best')
    if method == 'dujo_last':
        from .dujo import choose_dujo
        return choose_dujo(env, eval_mode='last')
    if method == 'myopic_milp':
        from .milp import choose_myopic_milp
        return choose_myopic_milp(env)
    if method == 'rolling_milp':
        from .milp import choose_rolling_milp
        return choose_rolling_milp(env, forecast_mode='hold')
    if method == 'rolling_milp_w4':
        from .milp import choose_rolling_milp
        return choose_rolling_milp(env, horizon_w=4, forecast_mode='hold')
    if method == 'rolling_milp_w6':
        from .milp import choose_rolling_milp
        return choose_rolling_milp(env, horizon_w=6, forecast_mode='hold')
    if method == 'clairvoyant_rolling_milp':
        from .milp import choose_rolling_milp
        return choose_rolling_milp(env, forecast_mode='clairvoyant')
    raise ValueError(f'Unknown method: {method}')
