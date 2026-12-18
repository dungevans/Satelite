"""Generate crisp LNCS-sized vector figures for docs/springer/."""
from __future__ import annotations

import json
from pathlib import Path
import matplotlib.pyplot as plt
from matplotlib.ticker import AutoMinorLocator

ROOT = Path(__file__).resolve().parents[2]
SPRINGER_DIR = Path(__file__).resolve().parent

plt.rcParams.update({
    "pdf.fonttype": 42,
    "font.family": "serif",
    "font.size": 9.8,
    "axes.titlesize": 10.0,
    "axes.labelsize": 10.0,
    "xtick.labelsize": 9.0,
    "ytick.labelsize": 9.0,
    "legend.fontsize": 9.2,
    "axes.linewidth": 0.85,
    "grid.color": "#D1D5DB",
    "grid.linestyle": ":",
    "grid.linewidth": 0.65,
})

STYLE = {
    "rolling_milp_w4": {"color": "#111827", "ls": "--", "marker": "s", "ms": 4.8, "lw": 1.55},
    "rolling_milp_w6": {"color": "#374151", "ls": "-.", "marker": "v", "ms": 5.0, "lw": 1.55},
    "rolling_milp":    {"color": "#111827", "ls": "--", "marker": "s", "ms": 4.8, "lw": 1.55},
    "graph_ppo":       {"color": "#B91C1C", "ls": "-",  "marker": "*", "ms": 6.4, "lw": 1.85},
    "mlp_ppo":         {"color": "#1D4ED8", "ls": (0, (2.2, 1.4)), "marker": "^", "ms": 4.8, "lw": 1.55},
    "plus_grid":       {"color": "#D97706", "ls": (0, (5.5, 1.5, 1.2, 1.5)), "marker": "o", "ms": 4.5, "lw": 1.50},
    "ldm":             {"color": "#7C3AED", "ls": (0, (4.0, 2.0)), "marker": "D", "ms": 4.2, "lw": 1.40},
    "exact_mwm":       {"color": "#047857", "ls": ":",  "marker": "P", "ms": 4.8, "lw": 1.50},
}


def _setup_ticks(ax, *, minor_x: bool = False, minor_y: bool = True):
    ax.tick_params(direction="in", top=True, right=True, which="both")
    if minor_x:
        ax.xaxis.set_minor_locator(AutoMinorLocator(2))
    if minor_y:
        ax.yaxis.set_minor_locator(AutoMinorLocator(2))
    ax.grid(True, which="major")


def make_fig3():
    atp_path = ROOT / "results/revision_20261215_091643/E06/e06_atp_sweep.json"
    data = json.loads(atp_path.read_text(encoding="utf-8"))
    taus = sorted(int(k) for k in data.keys())

    methods = [
        ("rolling_milp_w4", r"RH-MILP ($W=4$)"),
        ("rolling_milp_w6", r"RH-MILP ($W=6$)"),
        ("graph_ppo",       "Graph PPO"),
        ("mlp_ppo",         "Local MLP"),
        ("plus_grid",       "Grid"),
    ]

    fig, ax = plt.subplots(figsize=(4.5, 2.55))
    for m, label in methods:
        ys = [data[str(t)][m]["mean_gbit"] for t in taus]
        lo = [data[str(t)][m]["mean_gbit"] - data[str(t)][m]["ci95_low"] for t in taus]
        hi = [data[str(t)][m]["ci95_high"] - data[str(t)][m]["mean_gbit"] for t in taus]
        st = STYLE[m]
        ax.errorbar(
            taus,
            ys,
            yerr=[lo, hi],
            color=st["color"],
            linestyle=st["ls"],
            marker=st["marker"],
            markersize=st["ms"],
            linewidth=st["lw"],
            capsize=2.4,
            elinewidth=1.0,
            label=label,
            zorder=5 if m == "graph_ppo" else 3,
        )

    ax.axvline(30, color="#4B5563", linestyle=":", linewidth=1.25, zorder=1)
    ax.text(
        30.8,
        11200,
        "Max full lock ($W=4$)\n$d \\leq W-1 = 3$ ($30\\,\\mathrm{s}$)",
        fontsize=9.0,
        color="#1F2937",
    )
    ax.set_xlabel(r"Activation Warm-Up Delay $\tau$ (s)")
    ax.set_ylabel("Delivered Volume (Gbit / ep.)")
    ax.set_xticks(taus)
    ax.set_ylim(3800, 19400)
    _setup_ticks(ax, minor_x=False, minor_y=True)
    ax.legend(
        loc="upper right",
        ncol=2,
        fontsize=9.0,
        frameon=True,
        facecolor="white",
        edgecolor="#D1D5DB",
        framealpha=0.95,
        handlelength=2.0,
        columnspacing=0.9,
        borderpad=0.30,
    )
    fig.tight_layout(pad=0.35)
    fig.savefig(SPRINGER_DIR / "fig3_atp_delay_sweep.pdf", bbox_inches="tight", pad_inches=0.04)
    plt.close(fig)


def make_fig4():
    scale_path = ROOT / "results/paper_v04/sweeps/scale_sweep.json"
    data = json.loads(scale_path.read_text(encoding="utf-8"))
    sizes = sorted(int(k) for k in data.keys())

    methods = [
        ("graph_ppo",    "Graph PPO"),
        ("mlp_ppo",      "Local MLP"),
        ("plus_grid",    "Grid"),
        ("ldm",          "Duration"),
        ("exact_mwm",    "MRate"),
        ("rolling_milp", r"RH-MILP ($S\leq 32$)"),
    ]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(5.5, 2.58))
    for m, label in methods:
        xs = [s for s in sizes if m in data[str(s)]]
        ys = [data[str(s)][m]["mean_gbit"] for s in xs]
        ms = [data[str(s)][m]["dec_ms"] for s in xs]
        st = STYLE[m]
        z = 5 if m == "graph_ppo" else 3
        ax1.plot(
            xs, ys, color=st["color"], linestyle=st["ls"], marker=st["marker"],
            markersize=st["ms"], linewidth=st["lw"], label=label, zorder=z,
        )
        ax2.plot(
            xs, ms, color=st["color"], linestyle=st["ls"], marker=st["marker"],
            markersize=st["ms"], linewidth=st["lw"], zorder=z,
        )

    ax1.set_xticks(sizes)
    ax1.set_xlabel("Cluster Size $S$\n(a) Zero-Shot Generalization")
    ax1.set_ylabel("Delivered Volume (Gbit)")
    ax1.set_ylim(2500, 12300)
    _setup_ticks(ax1, minor_x=False, minor_y=True)

    ax2.set_xticks(sizes)
    ax2.set_yscale("log")
    ax2.set_xlabel("Cluster Size $S$\n(b) Decision Latency Scaling")
    ax2.set_ylabel("Decision Time (ms, log)")
    ax2.set_ylim(0.04, 450)
    ax2.tick_params(direction="in", top=True, right=True, which="both")
    ax2.grid(True, which="both")

    handles, labels = ax1.get_legend_handles_labels()
    fig.legend(
        handles,
        labels,
        loc="upper center",
        ncol=3,
        fontsize=9.2,
        frameon=True,
        facecolor="white",
        edgecolor="#D1D5DB",
        framealpha=0.95,
        handlelength=2.0,
        columnspacing=1.1,
        borderpad=0.30,
        bbox_to_anchor=(0.52, 1.00),
    )
    fig.tight_layout(rect=(0.0, 0.0, 1.0, 0.72), w_pad=1.5)
    fig.savefig(SPRINGER_DIR / "fig4_constellation_scaling.pdf", bbox_inches="tight", pad_inches=0.04)
    plt.close(fig)


if __name__ == "__main__":
    make_fig3()
    make_fig4()
    print("Generated Fig 3 and Fig 4 in", SPRINGER_DIR)
