"""Train Graph PPO. Run python -m leo_graph_rl.train --config configs/toy.yaml --quick

v0.2: periodic validation on a held-out trace set (disjoint seeds or a
separate --val-trace-dir); ``best_model.pt`` is the checkpoint with the
highest mean validation delivered data, ``model.pt`` is the last update.
Use ``--seed`` to launch independent runs for multi-seed statistics.
"""
from __future__ import annotations
import argparse
import csv
import dataclasses
import json
import os
import random
import time
from pathlib import Path
import numpy as np
import torch
from .config import load
from .env import ATPLaserEnv, OBS_VERSION
from .policy import GraphActorCritic
from .scenario import Trace, synthetic_trace
from .ppo import collect, update_ppo
from .baselines import choose

DEFAULT_VALIDATION = dict(seed_start=40000, num_traces=4, every=10)


def make_env(cfg, **overrides):
    args = {**cfg['scenario'], **cfg['environment'], **overrides}
    return ATPLaserEnv(**args)


def validation_traces(cfg, val_trace_dir=None, train_from_files=False):
    val = {**DEFAULT_VALIDATION, **(cfg.get('validation') or {})}
    if val_trace_dir:
        paths = sorted(Path(val_trace_dir).glob('*.npz'))
        if not paths:
            raise ValueError('No validation .npz traces found')
        return [Trace.load(p) for p in paths], val
    if train_from_files:
        # Synthetic validation would not match a TLE training distribution.
        return [], val
    if int(val['num_traces']) <= 0:
        return [], val
    seeds = range(int(val['seed_start']), int(val['seed_start']) + int(val['num_traces']))
    return [synthetic_trace(seed=s, **cfg['scenario']) for s in seeds], val


@torch.no_grad()
def validate(network, cfg, traces, hide_dual, hide_atp, hide_atp_progress=False, hide_recent_use=False):
    from .evaluate import play, env_settings
    network.eval()
    kw = env_settings(cfg['environment'])
    vals = [play(tr, 'graph_ppo', model=network, hide_dual=hide_dual, hide_atp=hide_atp,
                 hide_atp_progress=hide_atp_progress, hide_recent_use=hide_recent_use, **kw)[0]['delivered_gbit']
            for tr in traces]
    return float(np.mean(vals))


def _save(path, network, hidden, layers, encoder, hide_dual, hide_atp, cfg, seed, updates, source,
          extra=None, hide_atp_progress=False, hide_recent_use=False):
    torch.save(dict(model_state_dict=network.state_dict(), hidden=hidden, layers=layers,
                    encoder=encoder, force_maximal=bool(network.force_maximal),
                    use_ar=bool(network.use_ar),
                    hide_dual=hide_dual, hide_atp=hide_atp,
                    hide_atp_progress=bool(hide_atp_progress),
                    hide_recent_use=bool(hide_recent_use),
                    scenario_config=cfg['scenario'], environment_config=cfg['environment'],
                    train_seed=seed, training_updates=updates, trace_source=source,
                    obs_version=OBS_VERSION, **(extra or {})), path)


def _to_ordered_choices(obs: dict, act: np.ndarray) -> list[int]:
    """Convert a binary matching into an ordered maximal sequence ending with STOP."""
    ends = np.asarray(obs['edge_index'], dtype=np.int64)
    vis = np.asarray(obs['action_mask'], dtype=bool)
    ef = np.asarray(obs['edge_features'])
    n_nodes = int(obs['node_features'].shape[0])
    chosen = sorted(
        np.flatnonzero(act > 0.5).tolist(),
        key=lambda e: (float(ef[e, 3]), float(ef[e, 1])),
        reverse=True,
    )
    used = np.zeros(n_nodes, dtype=bool)
    seq: list[int] = []
    for e in chosen:
        u, v = int(ends[0, e]), int(ends[1, e])
        if vis[e] and not used[u] and not used[v]:
            seq.append(int(e))
            used[u] = True
            used[v] = True
    for e in np.argsort(-ef[:, 1]):
        ei = int(e)
        u, v = int(ends[0, ei]), int(ends[1, ei])
        if vis[ei] and not used[u] and not used[v]:
            seq.append(ei)
            used[u] = True
            used[v] = True
    seq.append(len(act))
    return seq


def _bc_warmstart(network: GraphActorCritic, env_fn, seeds: list[int],
                  teacher: str = 'persistence', epochs: int = 15,
                  minibatch: int = 64, lr: float = 1.5e-3, gamma: float = 0.99,
                  seed: int = 0, stats_out: dict | None = None) -> float:
    """Order-invariant Set-Aware causal behavioral cloning + critic return warm-start."""
    from .evaluate import _is_maximal
    rng = np.random.default_rng(seed)
    samples: list[tuple[dict, list[int], float]] = []
    empty_count = 0
    nonmaximal_count = 0
    for s in seeds:
        ep_env = env_fn(s) if callable(env_fn) else env_fn
        obs, _ = ep_env.reset(seed=s)
        ep: list[tuple[dict, list[int], float]] = []
        while True:
            cur_t = ep_env.t
            act = choose(ep_env, teacher, rng)
            if int(np.sum(act > 0.5)) == 0:
                empty_count += 1
            if not _is_maximal(ep_env.trace, cur_t, np.asarray(act)):
                nonmaximal_count += 1
            nxt_obs, rew, terminated, truncated, _ = ep_env.step(act)
            ep.append((obs, _to_ordered_choices(obs, act), float(rew)))
            obs = nxt_obs
            if terminated or truncated:
                break
        ret = 0.0
        ep_rets: list[tuple[dict, list[int], float]] = []
        for o_step, c_step, r_step in reversed(ep):
            ret = r_step + gamma * ret
            ep_rets.append((o_step, c_step, ret))
        samples.extend(reversed(ep_rets))
    device = next(network.parameters()).device
    rets_all = torch.tensor([r for _, _, r in samples], device=device, dtype=torch.float32)
    actor_opt = torch.optim.Adam(list(network.actor_parameters()), lr=float(lr), eps=1e-5)
    critic_opt = torch.optim.Adam(list(network.critic_parameters()), lr=3e-3, eps=1e-5)
    network.train()
    last_nll = 0.0
    for _ in range(epochs):
        order = rng.permutation(len(samples))
        nlls = []
        for chunk in np.array_split(order, max(1, int(np.ceil(len(order) / minibatch)))):
            idxs = list(map(int, chunk))
            batch_obs = [samples[i][0] for i in idxs]
            batch_seqs = [rng.permutation(samples[i][1][:-1]).tolist() for i in idxs]
            nll = network.set_bc_loss_batch(batch_obs, batch_seqs)
            if not torch.isfinite(nll):
                raise RuntimeError('Non-finite BC loss encountered')
            actor_opt.zero_grad(set_to_none=True)
            nll.backward()
            torch.nn.utils.clip_grad_norm_(network.actor_parameters(), 1.0)
            actor_opt.step()
            nlls.append(float(nll.item()))
        last_nll = float(np.mean(nlls))
    critic_epochs = max(epochs, 35)
    last_vloss = 0.0
    for _ in range(critic_epochs):
        order = rng.permutation(len(samples))
        vlosses = []
        for chunk in np.array_split(order, max(1, int(np.ceil(len(order) / minibatch)))):
            idxs = list(map(int, chunk))
            idx_t = torch.tensor(idxs, device=device)
            _, _, val = network.evaluate_batch([samples[i][0] for i in idxs],
                                               [samples[i][1] for i in idxs])
            v_loss = 0.5 * ((val - rets_all[idx_t]) ** 2).mean()
            critic_opt.zero_grad(set_to_none=True)
            v_loss.backward()
            torch.nn.utils.clip_grad_norm_(network.critic_parameters(), 1.0)
            critic_opt.step()
            vlosses.append(float(v_loss.item()))
        last_vloss = float(np.mean(vlosses))
    n_tot = max(1, len(samples))
    bc_stats = dict(
        n_samples=len(samples),
        empty_count=int(empty_count),
        empty_frac=float(empty_count / n_tot),
        nonmaximal_count=int(nonmaximal_count),
        nonmaximal_frac=float(nonmaximal_count / n_tot),
        last_nll=float(last_nll),
        last_vloss=float(last_vloss),
    )
    if stats_out is not None:
        stats_out.update(bc_stats)
    print(
        f"BC warm-start ({teacher}, actor={epochs}ep critic={critic_epochs}ep, n={len(samples)}, "
        f"empty={empty_count}, nonmax={nonmaximal_count}): nll={last_nll:.4f} v_loss={last_vloss:.4f}",
        flush=True,
    )
    return float(last_nll)


def train(cfg, quick: bool = False, outdir: str | Path = 'results/graph_ppo',
          encoder_override: str | None = None, hide_dual: bool = False, hide_atp: bool = False,
          hide_atp_progress: bool = False, hide_recent_use: bool = False,
          delay_surrogate: bool = False, surrogate_penalty: float = 0.05,
          device: str = 'cpu', trace_path: str | None = None, trace_dir: str | None = None,
          seed_override: int | None = None, val_trace_dir: str | None = None,
          bc_epochs: int | None = None, bc_teacher: str | None = None,
          use_ar: bool = True, ratio_mode: str = 'length_norm',
          preview_slots_override: int | None = None):
    t_start = time.perf_counter()
    if preview_slots_override is not None:
        cfg = {**cfg, 'environment': {**cfg['environment'], 'preview_slots': int(preview_slots_override)}}
    outdir = Path(outdir); outdir.mkdir(parents=True, exist_ok=True)
    ppo = cfg['ppo']
    base_seed = int(seed_override if seed_override is not None else ppo.get('seed', 0))
    random.seed(base_seed); np.random.seed(base_seed); torch.manual_seed(base_seed)
    # Tiny experiments are faster and easier to reproduce without BLAS oversubscription.
    torch.set_num_threads(min(int(os.getenv('TORCH_NUM_THREADS', '2')), torch.get_num_threads()))
    encoder = encoder_override or cfg['network']['encoder']
    hidden = int(cfg['network']['hidden'])
    layers = int(cfg['network']['layers'])
    default_max = float(cfg['environment'].get('setup_penalty', 0.0)) <= 0.0
    force_maximal = bool(cfg['network'].get('force_maximal', default_max))
    use_ar = bool(use_ar and cfg['network'].get('use_ar', True))
    network = GraphActorCritic(hidden=hidden, encoder=encoder, layers=layers,
                               force_maximal=force_maximal, use_ar=use_ar).to(device)
    base_lr = float(ppo['lr'])
    lr_anneal = bool(ppo.get('lr_anneal', True))
    target_kl = ppo.get('target_kl', 0.03)
    target_kl = None if target_kl is None else float(target_kl)
    optimizer = torch.optim.Adam(network.parameters(), lr=base_lr, eps=1e-5)
    if trace_path and trace_dir:
        raise ValueError('Use either --trace or --trace-dir')
    source = 'file' if trace_path else ('directory' if trace_dir else 'synthetic')
    train_env_overrides = {}
    if delay_surrogate:
        # Train without physical ATP readiness delay, replacing it with a switching penalty.
        # Validation and saved checkpoint environment_config ALWAYS keep true physical ATP!
        train_env_overrides = dict(atp_seconds=0.0, setup_penalty=float(surrogate_penalty))
    if trace_path or trace_dir:
        paths = ([Path(trace_path)] if trace_path else sorted(Path(trace_dir).glob('*.npz')))
        if not paths:
            raise ValueError('No .npz training traces found')
        traces = [Trace.load(path) for path in paths]
        if delay_surrogate:
            train_traces = [dataclasses.replace(tr, delay_slots=np.zeros_like(tr.delay_slots)) for tr in traces]
        else:
            train_traces = traces
        print(f'Training on {len(train_traces)} frozen traces (ensure separate test set)')
        env = lambda seed: make_env(cfg, trace=train_traces[seed % len(train_traces)],
                                    hide_dual=hide_dual, hide_atp=hide_atp,
                                    hide_atp_progress=hide_atp_progress,
                                    hide_recent_use=hide_recent_use, **train_env_overrides)
    else:
        env = make_env(cfg, hide_dual=hide_dual, hide_atp=hide_atp,
                       hide_atp_progress=hide_atp_progress,
                       hide_recent_use=hide_recent_use, **train_env_overrides)
    val_traces, val_cfg = validation_traces(cfg, val_trace_dir, train_from_files=bool(trace_path or trace_dir))
    if not val_traces:
        print('WARNING: no validation set -> best_model.pt will equal the last checkpoint')
    updates = 2 if quick else int(ppo['updates'])
    n_episodes = 2 if quick else int(ppo['episodes_per_update'])
    epochs = 2 if quick else int(ppo['epochs'])
    every = 1 if quick else max(1, int(val_cfg['every']))
    records = []
    best = (-float('inf'), 0)
    best_ppo = (-float('inf'), 0)
    best_path = outdir / 'best_model.pt'
    best_ppo_path = outdir / 'best_ppo_model.pt'
    n_bc_epochs = int(ppo.get('bc_epochs', 0)) if bc_epochs is None else int(bc_epochs)
    teacher_name = str(ppo.get('bc_teacher', 'persistence')) if bc_teacher is None else str(bc_teacher)
    extra_meta = dict(delay_surrogate=bool(delay_surrogate),
                      surrogate_penalty=float(surrogate_penalty) if delay_surrogate else 0.0,
                      bc_epochs=n_bc_epochs, bc_teacher=teacher_name,
                      ratio_mode=str(ratio_mode))
    bc_stats = None
    bc_val = None
    if n_bc_epochs > 0 and not quick:
        bc_seeds = (list(range(len(train_traces))) if (trace_path or trace_dir)
                    else [base_seed + i for i in range(16)])
        bc_stats = {}
        _bc_warmstart(network, env, bc_seeds, teacher=teacher_name, epochs=n_bc_epochs,
                      gamma=float(ppo['gamma']), seed=base_seed, stats_out=bc_stats)
        if val_traces:
            bc_val = validate(network, cfg, val_traces, hide_dual, hide_atp, hide_atp_progress, hide_recent_use)
            best = (bc_val, 0)
            _save(best_path, network, hidden, layers, encoder, hide_dual, hide_atp, cfg, base_seed,
                  0, source, dict(val_delivered_gbit=bc_val, bc_stats=bc_stats, **extra_meta),
                  hide_atp_progress=hide_atp_progress, hide_recent_use=hide_recent_use)
            print(f"BC init validation val={bc_val:.2f}", flush=True)
        _save(outdir / 'bc_only.pt', network, hidden, layers, encoder, hide_dual, hide_atp, cfg, base_seed,
              0, source, dict(val_delivered_gbit=bc_val, bc_stats=bc_stats, **extra_meta),
              hide_atp_progress=hide_atp_progress, hide_recent_use=hide_recent_use)
    for update in range(updates):
        if lr_anneal and updates > 1:
            frac = 1.0 - 0.9 * (update / (updates - 1))
            for pg in optimizer.param_groups:
                pg['lr'] = base_lr * frac
        seeds = [base_seed + update * n_episodes + i for i in range(n_episodes)]
        samples, stats = collect(network, env, seeds, gamma=ppo['gamma'], gae_lambda=ppo['gae_lambda'])
        summary = update_ppo(network, optimizer, samples, epochs=epochs,
                             minibatch=int(ppo['minibatch']), clip=float(ppo['clip']),
                             vf_coef=float(ppo['vf_coef']), ent_coef=float(ppo['ent_coef']),
                             max_grad_norm=float(ppo['max_grad_norm']), target_kl=target_kl,
                             seed=base_seed + update, ratio_mode=ratio_mode)
        row = {'update': update + 1, 'steps': len(samples),
               'mean_reward': float(np.mean([x['total_reward'] for x in stats])),
               'mean_delivered_gbit': float(np.mean([x['delivered_gbit'] for x in stats])),
               'mean_acquisition_starts': float(np.mean([x['starts'] for x in stats])), **summary,
               'val_delivered_gbit': ''}
        if val_traces and ((update + 1) % every == 0 or update + 1 == updates):
            score = validate(network, cfg, val_traces, hide_dual, hide_atp, hide_atp_progress, hide_recent_use)
            row['val_delivered_gbit'] = score
            if score >= best[0] - 1e-6:
                best = (max(best[0], score), update + 1)
                _save(best_path, network, hidden, layers, encoder, hide_dual, hide_atp, cfg, base_seed,
                      update + 1, source, dict(val_delivered_gbit=score, **extra_meta),
                      hide_atp_progress=hide_atp_progress, hide_recent_use=hide_recent_use)
            if score >= best_ppo[0] - 1e-6:
                best_ppo = (max(best_ppo[0], score), update + 1)
                _save(best_ppo_path, network, hidden, layers, encoder, hide_dual, hide_atp, cfg, base_seed,
                      update + 1, source, dict(val_delivered_gbit=score, **extra_meta),
                      hide_atp_progress=hide_atp_progress, hide_recent_use=hide_recent_use)
        records.append(row)
        val_txt = f" val={row['val_delivered_gbit']:.2f}" if row['val_delivered_gbit'] != '' else ''
        print(f"update={row['update']:3d} steps={row['steps']:4d} "
              f"delivered_gbit={row['mean_delivered_gbit']:.2f} "
              f"reward={row['mean_reward']:.3f} loss={row['loss']:.3f}{val_txt}", flush=True)
    checkpoint = outdir / 'model.pt'
    # Built-in weights_only=True can read this dict of tensors and primitive values.
    _save(checkpoint, network, hidden, layers, encoder, hide_dual, hide_atp, cfg, base_seed, updates, source,
          extra_meta, hide_atp_progress=hide_atp_progress, hide_recent_use=hide_recent_use)
    if not val_traces:
        _save(best_path, network, hidden, layers, encoder, hide_dual, hide_atp, cfg, base_seed, updates, source,
              extra_meta, hide_atp_progress=hide_atp_progress, hide_recent_use=hide_recent_use)
        _save(best_ppo_path, network, hidden, layers, encoder, hide_dual, hide_atp, cfg, base_seed, updates, source,
              extra_meta, hide_atp_progress=hide_atp_progress, hide_recent_use=hide_recent_use)
    else:
        print(f'Best validation {best[0]:.2f} Gbit at update {best[1]} -> {best_path}')
        print(f'Best PPO-only validation {best_ppo[0]:.2f} Gbit at update {best_ppo[1]} -> {best_ppo_path}')
    wall_s = time.perf_counter() - t_start
    with open(outdir / 'history.csv', 'w', newline='', encoding='utf-8') as fh:
        writer = csv.DictWriter(fh, fieldnames=list(records[0])); writer.writeheader(); writer.writerows(records)
    with open(outdir / 'config.json', 'w', encoding='utf-8') as fh:
        json.dump({**cfg, '_run': dict(seed=base_seed, best_update=best[1], best_val=best[0] if val_traces else None,
                                       best_ppo_update=best_ppo[1],
                                       best_ppo_val=best_ppo[0] if (val_traces and best_ppo[1] > 0) else None,
                                       bc_val=bc_val, bc_stats=bc_stats,
                                       obs_version=OBS_VERSION, use_ar=use_ar,
                                       hide_dual=bool(hide_dual), hide_atp=bool(hide_atp),
                                       hide_atp_progress=bool(hide_atp_progress),
                                       hide_recent_use=bool(hide_recent_use),
                                       preview_slots=int(cfg['environment'].get('preview_slots', 3)),
                                       ratio_mode=str(ratio_mode),
                                       delay_surrogate=bool(delay_surrogate),
                                       surrogate_penalty=float(surrogate_penalty) if delay_surrogate else 0.0,
                                       bc_epochs=n_bc_epochs, bc_teacher=teacher_name,
                                       train_wall_seconds=round(wall_s, 3))}, fh, ensure_ascii=False, indent=2)
    print(f'Checkpoint: {checkpoint}')
    return checkpoint, records


def main():
    parser = argparse.ArgumentParser(description='Graph PPO for ATP-aware LEO laser matching')
    parser.add_argument('--config', default='configs/toy.yaml')
    parser.add_argument('--out', default='results/graph_ppo')
    parser.add_argument('--quick', action='store_true', help='2 updates x 2 episodes (smoke run)')
    parser.add_argument('--encoder', choices=['graph', 'mlp'])
    parser.add_argument('--no-dual', action='store_true')
    parser.add_argument('--no-atp-observation', action='store_true')
    parser.add_argument('--no-atp-progress', action='store_true',
                        help='Ablation E01: zero only atp_progress and ready_if_kept edge features')
    parser.add_argument('--no-recent-use', action='store_true',
                        help='Ablation: zero previous, delay, price_observed, edge_load; keep ATP progress & dual')
    parser.add_argument('--preview-slots', type=int, default=None,
                        help='Override environment.preview_slots for training, validation, and checkpoint')
    parser.add_argument('--delay-surrogate', action='store_true',
                        help='Ablation: train with atp_seconds=0 + setup_penalty surrogate; validate/eval on physical ATP')
    parser.add_argument('--surrogate-penalty', type=float, default=0.05,
                        help='Switching penalty used when --delay-surrogate is active')
    parser.add_argument('--device', default='cpu')
    parser.add_argument('--seed', type=int, default=None, help='Override ppo.seed (multi-seed runs)')
    parser.add_argument('--trace', default=None, help='Train repeatedly on one fixed NPZ (overfit risk)')
    parser.add_argument('--trace-dir', default=None, help='Folder containing TRAIN NPZ traces only')
    parser.add_argument('--val-trace-dir', default=None, help='Folder containing VALIDATION NPZ traces')
    parser.add_argument('--bc-epochs', type=int, default=None, help='Optional causal BC warm-start epochs')
    parser.add_argument('--bc-teacher', default=None, help='Teacher policy for BC warm-start (e.g. persistence)')
    parser.add_argument('--no-ar', action='store_true', help='Disable autoregressive chosen-link summary (ablation)')
    parser.add_argument('--ratio-mode', choices=['length_norm', 'joint'], default='length_norm',
                        help='PPO ratio aggregation: length_norm (default) or joint sequence ratio')
    args = parser.parse_args()
    train(load(args.config), args.quick, args.out, args.encoder, args.no_dual, args.no_atp_observation,
          args.no_atp_progress, args.no_recent_use, args.delay_surrogate, args.surrogate_penalty,
          args.device, args.trace, args.trace_dir, args.seed, args.val_trace_dir,
          args.bc_epochs, args.bc_teacher, use_ar=not args.no_ar, ratio_mode=args.ratio_mode,
          preview_slots_override=args.preview_slots)


if __name__ == '__main__':
    main()
