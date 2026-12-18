"""Evaluate peer-reviewed baselines (+Grid, LDM, MRate/exact_mwm) on exact paper_v04 test suites.

Zero RL checkpoints are retrained; merges results into:
- results/paper_v04/dynamic_mesh/aggregated_summary.json
- results/paper_v04/starlink_tle/aggregated_summary.json
- results/paper_v04/sweeps/{atp_sweep,scale_sweep,load_sweep,oracle_s6}.json
"""
from __future__ import annotations
import csv
import json
from pathlib import Path
import numpy as np

from leo_graph_rl.config import load
from leo_graph_rl.evaluate import bootstrap_ci, env_settings, iqm, play
from leo_graph_rl.scenario import Trace, synthetic_trace


METRICS = [
    "delivered_gbit", "average_gbps", "served_demand_ratio", "starts",
    "occupied_unready_fraction", "mean_link_lifetime_slots", "jain_fairness",
    "disconnected_commodity_fraction", "nonmaximal_decision_fraction",
    "decision_ms_per_slot", "lp_ms_per_slot",
]


def _summarize_rows(rows: list[dict], pers_by_trace: dict[str, float]) -> dict:
    out: dict = {"n_seeds": 1, "n_traces": len(rows)}
    for m in METRICS:
        vals = np.array([float(r[m]) for r in rows], dtype=float)
        lo, hi = bootstrap_ci(vals, reps=5000)
        out[m] = {
            "mean": float(np.mean(vals)),
            "seed_std": 0.0,
            "iqm": iqm(vals),
            "ci95_low": lo,
            "ci95_high": hi,
        }
    if pers_by_trace:
        diffs = np.array(
            [float(r["delivered_gbit"]) - pers_by_trace[r["trace"]]
             for r in rows if r["trace"] in pers_by_trace],
            dtype=float,
        )
        lo_p, hi_p = bootstrap_ci(diffs, reps=5000)
        out["vs_persistence"] = {
            "mean_diff_gbit": float(diffs.mean()),
            "ci95_low": lo_p,
            "ci95_high": hi_p,
            "win_rate": float(np.mean(diffs > 1e-9)),
        }
    return out


def _eval_traces(traces: list[Trace], methods: list[str], env_kw: dict, base_seed: int = 50000) -> dict:
    out: dict = {}
    for m in methods:
        rows = []
        for i, tr in enumerate(traces):
            row, _ = play(tr, m, **env_kw, seed=base_seed + i)
            rows.append(row)
        vals = np.array([r["delivered_gbit"] for r in rows], dtype=float)
        lo, hi = bootstrap_ci(vals, reps=3000)
        dec_ms = float(np.mean([r["decision_ms_per_slot"] for r in rows]))
        lp_ms = float(np.mean([r["lp_ms_per_slot"] for r in rows]))
        out[m] = {
            "mean_gbit": float(np.mean(vals)),
            "seed_std": 0.0,
            "n_seeds": 1,
            "ci95_low": lo,
            "ci95_high": hi,
            "starts": float(np.mean([r["starts"] for r in rows])),
            "unready": float(np.mean([r["occupied_unready_fraction"] for r in rows])),
            "dec_ms": dec_ms,
            "lp_ms": lp_ms,
            "total_ms": dec_ms + lp_ms,
            "served_ratio": float(np.mean([r["served_demand_ratio"] for r in rows])),
        }
    return out


def _read_pers_map(csv_path: Path) -> dict[str, float]:
    if not csv_path.exists():
        return {}
    with open(csv_path, newline="", encoding="utf-8") as fh:
        return {
            r["trace"]: float(r["delivered_gbit"])
            for r in csv.DictReader(fh)
            if r["method"] == "persistence"
        }


def eval_suite(root: Path, suite_name: str, cfg_path: str, traces: list[Trace], methods: list[str]):
    cfg = load(cfg_path)
    env_kw = env_settings(cfg["environment"])
    suite_dir = root / suite_name
    pers_map = _read_pers_map(suite_dir / "baselines" / "per_trace.csv")

    agg_path = suite_dir / "aggregated_summary.json"
    summary = json.loads(agg_path.read_text(encoding="utf-8"))

    print(f"\n=== {suite_name} ({len(traces)} traces) ===")
    for m in methods:
        rows = [play(tr, m, **env_kw, seed=50000 + i)[0] for i, tr in enumerate(traces)]
        summary["baselines"][m] = _summarize_rows(rows, pers_map)
        s = summary["baselines"][m]
        print(
            f"  {m:12s}: {s['delivered_gbit']['mean']:8.1f} "
            f"[{s['delivered_gbit']['ci95_low']:.1f}, {s['delivered_gbit']['ci95_high']:.1f}] Gbit | "
            f"starts={s['starts']['mean']:5.1f} | rho={100*s['occupied_unready_fraction']['mean']:4.1f}% | "
            f"Jain={s['jain_fairness']['mean']:.3f} | dec={s['decision_ms_per_slot']['mean']:.2f}ms"
        )
    agg_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")


def main():
    root = Path("results/paper_v04")
    mesh_cfg = load("configs/dynamic_mesh.yaml")
    mesh_env = env_settings(mesh_cfg["environment"])
    mesh_traces = [
        synthetic_trace(seed=mesh_cfg["evaluation"]["seed_start"] + i, **mesh_cfg["scenario"])
        for i in range(mesh_cfg["evaluation"]["num_traces"])
    ]
    eval_suite(root, "dynamic_mesh", "configs/dynamic_mesh.yaml", mesh_traces, ["plus_grid", "ldm"])

    tle_paths = sorted(Path("data/processed/starlink_suite/test").glob("*.npz"))
    tle_traces = [Trace.load(p) for p in tle_paths]
    eval_suite(root, "starlink_tle", "configs/starlink_tle.yaml", tle_traces, ["plus_grid", "ldm"])

    sweeps = root / "sweeps"
    methods = ["plus_grid", "ldm", "exact_mwm"]

    # 3. ATP sweep (10 traces, tau in {0, 10, 20, 30, 50})
    atp_path = sweeps / "atp_sweep.json"
    atp_data = json.loads(atp_path.read_text(encoding="utf-8"))
    print("\n=== sweeps/atp_sweep.json ===")
    for tau_str in sorted(atp_data.keys(), key=lambda k: int(k)):
        scen = {**mesh_cfg["scenario"], "atp_seconds": float(tau_str)}
        traces = [synthetic_trace(seed=50000 + i, **scen) for i in range(10)]
        res = _eval_traces(traces, methods, mesh_env)
        atp_data[tau_str].update(res)
        print("  tau=%2ss: %s" % (tau_str, ", ".join(f"{m}={res[m]['mean_gbit']:.1f}" for m in methods)))
    atp_path.write_text(json.dumps(atp_data, indent=2), encoding="utf-8")

    # 4. Scale sweep (5 traces, S in {16, 32, 64, 128})
    scale_path = sweeps / "scale_sweep.json"
    scale_data = json.loads(scale_path.read_text(encoding="utf-8"))
    print("\n=== sweeps/scale_sweep.json ===")
    for s_str in sorted(scale_data.keys(), key=lambda k: int(k)):
        scen = {**mesh_cfg["scenario"], "num_satellites": int(s_str)}
        traces = [synthetic_trace(seed=50000 + i, **scen) for i in range(5)]
        res = _eval_traces(traces, methods, mesh_env)
        scale_data[s_str].update(res)
        print("  S=%3s: %s" % (s_str, ", ".join(f"{m}={res[m]['mean_gbit']:.1f} ({res[m]['dec_ms']:.2f}ms)" for m in methods)))
    scale_path.write_text(json.dumps(scale_data, indent=2), encoding="utf-8")

    # 5. Load sweep (5 traces, mult in {0.6, 1.0, 1.5})
    load_path = sweeps / "load_sweep.json"
    load_data = json.loads(load_path.read_text(encoding="utf-8"))
    print("\n=== sweeps/load_sweep.json ===")
    for ld_str in sorted(load_data.keys(), key=lambda k: float(k)):
        mult = float(ld_str)
        traces = []
        for i in range(5):
            tr = synthetic_trace(seed=50000 + i, **mesh_cfg["scenario"])
            traces.append(Trace(
                tr.num_satellites, tr.terminal_satellite, tr.edge_terminals,
                tr.visible, tr.capacity_gbps, tr.gateway_gbps * mult,
                tr.demand_gbps * mult, tr.delay_slots, tr.slot_seconds, tr.label,
            ))
        res = _eval_traces(traces, methods, mesh_env)
        load_data[ld_str].update(res)
        print("  load=%sx: %s" % (ld_str, ", ".join(f"{m}={res[m]['mean_gbit']:.1f}" for m in methods)))
    load_path.write_text(json.dumps(load_data, indent=2), encoding="utf-8")

    # 6. Oracle S=6 (10 traces, T=5, atp=10s, extra_chords=False)
    oracle_path = sweeps / "oracle_s6.json"
    oracle_data = json.loads(oracle_path.read_text(encoding="utf-8"))
    oracle_mean = oracle_data["exact_dp_oracle"]["mean_gbit"]
    oracle_traces = [
        synthetic_trace(seed=50000 + i, num_satellites=6, horizon=5,
                        slot_seconds=10.0, atp_seconds=10.0, extra_chords=False, topology="dynamic_mesh")
        for i in range(10)
    ]
    res_o = _eval_traces(oracle_traces, methods, mesh_env)
    print("\n=== sweeps/oracle_s6.json ===")
    for m, st in res_o.items():
        st["pct_of_oracle"] = 100.0 * st["mean_gbit"] / max(oracle_mean, 1e-9)
        oracle_data[m] = st
        print(f"  {m:12s}: {st['mean_gbit']:7.2f} Gbit ({st['pct_of_oracle']:5.1f}% DP) | dec={st['dec_ms']:.3f}ms")
    oracle_path.write_text(json.dumps(oracle_data, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
