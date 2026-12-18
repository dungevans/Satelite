"""ICISN 2027 revision verification checks & experiments (Dec 16-17, 2026).

All outputs go strictly under results/revision_20261216_icisn/ without touching
results/paper_v04/, results/revision_20261215_091643/, or data/processed/.
"""
from __future__ import annotations
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import copy
import csv
import dataclasses
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import numpy as np

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")
os.environ.setdefault("TORCH_NUM_THREADS", "1")

import torch
torch.set_num_threads(1)

from leo_graph_rl.atp import transition
from leo_graph_rl.baselines import choose
from leo_graph_rl.config import load
from leo_graph_rl.env import ATPLaserEnv, EDGE_FEATURES, OBS_VERSION
from leo_graph_rl.evaluate import _is_maximal, env_settings, evaluate_config, load_checkpoint, play
from leo_graph_rl.routing import evaluate as route_evaluate
from leo_graph_rl.scenario import Trace, synthetic_trace

SEEDS = [2026, 2027, 2028, 2029, 2030]


def _bootstrap_2way(m1: np.ndarray, m2: np.ndarray, *, paired_seeds: bool, reps: int = 50000, seed: int = 0) -> dict:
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


def _load_seed_matrix(
    parent: Path,
    eval_prefix: str = "eval_seed_",
    *,
    expected_traces: int = 10,
) -> tuple[list[str], np.ndarray]:
    rows_by_seed = {}
    traces: list[str] | None = None
    for s in SEEDS:
        with open(parent / f"{eval_prefix}{s}/per_trace.csv", encoding="utf-8") as fh:
            rs = list(csv.DictReader(fh))
        assert len(rs) == expected_traces, (
            f"Expected {expected_traces} trace rows in {parent} seed {s}, got {len(rs)}"
        )
        tr_names = [r["trace"] for r in rs]
        assert len(set(tr_names)) == len(tr_names), (
            f"Duplicate trace IDs in {parent} seed {s}: {tr_names}"
        )
        if traces is None:
            traces = tr_names
        else:
            assert tr_names == traces, f"Trace mismatch in {parent} seed {s}"
        rows_by_seed[s] = {r["trace"]: r for r in rs}
    assert traces is not None
    mat = np.array([[float(rows_by_seed[s][t]["delivered_gbit"]) for t in traces] for s in SEEDS], dtype=float)
    assert mat.shape == (len(SEEDS), expected_traces), f"Unexpected matrix shape {mat.shape} in {parent}"
    assert np.all(np.isfinite(mat)), f"Non-finite values in {parent}"
    return traces, mat


def cmd_latency_budget(args) -> None:
    """Mục 9: Observed P95 decision & full-step latency budget table from p06_uniform_latency.json + aggregated_summary.json."""
    out_dir = Path(args.out) / "latency_budget"
    out_dir.mkdir(parents=True, exist_ok=True)
    lat = json.loads(Path("results/revision_20261215_091643/review_checks/p06_uniform_latency.json").read_text())
    mesh_sum = json.loads(Path("results/paper_v04/dynamic_mesh/aggregated_summary.json").read_text())
    tle_sum = json.loads(Path("results/paper_v04/starlink_tle/aggregated_summary.json").read_text())

    methods_map = [
        ("exact_mwm", "baselines", "exact_mwm", "MRate"),
        ("persistence", "baselines", "persistence", "Persistence"),
        ("lookahead_persistence", "baselines", "lookahead_persistence", "ATP lookahead"),
        ("plus_grid", "baselines", "plus_grid", "Grid"),
        ("dujo", "baselines", "dujo", "DuJo"),
        ("myopic_milp", "baselines", "myopic_milp", "Myopic MILP"),
        ("rolling_milp", "baselines", "rolling_milp", "RH-MILP (W=4)"),
        ("mlp", "rl_variants", "mlp", "Local MLP"),
        ("graph", "rl_variants", "graph", "Graph PPO"),
    ]
    budgets_ms = [5.0, 20.0, 150.0, 250.0]
    report = {}
    for suite_name, agg in [("dynamic_mesh", mesh_sum), ("starlink_tle", tle_sum)]:
        rows = []
        for lat_key, group_key, agg_key, label in methods_map:
            st = lat[suite_name][lat_key]
            vol = float(agg[group_key][agg_key]["delivered_gbit"]["mean"])
            rows.append({
                "key": lat_key,
                "label": label,
                "vol_gbit": vol,
                "dec_mean_ms": st["dec_mean_ms"],
                "dec_p95_ms": st["dec_p95_ms"],
                "total_mean_ms": st["total_mean_ms"],
                "total_p95_ms": st["total_p95_ms"],
                "n_slots": st["n_slots"],
            })
        winners = {}
        for metric in ("dec_p95_ms", "total_p95_ms"):
            winners[metric] = {}
            for b in budgets_ms:
                elig = [r for r in rows if r[metric] <= b]
                best = max(elig, key=lambda r: r["vol_gbit"]) if elig else None
                winners[metric][str(int(b))] = (
                    {"label": best["label"], "vol_gbit": best["vol_gbit"], metric: best[metric]}
                    if best else None
                )
        report[suite_name] = {"methods": rows, "winners_by_observed_p95": winners}
    out_path = out_dir / "latency_budget_table.json"
    out_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"[M9] Wrote {out_path}", flush=True)


def cmd_scale_paired(args) -> None:
    """Mục 3: Paired Graph PPO vs Local MLP evaluation across S={16,32,64,128} on 10 traces."""
    out_dir = Path(args.out) / "scale_paired"
    out_dir.mkdir(parents=True, exist_ok=True)
    cfg = load("configs/dynamic_mesh.yaml")
    v04 = Path("results/paper_v04/dynamic_mesh")
    sizes = [16, 32, 64, 128]
    n_traces = int(args.num_traces)

    loaded = {}
    for name in ("graph", "mlp"):
        loaded[name] = []
        for s in SEEDS:
            mod, st = load_checkpoint(v04 / name / f"seed_{s}/best_model.pt")
            assert not st.get("hide_dual", False) and not st.get("hide_atp", False)
            assert not st.get("hide_atp_progress", False) and not st.get("hide_recent_use", False)
            assert env_settings(cfg["environment"], st)["preview_slots"] == 12
            loaded[name].append((s, mod, st, env_settings(cfg["environment"], st)))

    ep_rows = []
    slot_csv_path = out_dir / "per_slot_latency.csv"
    ep_csv_path = out_dir / "per_episode.csv"
    summary: dict = {"sizes": {}, "n_traces": n_traces, "seeds": SEEDS}

    with open(slot_csv_path, "w", newline="", encoding="utf-8") as sfh:
        sw = csv.DictWriter(sfh, fieldnames=["method", "S", "seed", "trace_seed", "slot", "dec_ms", "total_ms"])
        sw.writeheader()

        for s_cnt in sizes:
            scen = {**cfg["scenario"], "num_satellites": s_cnt}
            traces = [synthetic_trace(seed=50000 + i, **scen) for i in range(n_traces)]
            mats = {}
            lat_stats = {}

            for method in ("mlp", "graph"):
                # One warm-up episode per (method, S) using first seed checkpoint
                _, w_mod, w_st, w_env_kw = loaded[method][0]
                w_env = ATPLaserEnv(traces[0], **w_env_kw)
                obs, _ = w_env.reset()
                while True:
                    act, _, _, _, _ = w_mod.sample(obs, deterministic=True)
                    obs, _, done, trunc, _ = w_env.step(act)
                    if done or trunc:
                        break

                mat = np.zeros((len(SEEDS), n_traces), dtype=float)
                served_arr = []
                dec_all, tot_all = [], []
                for si, (seed, mod, st, env_kw) in enumerate(loaded[method]):
                    for ti, tr in enumerate(traces):
                        trace_seed = 50000 + ti
                        env = ATPLaserEnv(tr, **env_kw)
                        obs, _ = env.reset()
                        gbit = 0.0
                        starts = 0
                        for t in range(tr.horizon):
                            t0 = time.perf_counter()
                            act, _, _, _, _ = mod.sample(obs, deterministic=True)
                            t1 = time.perf_counter()
                            obs, _, done, trunc, info = env.step(act)
                            t2 = time.perf_counter()
                            dec_ms = (t1 - t0) * 1000.0
                            tot_ms = (t2 - t0) * 1000.0
                            dec_all.append(dec_ms)
                            tot_all.append(tot_ms)
                            sw.writerow({
                                "method": method, "S": s_cnt, "seed": seed,
                                "trace_seed": trace_seed, "slot": t,
                                "dec_ms": f"{dec_ms:.6f}", "total_ms": f"{tot_ms:.6f}",
                            })
                            gbit += float(info["delivered_gbit"])
                            starts += int(info["starts"])
                            if done or trunc:
                                break
                        demand_bits = float(np.sum(tr.demand_gbps) * tr.slot_seconds)
                        s_ratio = gbit / demand_bits if demand_bits else 1.0
                        mat[si, ti] = gbit
                        served_arr.append(s_ratio)
                        ep_rows.append({
                            "method": method, "S": s_cnt, "seed": seed,
                            "trace": tr.label, "trace_seed": trace_seed,
                            "delivered_gbit": gbit, "served_demand_ratio": s_ratio,
                            "starts": starts,
                        })
                mats[method] = mat
                lat_stats[method] = {
                    "n_slots": len(dec_all),
                    "mean_gbit": float(mat.mean()),
                    "seed_sd_gbit": float(mat.mean(axis=1).std(ddof=1)),
                    "served_ratio": float(np.mean(served_arr)),
                    "dec_mean_ms": float(np.mean(dec_all)),
                    "dec_p95_ms": float(np.percentile(dec_all, 95)),
                    "dec_p99_ms": float(np.percentile(dec_all, 99)),
                    "total_mean_ms": float(np.mean(tot_all)),
                    "total_p95_ms": float(np.percentile(tot_all, 95)),
                    "total_p99_ms": float(np.percentile(tot_all, 99)),
                }

            # Sanity check at S=16 against Table 1
            if s_cnt == 16:
                g16 = lat_stats["graph"]["mean_gbit"]
                m16 = lat_stats["mlp"]["mean_gbit"]
                assert abs(g16 - 9965.4) < 0.25, f"S=16 graph mismatch: {g16}"
                assert abs(m16 - 9633.5) < 0.25, f"S=16 mlp mismatch: {m16}"

            diff10 = _bootstrap_2way(mats["graph"], mats["mlp"], paired_seeds=False)
            diff5 = _bootstrap_2way(mats["graph"][:, :5], mats["mlp"][:, :5], paired_seeds=False)
            summary["sizes"][str(s_cnt)] = {
                "graph": lat_stats["graph"],
                "mlp": lat_stats["mlp"],
                "graph_minus_mlp_10traces": diff10,
                "graph_minus_mlp_first5traces": diff5,
            }
            print(
                f"[M3 S={s_cnt:3d}] graph={lat_stats['graph']['mean_gbit']:.1f} vs mlp={lat_stats['mlp']['mean_gbit']:.1f} | "
                f"diff10={diff10['mean_diff']:+.1f} wins={diff10['wins']}/10 ci2={diff10['ci_2way']} | "
                f"dec_p95={lat_stats['graph']['dec_p95_ms']:.2f}ms (mlp {lat_stats['mlp']['dec_p95_ms']:.2f}ms)",
                flush=True,
            )

    with open(ep_csv_path, "w", newline="", encoding="utf-8") as efh:
        ew = csv.DictWriter(efh, fieldnames=list(ep_rows[0].keys()))
        ew.writeheader()
        ew.writerows(ep_rows)
    (out_dir / "scale_paired_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"[M3] Wrote {out_dir / 'scale_paired_summary.json'}", flush=True)


def _complete_maximal(tr: Trace, t: int, action: np.ndarray) -> tuple[np.ndarray, list[int]]:
    """Deterministically complete matching on free terminals without modifying existing selections."""
    out = np.asarray(action, dtype=np.int8).copy()
    used = set(map(int, tr.edge_terminals[out.astype(bool)].reshape(-1)))
    avail = np.flatnonzero((tr.visible[t] > 0) & (tr.capacity_gbps[t] > 0) & (out == 0))
    # Sort descending by capacity, tie-break by lower edge index.
    order = sorted(avail.tolist(), key=lambda e: (-float(tr.capacity_gbps[t, e]), int(e)))
    added = []
    for e in order:
        u, v = int(tr.edge_terminals[e, 0]), int(tr.edge_terminals[e, 1])
        if u not in used and v not in used:
            out[e] = 1
            used.add(u)
            used.add(v)
            added.append(int(e))
    return out, added


def replay_two_branches(tr: Trace, actions_a: list[np.ndarray], env_kw: dict) -> dict:
    """Replay original actions (Branch A) and maximally completed actions (Branch B) from identical initial state.

    Returns episode metrics where:
    - added_ready_edge_slots: count of (t, e) edge-slots added by completion that are ready in Branch B
      and unready in Branch A (does not track distinct edge-start events separately from duration).
    - path_changed_slots: slots where active shortest-path dicts (lp_a.paths != lp_b.paths) differ,
      which includes both connectivity changes (newly reachable pairs) and path changes.
    """
    env_ra = ATPLaserEnv(tr, **env_kw)
    env_rb = ATPLaserEnv(tr, **env_kw)
    env_ra.reset()
    env_rb.reset()
    ep_a = 0.0
    ep_b = 0.0
    ep_added_ready_slots = 0
    ep_added_edges = 0
    ep_path_diff = 0
    active_added_edges: set[int] = set()
    for t, act_a in enumerate(actions_a):
        act_b, added = _complete_maximal(tr, t, act_a)
        ep_added_edges += len(added)
        for e in added:
            active_added_edges.add(e)
        active_added_edges = {e for e in active_added_edges if act_b[e] == 1}

        pre_age_a = env_ra.state.age.copy()
        pre_age_b = env_rb.state.age.copy()
        ready_a = (act_a > 0) & (pre_age_a >= tr.delay_slots)
        ready_b = (act_b > 0) & (pre_age_b >= tr.delay_slots)
        for e in active_added_edges:
            if ready_b[e] and not ready_a[e]:
                ep_added_ready_slots += 1

        lp_a = route_evaluate(tr, t, ready_a)
        lp_b = route_evaluate(tr, t, ready_b)
        if lp_a.paths != lp_b.paths:
            ep_path_diff += 1

        _, _, _, _, info_a = env_ra.step(act_a)
        _, _, _, _, info_b = env_rb.step(act_b)
        ep_a += float(info_a["delivered_gbit"])
        ep_b += float(info_b["delivered_gbit"])

    return {
        "gbit_a": ep_a,
        "gbit_b": ep_b,
        "added_edges": ep_added_edges,
        "added_ready_edge_slots": ep_added_ready_slots,
        "path_changed_slots": ep_path_diff,
    }


def cmd_stop_nonmaximal(args) -> None:
    """Mục 6: Two-branch 60-slot cumulative replay testing maximal completion on MILP decisions."""
    out_dir = Path(args.out) / "stop_nonmaximal"
    out_dir.mkdir(parents=True, exist_ok=True)
    mesh_cfg = load("configs/dynamic_mesh.yaml")
    mesh_traces = [synthetic_trace(seed=50000 + i, **mesh_cfg["scenario"]) for i in range(10)]
    tle_cfg = load("configs/starlink_tle.yaml")
    tle_traces = [Trace.load(p) for p in sorted(Path("data/processed/starlink_suite/test").glob("*.npz"))]

    report = {}
    for suite_name, traces, cfg in [
        ("dynamic_mesh", mesh_traces, mesh_cfg),
        ("starlink_tle", tle_traces, tle_cfg),
    ]:
        env_kw = env_settings(cfg["environment"])
        report[suite_name] = {}
        for method in ("rolling_milp", "myopic_milp"):
            trace_rows = []
            nonmax_slots = 0
            total_slots = 0
            added_edges_total = 0
            added_already_aged = 0
            added_ready_edge_slots_b = 0
            path_changed_slots = 0
            for ti, tr in enumerate(traces):
                # Branch A: collect MILP sequence and record A's trajectory
                env_a = ATPLaserEnv(tr, **env_kw)
                env_a.reset()
                rng = np.random.default_rng(50000 + ti)
                actions_a = []
                gbit_a = 0.0
                for t in range(tr.horizon):
                    act = choose(env_a, method, rng)
                    actions_a.append(np.asarray(act, dtype=np.int8))
                    if not _is_maximal(tr, t, act):
                        nonmax_slots += 1
                    total_slots += 1
                    _, _, done, trunc, info = env_a.step(act)
                    gbit_a += float(info["delivered_gbit"])
                    if done or trunc:
                        break

                # Replay both branches independently over the full trajectory.
                rep = replay_two_branches(tr, actions_a, env_kw)
                ep_a = float(rep["gbit_a"])
                ep_b = float(rep["gbit_b"])
                assert abs(ep_a - gbit_a) < 1e-6

                # Also count newly added edges that happened to inherit satisfied pre-age at completion time.
                env_check = ATPLaserEnv(tr, **env_kw)
                env_check.reset()
                for t, act_a in enumerate(actions_a):
                    act_b, added = _complete_maximal(tr, t, act_a)
                    for e in added:
                        if env_check.state.age[e] >= tr.delay_slots[e]:
                            added_already_aged += 1
                    env_check.step(act_b)

                added_edges_total += int(rep["added_edges"])
                added_ready_edge_slots_b += int(rep["added_ready_edge_slots"])
                path_changed_slots += int(rep["path_changed_slots"])
                diff = ep_b - ep_a
                pct = (100.0 * diff / ep_a) if ep_a > 0 else None
                trace_rows.append({
                    "trace": tr.label,
                    "gbit_a": ep_a,
                    "gbit_b": ep_b,
                    "delta_gbit": diff,
                    "delta_pct": pct,
                    "added_edges": int(rep["added_edges"]),
                    "added_ready_edge_slots": int(rep["added_ready_edge_slots"]),
                    "path_changed_slots": int(rep["path_changed_slots"]),
                })
            diffs = [r["delta_gbit"] for r in trace_rows]
            mean_a = float(np.mean([r["gbit_a"] for r in trace_rows]))
            mean_b = float(np.mean([r["gbit_b"] for r in trace_rows]))
            report[suite_name][method] = {
                "total_slots": total_slots,
                "nonmaximal_slots": nonmax_slots,
                "nonmaximal_fraction": nonmax_slots / max(1, total_slots),
                "added_edges_total": added_edges_total,
                "added_already_aged": added_already_aged,
                "added_ready_edge_slots_in_b": added_ready_edge_slots_b,
                "path_changed_slots": path_changed_slots,
                "mean_gbit_a": mean_a,
                "mean_gbit_b": mean_b,
                "mean_delta_gbit": float(np.mean(diffs)),
                "mean_delta_pct": (100.0 * float(np.mean(diffs)) / mean_a) if mean_a > 0 else None,
                "per_trace": trace_rows,
            }
            print(
                f"[M6 {suite_name} {method}] nonmax={nonmax_slots}/{total_slots} "
                f"added={added_edges_total} (pre_aged={added_already_aged}, ready_edge_slots_B={added_ready_edge_slots_b}) "
                f"path_dict_diff_slots={path_changed_slots} | A={mean_a:.2f} -> B={mean_b:.2f} ({mean_b-mean_a:+.2f})",
                flush=True,
            )
    out_path = out_dir / "milp_nonmaximal_check.json"
    out_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"[M6] Wrote {out_path}", flush=True)


def _eval_tle_traces(traces: list[Trace], cfg: dict, rl_models: dict[str, list[tuple]]) -> dict:
    env_kw = env_settings(cfg["environment"])
    out: dict = {}
    for m in ("exact_mwm", "plus_grid", "myopic_milp", "rolling_milp"):
        vals = []
        demands = []
        ratios = []
        for ti, tr in enumerate(traces):
            row, _ = play(tr, m, **env_kw, seed=50000 + ti)
            vals.append(float(row["delivered_gbit"]))
            demands.append(float(np.sum(tr.demand_gbps) * tr.slot_seconds))
            ratios.append(float(row["served_demand_ratio"]))
        out[m] = {
            "mean_gbit": float(np.mean(vals)),
            "served_ratio": float(np.mean(ratios)),
            "per_trace_gbit": vals,
        }
    for rl_name, ckpts in rl_models.items():
        mat = np.zeros((len(ckpts), len(traces)), dtype=float)
        ratios = []
        for si, (mod, st) in enumerate(ckpts):
            for ti, tr in enumerate(traces):
                row, _ = play(
                    tr, "graph_ppo", model=mod, seed=50000 + ti, **env_kw,
                    hide_dual=bool(st.get("hide_dual", False)),
                    hide_atp=bool(st.get("hide_atp", False)),
                    hide_atp_progress=bool(st.get("hide_atp_progress", False)),
                    hide_recent_use=bool(st.get("hide_recent_use", False)),
                )
                mat[si, ti] = float(row["delivered_gbit"])
                ratios.append(float(row["served_demand_ratio"]))
        out[rl_name] = {
            "mean_gbit": float(mat.mean()),
            "seed_sd": float(mat.mean(axis=1).std(ddof=1)),
            "served_ratio": float(np.mean(ratios)),
            "matrix": mat.tolist(),
        }
    out["mean_total_demand_gbit"] = float(np.mean([float(np.sum(tr.demand_gbps) * tr.slot_seconds) for tr in traces]))
    out["gateways_per_trace"] = [sorted(np.flatnonzero(tr.gateway_gbps[0] > 0).tolist()) for tr in traces]
    out["gateway_counts_per_trace"] = [len(g) for g in out["gateways_per_trace"]]
    return out


def _file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _validate_cached_checkpoint(
    ckpt_path: Path,
    expected_flags: dict[str, bool],
    expected_preview: int,
    expected_seed: int,
) -> bool:
    """Validate that a cached checkpoint matches expected seed, obs_version, preview_slots, and mask flags."""
    if not ckpt_path.exists():
        return False
    try:
        st = torch.load(ckpt_path, map_location="cpu", weights_only=False)
    except Exception:
        return False
    if int(st.get("obs_version", -1)) != OBS_VERSION:
        return False
    if int(st.get("train_seed", -1)) != int(expected_seed):
        return False
    env_cfg = st.get("environment_config") or {}
    if int(env_cfg.get("preview_slots", 12)) != int(expected_preview):
        return False
    for flag in ("hide_dual", "hide_atp", "hide_atp_progress", "hide_recent_use"):
        if bool(st.get(flag, False)) != bool(expected_flags.get(flag, False)):
            return False
    return True


def _validate_cached_eval_csv(
    eval_dir: Path,
    ckpt_path: Path | None,
    expected_preview: int,
    expected_flags: dict[str, bool],
    expected_rows: int = 10,
) -> bool:
    """Validate cached per_trace.csv integrity (row count, unique traces, finite values) and optional eval_meta.json."""
    csv_path = eval_dir / "per_trace.csv"
    if not csv_path.exists():
        return False
    try:
        with open(csv_path, encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
        if len(rows) != expected_rows:
            return False
        names = [r.get("trace", "") for r in rows]
        if any(not n for n in names) or len(set(names)) != expected_rows:
            return False
        vals = [float(r["delivered_gbit"]) for r in rows]
        if not np.all(np.isfinite(vals)):
            return False
    except Exception:
        return False

    meta_path = eval_dir / "eval_meta.json"
    if meta_path.exists():
        try:
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
        except Exception:
            return False
        if int(meta.get("obs_version", -1)) != OBS_VERSION:
            return False
        if int(meta.get("preview_slots", -1)) != int(expected_preview):
            return False
        if ckpt_path is not None and ckpt_path.exists():
            if meta.get("ckpt_sha256") != _file_sha256(ckpt_path):
                return False
        m_flags = meta.get("flags") or {}
        for flag in ("hide_dual", "hide_atp", "hide_atp_progress", "hide_recent_use"):
            if bool(m_flags.get(flag, False)) != bool(expected_flags.get(flag, False)):
                return False
    return True


def _write_eval_meta(
    eval_dir: Path,
    ckpt_path: Path,
    preview_slots: int,
    flags: dict[str, bool],
    n_rows: int,
) -> None:
    meta = {
        "ckpt_sha256": _file_sha256(ckpt_path),
        "obs_version": OBS_VERSION,
        "preview_slots": int(preview_slots),
        "flags": {k: bool(flags.get(k, False)) for k in ("hide_dual", "hide_atp", "hide_atp_progress", "hide_recent_use")},
        "n_rows": int(n_rows),
    }
    (eval_dir / "eval_meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")


def _validate_cached_tle_suite(suite_dir: Path, *, day: str, mode: str) -> bool:
    """Validate cached TLE train/val/test suite split counts, shapes, metadata, and gateway mode."""
    expected_counts = (("train", 16), ("val", 6), ("test", 10))
    for split_name, cnt in expected_counts:
        if len(list((suite_dir / split_name).glob("*.npz"))) != cnt:
            return False
    meta_path = suite_dir / "suite_meta.json"
    if meta_path.exists():
        try:
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
        except Exception:
            return False
        expected_meta = {
            "day": day,
            "gateway_mode": mode,
            "slots": 60,
            "slot_seconds": 10.0,
            "step_minutes": 45,
            "max_range_km": 3500.0,
            "mount_mode": "intra_inter_split",
            "channel_model": "fso_gaussian",
            "traffic_model": "geo_hotspot",
        }
        if any(meta.get(k) != v for k, v in expected_meta.items()):
            return False
    test_paths = sorted((suite_dir / "test").glob("*.npz"))
    try:
        for p in test_paths:
            tr = Trace.load(p)
            if tr.horizon != 60 or tr.num_satellites != 24:
                return False
            if mode == "fixed":
                gws = sorted(np.flatnonzero(tr.gateway_gbps[0] > 0).tolist())
                if gws != [0, 12]:
                    return False
    except Exception:
        return False
    return True


def cmd_tle_robustness(args) -> None:
    """Mục 7: Separate TLE day + gateway_mode evaluation using fixed 16/6/10 UTC schedule."""
    sys.path.insert(0, str(Path("scripts").resolve()))
    from build_tle_dataset import build_suite

    out_root = Path(args.out)
    data_root = out_root / "tle_datasets"
    rob_dir = out_root / "tle_robustness"
    rob_dir.mkdir(parents=True, exist_ok=True)
    cfg = load("configs/starlink_tle.yaml")
    v04_tle = Path("results/paper_v04/starlink_tle")
    rl_models = {
        "graph": [load_checkpoint(v04_tle / f"graph/seed_{s}/best_model.pt") for s in SEEDS],
        "mlp": [load_checkpoint(v04_tle / f"mlp/seed_{s}/best_model.pt") for s in SEEDS],
    }

    days = ["2026-12-01", "2026-12-02", "2026-12-03"]
    modes = ["top_degree", "slot0_degree", "fixed"]
    results: dict = {"days": {}, "gateway_overlap": {}, "reduced_target_2026_12_01": {}}

    orig_paths = sorted(Path("data/processed/starlink_suite/test").glob("*.npz"))
    orig_test_traces = [Trace.load(p) for p in orig_paths]
    force = bool(getattr(args, "force", False))

    traces_by_key: dict[tuple[str, str], list[Trace]] = {}
    paths_by_key: dict[tuple[str, str], list[Path]] = {}
    for day in days:
        results["days"][day] = {}
        for mode in modes:
            suite_dir = data_root / f"{day}_{mode}"
            test_dir = suite_dir / "test"
            if force or not _validate_cached_tle_suite(suite_dir, day=day, mode=mode):
                build_suite(
                    src_tle="data/raw/starlink.tle",
                    out_dir=suite_dir,
                    per_plane=12,
                    start_utc=f"{day}T00:00:00Z",
                    slots=60,
                    slot_seconds=10.0,
                    step_minutes=45,
                    n_train=16,
                    n_val=6,
                    n_test=10,
                    max_range_km=3500.0,
                    mount_mode="intra_inter_split",
                    channel_model="fso_gaussian",
                    traffic_model="geo_hotspot",
                    gateway_mode=mode,
                    overwrite=True,
                )
                (suite_dir / "suite_meta.json").write_text(json.dumps({
                    "day": day, "gateway_mode": mode, "slots": 60, "slot_seconds": 10.0,
                    "step_minutes": 45, "max_range_km": 3500.0, "mount_mode": "intra_inter_split",
                    "channel_model": "fso_gaussian", "traffic_model": "geo_hotspot",
                }, indent=2), encoding="utf-8")
            test_paths = sorted(test_dir.glob("*.npz"))
            assert len(test_paths) == len(orig_paths) == 10
            traces = [Trace.load(p) for p in test_paths]
            traces_by_key[(day, mode)] = traces
            paths_by_key[(day, mode)] = test_paths
            if day == "2026-12-01" and mode == "top_degree":
                assert [p.name for p in orig_paths] == [p.name for p in test_paths]
                assert [ta.label for ta in orig_test_traces] == [tb.label for tb in traces]
                for ta, tb in zip(orig_test_traces, traces):
                    assert np.array_equal(ta.visible, tb.visible)
                    np.testing.assert_allclose(ta.capacity_gbps, tb.capacity_gbps)
                    assert np.array_equal(ta.edge_terminals, tb.edge_terminals)
                    assert np.array_equal(ta.delay_slots, tb.delay_slots)
                    assert np.array_equal(ta.gateway_gbps, tb.gateway_gbps)
                    np.testing.assert_allclose(ta.demand_gbps, tb.demand_gbps)
            res = _eval_tle_traces(traces, cfg, rl_models)
            m_g = np.array(res["graph"]["matrix"])
            m_m = np.array(res["mlp"]["matrix"])
            m_my = np.broadcast_to(np.array(res["myopic_milp"]["per_trace_gbit"]), m_g.shape)
            m_rh = np.broadcast_to(np.array(res["rolling_milp"]["per_trace_gbit"]), m_g.shape)
            res["graph_minus_mlp"] = _bootstrap_2way(m_g, m_m, paired_seeds=False)
            res["myopic_minus_graph"] = _bootstrap_2way(m_my, m_g, paired_seeds=False)
            res["rh_minus_graph"] = _bootstrap_2way(m_rh, m_g, paired_seeds=False)
            results["days"][day][mode] = res
            print(
                f"[M7 {day} {mode:12s}] demand={res['mean_total_demand_gbit']:.1f} | "
                f"RH={res['rolling_milp']['mean_gbit']:.1f} Myo={res['myopic_milp']['mean_gbit']:.1f} "
                f"MLP={res['mlp']['mean_gbit']:.1f} Graph={res['graph']['mean_gbit']:.1f} Grid={res['plus_grid']['mean_gbit']:.1f}",
                flush=True,
            )

        # Verify identical UTC schedules & channel geometry across the 3 gateway modes on each day
        ref_names = [p.name for p in paths_by_key[(day, "top_degree")]]
        for mode in modes[1:]:
            assert [p.name for p in paths_by_key[(day, mode)]] == ref_names
            for ta, tb in zip(traces_by_key[(day, "top_degree")], traces_by_key[(day, mode)]):
                assert np.array_equal(ta.visible, tb.visible)
                np.testing.assert_allclose(ta.capacity_gbps, tb.capacity_gbps)
                assert np.array_equal(ta.edge_terminals, tb.edge_terminals)
                assert np.array_equal(ta.delay_slots, tb.delay_slots)

        # Gateway overlap across the 3 modes on each day
        g_top = [set(np.flatnonzero(tr.gateway_gbps[0] > 0).tolist()) for tr in traces_by_key[(day, "top_degree")]]
        g_s0 = [set(np.flatnonzero(tr.gateway_gbps[0] > 0).tolist()) for tr in traces_by_key[(day, "slot0_degree")]]
        g_fx = [set(np.flatnonzero(tr.gateway_gbps[0] > 0).tolist()) for tr in traces_by_key[(day, "fixed")]]
        results["gateway_overlap"][day] = {
            "exact_match_top_vs_slot0": sum(a == b for a, b in zip(g_top, g_s0)),
            "mean_shared_top_vs_slot0": float(np.mean([len(a & b) for a, b in zip(g_top, g_s0)])),
            "mean_shared_top_vs_fixed": float(np.mean([len(a & c) for a, c in zip(g_top, g_fx)])),
            "mean_shared_slot0_vs_fixed": float(np.mean([len(b & c) for b, c in zip(g_s0, g_fx)])),
        }

    # Auxiliary controlled-demand reduced-target check on 2026-12-01:
    # Zero demand on union of candidate gateway nodes across all 3 modes per trace.
    union_traces_by_mode: dict[str, list[Trace]] = {m: [] for m in modes}
    for i in range(10):
        union_gw = set()
        for m in modes:
            union_gw.update(np.flatnonzero(traces_by_key[("2026-12-01", m)][i].gateway_gbps[0] > 0).tolist())
        for m in modes:
            tr = traces_by_key[("2026-12-01", m)][i]
            d_common = tr.demand_gbps.copy()
            for g in union_gw:
                d_common[:, g] = 0.0
            union_traces_by_mode[m].append(dataclasses.replace(tr, demand_gbps=d_common))
        for m in modes[1:]:
            np.testing.assert_allclose(
                union_traces_by_mode[m][i].demand_gbps,
                union_traces_by_mode["top_degree"][i].demand_gbps,
                rtol=0.0,
                atol=1e-12,
            )
    for m in modes:
        res_ctrl = _eval_tle_traces(union_traces_by_mode[m], cfg, rl_models)
        results["reduced_target_2026_12_01"][m] = res_ctrl
        print(
            f"[M7 ctrl 2026-12-01 {m:12s}] demand={res_ctrl['mean_total_demand_gbit']:.1f} | "
            f"RH={res_ctrl['rolling_milp']['mean_gbit']:.1f} Myo={res_ctrl['myopic_milp']['mean_gbit']:.1f} "
            f"MLP={res_ctrl['mlp']['mean_gbit']:.1f} Graph={res_ctrl['graph']['mean_gbit']:.1f}",
            flush=True,
        )

    out_path = rob_dir / "tle_multiday_gateway.json"
    out_path.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"[M7] Wrote {out_path}", flush=True)


def _sub_env() -> dict[str, str]:
    env = os.environ.copy()
    env["OMP_NUM_THREADS"] = "1"
    env["MKL_NUM_THREADS"] = "1"
    env["TORCH_NUM_THREADS"] = "1"
    env["PYTHONPATH"] = str(Path("src").resolve())
    return env


def _train_one(
    py: str,
    cfg_path: str,
    seed: int,
    out_dir: Path,
    extra_args: list[str],
    *,
    expected_flags: dict[str, bool],
    expected_preview: int,
    force: bool = False,
) -> tuple[int, float]:
    out_dir.mkdir(parents=True, exist_ok=True)
    if not force and _validate_cached_checkpoint(out_dir / "model.pt", expected_flags, expected_preview, seed) and (out_dir / "best_model.pt").exists():
        return seed, 0.0
    t0 = time.perf_counter()
    cmd = [py, "-m", "leo_graph_rl.train", "--config", cfg_path, "--seed", str(seed), "--out", str(out_dir)] + extra_args
    with open(out_dir / "train.log", "w", encoding="utf-8") as fh:
        res = subprocess.run(cmd, stdout=fh, stderr=subprocess.STDOUT, env=_sub_env(), text=True)
    dt = time.perf_counter() - t0
    if res.returncode != 0:
        tail = "\n".join((out_dir / "train.log").read_text(encoding="utf-8").splitlines()[-25:])
        raise RuntimeError(f"Training failed seed={seed}:\n{tail}")
    return seed, dt


def _eval_one(
    cfg_path: str,
    ckpt_path: Path,
    eval_dir: Path,
    *,
    expected_preview: int,
    expected_flags: dict[str, bool],
    force: bool = False,
) -> None:
    eval_dir.mkdir(parents=True, exist_ok=True)
    if not force and _validate_cached_eval_csv(eval_dir, ckpt_path, expected_preview, expected_flags, expected_rows=10):
        return
    cfg = copy.deepcopy(load(cfg_path))
    cfg["evaluation"]["methods"] = ["graph_ppo"]
    evaluate_config(cfg, checkpoint=str(ckpt_path), outdir=str(eval_dir), bootstrap_reps=2000)
    _write_eval_meta(eval_dir, ckpt_path, expected_preview, expected_flags, n_rows=int(cfg["evaluation"]["num_traces"]))


def compute_2x2_bootstrap(
    mats: dict[str, np.ndarray],
    *,
    reps: int = 50000,
    seed: int = 0,
) -> dict:
    """Compute shared-seed and independent-seed two-way bootstrap contrasts for 2x2 factorial cells."""
    keys = ("Y11", "Y01", "Y10", "Y00")
    ref_shape = mats["Y11"].shape
    for k in keys:
        assert k in mats, f"Missing cell {k}"
        assert mats[k].shape == ref_shape, f"Shape mismatch on {k}: {mats[k].shape} vs {ref_shape}"
        assert np.all(np.isfinite(mats[k])), f"Non-finite values in cell {k}"

    rng = np.random.default_rng(seed)
    n_s, n_t = ref_shape
    ti = rng.integers(0, n_t, (reps, n_t))
    si_shared = rng.integers(0, n_s, (reps, n_s))
    b_shared = {k: mats[k][si_shared[:, :, None], ti[:, None, :]].mean(axis=(1, 2)) for k in keys}
    si_indep = {k: rng.integers(0, n_s, (reps, n_s)) for k in keys}
    b_indep = {k: mats[k][si_indep[k][:, :, None], ti[:, None, :]].mean(axis=(1, 2)) for k in keys}

    def _summarize_contrast(expr_fn) -> dict:
        pt = float(expr_fn(mats).mean())
        sh = expr_fn(b_shared)
        ind = expr_fn(b_indep)
        return {
            "point_mean_gbit": pt,
            "ci_2way_shared_seed": [float(np.percentile(sh, 2.5)), float(np.percentile(sh, 97.5))],
            "ci_2way_indep_seed": [float(np.percentile(ind, 2.5)), float(np.percentile(ind, 97.5))],
        }

    return {
        "main_direct_atp": _summarize_contrast(lambda d: 0.5 * ((d["Y11"] - d["Y01"]) + (d["Y10"] - d["Y00"]))),
        "main_recent_use": _summarize_contrast(lambda d: 0.5 * ((d["Y11"] - d["Y10"]) + (d["Y01"] - d["Y00"]))),
        "interaction": _summarize_contrast(lambda d: (d["Y11"] - d["Y01"]) - (d["Y10"] - d["Y00"])),
        "Y11_minus_Y01_direct_atp_given_recent_on": _summarize_contrast(lambda d: d["Y11"] - d["Y01"]),
        "Y10_minus_Y00_direct_atp_given_recent_off": _summarize_contrast(lambda d: d["Y10"] - d["Y00"]),
        "Y11_minus_Y10_recent_given_direct_on": _summarize_contrast(lambda d: d["Y11"] - d["Y10"]),
        "Y01_minus_Y00_recent_given_direct_off": _summarize_contrast(lambda d: d["Y01"] - d["Y00"]),
        "Y11_minus_Y00_joint": _summarize_contrast(lambda d: d["Y11"] - d["Y00"]),
    }


def cmd_mesh_2x2(args) -> None:
    """Mục 4: Smoke verify, train 5-seed no_recent_use_only on Dynamic Mesh, and run shared/indep-index 2x2 analysis."""
    py = sys.executable
    out_dir = Path(args.out) / "mesh_2x2"
    var_dir = out_dir / "no_recent_use_only"
    cfg_path = "configs/dynamic_mesh.yaml"
    force = bool(getattr(args, "force", False))
    y10_flags = {"hide_dual": False, "hide_atp": False, "hide_atp_progress": False, "hide_recent_use": True}

    # Train 5 seeds with bounded concurrency
    jobs = [(s, var_dir / f"seed_{s}") for s in SEEDS]
    with ThreadPoolExecutor(max_workers=int(args.workers)) as pool:
        futs = [
            pool.submit(
                _train_one, py, cfg_path, s, d, ["--no-recent-use"],
                expected_flags=y10_flags, expected_preview=12, force=force,
            )
            for s, d in jobs
        ]
        for f in as_completed(futs):
            s, dt = f.result()
            print(f"[M4 train] no_recent_use_only seed={s} done ({dt:.1f}s)", flush=True)

    # Sequential uncontended evaluation of best_model.pt on traces 50000..50009
    for s in SEEDS:
        _eval_one(
            cfg_path, var_dir / f"seed_{s}/best_model.pt", var_dir / f"eval_seed_{s}",
            expected_preview=12, expected_flags=y10_flags, force=force,
        )

    # Load all 4 cells of the 2x2 matrix and verify exact trace match, obs_version, preview, and checkpoint masks
    cells = {
        "Y11": (Path("results/paper_v04/dynamic_mesh/graph"), {"hide_dual": False, "hide_atp": False, "hide_atp_progress": False, "hide_recent_use": False}),
        "Y01": (Path("results/revision_20261215_091643/E01_mesh/no_atp_progress"), {"hide_dual": False, "hide_atp": False, "hide_atp_progress": True, "hide_recent_use": False}),
        "Y10": (var_dir, y10_flags),
        "Y00": (Path("results/paper_v04/dynamic_mesh/no_atp"), {"hide_dual": False, "hide_atp": True, "hide_atp_progress": False, "hide_recent_use": False}),
    }
    mats = {}
    ref_traces = None
    cell_stats = {}
    for k, (p, exp_flags) in cells.items():
        traces, mat = _load_seed_matrix(p, expected_traces=10)
        if ref_traces is None:
            ref_traces = traces
        else:
            assert traces == ref_traces, f"Trace mismatch on {k}"
        for s in SEEDS:
            cfg_s = json.loads((p / f"seed_{s}/config.json").read_text())
            assert cfg_s["_run"]["obs_version"] == OBS_VERSION
            assert cfg_s["environment"]["preview_slots"] == 12
            assert _validate_cached_checkpoint(p / f"seed_{s}/best_model.pt", exp_flags, 12, s), (
                f"Checkpoint mask/preview mismatch in cell {k} seed {s}"
            )
        mats[k] = mat
        cell_stats[k] = {
            "mean_gbit": float(mat.mean()),
            "seed_sd": float(mat.mean(axis=1).std(ddof=1)),
        }

    effects = compute_2x2_bootstrap(mats, reps=50000, seed=0)
    res = {"cells": cell_stats, "effects": effects}
    out_path = out_dir / "mesh_2x2_summary.json"
    out_path.write_text(json.dumps(res, indent=2), encoding="utf-8")
    print("[M4] Summary:", json.dumps(res, indent=2), flush=True)


def cmd_preview4(args) -> None:
    """Mục 5: Train 5-seed Graph PPO with preview_slots=4 on Dynamic Mesh & compare to Graph-12."""
    py = sys.executable
    out_dir = Path(args.out) / "preview4"
    var_dir = out_dir / "graph_p4"
    cfg_path = "configs/dynamic_mesh.yaml"
    force = bool(getattr(args, "force", False))
    p_flags = {"hide_dual": False, "hide_atp": False, "hide_atp_progress": False, "hide_recent_use": False}

    with ThreadPoolExecutor(max_workers=int(args.workers)) as pool:
        futs = [
            pool.submit(
                _train_one, py, cfg_path, s, var_dir / f"seed_{s}", ["--preview-slots", "4"],
                expected_flags=p_flags, expected_preview=4, force=force,
            )
            for s in SEEDS
        ]
        for f in as_completed(futs):
            s, dt = f.result()
            print(f"[M5 train] graph_p4 seed={s} done ({dt:.1f}s)", flush=True)

    # Verify config metadata & evaluate best_model.pt sequentially under uncontended single-thread
    for s in SEEDS:
        cfg_s = json.loads((var_dir / f"seed_{s}/config.json").read_text())
        assert cfg_s["environment"]["preview_slots"] == 4
        assert cfg_s["_run"]["preview_slots"] == 4
        assert _validate_cached_checkpoint(var_dir / f"seed_{s}/best_model.pt", p_flags, 4, s)
        _eval_one(
            cfg_path, var_dir / f"seed_{s}/best_model.pt", var_dir / f"eval_seed_{s}",
            expected_preview=4, expected_flags=p_flags, force=force,
        )

    # Also evaluate original Graph-12 checkpoints under inference-time shift preview_slots=4
    shift_dir = out_dir / "graph12_eval_p4"
    cfg4 = copy.deepcopy(load(cfg_path))
    cfg4["environment"]["preview_slots"] = 4
    cfg4["evaluation"]["methods"] = ["graph_ppo"]
    v04_graph = Path("results/paper_v04/dynamic_mesh/graph")
    for s in SEEDS:
        ev_dir = shift_dir / f"eval_seed_{s}"
        ckpt_path = v04_graph / f"seed_{s}/best_model.pt"
        if force or not _validate_cached_eval_csv(ev_dir, ckpt_path, 4, p_flags, expected_rows=10):
            # Force preview_slots=4 in env by overriding after state load using temporary config wrapper:
            # Since play() uses env_settings(cfg, state) where checkpoint environment_config wins,
            # run traces directly with explicit preview_slots=4 for the inference-shift check.
            ev_dir.mkdir(parents=True, exist_ok=True)
            mod, st = load_checkpoint(ckpt_path)
            traces = [synthetic_trace(seed=cfg4["evaluation"]["seed_start"] + i, **cfg4["scenario"])
                      for i in range(cfg4["evaluation"]["num_traces"])]
            env_kw = {**env_settings(cfg4["environment"], st), "preview_slots": 4}
            rows = []
            for ti, tr in enumerate(traces):
                row, _ = play(tr, "graph_ppo", model=mod, seed=cfg4["evaluation"]["seed_start"] + ti, **env_kw,
                              hide_dual=bool(st.get("hide_dual", False)),
                              hide_atp=bool(st.get("hide_atp", False)),
                              hide_atp_progress=bool(st.get("hide_atp_progress", False)),
                              hide_recent_use=bool(st.get("hide_recent_use", False)))
                rows.append(row)
            with open(ev_dir / "per_trace.csv", "w", newline="", encoding="utf-8") as fh:
                w = csv.DictWriter(fh, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
            _write_eval_meta(ev_dir, ckpt_path, 4, p_flags, n_rows=len(rows))

    tr_12, m_12 = _load_seed_matrix(v04_graph)
    tr_p4, m_p4 = _load_seed_matrix(var_dir)
    tr_s4, m_s4 = _load_seed_matrix(shift_dir)
    assert tr_12 == tr_p4 == tr_s4

    res = {
        "graph_p12": {"mean_gbit": float(m_12.mean()), "seed_sd": float(m_12.mean(axis=1).std(ddof=1))},
        "graph_p4_trained": {"mean_gbit": float(m_p4.mean()), "seed_sd": float(m_p4.mean(axis=1).std(ddof=1))},
        "graph_p12_eval_p4_shift": {"mean_gbit": float(m_s4.mean()), "seed_sd": float(m_s4.mean(axis=1).std(ddof=1))},
        "p12_minus_p4_trained_indep": _bootstrap_2way(m_12, m_p4, paired_seeds=False),
        "p12_minus_p4_trained_paired": _bootstrap_2way(m_12, m_p4, paired_seeds=True),
        "p12_minus_p12_eval_p4_paired": _bootstrap_2way(m_12, m_s4, paired_seeds=True),
    }
    out_path = out_dir / "preview4_summary.json"
    out_path.write_text(json.dumps(res, indent=2), encoding="utf-8")
    print("[M5] Summary:", json.dumps(res, indent=2), flush=True)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--out", default="results/revision_20261216_icisn")
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("latency-budget").set_defaults(func=cmd_latency_budget)
    sp = sub.add_parser("scale-paired")
    sp.add_argument("--num-traces", type=int, default=10)
    sp.set_defaults(func=cmd_scale_paired)
    sub.add_parser("stop-nonmaximal").set_defaults(func=cmd_stop_nonmaximal)
    tle_p = sub.add_parser("tle-robustness")
    tle_p.add_argument("--force", action="store_true")
    tle_p.set_defaults(func=cmd_tle_robustness)
    m4 = sub.add_parser("mesh-2x2")
    m4.add_argument("--workers", type=int, default=3)
    m4.add_argument("--force", action="store_true")
    m4.set_defaults(func=cmd_mesh_2x2)
    m5 = sub.add_parser("preview4")
    m5.add_argument("--workers", type=int, default=3)
    m5.add_argument("--force", action="store_true")
    m5.set_defaults(func=cmd_preview4)

    args = p.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
