"""Replay the two nominal TLE cells without supplementary inputs.

Run from leo_graph_rl_env with PYTHONPATH=src:. using the project's Python.
Only reads frozen traces, project checkpoints and archived episode CSVs.
All contrasts compare Y10 (age and readiness) with Y00 (neither group).
The gateway cut bounds the delivered volume under a given schedule and
does not account for downstream bottlenecks. The all-visible calculation
relaxes conflicts at receiving terminals and ignores acquisition delays.
Confidence intervals are exploratory percentile intervals, unadjusted.
"""
from pathlib import Path
import csv
import numpy as np
import torch
from leo_graph_rl.evaluate import load_checkpoint, env_settings
from leo_graph_rl.env import ATPLaserEnv
from leo_graph_rl.scenario import Trace

torch.set_num_threads(1)
paths = {
    'Y10':Path('results/tle_extension_3Oe2fIQb/Y10'),
    'Y00':Path('results/revision_20261215_091643/E02/no_atp'),
}
traces = [Trace.load(f) for f in sorted(Path('data/processed/starlink_suite/test').glob('*.npz'))]
assert len(traces)==10

def connected(tr,t,mask):
    """Return the number of destinations connected to any source and their demand."""
    host = tr.terminal_satellite
    dst = tr.demand_gbps[t]
    edges = host[tr.edge_terminals[mask & (tr.capacity_gbps[t]>0)]]
    comp = set(np.flatnonzero(tr.gateway_gbps[t]>0))
    prev = -1
    while len(comp)>prev:
        prev = len(comp)
        for u,v in edges:
            if u in comp or v in comp:
                comp.update([u,v])
    return (dst[list(comp)]>0).sum(), dst[list(comp)].sum()

def gateway_metrics(tr,t,mask):
    """Compute an outgoing cut bound ignoring downstream competition."""
    host = tr.terminal_satellite
    gw = tr.gateway_gbps[t]
    terminals = tr.edge_terminals
    cross = (gw[host[terminals]]>0).sum(1)==1
    ids = np.where(mask & cross)[0]
    edge_rate = tr.capacity_gbps[t,ids]
    ports = terminals[ids]
    bound = 0.
    for src in np.flatnonzero(gw>0):
        maxima = [edge_rate[(ports==p).any(1)].max(initial=0.)
                  for p in np.flatnonzero(host==src)]
        bound += min(gw[src],sum(maxima))
    return bound,len(ids)

def measure(tr,model,cfg):
    env = ATPLaserEnv(tr, **env_settings({},cfg),hide_atp=cfg.get('hide_atp',False),
                      hide_recent_use=cfg.get('hide_recent_use',False))
    obs,_ = env.reset()
    vol,cut,links,hits,dem = 0.,0.,0,0,0.
    for t in range(tr.horizon):
        act = model.sample(obs,deterministic=True)[0]
        obs,_,_,_,info = env.step(act)
        ready = env.price_observed.astype(bool)
        assert ready.sum()==info['ready']
        n,r = connected(tr,t,ready)
        c,m = gateway_metrics(tr,t,ready)
        assert info['throughput_gbps']<=c+1e-6
        vol += info['delivered_gbit']
        cut += c*tr.slot_seconds
        links += m
        hits += n
        dem += r
    return [vol, cut, cut-vol, links/tr.horizon, 100*hits/(tr.demand_gbps>0).sum(),
            100*dem/tr.demand_gbps.sum(),100*vol/(tr.demand_gbps.sum()*tr.slot_seconds)]

def main():
    all_visible,ub = [],[]
    for tr in traces:
        visible = tr.visible.astype(bool)
        all_visible.extend([connected(tr,t,visible[t])[0] for t in range(tr.horizon)])
        ub.append(sum(gateway_metrics(tr,t,visible[t])[0] for t in range(tr.horizon))*tr.slot_seconds)
    print('Destination counts under all visible links:',min(all_visible),max(all_visible))
    print('Mean gateway cut upper bound (Gbit):',np.mean(ub))
    demand = np.array([tr.demand_gbps.sum()*tr.slot_seconds for tr in traces])
    print('Upper bound on mean of served fractions (%):',100*np.mean(ub/demand))
    print('Upper bound on pooled served fraction (%):',100*np.sum(ub)/np.sum(demand))
    values={}
    for k,d in paths.items():
        runs=[]
        for s in range(2026,2031):
            model,cfg = load_checkpoint(d/f'seed_{s}/best_model.pt')
            assert cfg['train_seed']==s and cfg.get('hide_atp',False)==(k=='Y00')
            assert cfg.get('hide_recent_use',False)==(k=='Y10')
            assert not cfg.get('hide_atp_progress',False) and not cfg.get('hide_dual',False)
            with (d/f'eval_seed_{s}/per_trace.csv').open() as f:
                expected={r['trace']:float(r['delivered_gbit']) for r in csv.DictReader(f)}
            results=np.array([measure(tr,model,cfg) for tr in traces])
            np.testing.assert_allclose(results[:,0],[expected[tr.label] for tr in traces],rtol=0,atol=1e-5)
            runs.append(results)
        values[k]=np.array(runs)
    # Reproduce the order of resampling in compute_2x2_bootstrap.
    rng=np.random.default_rng(0)
    ti=rng.integers(0,10,(50000,10))
    shared=rng.integers(0,5,(50000,5))
    seeds={k:rng.integers(0,5,(50000,5)) for k in ('Y11','Y01','Y10','Y00')}
    metrics=['delivered_gbit','ready_gateway_cut_gbit','cut_minus_delivered_gbit',
             'ready_gateway_edges_per_slot','reachable_dest_pct','reachable_demand_pct','served_pct']
    for i,name in enumerate(metrics):
        def draw(k):
            return values[k][:,:,i][seeds[k][:,:,None],ti[:,None,:]].mean((1,2))
        ci=np.percentile(draw('Y10')-draw('Y00'),[2.5,97.5])
        a,b=[values[k][:,:,i].mean() for k in ('Y10','Y00')]
        print(name,'Y10, Y00, diff, CI:',np.round([a,b,a-b,*ci],5))
    gap=values['Y10']-values['Y00']
    print('Delta by seed (2026 to 2030)',gap.mean(1).round(2))
    print('Delta by window (UTC order)',gap.mean(0).round(2))
    print('Shared-seed CI, difference in ready gateway cuts:',
          np.percentile(gap[:,:,1][shared[:,:,None],ti[:,None,:]].mean((1,2)),[2.5,97.5]))
    for j in range(5):
        rng=np.random.default_rng(0)
        trace_draw=rng.integers(0,10,(50000,10))
        rng.integers(0,4,(50000,4))
        sd={k:rng.integers(0,4,(50000,4)) for k in ('Y11','Y01','Y10','Y00')}
        def omit(k):
            x=np.delete(values[k][:,:,1],j,axis=0)
            return x[sd[k][:,:,None],trace_draw[:,None,:]].mean((1,2))
        print('Gateway cut diff CI omitting',2026+j,
              np.percentile(omit('Y10')-omit('Y00'),[2.5,97.5]))
if __name__=='__main__':
    main()
