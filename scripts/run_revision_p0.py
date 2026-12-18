"""Run P0 revision experiments (E01, E04, E05, E06, E08) cleanly into an output dir.

- Parallel training across single-threaded workers (`OMP/MKL/TORCH_NUM_THREADS=1`).
- Sequential single-threaded evaluation strictly AFTER training finishes so timings are uncontended.
- Never modifies `results/paper_v04/`.
"""
from __future__ import annotations
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import copy
import csv
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import numpy as np

from leo_graph_rl.baselines import choose
from leo_graph_rl.config import load
from leo_graph_rl.env import ATPLaserEnv
from leo_graph_rl.evaluate import bootstrap_ci, env_settings, evaluate_config, load_checkpoint, play
from leo_graph_rl.scenario import Trace, synthetic_trace


SEEDS = [2026, 2027, 2028, 2029, 2030]
TLE_DIR = "data/processed/starlink_suite"


def _sub_env() -> dict[str, str]:
    env = os.environ.copy()
    env["OMP_NUM_THREADS"] = "1"
    env["MKL_NUM_THREADS"] = "1"
    env["TORCH_NUM_THREADS"] = "1"
    env["PYTHONPATH"] = str(Path("src").resolve())
    return env


def _train_job(py: str, tag: str, cfg_path: str, seed: int, out_dir: Path, extra_args: list[str]) -> tuple[str, int, float]:
    out_dir.mkdir(parents=True, exist_ok=True)
    if (out_dir / "model.pt").exists():
        return tag, seed, 0.0
    t0 = time.perf_counter()
    cmd = [py, "-m", "leo_graph_rl.train", "--config", cfg_path, "--seed", str(seed), "--out", str(out_dir)] + extra_args
    with open(out_dir / "train.log", "w", encoding="utf-8") as fh:
        res = subprocess.run(cmd, stdout=fh, stderr=subprocess.STDOUT, env=_sub_env(), text=True)
    dt = time.perf_counter() - t0
    if res.returncode != 0:
        tail = "\n".join((out_dir / "train.log").read_text(encoding="utf-8").splitlines()[-25:])
        raise RuntimeError(f"Training failed ({tag}, seed={seed}):\n{tail}")
    return tag, seed, dt


def _eval_ckpt(cfg_path: str, ckpt_path: Path, out_dir: Path, *, trace_dir: str | None = None):
    out_dir.mkdir(parents=True, exist_ok=True)
    if (out_dir / "per_trace.csv").exists():
        return
    cfg = copy.deepcopy(load(cfg_path))
    cfg["evaluation"]["methods"] = ["graph_ppo"]
    evaluate_config(cfg, checkpoint=str(ckpt_path), outdir=str(out_dir),
                    trace_dir=trace_dir, bootstrap_reps=2000)


def _eval_baselines_csv(cfg_path: str, methods: list[str], out_csv: Path, *, trace_dir: str | None = None):
    out_csv.parent.mkdir(parents=True, exist_ok=True)
    cfg = load(cfg_path)
    env_kw = env_settings(cfg["environment"])
    if trace_dir:
        traces = [Trace.load(p) for p in sorted(Path(trace_dir).glob("*.npz"))]
    else:
        traces = [synthetic_trace(seed=cfg["evaluation"]["seed_start"] + i, **cfg["scenario"])
                  for i in range(cfg["evaluation"]["num_traces"])]
    rows = []
    for i, tr in enumerate(traces):
        seed = cfg["evaluation"]["seed_start"] + i
        for m in methods:
            row, _ = play(tr, m, **env_kw, seed=seed)
            rows.append(row)
    with open(out_csv, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)
    return rows


def _run_e06(out_dir: Path, v04_dir: Path):
    out_dir.mkdir(parents=True, exist_ok=True)
    cfg = load("configs/dynamic_mesh.yaml")
    env_kw = env_settings(cfg["environment"])
    graph_models = [load_checkpoint(v04_dir / f"dynamic_mesh/graph/seed_{s}/best_model.pt")[0] for s in SEEDS]
    mlp_models = [load_checkpoint(v04_dir / f"dynamic_mesh/mlp/seed_{s}/best_model.pt")[0] for s in SEEDS]

    delays = [0.0, 10.0, 20.0, 30.0, 40.0, 50.0]
    classical = ["persistence", "lookahead_persistence", "dual_greedy", "plus_grid", "ldm", "exact_mwm",
                 "rolling_milp_w4", "rolling_milp_w6"]
    sweep_out: dict[str, dict] = {}
    milp_diag: dict[str, dict] = {}

    for tau in delays:
        tau_key = str(int(tau))
        scen = {**cfg["scenario"], "atp_seconds": tau}
        traces = [synthetic_trace(seed=50000 + i, **scen) for i in range(10)]
        tau_res: dict = {}

        # Classical + RH-MILP W=4,6
        for m in classical:
            rows = []
            slot_statuses: dict[str, int] = {}
            gaps: list[float] = []
            solve_times: list[float] = []
            failed_slots = 0
            total_slots = 0
            for i, tr in enumerate(traces):
                if m in ("rolling_milp_w4", "rolling_milp_w6"):
                    env = ATPLaserEnv(tr, **env_kw)
                    env.reset()
                    tot_gbit = 0.0
                    starts = 0
                    occ = 0
                    not_ready = 0
                    dec_s = 0.0
                    lp_s = 0.0
                    while True:
                        t0 = time.perf_counter()
                        act = choose(env, m)
                        t1 = time.perf_counter()
                        mr = getattr(env, "last_milp_result", None)
                        if mr is not None:
                            total_slots += 1
                            st_k = f"{mr.status}:{mr.message}"
                            slot_statuses[st_k] = slot_statuses.get(st_k, 0) + 1
                            if not np.isnan(mr.mip_gap):
                                gaps.append(float(mr.mip_gap))
                            solve_times.append(float(mr.solve_ms))
                            if mr.failed:
                                failed_slots += 1
                        _, _, done, trunc, info = env.step(act)
                        lp_s += time.perf_counter() - t1
                        dec_s += t1 - t0
                        tot_gbit += info["delivered_gbit"]
                        starts += info["starts"]
                        occ += info["occupied"]
                        not_ready += info["atp_occupancy"]
                        if done or trunc:
                            break
                    rows.append({
                        "delivered_gbit": tot_gbit,
                        "starts": starts,
                        "occupied_unready_fraction": not_ready / max(1, occ),
                        "decision_ms_per_slot": 1000.0 * dec_s / tr.horizon,
                        "lp_ms_per_slot": 1000.0 * lp_s / tr.horizon,
                    })
                else:
                    row, _ = play(tr, m, **env_kw, seed=50000 + i)
                    rows.append(row)
            vals = np.array([r["delivered_gbit"] for r in rows], dtype=float)
            lo, hi = bootstrap_ci(vals, reps=3000)
            tau_res[m] = {
                "mean_gbit": float(vals.mean()),
                "seed_std": 0.0,
                "n_seeds": 1,
                "ci95_low": lo,
                "ci95_high": hi,
                "starts": float(np.mean([r["starts"] for r in rows])),
                "unready": float(np.mean([r["occupied_unready_fraction"] for r in rows])),
                "dec_ms": float(np.mean([r["decision_ms_per_slot"] for r in rows])),
                "lp_ms": float(np.mean([r["lp_ms_per_slot"] for r in rows])),
            }
            if m in ("rolling_milp_w4", "rolling_milp_w6"):
                milp_diag.setdefault(tau_key, {})[m] = {
                    "mean_gbit": float(vals.mean()),
                    "ci95_low": lo,
                    "ci95_high": hi,
                    "starts": float(np.mean([r["starts"] for r in rows])),
                    "unready": float(np.mean([r["occupied_unready_fraction"] for r in rows])),
                    "dec_ms": float(np.mean([r["decision_ms_per_slot"] for r in rows])),
                    "total_slots": total_slots,
                    "failed_slots": failed_slots,
                    "status_counts": slot_statuses,
                    "mean_mip_gap": float(np.mean(gaps)) if gaps else float("nan"),
                    "max_mip_gap": float(np.max(gaps)) if gaps else float("nan"),
                    "p95_solve_ms": float(np.percentile(solve_times, 95)) if solve_times else 0.0,
                }
                print(f"[E06 tau={tau_key}s] {m}: {vals.mean():.1f} [{lo:.1f}, {hi:.1f}] | "
                      f"failed={failed_slots}/{total_slots} | gap_mean={milp_diag[tau_key][m]['mean_mip_gap']:.4f} | "
                      f"dec={tau_res[m]['dec_ms']:.2f}ms | statuses={slot_statuses}", flush=True)

        # Evaluate 20s-trained RL policies across ATP sweep delays (zeroshot in tau)
        for m, mods in [("graph_ppo", graph_models), ("mlp_ppo", mlp_models)]:
            per_seed = []
            for mod in mods:
                sr = [play(tr, "graph_ppo", model=mod, **env_kw, seed=50000 + i)[0] for i, tr in enumerate(traces)]
                per_seed.append(sr)
            per_seed_means = [float(np.mean([r["delivered_gbit"] for r in sr])) for sr in per_seed]
            per_trace_vals = np.array([
                float(np.mean([per_seed[si][ti]["delivered_gbit"] for si in range(len(mods))]))
                for ti in range(len(traces))
            ], dtype=float)
            flat = [r for sr in per_seed for r in sr]
            lo, hi = bootstrap_ci(per_trace_vals, reps=3000)
            tau_res[m] = {
                "mean_gbit": float(per_trace_vals.mean()),
                "seed_std": float(np.std(per_seed_means, ddof=1)),
                "n_seeds": len(mods),
                "ci95_low": lo,
                "ci95_high": hi,
                "starts": float(np.mean([r["starts"] for r in flat])),
                "unready": float(np.mean([r["occupied_unready_fraction"] for r in flat])),
                "dec_ms": float(np.mean([r["decision_ms_per_slot"] for r in flat])),
                "lp_ms": float(np.mean([r["lp_ms_per_slot"] for r in flat])),
            }
        sweep_out[tau_key] = tau_res

    (out_dir / "e06_atp_sweep.json").write_text(json.dumps(sweep_out, indent=2), encoding="utf-8")
    (out_dir / "e06_milp_diagnostics.json").write_text(json.dumps(milp_diag, indent=2), encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--v04", default="results/paper_v04")
    ap.add_argument("--workers", type=int, default=12)
    args = ap.parse_args()

    out = Path(args.out)
    v04 = Path(args.v04)
    py = sys.executable

    # --- Phase 1: Parallel training (12 single-threaded processes) ---
    jobs = []
    for s in SEEDS:
        jobs.append(("E01_mesh", "configs/dynamic_mesh.yaml", s, out / "E01_mesh/no_atp_progress" / f"seed_{s}",
                     ["--no-atp-progress"]))
        jobs.append(("E01_tle", "configs/starlink_tle.yaml", s, out / "E01_tle/no_atp_progress" / f"seed_{s}",
                     ["--no-atp-progress", "--trace-dir", f"{TLE_DIR}/train", "--val-trace-dir", f"{TLE_DIR}/val"]))
        jobs.append(("E04_bc_ppo", "configs/starlink_tle.yaml", s, out / "E04_tle/bc_ppo" / f"seed_{s}",
                     ["--trace-dir", f"{TLE_DIR}/train", "--val-trace-dir", f"{TLE_DIR}/val"]))
        jobs.append(("E04_scratch", "configs/starlink_tle.yaml", s, out / "E04_tle/ppo_scratch" / f"seed_{s}",
                     ["--bc-epochs", "0", "--trace-dir", f"{TLE_DIR}/train", "--val-trace-dir", f"{TLE_DIR}/val"]))
        jobs.append(("E05_mesh", "configs/dynamic_mesh.yaml", s, out / "E05_mesh/joint_ratio" / f"seed_{s}",
                     ["--ratio-mode", "joint"]))

    print(f"Launching {len(jobs)} training jobs with {args.workers} workers...", flush=True)
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futs = [pool.submit(_train_job, py, *j) for j in jobs]
        for fut in as_completed(futs):
            tag, seed, dt = fut.result()
            print(f"[TRAIN DONE] {tag} seed={seed} ({dt:.1f}s)", flush=True)

    # --- Phase 2: Sequential single-threaded evaluation (uncontended timing) ---
    print("Starting sequential single-threaded evaluations...", flush=True)
    for s in SEEDS:
        _eval_ckpt("configs/dynamic_mesh.yaml", out / "E01_mesh/no_atp_progress" / f"seed_{s}/best_model.pt",
                   out / "E01_mesh/no_atp_progress" / f"eval_seed_{s}")
        _eval_ckpt("configs/starlink_tle.yaml", out / "E01_tle/no_atp_progress" / f"seed_{s}/best_model.pt",
                   out / "E01_tle/no_atp_progress" / f"eval_seed_{s}", trace_dir=f"{TLE_DIR}/test")
        for tag, ck in [("bc_only", "bc_only.pt"), ("best_ppo", "best_ppo_model.pt"), ("best_model", "best_model.pt")]:
            _eval_ckpt("configs/starlink_tle.yaml", out / "E04_tle/bc_ppo" / f"seed_{s}" / ck,
                       out / f"E04_tle/{tag}" / f"eval_seed_{s}", trace_dir=f"{TLE_DIR}/test")
        _eval_ckpt("configs/starlink_tle.yaml", out / "E04_tle/ppo_scratch" / f"seed_{s}/best_model.pt",
                   out / "E04_tle/ppo_scratch" / f"eval_seed_{s}", trace_dir=f"{TLE_DIR}/test")
        _eval_ckpt("configs/dynamic_mesh.yaml", out / "E05_mesh/joint_ratio" / f"seed_{s}/best_model.pt",
                   out / "E05_mesh/joint_ratio" / f"eval_seed_{s}")

    # Phase 3: E06 (RH-MILP W=4,6 across delays 30,40,50s + full ATP sweep) & E08 per-trace CSVs for plus_grid, ldm
    _run_e06(out / "E06", v04)
    _eval_baselines_csv("configs/dynamic_mesh.yaml", ["plus_grid", "ldm"], out / "E08/mesh_extra_baselines.csv")
    _eval_baselines_csv("configs/starlink_tle.yaml", ["plus_grid", "ldm"], out / "E08/tle_extra_baselines.csv",
                        trace_dir=f"{TLE_DIR}/test")
    print("ALL P0 TRAINING + SEQUENTIAL EVALS COMPLETE", flush=True)


if __name__ == "__main__":
    main()
