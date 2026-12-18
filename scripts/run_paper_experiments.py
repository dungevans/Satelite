"""Orchestrate publication-grade multi-seed runs, sweeps, and LaTeX tables.

Subcommands:
  multiseed    Run 5-seed RL ablations + once-only deterministic baselines
  starlink     Run multi-seed RL ablations + baselines on FSO Starlink suite
  atp-sweep    Sweep tau_ATP in {0, 10, 20, 30, 50} s on dynamic_mesh
  scale-sweep  Zero-shot scaling from 16 -> 32 -> 64 -> 128 satellites
  load-sweep   Robustness across demand multipliers {0.6, 1.0, 1.5}
"""
from __future__ import annotations
import argparse
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor, as_completed
import copy
import csv
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import numpy as np

from leo_graph_rl.config import load
from leo_graph_rl.evaluate import bootstrap_ci, evaluate_config, iqm, load_checkpoint, play
from leo_graph_rl.oracle import solve_exact_tiny
from leo_graph_rl.scenario import Trace, synthetic_trace

VARIANTS = {
    "graph": [],
    "mlp": ["--encoder", "mlp"],
    "no_ar": ["--no-ar"],
    "no_dual": ["--no-dual"],
    "no_atp": ["--no-atp-observation"],
    "no_atp_progress": ["--no-atp-progress"],
    "delay_surrogate": ["--delay-surrogate", "--surrogate-penalty", "0.05"],
    "ppo_scratch": ["--bc-epochs", "0"],
    "joint_ratio": ["--ratio-mode", "joint"],
}

VARIANT_LABELS = {
    "graph": "Graph PPO (Full)",
    "mlp": "MLP PPO",
    "no_ar": "Graph PPO (No AR)",
    "no_dual": "Graph PPO (No Dual)",
    "no_atp": "Graph PPO (No ATP Obs)",
    "no_atp_progress": "Graph PPO (No ATP Progress)",
    "delay_surrogate": "Graph PPO (Delay Surr.)",
    "ppo_scratch": "Graph PPO (No BC)",
    "joint_ratio": "Graph PPO (Joint Ratio)",
}

BASELINE_LABELS = {
    "greedy": "Greedy",
    "exact_mwm": "Exact MWM",
    "persistence": "Persistence",
    "lookahead_persistence": "Lookahead Persistence",
    "dual_greedy": "Dual Greedy",
    "dujo": "DuJo (Gu et al., 2026)",
    "myopic_milp": "Myopic MILP (1-slot)",
    "rolling_milp": "Rolling MILP (Causal)",
    "clairvoyant_rolling_milp": "Clairvoyant MILP (UB)",
}


def _run_cmd(cmd: list[str], log_path: Path):
    env = os.environ.copy()
    env.setdefault("OMP_NUM_THREADS", "1")
    env.setdefault("MKL_NUM_THREADS", "1")
    env.setdefault("TORCH_NUM_THREADS", "1")
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with open(log_path, "w", encoding="utf-8") as fh:
        res = subprocess.run(cmd, stdout=fh, stderr=subprocess.STDOUT, env=env, text=True)
    if res.returncode != 0:
        tail = log_path.read_text(encoding="utf-8").splitlines()[-20:]
        raise RuntimeError(f"Command failed ({res.returncode}): {' '.join(cmd)}\n" + "\n".join(tail))


def _eval_rl_only(cfg_path: str, ckpt: Path, outdir: Path, *,
                  trace_dir: str | None = None, bootstrap_reps: int = 2000):
    cfg = copy.deepcopy(load(cfg_path))
    cfg["evaluation"]["methods"] = ["graph_ppo"]
    evaluate_config(cfg, checkpoint=str(ckpt), outdir=str(outdir),
                    trace_dir=trace_dir, bootstrap_reps=bootstrap_reps)


def _train_and_eval_job(
    py: str,
    cfg_path: str,
    variant: str,
    seed: int,
    run_dir: Path,
    eval_dir: Path,
    train_trace_dir: str | None,
    val_trace_dir: str | None,
    test_trace_dir: str | None,
):
    if not (run_dir / "model.pt").exists():
        cmd = [py, "-m", "leo_graph_rl.train", "--config", cfg_path,
               "--seed", str(seed), "--out", str(run_dir)] + VARIANTS[variant]
        if train_trace_dir:
            cmd += ["--trace-dir", train_trace_dir]
        if val_trace_dir:
            cmd += ["--val-trace-dir", val_trace_dir]
        _run_cmd(cmd, run_dir / "train.log")

    if not (eval_dir / "per_trace.csv").exists():
        eval_cmd = [
            py, "-c",
            (
                "import copy; from leo_graph_rl.config import load; "
                "from leo_graph_rl.evaluate import evaluate_config; "
                f"cfg=copy.deepcopy(load({cfg_path!r})); cfg['evaluation']['methods']=['graph_ppo']; "
                f"evaluate_config(cfg, checkpoint={str(run_dir / 'best_model.pt')!r}, "
                f"outdir={str(eval_dir)!r}, trace_dir={test_trace_dir!r}, bootstrap_reps=2000)"
            ),
        ]
        _run_cmd(eval_cmd, eval_dir / "eval.log")
    return variant, seed


def _read_csv_rows(path: Path) -> list[dict]:
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def _summarize_method_rows(rows: list[dict], pers_by_trace: dict[str, float],
                           dujo_by_trace: dict[str, float]) -> dict:
    """Aggregate rows (possibly across multiple seeds) with trace-level bootstrap CIs."""
    metrics = [
        "delivered_gbit", "average_gbps", "served_demand_ratio", "starts",
        "occupied_unready_fraction", "mean_link_lifetime_slots", "jain_fairness",
        "disconnected_commodity_fraction", "nonmaximal_decision_fraction",
        "decision_ms_per_slot", "lp_ms_per_slot",
    ]
    out: dict = {}
    # Group by seed first to get seed-level means, and by trace for trace-clustered bootstrap
    seeds = sorted({r.get("_train_seed", r["seed"]) for r in rows})
    traces = sorted({r["trace"] for r in rows})
    out["n_seeds"] = len(seeds)
    out["n_traces"] = len(traces)

    for m in metrics:
        per_seed_means = [
            float(np.mean([float(r[m]) for r in rows if r.get("_train_seed", r["seed"]) == s]))
            for s in seeds
        ]
        per_trace_vals = np.array([
            float(np.mean([float(r[m]) for r in rows if r["trace"] == tr]))
            for tr in traces
        ], dtype=float)
        lo, hi = bootstrap_ci(per_trace_vals, reps=5000)
        out[m] = {
            "mean": float(np.mean(per_seed_means)),
            "seed_std": float(np.std(per_seed_means, ddof=1)) if len(per_seed_means) > 1 else 0.0,
            "iqm": iqm(per_trace_vals),
            "ci95_low": lo,
            "ci95_high": hi,
        }

    if pers_by_trace:
        diffs_p = np.array([
            float(np.mean([float(r["delivered_gbit"]) for r in rows if r["trace"] == tr])) - pers_by_trace[tr]
            for tr in traces if tr in pers_by_trace
        ], dtype=float)
        lo_p, hi_p = bootstrap_ci(diffs_p, reps=5000)
        out["vs_persistence"] = {
            "mean_diff_gbit": float(diffs_p.mean()),
            "ci95_low": lo_p,
            "ci95_high": hi_p,
            "win_rate": float(np.mean(diffs_p > 1e-9)),
        }
    if dujo_by_trace:
        diffs_d = np.array([
            float(np.mean([float(r["delivered_gbit"]) for r in rows if r["trace"] == tr])) - dujo_by_trace[tr]
            for tr in traces if tr in dujo_by_trace
        ], dtype=float)
        lo_d, hi_d = bootstrap_ci(diffs_d, reps=5000)
        out["vs_dujo"] = {
            "mean_diff_gbit": float(diffs_d.mean()),
            "ci95_low": lo_d,
            "ci95_high": hi_d,
            "win_rate": float(np.mean(diffs_d > 1e-9)),
        }
    return out


def _write_latex_table(path: Path, title: str, label: str, ordered_items: list[tuple[str, dict]]):
    lines = [
        "% Auto-generated by scripts/run_paper_experiments.py",
        r"\begin{table}[t]",
        r"\centering\small",
        f"\\caption{{{title}}}",
        f"\\label{{{label}}}",
        r"\begin{tabular}{lrrrrrr}",
        r"\toprule",
        r"Method & Delivered (Gbit) & 95\% CI & Starts & $\rho_{\mathrm{ATP}}$ & Jain & Time (ms/slot) \\",
        r"\midrule",
    ]
    for name, s in ordered_items:
        dg = s["delivered_gbit"]
        mean_str = f"{dg['mean']:.1f}" if s["n_seeds"] <= 1 else f"{dg['mean']:.1f} $\\pm$ {dg['seed_std']:.1f}"
        ci_str = f"[{dg['ci95_low']:.1f}, {dg['ci95_high']:.1f}]"
        starts = f"{s['starts']['mean']:.1f}"
        rho = f"{100.0 * s['occupied_unready_fraction']['mean']:.1f}\\%"
        jain = f"{s['jain_fairness']['mean']:.3f}"
        ms = f"{s['decision_ms_per_slot']['mean']:.2f}"
        lines.append(f"{name} & {mean_str} & {ci_str} & {starts} & {rho} & {jain} & {ms} \\\\")
    lines += [r"\bottomrule", r"\end{tabular}", r"\end{table}"]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _run_suite(cfg_path: str, variants: list[str], seeds: list[int], workers: int, out_dir: Path,
               train_trace_dir: str | None = None, val_trace_dir: str | None = None,
               test_trace_dir: str | None = None, title: str = "Comparison"):
    out_dir.mkdir(parents=True, exist_ok=True)
    py = sys.executable

    # 1. Run deterministic classical / optimization baselines ONCE on the shared test traces
    base_dir = out_dir / "baselines"
    if not (base_dir / "per_trace.csv").exists():
        cfg = copy.deepcopy(load(cfg_path))
        cfg["evaluation"]["methods"] = [m for m in cfg["evaluation"]["methods"] if m != "graph_ppo"]
        evaluate_config(cfg, checkpoint=None, outdir=str(base_dir),
                        trace_dir=test_trace_dir, bootstrap_reps=5000)

    # 2. Train & evaluate each (variant, seed) in parallel
    jobs = [(v, s) for v in variants for s in seeds]
    print(f"Launching {len(jobs)} training+eval jobs with {workers} workers -> {out_dir}", flush=True)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futs = []
        for v, s in jobs:
            run_d = out_dir / v / f"seed_{s}"
            ev_d = out_dir / v / f"eval_seed_{s}"
            futs.append(pool.submit(
                _train_and_eval_job, py, cfg_path, v, s, run_d, ev_d,
                train_trace_dir, val_trace_dir, test_trace_dir,
            ))
        for fut in as_completed(futs):
            v, s = fut.result()
            print(f"[DONE] variant={v} seed={s}", flush=True)

    # 3. Aggregate baseline + multi-seed RL summaries
    base_rows = _read_csv_rows(base_dir / "per_trace.csv")
    pers_map = {r["trace"]: float(r["delivered_gbit"]) for r in base_rows if r["method"] == "persistence"}
    dujo_map = {r["trace"]: float(r["delivered_gbit"]) for r in base_rows if r["method"] == "dujo"}

    summary: dict[str, dict] = {"baselines": {}, "rl_variants": {}}
    base_methods = list(dict.fromkeys(r["method"] for r in base_rows))
    for m in base_methods:
        m_rows = [r for r in base_rows if r["method"] == m]
        summary["baselines"][m] = _summarize_method_rows(m_rows, pers_map, dujo_map)

    best_checkpoints: dict[str, tuple[float, str]] = {}
    for v in variants:
        all_rows = []
        for s in seeds:
            ev_rows = _read_csv_rows(out_dir / v / f"eval_seed_{s}" / "per_trace.csv")
            for r in ev_rows:
                r["_train_seed"] = str(s)
            all_rows.extend(ev_rows)
            mean_g = float(np.mean([float(r["delivered_gbit"]) for r in ev_rows]))
            ckpt = str(out_dir / v / f"seed_{s}" / "best_model.pt")
            if v not in best_checkpoints or mean_g > best_checkpoints[v][0]:
                best_checkpoints[v] = (mean_g, ckpt)
        summary["rl_variants"][v] = _summarize_method_rows(all_rows, pers_map, dujo_map)

    summary["_meta"] = {
        "config": cfg_path,
        "seeds": seeds,
        "variants": variants,
        "best_checkpoints": {k: v[1] for k, v in best_checkpoints.items()},
    }
    (out_dir / "aggregated_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    # Export LaTeX tables
    main_items = [(BASELINE_LABELS.get(m, m), summary["baselines"][m]) for m in base_methods]
    if "graph" in summary["rl_variants"]:
        main_items.append((VARIANT_LABELS["graph"], summary["rl_variants"]["graph"]))
    _write_latex_table(out_dir / "table_main.tex", f"{title}: Main Comparison", "tab:main", main_items)

    abl_items = [(VARIANT_LABELS[v], summary["rl_variants"][v]) for v in variants]
    _write_latex_table(out_dir / "table_ablation.tex", f"{title}: Ablation Study", "tab:ablation", abl_items)
    print(f"Wrote {out_dir}/aggregated_summary.json, table_main.tex, table_ablation.tex")


def cmd_multiseed(args):
    _run_suite(
        args.config,
        args.variants,
        args.seeds,
        args.workers,
        Path(args.out),
        title="Dynamic Mesh (16 Satellites)",
    )


def cmd_starlink(args):
    _run_suite(
        args.config,
        args.variants,
        args.seeds,
        args.workers,
        Path(args.out),
        train_trace_dir=args.train_dir,
        val_trace_dir=args.val_dir,
        test_trace_dir=args.test_dir,
        title="Starlink 24-Sat FSO TLE Suite",
    )


def _resolve_ckpts(explicit: list[str] | None, mesh_dir: str | None, variant: str) -> list[str]:
    if explicit:
        return [str(p) for p in explicit]
    if mesh_dir:
        found = sorted((Path(mesh_dir) / variant).glob("seed_*/best_model.pt"))
        if found:
            return [str(p) for p in found]
    raise ValueError(f"Provide --{variant}-ckpt or --mesh-dir with {variant}/seed_*/best_model.pt")


def _load_models(ckpt_paths: list[str]):
    return [load_checkpoint(p)[0] for p in ckpt_paths]


def _eval_traces_all_methods(traces: list[Trace], methods: list[str], graph_models: list,
                             mlp_models: list, cfg: dict, base_seed: int = 50000) -> dict:
    preview = cfg["environment"]["preview_slots"]
    rate_scale = cfg["environment"]["rate_scale_gbps"]
    out: dict = {}
    for m in methods:
        if m in ("graph_ppo", "mlp_ppo"):
            models = graph_models if m == "graph_ppo" else mlp_models
            per_seed_rows = []
            for mod in models:
                s_rows = []
                for i, tr in enumerate(traces):
                    row, _ = play(tr, "graph_ppo", model=mod, preview_slots=preview,
                                  rate_scale_gbps=rate_scale, seed=base_seed + i)
                    s_rows.append(row)
                per_seed_rows.append(s_rows)
            per_seed_means = [float(np.mean([r["delivered_gbit"] for r in sr])) for sr in per_seed_rows]
            per_trace_vals = np.array([
                float(np.mean([per_seed_rows[s_idx][i]["delivered_gbit"] for s_idx in range(len(models))]))
                for i in range(len(traces))
            ], dtype=float)
            flat_rows = [r for sr in per_seed_rows for r in sr]
            seed_std = float(np.std(per_seed_means, ddof=1)) if len(per_seed_means) > 1 else 0.0
            n_seeds = len(models)
        else:
            flat_rows = []
            for i, tr in enumerate(traces):
                row, _ = play(tr, m, preview_slots=preview, rate_scale_gbps=rate_scale, seed=base_seed + i)
                flat_rows.append(row)
            per_trace_vals = np.array([r["delivered_gbit"] for r in flat_rows], dtype=float)
            seed_std = 0.0
            n_seeds = 1
        lo, hi = bootstrap_ci(per_trace_vals, reps=3000)
        dec_ms = float(np.mean([r["decision_ms_per_slot"] for r in flat_rows]))
        lp_ms = float(np.mean([r["lp_ms_per_slot"] for r in flat_rows]))
        out[m] = {
            "mean_gbit": float(np.mean(per_trace_vals)),
            "seed_std": seed_std,
            "n_seeds": n_seeds,
            "ci95_low": lo,
            "ci95_high": hi,
            "starts": float(np.mean([r["starts"] for r in flat_rows])),
            "unready": float(np.mean([r["occupied_unready_fraction"] for r in flat_rows])),
            "dec_ms": dec_ms,
            "lp_ms": lp_ms,
            "total_ms": dec_ms + lp_ms,
            "served_ratio": float(np.mean([r["served_demand_ratio"] for r in flat_rows])),
        }
    return out


def cmd_atp_sweep(args):
    out_dir = Path(args.out); out_dir.mkdir(parents=True, exist_ok=True)
    cfg = load(args.config)
    graph_models = _load_models(_resolve_ckpts(args.graph_ckpt, args.mesh_dir, "graph"))
    mlp_models = _load_models(_resolve_ckpts(args.mlp_ckpt, args.mesh_dir, "mlp"))
    delays = [0.0, 10.0, 20.0, 30.0, 40.0, 50.0]
    methods = ["greedy", "persistence", "lookahead_persistence", "dual_greedy",
               "dujo", "myopic_milp", "rolling_milp", "mlp_ppo", "graph_ppo"]
    results: dict[str, dict] = {}
    for atp_s in delays:
        scen = {**cfg["scenario"], "atp_seconds": atp_s}
        traces = [synthetic_trace(seed=50000 + i, **scen) for i in range(args.num_traces)]
        key = str(int(atp_s))
        res_tau = _eval_traces_all_methods(traces, methods, graph_models, mlp_models, cfg)
        results[key] = res_tau
        for m, st in res_tau.items():
            print(f"[ATP={atp_s:4.0f}s] {m:22s}: {st['mean_gbit']:8.1f}±{st['seed_std']:5.1f} Gbit (starts={st['starts']:5.1f})", flush=True)
    (out_dir / "atp_sweep.json").write_text(json.dumps(results, indent=2), encoding="utf-8")


def _write_latency_table(path: Path, sizes: list[int], results: dict):
    lines = [
        "% Auto-generated by scripts/run_paper_experiments.py scale-sweep",
        r"\begin{table}[t]",
        r"\centering\small",
        r"\caption{Per-Slot Latency Breakdown (Decision / Routing LP ms) across Constellation Sizes}",
        r"\label{tab:latency_breakdown}",
        r"\begin{tabular}{l" + "c" * len(sizes) + "}",
        r"\toprule",
        "Method & " + " & ".join([f"$S={s}$ (Dec / LP)" for s in sizes]) + r" \\",
        r"\midrule",
    ]
    ordered = ["persistence", "lookahead_persistence", "dual_greedy", "dujo", "rolling_milp", "mlp_ppo", "graph_ppo"]
    pretty = {**BASELINE_LABELS, "mlp_ppo": "MLP PPO", "graph_ppo": "Graph PPO (Ours)"}
    for m in ordered:
        cells = []
        for s in sizes:
            d = results[str(s)].get(m)
            cells.append("--" if d is None else f"{d['dec_ms']:.2f} / {d['lp_ms']:.2f}")
        lines.append(f"{pretty.get(m, m)} & " + " & ".join(cells) + r" \\")
    lines += [r"\bottomrule", r"\end{tabular}", r"\end{table}"]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def cmd_scale_sweep(args):
    out_dir = Path(args.out); out_dir.mkdir(parents=True, exist_ok=True)
    cfg = load(args.config)
    graph_models = _load_models(_resolve_ckpts(args.graph_ckpt, args.mesh_dir, "graph"))
    mlp_models = _load_models(_resolve_ckpts(args.mlp_ckpt, args.mesh_dir, "mlp"))
    sizes = [16, 32, 64, 128]
    results: dict[str, dict] = {}
    for s_cnt in sizes:
        scen = {**cfg["scenario"], "num_satellites": s_cnt}
        traces = [synthetic_trace(seed=50000 + i, **scen) for i in range(args.num_traces)]
        methods = ["greedy", "persistence", "lookahead_persistence", "dual_greedy", "mlp_ppo", "graph_ppo"]
        if s_cnt <= 32:
            methods += ["dujo", "rolling_milp"]
        res_s = _eval_traces_all_methods(traces, methods, graph_models, mlp_models, cfg)
        results[str(s_cnt)] = res_s
        for m, st in res_s.items():
            print(f"[S={s_cnt:3d}] {m:22s}: {st['mean_gbit']:8.1f}±{st['seed_std']:5.1f} Gbit | dec={st['dec_ms']:6.2f}ms lp={st['lp_ms']:5.2f}ms", flush=True)
    (out_dir / "scale_sweep.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    _write_latency_table(out_dir / "table_latency_breakdown.tex", sizes, results)


def cmd_load_sweep(args):
    out_dir = Path(args.out); out_dir.mkdir(parents=True, exist_ok=True)
    cfg = load(args.config)
    graph_models = _load_models(_resolve_ckpts(args.graph_ckpt, args.mesh_dir, "graph"))
    mlp_models = _load_models(_resolve_ckpts(args.mlp_ckpt, args.mesh_dir, "mlp"))
    scales = [0.6, 1.0, 1.5]
    methods = ["persistence", "lookahead_persistence", "dual_greedy", "dujo", "rolling_milp", "mlp_ppo", "graph_ppo"]
    results: dict[str, dict] = {}
    for mult in scales:
        key = f"{mult:.1f}"
        traces = []
        for i in range(args.num_traces):
            tr = synthetic_trace(seed=50000 + i, **cfg["scenario"])
            tr = Trace(tr.num_satellites, tr.terminal_satellite, tr.edge_terminals,
                       tr.visible, tr.capacity_gbps, tr.gateway_gbps * mult,
                       tr.demand_gbps * mult, tr.delay_slots, tr.slot_seconds, tr.label)
            traces.append(tr)
        res_l = _eval_traces_all_methods(traces, methods, graph_models, mlp_models, cfg)
        results[key] = res_l
        for m, st in res_l.items():
            print(f"[Load={mult:.1f}x] {m:22s}: {st['mean_gbit']:8.1f}±{st['seed_std']:5.1f} Gbit (ratio={st['served_ratio']:.3f})", flush=True)
    (out_dir / "load_sweep.json").write_text(json.dumps(results, indent=2), encoding="utf-8")


def _solve_oracle_worker(tr: Trace) -> tuple[float, float, int]:
    t0 = time.perf_counter()
    res = solve_exact_tiny(tr, max_edges=tr.num_edges, max_slots=tr.horizon)
    ms = (time.perf_counter() - t0) * 1000.0 / max(1, tr.horizon)
    return float(res["delivered_gbit"]), ms, int(res["state_count"])


def cmd_oracle_bench(args):
    out_dir = Path(args.out); out_dir.mkdir(parents=True, exist_ok=True)
    cfg = load(args.config)
    graph_models = _load_models(_resolve_ckpts(args.graph_ckpt, args.mesh_dir, "graph"))
    mlp_models = _load_models(_resolve_ckpts(args.mlp_ckpt, args.mesh_dir, "mlp"))
    traces = [
        synthetic_trace(seed=50000 + i, num_satellites=6, horizon=5,
                        slot_seconds=10.0, atp_seconds=10.0, extra_chords=False, topology="dynamic_mesh")
        for i in range(args.num_traces)
    ]
    oracle_vals, oracle_ms, oracle_states = [], [], []
    with ProcessPoolExecutor(max_workers=min(args.workers, len(traces))) as pool:
        for val, ms, states in pool.map(_solve_oracle_worker, traces):
            oracle_vals.append(val); oracle_ms.append(ms); oracle_states.append(states)
    oracle_mean = float(np.mean(oracle_vals))
    oracle_lo, oracle_hi = bootstrap_ci(np.array(oracle_vals, dtype=float), reps=3000)

    methods = ["greedy", "persistence", "lookahead_persistence", "dual_greedy",
               "dujo", "myopic_milp", "rolling_milp", "mlp_ppo", "graph_ppo"]
    res = _eval_traces_all_methods(traces, methods, graph_models, mlp_models, cfg)
    out = {
        "exact_dp_oracle": {
            "mean_gbit": oracle_mean,
            "seed_std": 0.0,
            "n_seeds": 1,
            "ci95_low": oracle_lo,
            "ci95_high": oracle_hi,
            "dec_ms": float(np.mean(oracle_ms)),
            "pct_of_oracle": 100.0,
            "mean_dp_states": float(np.mean(oracle_states)),
        }
    }
    for m, st in res.items():
        st["pct_of_oracle"] = 100.0 * st["mean_gbit"] / max(oracle_mean, 1e-9)
        out[m] = st
        print(f"[Oracle S=6] {m:22s}: {st['mean_gbit']:7.2f} ({st['pct_of_oracle']:5.1f}% DP) | {st['dec_ms']:7.2f} ms", flush=True)
    print(f"[Oracle S=6] {'exact_dp_oracle':22s}: {oracle_mean:7.2f} (100.0% DP) | {np.mean(oracle_ms):7.2f} ms", flush=True)
    (out_dir / "oracle_s6.json").write_text(json.dumps(out, indent=2), encoding="utf-8")

    pretty = {**BASELINE_LABELS, "mlp_ppo": "MLP PPO", "graph_ppo": "Graph PPO (Ours)", "exact_dp_oracle": "Exact DP Oracle (UB)"}
    lines = [
        "% Auto-generated by scripts/run_paper_experiments.py oracle-bench",
        r"\begin{table}[t]",
        r"\centering\small",
        r"\caption{Optimality Gap against Exact DP Oracle ($S=6$ Dynamic Mesh, $T=5$ Slots, $\tau_{\mathrm{ATP}}=10\text{ s}$)}",
        r"\label{tab:oracle_s6}",
        r"\begin{tabular}{lrrr}",
        r"\toprule",
        r"Method & Delivered (Gbit) & \% of Exact DP & Time (ms/slot) \\",
        r"\midrule",
    ]
    for m in ["greedy", "persistence", "lookahead_persistence", "dual_greedy", "dujo",
              "myopic_milp", "mlp_ppo", "graph_ppo", "rolling_milp", "exact_dp_oracle"]:
        d = out[m]
        lines.append(f"{pretty.get(m, m)} & {d['mean_gbit']:.1f} & {d['pct_of_oracle']:.1f}\\% & {d['dec_ms']:.2f} \\\\")
    lines += [r"\bottomrule", r"\end{tabular}", r"\end{table}"]
    (out_dir / "table_oracle_s6.tex").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    p = argparse.ArgumentParser(description="Run publication experiments for leo_graph_rl")
    sub = p.add_subparsers(dest="cmd", required=True)

    p_ms = sub.add_parser("multiseed")
    p_ms.add_argument("--config", default="configs/dynamic_mesh.yaml")
    p_ms.add_argument("--variants", nargs="+", default=["graph", "mlp", "no_ar", "no_dual", "no_atp", "delay_surrogate"])
    p_ms.add_argument("--seeds", type=int, nargs="+", default=[2026, 2027, 2028, 2029, 2030])
    p_ms.add_argument("--workers", type=int, default=3)
    p_ms.add_argument("--out", default="results/paper_v04/dynamic_mesh")
    p_ms.set_defaults(func=cmd_multiseed)

    p_st = sub.add_parser("starlink")
    p_st.add_argument("--config", default="configs/starlink_tle.yaml")
    p_st.add_argument("--train-dir", default="data/processed/starlink_suite/train")
    p_st.add_argument("--val-dir", default="data/processed/starlink_suite/val")
    p_st.add_argument("--test-dir", default="data/processed/starlink_suite/test")
    p_st.add_argument("--variants", nargs="+", default=["graph", "mlp", "no_dual"])
    p_st.add_argument("--seeds", type=int, nargs="+", default=[2026, 2027, 2028, 2029, 2030])
    p_st.add_argument("--workers", type=int, default=3)
    p_st.add_argument("--out", default="results/paper_v04/starlink_tle")
    p_st.set_defaults(func=cmd_starlink)

    for name, fn, default_n in [("atp-sweep", cmd_atp_sweep, 10),
                                ("scale-sweep", cmd_scale_sweep, 5),
                                ("load-sweep", cmd_load_sweep, 5),
                                ("oracle-bench", cmd_oracle_bench, 10)]:
        sp = sub.add_parser(name)
        sp.add_argument("--config", default="configs/dynamic_mesh.yaml")
        sp.add_argument("--mesh-dir", default=None)
        sp.add_argument("--graph-ckpt", nargs="+", default=None)
        sp.add_argument("--mlp-ckpt", nargs="+", default=None)
        sp.add_argument("--num-traces", type=int, default=default_n)
        sp.add_argument("--workers", type=int, default=8)
        sp.add_argument("--out", default="results/paper_v04/sweeps")
        sp.set_defaults(func=fn)

    args = p.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
