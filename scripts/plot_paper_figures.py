"""Generate publication-ready IEEE figures (PNG + PDF, 300 DPI) from paper_v03 outputs."""
from __future__ import annotations
import argparse
import csv
import json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 9.5,
    "axes.titlesize": 10.5,
    "axes.titleweight": "bold",
    "axes.labelsize": 9.5,
    "legend.fontsize": 8.2,
    "xtick.labelsize": 8.5,
    "ytick.labelsize": 8.5,
    "axes.spines.top": False,
    "axes.spines.right": False,
})

COLORS = {
    "graph": "#0F766E",
    "graph_ppo": "#0F766E",
    "mlp": "#2563EB",
    "mlp_ppo": "#2563EB",
    "no_ar": "#DB2777",
    "no_dual": "#D97706",
    "no_atp": "#7C3AED",
    "delay_surrogate": "#DC2626",
    "rolling_milp": "#111827",
    "myopic_milp": "#6B7280",
    "dujo": "#B45309",
    "dual_greedy": "#059669",
    "lookahead_persistence": "#0284C7",
    "persistence": "#4B5563",
    "exact_mwm": "#9CA3AF",
    "greedy": "#CBD5E1",
}


def _save_both(fig, out_dir: Path, stem: str):
    out_dir.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_dir / f"{stem}.png", dpi=300, bbox_inches="tight")
    fig.savefig(out_dir / f"{stem}.pdf", bbox_inches="tight")
    plt.close(fig)
    print(f"Saved {stem}.png and {stem}.pdf")


def plot_learning_curves(mesh_dir: Path, out_dir: Path):
    variants = ["graph", "mlp", "no_ar", "no_dual", "no_atp", "delay_surrogate"]
    labels = {
        "graph": "Graph PPO (Full)",
        "mlp": "MLP PPO",
        "no_ar": "No AR",
        "no_dual": "No Dual",
        "no_atp": "No ATP Obs",
        "delay_surrogate": "Delay Surrogate",
    }
    fig, ax = plt.subplots(figsize=(6.4, 3.8))
    for v in variants:
        vdir = mesh_dir / v
        if not vdir.exists():
            continue
        curves = []
        updates_x = None
        for sdir in sorted(vdir.glob("seed_*")):
            hist = sdir / "history.csv"
            if not hist.exists():
                continue
            with open(hist, newline="", encoding="utf-8") as fh:
                rows = [r for r in csv.DictReader(fh) if r.get("val_delivered_gbit", "") != ""]
            if not rows:
                continue
            updates_x = np.array([int(r["update"]) for r in rows])
            curves.append([float(r["val_delivered_gbit"]) for r in rows])
        if not curves or updates_x is None:
            continue
        arr = np.asarray(curves, dtype=float)
        mean = arr.mean(axis=0)
        se = arr.std(axis=0, ddof=1) / np.sqrt(arr.shape[0]) if arr.shape[0] > 1 else np.zeros_like(mean)
        ci = 1.96 * se
        ax.plot(updates_x, mean, label=labels[v], color=COLORS[v], linewidth=2.0)
        ax.fill_between(updates_x, mean - ci, mean + ci, color=COLORS[v], alpha=0.14)
    ax.set_xlabel("PPO Update")
    ax.set_ylabel("Validation Delivered Data (Gbit)")
    ax.set_title("5-Seed Validation Learning Curves (Dynamic Mesh, 16 Satellites)")
    ax.grid(True, linestyle="--", alpha=0.35)
    ax.legend(loc="lower right", frameon=True)
    _save_both(fig, out_dir, "fig1_learning_curves")


def plot_pareto(mesh_dir: Path, out_dir: Path):
    summary = json.loads((mesh_dir / "aggregated_summary.json").read_text(encoding="utf-8"))
    pts = []
    pretty = {
        "greedy": "Greedy",
        "exact_mwm": "Exact MWM",
        "persistence": "Persistence",
        "lookahead_persistence": "Lookahead Pers.",
        "dual_greedy": "Dual Greedy",
        "dujo": "DuJo",
        "myopic_milp": "Myopic MILP",
        "rolling_milp": "Rolling MILP",
        "clairvoyant_rolling_milp": "Clairvoyant MILP",
    }
    for k, s in summary["baselines"].items():
        pts.append((k, pretty.get(k, k.replace("_", " ").title()), s["decision_ms_per_slot"]["mean"],
                    s["delivered_gbit"]["mean"], s["delivered_gbit"]["ci95_low"], s["delivered_gbit"]["ci95_high"]))
    g = summary["rl_variants"].get("graph")
    if g:
        pts.append(("graph_ppo", "Graph PPO (Ours)", g["decision_ms_per_slot"]["mean"],
                    g["delivered_gbit"]["mean"], g["delivered_gbit"]["ci95_low"], g["delivered_gbit"]["ci95_high"]))

    fig, ax = plt.subplots(figsize=(6.4, 3.9))
    for key, label, ms, gbit, lo, hi in pts:
        marker = "*" if key == "graph_ppo" else ("s" if "milp" in key or key == "dujo" else "o")
        size = 180 if key == "graph_ppo" else 65
        ax.errorbar(ms, gbit, yerr=[[gbit - lo], [hi - gbit]], fmt=marker, markersize=np.sqrt(size),
                    color=COLORS.get(key, "#374151"), ecolor=COLORS.get(key, "#374151"),
                    capsize=3, label=label, zorder=4 if key == "graph_ppo" else 3)
    ax.set_xscale("log")
    ax.set_xlabel("Decision Time per Slot (ms, log scale)")
    ax.set_ylabel("Delivered Data (Gbit / episode)")
    ax.set_title("Throughput vs. Decision Latency Pareto Trade-off (Dynamic Mesh)")
    ax.grid(True, which="both", linestyle="--", alpha=0.32)
    ax.legend(loc="lower right", ncol=2, frameon=True, fontsize=7.8)
    _save_both(fig, out_dir, "fig2_pareto_throughput_latency")


def plot_atp_sweep(sweeps_dir: Path, out_dir: Path):
    p = sweeps_dir / "atp_sweep.json"
    if not p.exists():
        return
    data = json.loads(p.read_text(encoding="utf-8"))
    taus = sorted([int(k) for k in data.keys()])
    methods = [("rolling_milp", "Rolling MILP"), ("graph_ppo", "Graph PPO (Ours)"),
               ("mlp_ppo", "MLP PPO"), ("dual_greedy", "Dual Greedy"),
               ("lookahead_persistence", "Lookahead Pers."),
               ("persistence", "Persistence"), ("myopic_milp", "Myopic MILP"), ("dujo", "DuJo")]
    fig, ax = plt.subplots(figsize=(6.4, 3.8))
    for m, label in methods:
        if m not in data[str(taus[0])]:
            continue
        ys = [data[str(t)][m]["mean_gbit"] for t in taus]
        lo = [data[str(t)][m]["mean_gbit"] - data[str(t)][m]["ci95_low"] for t in taus]
        hi = [data[str(t)][m]["ci95_high"] - data[str(t)][m]["mean_gbit"] for t in taus]
        ls = "--" if m == "rolling_milp" else "-"
        lw = 2.3 if m == "graph_ppo" else 1.6
        ax.errorbar(taus, ys, yerr=[lo, hi], marker="o", linestyle=ls, linewidth=lw,
                    capsize=2.5, color=COLORS.get(m, "#374151"), label=label)
    ax.set_xlabel(r"ATP Acquisition Time $\tau_{\mathrm{ATP}}$ (s)")
    ax.set_ylabel("Delivered Data (Gbit / episode)")
    ax.set_title("Sensitivity to Physical ATP Acquisition Delay")
    ax.set_xticks(taus)
    ax.grid(True, linestyle="--", alpha=0.35)
    ax.legend(loc="upper right", ncol=2, frameon=True, fontsize=7.8)
    _save_both(fig, out_dir, "fig3_atp_delay_sweep")


def plot_scale_sweep(sweeps_dir: Path, out_dir: Path):
    p = sweeps_dir / "scale_sweep.json"
    if not p.exists():
        return
    data = json.loads(p.read_text(encoding="utf-8"))
    sizes = sorted([int(k) for k in data.keys()])
    methods = [("graph_ppo", "Graph PPO (16-sat Zero-Shot)"), ("mlp_ppo", "MLP PPO (Zero-Shot)"),
               ("dual_greedy", "Dual Greedy"), ("lookahead_persistence", "Lookahead Pers."),
               ("persistence", "Persistence"), ("greedy", "Greedy"),
               ("rolling_milp", "Rolling MILP (<=32)"), ("dujo", "DuJo (<=32)")]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 3.8))
    for m, label in methods:
        xs = [s for s in sizes if m in data[str(s)]]
        if not xs:
            continue
        ys = [data[str(s)][m]["mean_gbit"] for s in xs]
        ms = [data[str(s)][m]["dec_ms"] for s in xs]
        lw = 2.3 if m == "graph_ppo" else 1.5
        ls = "--" if m in ("rolling_milp", "dujo") else "-"
        ax1.plot(xs, ys, marker="o", linewidth=lw, linestyle=ls, color=COLORS.get(m, "#374151"), label=label)
        ax2.plot(xs, ms, marker="s", linewidth=lw, linestyle=ls, color=COLORS.get(m, "#374151"), label=label)
    ax1.set_xticks(sizes); ax1.set_xlabel("Number of Satellites"); ax1.set_ylabel("Delivered Data (Gbit)")
    ax1.set_title("Zero-Shot Generalization (16 -> 128 Satellites)")
    ax1.grid(True, linestyle="--", alpha=0.35)
    ax2.set_xticks(sizes); ax2.set_yscale("log"); ax2.set_xlabel("Number of Satellites")
    ax2.set_ylabel("Decision Time (ms/slot, log)")
    ax2.set_title("Inference Latency Scaling")
    ax2.grid(True, which="both", linestyle="--", alpha=0.35)
    handles, lbls = ax1.get_legend_handles_labels()
    fig.legend(handles, lbls, loc="lower center", ncol=4, frameon=True, fontsize=8.0,
               bbox_to_anchor=(0.5, -0.02))
    fig.tight_layout(rect=(0.0, 0.12, 1.0, 1.0))
    _save_both(fig, out_dir, "fig4_constellation_scaling")


def plot_starlink(tle_dir: Path, out_dir: Path):
    p = tle_dir / "aggregated_summary.json"
    if not p.exists():
        return
    summary = json.loads(p.read_text(encoding="utf-8"))
    order = [
        ("greedy", "Greedy", summary["baselines"].get("greedy")),
        ("persistence", "Persistence", summary["baselines"].get("persistence")),
        ("lookahead_persistence", "Lookahead Pers.", summary["baselines"].get("lookahead_persistence")),
        ("dual_greedy", "Dual Greedy", summary["baselines"].get("dual_greedy")),
        ("dujo", "DuJo", summary["baselines"].get("dujo")),
        ("myopic_milp", "Myopic MILP", summary["baselines"].get("myopic_milp")),
        ("mlp", "MLP PPO", summary["rl_variants"].get("mlp")),
        ("no_dual", "Graph (No Dual)", summary["rl_variants"].get("no_dual")),
        ("graph", "Graph PPO (Ours)", summary["rl_variants"].get("graph")),
        ("rolling_milp", "Rolling MILP", summary["baselines"].get("rolling_milp")),
    ]
    items = [(k, lbl, d) for k, lbl, d in order if d is not None]
    fig, ax = plt.subplots(figsize=(7.6, 3.8))
    xs = np.arange(len(items))
    vals = [d["delivered_gbit"]["mean"] for _, _, d in items]
    lo = [d["delivered_gbit"]["mean"] - d["delivered_gbit"]["ci95_low"] for _, _, d in items]
    hi = [d["delivered_gbit"]["ci95_high"] - d["delivered_gbit"]["mean"] for _, _, d in items]
    cols = [COLORS.get(k, "#4B5563") for k, _, _ in items]
    ax.bar(xs, vals, yerr=[lo, hi], color=cols, capsize=3, edgecolor="#111827", linewidth=0.7)
    ax.set_xticks(xs)
    ax.set_xticklabels([lbl for _, lbl, _ in items], rotation=22, ha="right")
    ax.set_ylabel("Delivered Data (Gbit / 10-min window)")
    ax.set_title("Starlink 24-Satellite 2-Plane FSO Suite (n=10 Held-out Windows)")
    ax.grid(axis="y", linestyle="--", alpha=0.35)
    _save_both(fig, out_dir, "fig5_starlink_tle")


def plot_latency_breakdown(sweeps_dir: Path, out_dir: Path):
    p = sweeps_dir / "scale_sweep.json"
    if not p.exists():
        return
    data = json.loads(p.read_text(encoding="utf-8"))
    sizes = sorted([int(k) for k in data.keys()])
    fig, ax = plt.subplots(figsize=(6.4, 3.6))
    xs = np.arange(len(sizes))
    w = 0.28
    g_dec = [data[str(s)]["graph_ppo"]["dec_ms"] for s in sizes]
    g_lp = [data[str(s)]["graph_ppo"]["lp_ms"] for s in sizes]
    m_dec = [data[str(s)]["mlp_ppo"]["dec_ms"] for s in sizes]
    m_lp = [data[str(s)]["mlp_ppo"]["lp_ms"] for s in sizes]
    ax.bar(xs - w / 2, g_dec, width=w, color="#0F766E", label="Graph PPO Inference")
    ax.bar(xs - w / 2, g_lp, width=w, bottom=g_dec, color="#5EEAD4", label="Routing LP (Graph)")
    ax.bar(xs + w / 2, m_dec, width=w, color="#2563EB", label="MLP PPO Inference")
    ax.bar(xs + w / 2, m_lp, width=w, bottom=m_dec, color="#93C5FD", label="Routing LP (MLP)")
    ax.set_xticks(xs)
    ax.set_xticklabels([f"S={s}" for s in sizes])
    ax.set_ylabel("Per-Slot Wall Time (ms)")
    ax.set_title("Decision Inference vs. Routing LP Breakdown (S=16..128)")
    ax.grid(axis="y", linestyle="--", alpha=0.35)
    ax.legend(loc="upper left", ncol=2, frameon=True, fontsize=7.8)
    _save_both(fig, out_dir, "fig6_latency_breakdown")


def plot_oracle_gap(sweeps_dir: Path, out_dir: Path):
    p = sweeps_dir / "oracle_s6.json"
    if not p.exists():
        return
    data = json.loads(p.read_text(encoding="utf-8"))
    order = [
        ("greedy", "Greedy"),
        ("persistence", "Persistence"),
        ("lookahead_persistence", "Lookahead Pers."),
        ("dual_greedy", "Dual Greedy"),
        ("dujo", "DuJo"),
        ("myopic_milp", "Myopic MILP"),
        ("mlp_ppo", "MLP PPO"),
        ("graph_ppo", "Graph PPO (Ours)"),
        ("rolling_milp", "Rolling MILP"),
        ("exact_dp_oracle", "Exact DP Oracle (UB)"),
    ]
    items = [(k, lbl, data[k]) for k, lbl in order if k in data]
    fig, ax = plt.subplots(figsize=(6.4, 3.8))
    ys = np.arange(len(items))
    pcts = [d["pct_of_oracle"] for _, _, d in items]
    cols = [COLORS.get(k, "#111827") for k, _, _ in items]
    bars = ax.barh(ys, pcts, color=cols, edgecolor="#111827", linewidth=0.6)
    ax.set_yticks(ys)
    ax.set_yticklabels([lbl for _, lbl, _ in items])
    ax.set_xlabel("% of Clairvoyant Exact DP Oracle Throughput")
    ax.set_title("Optimality Gap on Exact-Solvable S=6 Dynamic Mesh (T=5)")
    ax.set_xlim(0, 112)
    ax.grid(axis="x", linestyle="--", alpha=0.35)
    for bar, val in zip(bars, pcts):
        ax.text(val + 1.0, bar.get_y() + bar.get_height() / 2, f"{val:.1f}%", va="center", fontsize=8.0)
    _save_both(fig, out_dir, "fig7_oracle_gap")


def main():
    p = argparse.ArgumentParser(description="Generate IEEE paper figures")
    p.add_argument("--root", default="results/paper_v04")
    p.add_argument("--out", default="results/paper_v04/figures")
    args = p.parse_args()
    root = Path(args.root); out = Path(args.out)
    if (root / "dynamic_mesh").exists():
        plot_learning_curves(root / "dynamic_mesh", out)
        if (root / "dynamic_mesh" / "aggregated_summary.json").exists():
            plot_pareto(root / "dynamic_mesh", out)
    if (root / "sweeps").exists():
        plot_atp_sweep(root / "sweeps", out)
        plot_scale_sweep(root / "sweeps", out)
        plot_latency_breakdown(root / "sweeps", out)
        plot_oracle_gap(root / "sweeps", out)
    if (root / "starlink_tle").exists():
        plot_starlink(root / "starlink_tle", out)


if __name__ == "__main__":
    main()
