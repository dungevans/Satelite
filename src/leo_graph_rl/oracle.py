"""Tiny exact, clairvoyant reference via dynamic programming over matchings.

This is intentionally restricted to very small traces and uses *all future*
visibility/demand. It is an offline upper bound, NOT a deployable RL baseline,
NOT a mixed-integer LP optimum over multiple routing paths.
"""
from __future__ import annotations
from functools import lru_cache
import numpy as np
from .scenario import Trace
from .atp import ATPState,transition
from .routing import evaluate


def matchings(edge_terminals:np.ndarray,visible:np.ndarray):
    """Generate all feasible matchings for one snapshot, including empty."""
    edges=np.asarray(edge_terminals)
    active=[int(i) for i in np.flatnonzero(visible)]
    selection=np.zeros(len(edges),dtype=np.int8)
    def recurse(pos,used):
        if pos>=len(active):
            yield selection.copy();return
        e=active[pos]
        yield from recurse(pos+1,used)
        u,v=map(int,edges[e])
        if u not in used and v not in used:
            selection[e]=1
            yield from recurse(pos+1,used|{u,v})
            selection[e]=0
    yield from recurse(0,set())


def solve_exact_tiny(trace:Trace, max_edges=8,max_slots=5):
    if trace.num_edges>max_edges or trace.horizon>max_slots:
        raise ValueError('Tiny oracle limited to <=8 links, <=5 slots by default')
    actions=[list(matchings(trace.edge_terminals,trace.visible[t])) for t in range(trace.horizon)]
    e=trace.num_edges
    empty=tuple([0]*e)
    @lru_cache(maxsize=None)
    def value(t,prev,age):
        if t==trace.horizon:return 0.0,()
        state=ATPState(np.array(prev,dtype=np.int8),np.array(age,dtype=np.int64))
        best=-float('inf');bestseq=()
        for choice in actions[t]:
            nxt,_,ready=transition(state,choice,trace.delay_slots)
            throughput=evaluate(trace,t,ready).throughput_gbps
            future,seq=value(t+1,tuple(map(int,nxt.previous)),tuple(map(int,nxt.age)))
            score=trace.slot_seconds*throughput+future
            if score>best:
                best=score;bestseq=(tuple(map(int,choice)),)+seq
        return best,bestseq
    result,sequence=value(0,empty,empty)
    return {'delivered_gbit':result,'actions':np.asarray(sequence,dtype=np.int8),
            'state_count':value.cache_info().currsize}
