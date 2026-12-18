"""Paired-trace evaluation of learned policy vs classical matching baselines.

No training/test trace overlap when --seed-start differs from training seeds.
All solvers call the same physical ATP transition and routing-LP evaluator.

v0.2 adds: environment settings taken from the checkpoint, decision vs. LP
wall-clock time, link lifetime, per-gateway utilisation, disconnected
commodities, Jain fairness, non-maximal (early-STOP) decisions, IQM and
percentile-bootstrap 95% CIs over traces (Agarwal et al., 2021).
"""
from __future__ import annotations
import argparse, csv, json, time
from pathlib import Path
import numpy as np
import torch
from .baselines import choose
from .config import load
from .env import ATPLaserEnv, OBS_VERSION
from .scenario import synthetic_trace, Trace
from .policy import GraphActorCritic

ENV_KEYS = ('reward_reference_gbps', 'rate_scale_gbps', 'setup_penalty', 'unmet_penalty', 'preview_slots')
SUMMARY_METRICS = ('delivered_gbit', 'average_gbps', 'served_demand_ratio', 'starts',
                   'occupied_unready_fraction', 'total_reward', 'mean_link_lifetime_slots',
                   'jain_fairness', 'disconnected_commodity_fraction', 'nonmaximal_decision_fraction',
                   'mean_gateway_utilization', 'decision_ms_per_slot', 'lp_ms_per_slot')


def load_checkpoint(path, device='cpu'):
    # Only load checkpoints you created/trust. weights_only=True avoids pickle execution.
    info = torch.load(path, map_location=device, weights_only=True)
    version = int(info.get('obs_version', 1))
    if version != OBS_VERSION:
        raise ValueError(f'{path}: checkpoint uses observation version {version}, environment uses '
                         f'{OBS_VERSION}. Retrain the policy with the current code (v0.2 features '
                         f'are scale-free and include the dual potential).')
    model = GraphActorCritic(hidden=int(info['hidden']), encoder=str(info['encoder']),
                             layers=int(info['layers']),
                             force_maximal=bool(info.get('force_maximal', True)),
                             use_ar=bool(info.get('use_ar', True))).to(device)
    model.load_state_dict(info['model_state_dict'])
    model.eval()
    return model, info


def env_settings(cfg_env: dict, state: dict | None = None) -> dict:
    """Checkpoint environment settings win over the YAML (train/test consistency)."""
    merged = dict(cfg_env)
    if state:
        merged.update(state.get('environment_config', {}) or {})
    return {k: merged[k] for k in ENV_KEYS if k in merged and merged[k] is not None}


def _is_maximal(trace: Trace, t: int, action: np.ndarray) -> bool:
    used = set(map(int, trace.edge_terminals[action.astype(bool)].reshape(-1)))
    for e in np.flatnonzero(trace.visible[t] & (trace.capacity_gbps[t] > 0)):
        u, v = map(int, trace.edge_terminals[e])
        if not action[e] and u not in used and v not in used:
            return False
    return True


def _lifetimes(actions: np.ndarray) -> list[int]:
    """Lengths of maximal runs of consecutive reservations per link (right-censored at horizon)."""
    runs = []
    for col in actions.T:
        length = 0
        for x in col:
            if x:
                length += 1
            elif length:
                runs.append(length); length = 0
        if length:
            runs.append(length)
    return runs


def jain(x: np.ndarray) -> float:
    x = np.asarray(x, dtype=float)
    if x.size == 0 or not np.any(x > 0):
        return 1.0 if x.size else float('nan')
    return float(x.sum() ** 2 / (x.size * np.sum(x ** 2)))


def play(trace: Trace, method: str, model=None, setup_penalty=0.0, unmet_penalty=0.0,
         reward_reference_gbps=20.0, rate_scale_gbps=None, preview_slots=3,
         hide_dual=False, hide_atp=False, hide_atp_progress=False, hide_recent_use=False, seed=0):
    env = ATPLaserEnv(trace, setup_penalty=setup_penalty, unmet_penalty=unmet_penalty,
                      reward_reference_gbps=reward_reference_gbps, rate_scale_gbps=rate_scale_gbps,
                      preview_slots=preview_slots, hide_dual=hide_dual, hide_atp=hide_atp,
                      hide_atp_progress=hide_atp_progress, hide_recent_use=hide_recent_use)
    obs, _ = env.reset()
    rng = np.random.default_rng(seed)
    trajectory, actions = [], []
    total_reward = 0.0
    decision_s = lp_s = 0.0
    nonmaximal = 0
    while True:
        t0 = time.perf_counter()
        if method == 'graph_ppo':
            if model is None:
                raise ValueError('graph_ppo requires checkpoint')
            action, _, _, _, _ = model.sample(obs, deterministic=True)
        else:
            action = choose(env, method, rng)
        t1 = time.perf_counter()
        nonmaximal += int(not _is_maximal(trace, env.t, np.asarray(action)))
        actions.append(np.asarray(action, dtype=np.int8))
        obs, reward, done, truncated, info = env.step(action)
        lp_s += time.perf_counter() - t1  # ATP transition + routing LP + features
        decision_s += t1 - t0
        trajectory.append(info)
        total_reward += reward
        if done or truncated:
            break
    horizon = len(trajectory)
    delivered = float(sum(r['delivered_gbit'] for r in trajectory))
    avg_rate = delivered / (trace.horizon * trace.slot_seconds)
    demand_bits = float(np.sum(trace.demand_gbps) * trace.slot_seconds)
    total_occupied = sum(x['occupied'] for x in trajectory)
    total_not_ready = sum(x['atp_occupancy'] for x in trajectory)
    served_tgt = np.sum([x['served_by_target_gbps'] for x in trajectory], axis=0)
    served_src = np.sum([x['served_by_source_gbps'] for x in trajectory], axis=0)
    demand_tot = trace.demand_gbps.sum(axis=0)
    gateway_tot = trace.gateway_gbps.sum(axis=0)
    targets = demand_tot > 0
    gateways = gateway_tot > 0
    cand = sum(x['candidate_commodities'] for x in trajectory)
    conn = sum(x['connected_commodities'] for x in trajectory)
    runs = _lifetimes(np.stack(actions))
    gw_util = served_src[gateways] / gateway_tot[gateways]
    metrics = dict(method=method, trace=trace.label, seed=seed,
        delivered_gbit=delivered, average_gbps=avg_rate,
        served_demand_ratio=delivered / demand_bits if demand_bits else 1.0,
        starts=sum(x['starts'] for x in trajectory),
        occupied_unready_fraction=total_not_ready / max(1, total_occupied),
        total_reward=total_reward,
        avg_active_links=float(np.mean([x['ready'] for x in trajectory])),
        avg_connected_commodities=float(np.mean([x['connected_commodities'] for x in trajectory])),
        disconnected_commodity_fraction=(1.0 - conn / cand) if cand else 0.0,
        mean_link_lifetime_slots=float(np.mean(runs)) if runs else 0.0,
        jain_fairness=jain(served_tgt[targets] / demand_tot[targets]) if np.any(targets) else 1.0,
        mean_gateway_utilization=float(np.mean(gw_util)) if gw_util.size else 0.0,
        max_gateway_utilization=float(np.max(gw_util)) if gw_util.size else 0.0,
        nonmaximal_decision_fraction=nonmaximal / max(1, horizon),
        decision_ms_per_slot=1000.0 * decision_s / max(1, horizon),
        lp_ms_per_slot=1000.0 * lp_s / max(1, horizon))
    return metrics, trajectory


def iqm(x: np.ndarray) -> float:
    x = np.sort(np.asarray(x, dtype=float))
    if x.size < 4:
        return float(x.mean())
    lo, hi = int(np.floor(0.25 * x.size)), int(np.ceil(0.75 * x.size))
    return float(x[lo:hi].mean())


def bootstrap_ci(x: np.ndarray, reps: int = 5000, alpha: float = 0.05, seed: int = 0, stat=np.mean):
    """Percentile bootstrap CI, resampling whole traces."""
    x = np.asarray(x, dtype=float)
    if x.size < 2:
        v = float(x.mean()) if x.size else float('nan')
        return v, v
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, x.size, size=(reps, x.size))
    stats = np.apply_along_axis(stat, 1, x[idx]) if stat is not np.mean else x[idx].mean(axis=1)
    return float(np.quantile(stats, alpha / 2)), float(np.quantile(stats, 1 - alpha / 2))


def summarize(rows: list[dict], methods: list[str], reps: int = 5000) -> dict:
    summary = {}
    for method in methods:
        samples = [r for r in rows if r['method'] == method]
        summary[method] = {}
        for metric in SUMMARY_METRICS:
            vals = np.array([r[metric] for r in samples], dtype=float)
            lo, hi = bootstrap_ci(vals, reps=reps)
            summary[method][metric] = dict(mean=float(vals.mean()),
                std=float(vals.std(ddof=1)) if len(vals) > 1 else 0.0,
                iqm=iqm(vals), ci95_low=lo, ci95_high=hi, n=len(vals))
    if 'persistence' in methods:
        p = {r['seed']: r['delivered_gbit'] for r in rows if r['method'] == 'persistence'}
        paired = {}
        for method in methods:
            if method == 'persistence':
                continue
            diff = np.array([r['delivered_gbit'] - p[r['seed']] for r in rows if r['method'] == method])
            lo, hi = bootstrap_ci(diff, reps=reps)
            paired[method] = dict(mean_difference_gbit=float(diff.mean()),
                                  sd_difference_gbit=float(diff.std(ddof=1)) if len(diff) > 1 else 0.0,
                                  ci95_low=lo, ci95_high=hi,
                                  win_rate=float(np.mean(diff > 1e-9)), n=len(diff))
        summary['paired_vs_persistence'] = paired
    return summary


def evaluate_config(cfg, *, checkpoint=None, outdir='results/evaluation',
                    num_traces=None, seed_start=None, trace_path=None, trace_dir=None,
                    bootstrap_reps=5000):
    outdir = Path(outdir); outdir.mkdir(parents=True, exist_ok=True)
    num_traces = int(num_traces if num_traces is not None else cfg['evaluation']['num_traces'])
    seed_start = int(seed_start if seed_start is not None else cfg['evaluation']['seed_start'])
    model = None; state = {}
    if checkpoint:
        model, state = load_checkpoint(checkpoint)
    methods = list(cfg['evaluation']['methods'])
    if model is not None and 'graph_ppo' not in methods:
        methods.append('graph_ppo')
    if model is None:
        methods = [m for m in methods if m != 'graph_ppo']
    if trace_path and trace_dir:
        raise ValueError('Use --trace OR --trace-dir')
    if trace_dir:
        paths = sorted(Path(trace_dir).glob('*.npz'))
        if not paths:
            raise ValueError('No evaluation .npz traces found')
        traces = [Trace.load(p) for p in paths]
    elif trace_path:
        traces = [Trace.load(trace_path)]
    else:
        # Test scenario comes from the YAML on purpose (allows 16 -> 64/128 generalisation tests).
        traces = [synthetic_trace(seed=seed_start + i, **cfg['scenario']) for i in range(num_traces)]
    env_kw = env_settings(cfg['environment'], state)
    rows = []
    for i, trace in enumerate(traces):
        seed = seed_start + i
        for method in methods:
            row, _ = play(trace, method, model=model, seed=seed, **env_kw,
                          hide_dual=bool(state.get('hide_dual', False)),
                          hide_atp=bool(state.get('hide_atp', False)),
                          hide_atp_progress=bool(state.get('hide_atp_progress', False)),
                          hide_recent_use=bool(state.get('hide_recent_use', False)))
            rows.append(row)
            print(f"trace={trace.label:>22s} method={method:>12s} "
                  f"Gbit={row['delivered_gbit']:8.2f} starts={row['starts']:3d} "
                  f"dec={row['decision_ms_per_slot']:6.2f}ms lp={row['lp_ms_per_slot']:6.2f}ms", flush=True)
    with open(outdir / 'per_trace.csv', 'w', newline='', encoding='utf-8') as fh:
        writer = csv.DictWriter(fh, fieldnames=rows[0].keys()); writer.writeheader(); writer.writerows(rows)
    summary = summarize(rows, methods, reps=bootstrap_reps)
    summary['_meta'] = dict(checkpoint=str(checkpoint) if checkpoint else None, environment=env_kw,
                            num_traces=len(traces), obs_version=OBS_VERSION,
                            ci='percentile bootstrap over traces, 95%')
    with open(outdir / 'summary.json', 'w', encoding='utf-8') as fh:
        json.dump(summary, fh, ensure_ascii=False, indent=2)
    print(f'Wrote {outdir}/per_trace.csv and summary.json')
    return rows, summary


def main():
    p = argparse.ArgumentParser(description='Evaluate ATP-aware scheduling on paired traces')
    p.add_argument('--config', default='configs/toy.yaml')
    p.add_argument('--checkpoint', default=None)
    p.add_argument('--out', default='results/evaluation')
    p.add_argument('--num-traces', type=int)
    p.add_argument('--seed-start', type=int)
    p.add_argument('--trace', default=None, help='Optional frozen .npz precomputed trace')
    p.add_argument('--trace-dir', default=None, help='Optional held-out directory of .npz traces')
    p.add_argument('--bootstrap-reps', type=int, default=5000)
    args = p.parse_args()
    evaluate_config(load(args.config), checkpoint=args.checkpoint, outdir=args.out,
                    num_traces=args.num_traces, seed_start=args.seed_start,
                    trace_path=args.trace, trace_dir=args.trace_dir, bootstrap_reps=args.bootstrap_reps)


if __name__ == '__main__':
    main()
