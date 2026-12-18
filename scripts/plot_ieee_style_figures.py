"""Generate publication-ready IEEE-style figures (PDF + 600 DPI PNG) from results/paper_v04.

Strictly compares ONLY against peer-reviewed journal/conference baselines
(zero arXiv preprints), uses color-only encoding (no hatching), and uses
horizontal bar charts for all categorical comparisons.
"""
from __future__ import annotations
import argparse
import csv
import json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import AutoMinorLocator

plt.rcParams.update({
    "font.family": "serif",
    "font.serif": ["Liberation Serif", "Nimbus Roman", "DejaVu Serif"],
    "mathtext.fontset": "stix",
    "pdf.fonttype": 42,
    "ps.fonttype": 42,
    "font.size": 10.5,
    "axes.labelsize": 11.0,
    "axes.titlesize": 11.0,
    "xtick.labelsize": 9.5,
    "ytick.labelsize": 9.5,
    "legend.fontsize": 8.5,
    "axes.spines.top": True,
    "axes.spines.right": True,
    "axes.linewidth": 0.9,
    "axes.axisbelow": True,
    "xtick.direction": "in",
    "ytick.direction": "in",
    "xtick.top": True,
    "ytick.right": True,
    "xtick.major.size": 3.8,
    "ytick.major.size": 3.8,
    "xtick.minor.size": 2.0,
    "ytick.minor.size": 2.0,
    "xtick.major.width": 0.8,
    "ytick.major.width": 0.8,
    "grid.color": "#C8C8C8",
    "grid.linestyle": "--",
    "grid.linewidth": 0.5,
    "grid.alpha": 0.75,
})

# Colorblind-friendly palette (Okabe-Ito + IEEE high-contrast tones), color-only (no hatching)
STYLE = {
    "graph":                    {"color": "#C0392B", "ls": "-",  "marker": "*", "ms": 7.8, "lw": 2.1},
    "graph_ppo":                {"color": "#C0392B", "ls": "-",  "marker": "*", "ms": 7.8, "lw": 2.1},
    "rolling_milp":             {"color": "#1F2937", "ls": "--", "marker": "s", "ms": 4.8, "lw": 1.6},
    "rolling_milp_w4":          {"color": "#1F2937", "ls": "--", "marker": "s", "ms": 4.8, "lw": 1.6},
    "rolling_milp_w6":          {"color": "#4B5563", "ls": "-.", "marker": "v", "ms": 5.0, "lw": 1.6},
    "clairvoyant_rolling_milp": {"color": "#6B7280", "ls": ":",  "marker": "D", "ms": 4.5, "lw": 1.4},
    "mlp":                      {"color": "#0072B2", "ls": "-",  "marker": "^", "ms": 5.0, "lw": 1.6},
    "mlp_ppo":                  {"color": "#0072B2", "ls": "-",  "marker": "^", "ms": 5.0, "lw": 1.6},
    "plus_grid":                {"color": "#D55E00", "ls": "-.", "marker": "P", "ms": 5.2, "lw": 1.6},
    "lookahead_persistence":    {"color": "#009E73", "ls": "-.", "marker": "D", "ms": 4.5, "lw": 1.5},
    "dual_greedy":              {"color": "#56B4E9", "ls": "-",  "marker": "v", "ms": 4.8, "lw": 1.5},
    "ldm":                      {"color": "#CC79A7", "ls": "--", "marker": "o", "ms": 4.8, "lw": 1.5},
    "myopic_milp":              {"color": "#7E2F8E", "ls": "--", "marker": "X", "ms": 5.0, "lw": 1.5},
    "persistence":              {"color": "#64748B", "ls": ":",  "marker": "p", "ms": 4.8, "lw": 1.4},
    "exact_mwm":                {"color": "#E69F00", "ls": ":",  "marker": "h", "ms": 4.8, "lw": 1.4},
    "greedy":                   {"color": "#94A3B8", "ls": ":",  "marker": "d", "ms": 4.4, "lw": 1.3},
    "no_ar":                    {"color": "#C2185B", "ls": "--", "marker": "s", "ms": 4.5, "lw": 1.5},
    "no_dual":                  {"color": "#E67E22", "ls": "-.", "marker": "D", "ms": 4.5, "lw": 1.5},
    "no_atp":                   {"color": "#7E2F8E", "ls": ":",  "marker": "v", "ms": 4.8, "lw": 1.5},
    "delay_surrogate":          {"color": "#2E8B57", "ls": "--", "marker": "P", "ms": 4.6, "lw": 1.5},
    "exact_dp_oracle":          {"color": "#111827", "ls": "-",  "marker": "s", "ms": 5.0, "lw": 1.6},
}


def _ieee_legend(ax_or_fig, **kwargs):
    defaults = dict(
        frameon=True,
        facecolor="white",
        edgecolor="black",
        fancybox=False,
        framealpha=1.0,
        borderpad=0.35,
        handlelength=1.8,
        handletextpad=0.45,
        columnspacing=0.85,
    )
    defaults.update(kwargs)
    leg = ax_or_fig.legend(**defaults)
    leg.get_frame().set_linewidth(0.7)
    return leg


def _setup_grid_ticks(ax, minor_x: bool = True, minor_y: bool = True):
    ax.grid(True)
    if minor_x:
        ax.xaxis.set_minor_locator(AutoMinorLocator(2))
    if minor_y:
        ax.yaxis.set_minor_locator(AutoMinorLocator(2))


def _save_both(fig, out_dir: Path, stem: str):
    out_dir.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_dir / f"{stem}.png", dpi=600, bbox_inches="tight", pad_inches=0.04)
    fig.savefig(out_dir / f"{stem}.pdf", bbox_inches="tight", pad_inches=0.04)
    plt.close(fig)
    print(f"Saved {stem}.png (600 DPI) and {stem}.pdf")


def plot_fig0_main_mesh(mesh_dir: Path, out_dir: Path):
    summary = json.loads((mesh_dir / "aggregated_summary.json").read_text(encoding="utf-8"))
    order = [
        ("exact_mwm",             "MRate (TCOM'25)",           summary["baselines"].get("exact_mwm")),
        ("greedy",                "Greedy",                    summary["baselines"].get("greedy")),
        ("ldm",                   "LDM (TWC'21)",              summary["baselines"].get("ldm")),
        ("persistence",           "Persistence",               summary["baselines"].get("persistence")),
        ("myopic_milp",           "Myopic MILP",               summary["baselines"].get("myopic_milp")),
        ("dual_greedy",           "Dual-Greedy",               summary["baselines"].get("dual_greedy")),
        ("lookahead_persistence", "ATP-Lookahead (TAES'24)",   summary["baselines"].get("lookahead_persistence")),
        ("plus_grid",             "+Grid (CoNEXT'19)",         summary["baselines"].get("plus_grid")),
        ("mlp",                   "MLP PPO",                   summary["rl_variants"].get("mlp")),
        ("graph",                 "Graph PPO (Ours)",          summary["rl_variants"].get("graph")),
        ("rolling_milp",          "RH-MILP ($W=4$)",           summary["baselines"].get("rolling_milp")),
    ]
    items = [(k, lbl, d) for k, lbl, d in order if d is not None]
    fig, ax = plt.subplots(figsize=(5.6, 3.6))
    ys = np.arange(len(items))
    vals = [d["delivered_gbit"]["mean"] for _, _, d in items]
    lo = [d["delivered_gbit"]["mean"] - d["delivered_gbit"]["ci95_low"] for _, _, d in items]
    hi = [d["delivered_gbit"]["ci95_high"] - d["delivered_gbit"]["mean"] for _, _, d in items]
    for idx, (k, _, d) in enumerate(items):
        st = STYLE[k]
        ax.barh(
            ys[idx], vals[idx], height=0.66,
            xerr=[[lo[idx]], [hi[idx]]],
            color=st["color"], edgecolor="black",
            linewidth=0.75 if k != "graph" else 1.35, capsize=2.2,
            error_kw={"elinewidth": 0.85, "ecolor": "black"},
        )
        hi_end = d["delivered_gbit"]["ci95_high"]
        ax.text(
            hi_end + 180, ys[idx], f"{vals[idx]:.0f}",
            va="center", ha="left", fontsize=7.6,
            fontweight="bold" if k == "graph" else "normal",
        )
    ax.set_yticks(ys)
    ax.set_yticklabels([lbl for _, lbl, _ in items], fontsize=8.0)
    ax.set_xlabel("Total Delivered Volume (Gbit / episode)")
    ax.set_xlim(0, 13400)
    ax.grid(axis="x")
    ax.xaxis.set_minor_locator(AutoMinorLocator(2))
    _save_both(fig, out_dir, "fig0_main_mesh_comparison")


def plot_fig1_learning_curves(mesh_dir: Path, out_dir: Path):
    variants = ["graph", "mlp", "no_ar", "no_dual", "no_atp", "delay_surrogate"]
    labels = {
        "graph": "Graph PPO (Full)",
        "mlp": "MLP PPO",
        "no_ar": "Graph PPO (No AR)",
        "no_dual": "Graph PPO (No Dual)",
        "no_atp": "Graph PPO (No ATP Obs)",
        "delay_surrogate": "Delay Surrogate",
    }
    fig, ax = plt.subplots(figsize=(4.8, 3.15))
    for v in variants:
        vdir = mesh_dir / v
        if not vdir.exists():
            continue
        curves, updates_x = [], None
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
        st = STYLE[v]
        ax.plot(
            updates_x, mean,
            label=labels[v], color=st["color"], linestyle=st["ls"],
            marker=st["marker"], markersize=st["ms"] * 0.85, markevery=2,
            linewidth=st["lw"], zorder=4 if v == "graph" else 3,
        )
        ax.fill_between(updates_x, mean - ci, mean + ci, color=st["color"], alpha=0.13, linewidth=0)
    ax.set_xlabel("PPO Update Step")
    ax.set_ylabel("Validation Delivered Volume (Gbit)")
    ax.set_ylim(3800, 11400)
    _setup_grid_ticks(ax)
    _ieee_legend(ax, loc="lower right", ncol=2, fontsize=7.0)
    _save_both(fig, out_dir, "fig1_learning_curves")


def plot_fig2_pareto(mesh_dir: Path, out_dir: Path):
    summary = json.loads((mesh_dir / "aggregated_summary.json").read_text(encoding="utf-8"))
    order = [
        ("exact_mwm",             "MRate",              summary["baselines"].get("exact_mwm")),
        ("persistence",           "Persistence",        summary["baselines"].get("persistence")),
        ("plus_grid",             "+Grid",              summary["baselines"].get("plus_grid")),
        ("lookahead_persistence", "ATP-Lookahead",      summary["baselines"].get("lookahead_persistence")),
        ("dual_greedy",           "Dual-Greedy",        summary["baselines"].get("dual_greedy")),
        ("ldm",                   "LDM",                summary["baselines"].get("ldm")),
        ("mlp_ppo",               "Local-MLP PPO",      summary["rl_variants"].get("mlp")),
        ("graph_ppo",             "Graph PPO (Ours)",   summary["rl_variants"].get("graph")),
        ("myopic_milp",           "Myopic MILP",        summary["baselines"].get("myopic_milp")),
        ("rolling_milp",          "RH-MILP ($W=4$)",    summary["baselines"].get("rolling_milp")),
    ]
    pts = [
        (k, lbl, s["decision_ms_per_slot"]["mean"],
         s["delivered_gbit"]["mean"], s["delivered_gbit"]["ci95_low"], s["delivered_gbit"]["ci95_high"])
        for k, lbl, s in order if s is not None
    ]

    fig, ax = plt.subplots(figsize=(5.3, 3.65))
    pareto_cand = sorted(pts, key=lambda t: t[2])
    frontier = []
    best_y = -1e18
    for _, _, ms, y, _, _ in pareto_cand:
        if y > best_y:
            frontier.append((ms, y))
            best_y = y
    if len(frontier) >= 2:
        ax.plot([p[0] for p in frontier], [p[1] for p in frontier],
                color="#7F8C8D", linestyle=":", linewidth=1.2, zorder=1, label="_nolegend_")

    for key, label, ms, gbit, lo, hi in pts:
        st = STYLE[key]
        msize = 10.5 if key == "graph_ppo" else 6.4
        ax.errorbar(
            ms, gbit, yerr=[[gbit - lo], [hi - gbit]],
            fmt=st["marker"], markersize=msize, color=st["color"],
            ecolor=st["color"], elinewidth=1.1, capsize=2.5,
            markeredgecolor="black" if key == "graph_ppo" else st["color"],
            markeredgewidth=0.65 if key == "graph_ppo" else 0.85,
            label=label, zorder=5 if key == "graph_ppo" else 3,
        )

    ax.set_xscale("log")
    ax.set_xlim(0.022, 460.0)
    ax.set_ylim(1800, 12900)
    ax.set_xlabel("Decision Time per Slot (ms, log scale)")
    ax.set_ylabel("Total Delivered Volume (Gbit / episode)")
    ax.grid(True, which="both")
    ax.yaxis.set_minor_locator(AutoMinorLocator(2))
    _ieee_legend(ax, loc="lower right", ncol=2, fontsize=8.2)
    _save_both(fig, out_dir, "fig2_pareto_throughput_latency")


def plot_fig3_atp_sweep(sweeps_dir: Path, out_dir: Path, atp_json: Path | None = None):
    data = json.loads((atp_json or (sweeps_dir / "atp_sweep.json")).read_text(encoding="utf-8"))
    taus = sorted(int(k) for k in data.keys())
    methods = [
        ("rolling_milp_w4",       r"RH-MILP ($W=4$)"),
        ("rolling_milp_w6",       r"RH-MILP ($W=6$)"),
        ("rolling_milp",          r"RH-MILP ($W=4$)"),
        ("graph_ppo",             "Graph PPO"),
        ("mlp_ppo",               "Local MLP"),
        ("plus_grid",             "Grid"),
        ("lookahead_persistence", "ATP lookahead"),
        ("ldm",                   "Duration"),
        ("exact_mwm",             "MRate"),
    ]
    seen_labels = set()
    fig, ax = plt.subplots(figsize=(5.6, 3.10))
    for m, label in methods:
        if m not in data[str(taus[0])] or label in seen_labels:
            continue
        seen_labels.add(label)
        ys = [data[str(t)][m]["mean_gbit"] for t in taus]
        lo = [data[str(t)][m]["mean_gbit"] - data[str(t)][m]["ci95_low"] for t in taus]
        hi = [data[str(t)][m]["ci95_high"] - data[str(t)][m]["mean_gbit"] for t in taus]
        st = STYLE[m]
        ax.errorbar(
            taus, ys, yerr=[lo, hi],
            color=st["color"], linestyle=st["ls"], marker=st["marker"],
            markersize=st["ms"], linewidth=st["lw"], capsize=2.2, elinewidth=0.95,
            label=label, zorder=5 if m == "graph_ppo" else 3,
        )
    ax.axvline(30, color="#6B7280", linestyle=":", linewidth=1.2, zorder=1)
    ax.text(30.9, 12700, r"Max full lock ($W=4$)" + "\n" + r"$d \leq W-1 = 3$ ($30\mathrm{s}$)",
            fontsize=8.2, color="#374151")
    ax.set_xlabel(r"Activation Warm-Up Delay $\tau$ (s)")
    ax.set_ylabel("Total Delivered Volume (Gbit / episode)")
    ax.set_xticks(taus)
    ax.set_ylim(0, 22400)
    _setup_grid_ticks(ax, minor_x=False, minor_y=True)
    _ieee_legend(ax, loc="upper right", ncol=2, fontsize=8.0)
    _save_both(fig, out_dir, "fig3_atp_delay_sweep")


def plot_fig4_scaling(sweeps_dir: Path, out_dir: Path):
    data = json.loads((sweeps_dir / "scale_sweep.json").read_text(encoding="utf-8"))
    sizes = sorted(int(k) for k in data.keys())
    methods = [
        ("graph_ppo",             "Graph PPO"),
        ("mlp_ppo",               "Local MLP"),
        ("plus_grid",             "Grid"),
        ("lookahead_persistence", "ATP lookahead"),
        ("ldm",                   "Duration"),
        ("persistence",           "Persistence"),
        ("exact_mwm",             "MRate"),
        ("rolling_milp",          r"RH-MILP ($S\leq 32$)"),
    ]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.6, 2.90))
    for m, label in methods:
        xs = [s for s in sizes if m in data[str(s)]]
        if not xs:
            continue
        ys = [data[str(s)][m]["mean_gbit"] for s in xs]
        ms = [data[str(s)][m]["dec_ms"] for s in xs]
        st = STYLE[m]
        ax1.plot(xs, ys, color=st["color"], linestyle=st["ls"], marker=st["marker"],
                 markersize=st["ms"], linewidth=st["lw"], label=label, zorder=5 if m == "graph_ppo" else 3)
        ax2.plot(xs, ms, color=st["color"], linestyle=st["ls"], marker=st["marker"],
                 markersize=st["ms"], linewidth=st["lw"], zorder=5 if m == "graph_ppo" else 3)

    ax1.set_xticks(sizes)
    ax1.set_xlabel("Cluster Size $S$\n(a) Zero-Shot Generalization ($S=16 \\to 128$)")
    ax1.set_ylabel("Total Delivered Volume (Gbit)")
    ax1.set_ylim(2400, 12600)
    _setup_grid_ticks(ax1, minor_x=False, minor_y=True)

    ax2.set_xticks(sizes)
    ax2.set_yscale("log")
    ax2.set_xlabel("Cluster Size $S$\n(b) Decision Latency Scaling")
    ax2.set_ylabel("Decision Time per Slot (ms, log)")
    ax2.set_ylim(0.03, 700)
    ax2.grid(True, which="both")

    handles, lbls = ax1.get_legend_handles_labels()
    _ieee_legend(fig, handles=handles, labels=lbls, loc="upper center", ncol=4,
                 fontsize=8.6, bbox_to_anchor=(0.5, 1.04))
    fig.tight_layout(rect=(0.0, 0.0, 1.0, 0.86), w_pad=1.6)
    _save_both(fig, out_dir, "fig4_constellation_scaling")


def plot_fig5_starlink_tle(tle_dir: Path, out_dir: Path):
    summary = json.loads((tle_dir / "aggregated_summary.json").read_text(encoding="utf-8"))
    order = [
        ("plus_grid",             "+Grid (CoNEXT'19)",       summary["baselines"].get("plus_grid")),
        ("ldm",                   "LDM (TWC'21)",            summary["baselines"].get("ldm")),
        ("no_dual",               "Graph (No Dual)",         summary["rl_variants"].get("no_dual")),
        ("persistence",           "Persistence",             summary["baselines"].get("persistence")),
        ("lookahead_persistence", "ATP-Lookahead (TAES'24)", summary["baselines"].get("lookahead_persistence")),
        ("exact_mwm",             "MRate (TCOM'25)",         summary["baselines"].get("exact_mwm")),
        ("graph",                 "Graph PPO (Ours)",        summary["rl_variants"].get("graph")),
        ("mlp",                   "MLP PPO",                 summary["rl_variants"].get("mlp")),
        ("myopic_milp",           "Myopic MILP",             summary["baselines"].get("myopic_milp")),
        ("rolling_milp",          "RH-MILP ($W=4$)",         summary["baselines"].get("rolling_milp")),
    ]
    items = [(k, lbl, d) for k, lbl, d in order if d is not None]
    fig, ax = plt.subplots(figsize=(5.6, 3.45))
    ys = np.arange(len(items))
    vals = [d["delivered_gbit"]["mean"] for _, _, d in items]
    lo = [d["delivered_gbit"]["mean"] - d["delivered_gbit"]["ci95_low"] for _, _, d in items]
    hi = [d["delivered_gbit"]["ci95_high"] - d["delivered_gbit"]["mean"] for _, _, d in items]
    for idx, (k, _, d) in enumerate(items):
        st = STYLE[k]
        ax.barh(
            ys[idx], vals[idx], height=0.66,
            xerr=[[lo[idx]], [hi[idx]]],
            color=st["color"], edgecolor="black",
            linewidth=0.75 if k != "graph" else 1.35, capsize=2.2,
            error_kw={"elinewidth": 0.85, "ecolor": "black"},
        )
        hi_end = d["delivered_gbit"]["ci95_high"]
        ax.text(
            hi_end + 65, ys[idx], f"{vals[idx]:.0f}",
            va="center", ha="left", fontsize=7.6,
            fontweight="bold" if k == "graph" else "normal",
        )
    ax.set_yticks(ys)
    ax.set_yticklabels([lbl for _, lbl, _ in items], fontsize=8.0)
    ax.set_xlabel("Delivered Volume (Gbit / window)")
    ax.set_xlim(0, 4050)
    ax.grid(axis="x")
    ax.xaxis.set_minor_locator(AutoMinorLocator(2))
    _save_both(fig, out_dir, "fig5_starlink_tle")


def plot_fig6_latency_breakdown(sweeps_dir: Path, out_dir: Path):
    data = json.loads((sweeps_dir / "scale_sweep.json").read_text(encoding="utf-8"))
    sizes = sorted(int(k) for k in data.keys())
    fig, ax = plt.subplots(figsize=(5.1, 3.05))
    ys = np.arange(len(sizes))
    h = 0.34
    g_dec = np.array([data[str(s)]["graph_ppo"]["dec_ms"] for s in sizes])
    g_lp = np.array([data[str(s)]["graph_ppo"]["lp_ms"] for s in sizes])
    m_dec = np.array([data[str(s)]["mlp_ppo"]["dec_ms"] for s in sizes])
    m_lp = np.array([data[str(s)]["mlp_ppo"]["lp_ms"] for s in sizes])

    ax.barh(ys + h / 2, g_dec, height=h, color="#C0392B", edgecolor="black", linewidth=0.75,
            label="Graph PPO Decision")
    ax.barh(ys + h / 2, g_lp, height=h, left=g_dec, color="#F1948A",
            edgecolor="black", linewidth=0.75, label="Routing LP (Graph)")
    ax.barh(ys - h / 2, m_dec, height=h, color="#0072B2", edgecolor="black", linewidth=0.75,
            label="MLP PPO Decision")
    ax.barh(ys - h / 2, m_lp, height=h, left=m_dec, color="#85C1E9",
            edgecolor="black", linewidth=0.75, label="Routing LP (MLP)")

    for i in range(len(sizes)):
        ax.text(g_dec[i] + g_lp[i] + 0.35, ys[i] + h / 2, f"{g_dec[i]+g_lp[i]:.1f} ms",
                ha="left", va="center", fontsize=7.2)
        ax.text(m_dec[i] + m_lp[i] + 0.35, ys[i] - h / 2, f"{m_dec[i]+m_lp[i]:.1f} ms",
                ha="left", va="center", fontsize=7.2)

    ax.set_yticks(ys)
    ax.set_yticklabels([f"$S={s}$" for s in sizes])
    ax.set_ylabel("Cluster Graph Size $S$")
    ax.set_xlabel("Per-Slot Wall Time (ms)")
    ax.set_xlim(0, 25.5)
    ax.grid(axis="x")
    ax.xaxis.set_minor_locator(AutoMinorLocator(2))
    _ieee_legend(ax, loc="lower right", ncol=1, fontsize=7.2)
    _save_both(fig, out_dir, "fig6_latency_breakdown")


def plot_fig7_oracle_gap(sweeps_dir: Path, out_dir: Path):
    data = json.loads((sweeps_dir / "oracle_s6.json").read_text(encoding="utf-8"))
    order = [
        ("greedy",                "Greedy"),
        ("persistence",           "Persistence"),
        ("dual_greedy",           "Dual-Greedy"),
        ("exact_mwm",             "MRate (TCOM'25)"),
        ("lookahead_persistence", "ATP-Lookahead (TAES'24)"),
        ("ldm",                   "LDM (TWC'21)"),
        ("myopic_milp",           "Myopic MILP"),
        ("graph_ppo",             "Graph PPO (Ours)"),
        ("plus_grid",             "+Grid (CoNEXT'19)"),
        ("mlp_ppo",               "MLP PPO"),
        ("rolling_milp",          "RH-MILP ($W=4$)"),
        ("exact_dp_oracle",       "Exact DP Oracle"),
    ]
    items = [(k, lbl, data[k]) for k, lbl in order if k in data]
    fig, ax = plt.subplots(figsize=(5.3, 3.55))
    ys = np.arange(len(items))
    for i, (k, _, d) in enumerate(items):
        st = STYLE[k]
        ax.barh(ys[i], d["pct_of_oracle"], height=0.66, color=st["color"],
                edgecolor="black", linewidth=0.75 if k != "graph_ppo" else 1.3)
        ax.text(
            d["pct_of_oracle"] + 1.2, ys[i], f"{d['pct_of_oracle']:.1f}%",
            va="center", fontsize=7.6, fontweight="bold" if k == "graph_ppo" else "normal",
        )
    ax.axvline(100.0, color="black", linestyle="--", linewidth=0.8)
    ax.set_yticks(ys)
    ax.set_yticklabels([lbl for _, lbl, _ in items], fontsize=8.0)
    ax.set_xlabel("% of Exact DP Global Optimum ($S=6, T=5$)")
    ax.set_xlim(0, 115)
    ax.grid(axis="x")
    ax.xaxis.set_minor_locator(AutoMinorLocator(2))
    _save_both(fig, out_dir, "fig7_oracle_gap")


def plot_fig8_load_sweep(sweeps_dir: Path, out_dir: Path):
    p = sweeps_dir / "load_sweep.json"
    if not p.exists():
        return
    data = json.loads(p.read_text(encoding="utf-8"))
    loads = sorted(data.keys(), key=lambda x: float(x))
    methods = [
        ("exact_mwm",             "MRate (TCOM'25)"),
        ("ldm",                   "LDM (TWC'21)"),
        ("persistence",           "Persistence"),
        ("dual_greedy",           "Dual-Greedy"),
        ("lookahead_persistence", "ATP-Lookahead"),
        ("plus_grid",             "+Grid (CoNEXT'19)"),
        ("mlp_ppo",               "MLP PPO"),
        ("graph_ppo",             "Graph PPO (Ours)"),
        ("rolling_milp",          "RH-MILP ($W=4$)"),
    ]
    fig, ax = plt.subplots(figsize=(5.9, 4.1))
    ys = np.arange(len(loads))
    n_m = len(methods)
    h = 0.84 / n_m
    for j, (m, lbl) in enumerate(methods):
        st = STYLE[m]
        offset = (j - (n_m - 1) / 2.0) * h
        vals = [data[ld][m]["mean_gbit"] for ld in loads]
        lo = [data[ld][m]["mean_gbit"] - data[ld][m]["ci95_low"] for ld in loads]
        hi = [data[ld][m]["ci95_high"] - data[ld][m]["mean_gbit"] for ld in loads]
        ax.barh(
            ys + offset, vals, height=h, xerr=[lo, hi],
            color=st["color"], edgecolor="black",
            linewidth=0.65 if m != "graph_ppo" else 1.25, capsize=1.5,
            error_kw={"elinewidth": 0.7, "ecolor": "black"}, label=lbl,
        )
    ax.set_yticks(ys)
    ax.set_yticklabels([rf"${ld}\times$ Load" for ld in loads])
    ax.set_ylabel("Demand / Source Load Multiplier ($S=16$)")
    ax.set_xlabel("Total Delivered Volume (Gbit)")
    ax.set_xlim(0, 17800)
    ax.grid(axis="x")
    ax.xaxis.set_minor_locator(AutoMinorLocator(2))
    _ieee_legend(ax, loc="upper center", ncol=3, fontsize=6.9, bbox_to_anchor=(0.5, 1.21))
    _save_both(fig, out_dir, "fig8_load_sweep")


def main():
    p = argparse.ArgumentParser(description="Generate peer-reviewed IEEE-style figures from paper_v04 (0% arXiv).")
    p.add_argument("--root", default="results/paper_v04")
    p.add_argument("--out", default="results/paper_v04/figures_ieee")
    p.add_argument("--atp-json", default=None)
    args = p.parse_args()
    root = Path(args.root)
    out = Path(args.out)

    if (root / "dynamic_mesh").exists():
        if (root / "dynamic_mesh" / "aggregated_summary.json").exists():
            plot_fig0_main_mesh(root / "dynamic_mesh", out)
        plot_fig1_learning_curves(root / "dynamic_mesh", out)
        if (root / "dynamic_mesh" / "aggregated_summary.json").exists():
            plot_fig2_pareto(root / "dynamic_mesh", out)
    if (root / "sweeps").exists():
        plot_fig3_atp_sweep(root / "sweeps", out, Path(args.atp_json) if args.atp_json else None)
        plot_fig4_scaling(root / "sweeps", out)
        plot_fig6_latency_breakdown(root / "sweeps", out)
        plot_fig7_oracle_gap(root / "sweeps", out)
        plot_fig8_load_sweep(root / "sweeps", out)
    if (root / "starlink_tle").exists():
        plot_fig5_starlink_tle(root / "starlink_tle", out)


if __name__ == "__main__":
    main()
