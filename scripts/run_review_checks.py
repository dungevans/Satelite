"""Run verification checks for REVIEW_6P_2026-12-15.md using existing checkpoints.

Outputs saved strictly under results/revision_20261215_091643/review_checks/:
- e01_tle_best_ppo_per_trace.csv & p03_e01_sensitivity.json (P0.3)
- p05_e04_cis.json (P0.5 paired seed+trace & independent-seed 2-way CIs)
- p06_uniform_latency.json (P0.6 uniform single-threaded per-slot mean & P95 latency)
"""
from __future__ import annotations
import csv
import json
import os
import time
from pathlib import Path
import numpy as np

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")
os.environ.setdefault("TORCH_NUM_THREADS", "1")

import torch
torch.set_num_threads(1)

from leo_graph_rl.baselines import choose
from leo_graph_rl.config import load
from leo_graph_rl.env import ATPLaserEnv
from leo_graph_rl.evaluate import env_settings, load_checkpoint, play
from leo_graph_rl.scenario import Trace, synthetic_trace


SEEDS = [2026, 2027, 2028, 2029, 2030]


def _bootstrap_2way(m1: np.ndarray, m2: np.ndarray, *, paired_seeds: bool, reps: int = 50000, seed: int = 0):
    diffs_tr = m1.mean(axis=0) - m2.mean(axis=0)
    rng1 = np.random.default_rng(seed)
    nt = m1.shape[1]
    ti1 = rng1.integers(0, nt, (reps, nt))
    ci1 = np.percentile(diffs_tr[ti1].mean(axis=1), [2.5, 97.5])

    rng2 = np.random.default_rng(seed)
    ti2 = rng2.integers(0, nt, (reps, nt))
    s1 = rng2.integers(0, m1.shape[0], (reps, m1.shape[0]))
    if paired_seeds:
        assert m1.shape[0] == m2.shape[0]
        s2 = s1
    else:
        s2 = rng2.integers(0, m2.shape[0], (reps, m2.shape[0]))
    b1 = m1[s1[:, :, None], ti2[:, None, :]].mean(axis=(1, 2))
    b2 = m2[s2[:, :, None], ti2[:, None, :]].mean(axis=(1, 2))
    ci2 = np.percentile(b1 - b2, [2.5, 97.5])
    return {
        "mean_diff": float(diffs_tr.mean()),
        "wins": int((diffs_tr > 1e-9).sum()),
        "n_traces": int(nt),
        "ci_1way": [float(ci1[0]), float(ci1[1])],
        "ci_2way": [float(ci2[0]), float(ci2[1])],
    }


def _load_matrix(parent: Path):
    rows_by_seed = {}
    traces = None
    for s in SEEDS:
        with open(parent / f"eval_seed_{s}/per_trace.csv", encoding="utf-8") as f:
            rs = list(csv.DictReader(f))
        if traces is None:
            traces = [r["trace"] for r in rs]
        else:
            assert [r["trace"] for r in rs] == traces
        rows_by_seed[s] = {r["trace"]: r for r in rs}
    mat = np.array([[float(rows_by_seed[s][t]["delivered_gbit"]) for t in traces] for s in SEEDS])
    return traces, mat, rows_by_seed


def run_p03(rev_dir: Path, out_dir: Path):
    tle_cfg = load("configs/starlink_tle.yaml")
    env_kw = env_settings(tle_cfg["environment"])
    test_traces = [Trace.load(p) for p in sorted(Path("data/processed/starlink_suite/test").glob("*.npz"))]

    all_rows = []
    mat_e01_ppo = np.zeros((len(SEEDS), len(test_traces)), dtype=float)
    for si, s in enumerate(SEEDS):
        ckpt = rev_dir / f"E01_tle/no_atp_progress/seed_{s}/best_ppo_model.pt"
        mod, state = load_checkpoint(ckpt)
        for ti, tr in enumerate(test_traces):
            row, _ = play(
                tr, "graph_ppo", model=mod, seed=50000 + ti, **env_kw,
                hide_dual=bool(state.get("hide_dual", False)),
                hide_atp=bool(state.get("hide_atp", False)),
                hide_atp_progress=bool(state.get("hide_atp_progress", False)),
            )
            row["train_seed"] = s
            all_rows.append(row)
            mat_e01_ppo[si, ti] = float(row["delivered_gbit"])

    with open(out_dir / "e01_tle_best_ppo_per_trace.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(all_rows[0].keys()))
        w.writeheader()
        w.writerows(all_rows)

    tr_full, mat_full_ppo, _ = _load_matrix(rev_dir / "E04_tle/best_ppo")
    assert tr_full == [t.label for t in test_traces]

    res = {
        "full_best_ppo_mean": float(mat_full_ppo.mean()),
        "full_best_ppo_seed_sd": float(mat_full_ppo.mean(axis=1).std(ddof=1)),
        "e01_best_ppo_mean": float(mat_e01_ppo.mean()),
        "e01_best_ppo_seed_sd": float(mat_e01_ppo.mean(axis=1).std(ddof=1)),
        "e01_best_ppo_starts": float(np.mean([r["starts"] for r in all_rows])),
        "e01_best_ppo_rho_atp": float(np.mean([r["occupied_unready_fraction"] for r in all_rows])),
        "diff_full_minus_e01_best_ppo": _bootstrap_2way(mat_full_ppo, mat_e01_ppo, paired_seeds=False),
    }
    (out_dir / "p03_e01_sensitivity.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    print("[P0.3]", json.dumps(res, indent=2), flush=True)


def run_p05(rev_dir: Path, out_dir: Path):
    tr_bc, m_bc, _ = _load_matrix(rev_dir / "E04_tle/bc_only")
    tr_ppo, m_ppo, _ = _load_matrix(rev_dir / "E04_tle/best_ppo")
    tr_scr, m_scr, _ = _load_matrix(rev_dir / "E04_tle/ppo_scratch")
    assert tr_bc == tr_ppo == tr_scr
    res = {
        "bc_only_mean": float(m_bc.mean()),
        "bc_only_seed_sd": float(m_bc.mean(axis=1).std(ddof=1)),
        "best_ppo_mean": float(m_ppo.mean()),
        "best_ppo_seed_sd": float(m_ppo.mean(axis=1).std(ddof=1)),
        "ppo_scratch_mean": float(m_scr.mean()),
        "ppo_scratch_seed_sd": float(m_scr.mean(axis=1).std(ddof=1)),
        "bc_ppo_minus_bc_only_paired_seed_trace": _bootstrap_2way(m_ppo, m_bc, paired_seeds=True),
        "bc_ppo_minus_ppo_scratch_indep_seeds": _bootstrap_2way(m_ppo, m_scr, paired_seeds=False),
    }
    (out_dir / "p05_e04_cis.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    print("[P0.5]", json.dumps(res, indent=2), flush=True)


def _time_method(traces: list[Trace], method: str, env_kw: dict, *, models=None, states=None) -> dict:
    # Warm-up 1 episode cleanly
    w_state = states[0] if states else {}
    w_mod = models[0] if models else None
    w_env = ATPLaserEnv(
        traces[0], **env_kw,
        hide_dual=bool(w_state.get("hide_dual", False)),
        hide_atp=bool(w_state.get("hide_atp", False)),
        hide_atp_progress=bool(w_state.get("hide_atp_progress", False)),
    )
    obs, _ = w_env.reset()
    rng = np.random.default_rng(50000)
    while True:
        act = w_mod.sample(obs, deterministic=True)[0] if method == "graph_ppo" else choose(w_env, method, rng)
        obs, _, done, trunc, _ = w_env.step(act)
        if done or trunc:
            break

    dec_slots, tot_slots = [], []
    runs = list(zip(models, states)) if models else [(None, {})]
    for mod, st in runs:
        for ti, tr in enumerate(traces):
            env = ATPLaserEnv(
                tr, **env_kw,
                hide_dual=bool(st.get("hide_dual", False)),
                hide_atp=bool(st.get("hide_atp", False)),
                hide_atp_progress=bool(st.get("hide_atp_progress", False)),
            )
            obs, _ = env.reset()
            rng_i = np.random.default_rng(50000 + ti)
            while True:
                t0 = time.perf_counter()
                act = mod.sample(obs, deterministic=True)[0] if method == "graph_ppo" else choose(env, method, rng_i)
                t1 = time.perf_counter()
                obs, _, done, trunc, _ = env.step(act)
                t2 = time.perf_counter()
                dec_slots.append((t1 - t0) * 1000.0)
                tot_slots.append((t2 - t0) * 1000.0)
                if done or trunc:
                    break
    return {
        "n_slots": len(dec_slots),
        "dec_mean_ms": float(np.mean(dec_slots)),
        "dec_p95_ms": float(np.percentile(dec_slots, 95)),
        "total_mean_ms": float(np.mean(tot_slots)),
        "total_p95_ms": float(np.percentile(tot_slots, 95)),
    }


def run_p06(v04_dir: Path, out_dir: Path):
    res = {"dynamic_mesh": {}, "starlink_tle": {}}
    mesh_cfg = load("configs/dynamic_mesh.yaml")
    mesh_env = env_settings(mesh_cfg["environment"])
    mesh_traces = [synthetic_trace(seed=50000 + i, **mesh_cfg["scenario"]) for i in range(10)]

    tle_cfg = load("configs/starlink_tle.yaml")
    tle_env = env_settings(tle_cfg["environment"])
    tle_traces = [Trace.load(p) for p in sorted(Path("data/processed/starlink_suite/test").glob("*.npz"))]

    for suite_name, traces, env_kw, suite_dir in [
        ("dynamic_mesh", mesh_traces, mesh_env, v04_dir / "dynamic_mesh"),
        ("starlink_tle", tle_traces, tle_env, v04_dir / "starlink_tle"),
    ]:
        for m in ["exact_mwm", "ldm", "persistence", "lookahead_persistence", "plus_grid", "dujo", "myopic_milp", "rolling_milp"]:
            st = _time_method(traces, m, env_kw)
            res[suite_name][m] = st
            print(f"[P0.6 {suite_name}] {m:22s}: dec={st['dec_mean_ms']:.2f} (p95={st['dec_p95_ms']:.2f}) | tot={st['total_mean_ms']:.2f} (p95={st['total_p95_ms']:.2f})", flush=True)
        for rl_name in ["mlp", "graph"]:
            loaded = [load_checkpoint(suite_dir / rl_name / f"seed_{s}/best_model.pt") for s in SEEDS]
            mods = [x[0] for x in loaded]
            sts = [x[1] for x in loaded]
            st = _time_method(traces, "graph_ppo", env_kw, models=mods, states=sts)
            res[suite_name][rl_name] = st
            print(f"[P0.6 {suite_name}] {rl_name:22s}: dec={st['dec_mean_ms']:.2f} (p95={st['dec_p95_ms']:.2f}) | tot={st['total_mean_ms']:.2f} (p95={st['total_p95_ms']:.2f})", flush=True)

    (out_dir / "p06_uniform_latency.json").write_text(json.dumps(res, indent=2), encoding="utf-8")


def main():
    rev = Path("results/revision_20261215_091643")
    v04 = Path("results/paper_v04")
    out = rev / "review_checks"
    out.mkdir(parents=True, exist_ok=True)
    run_p03(rev, out)
    run_p05(rev, out)
    run_p06(v04, out)
    print("REVIEW CHECKS COMPLETE", flush=True)


if __name__ == "__main__":
    main()
