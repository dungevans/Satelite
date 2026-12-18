"""Visualize the graph structure, visibility timeline, and node degrees of a Trace (.npz).

Usage:
    python scripts/visualize_trace.py \
        --trace data/processed/starlink_2p_train.npz \
        --out results/starlink_2p_train_graph.png
"""
from __future__ import annotations
import argparse
from pathlib import Path
import numpy as np
import networkx as nx
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from leo_graph_rl.scenario import Trace


def visualize_trace(trace_path: str | Path, out_path: str | Path, slot: int | None = None) -> Path:
    tr = Trace.load(trace_path)
    sat = tr.terminal_satellite
    gw_mask = tr.gateway_gbps.max(axis=0) > 1e-9

    # Build satellite-level multigraph / aggregated graph
    G = nx.Graph()
    for s in range(tr.num_satellites):
        G.add_node(s, is_gw=bool(gw_mask[s]))

    edge_vis_frac = tr.visible.mean(axis=0)
    edge_mean_cap = np.array([
        float(tr.capacity_gbps[tr.visible[:, e] > 0, e].mean()) if np.any(tr.visible[:, e] > 0) else 0.0
        for e in range(tr.num_edges)
    ])

    # Track satellite pairs (if multiple terminal pairs connect same sat pair, keep max vis / sum cap)
    pair_info: dict[tuple[int, int], dict] = {}
    for e, (u, v) in enumerate(tr.edge_terminals):
        i, j = int(sat[u]), int(sat[v])
        key = (min(i, j), max(i, j))
        vis_val = float(tr.visible[slot, e]) if slot is not None else float(edge_vis_frac[e])
        cap_val = float(tr.capacity_gbps[slot, e]) if slot is not None else float(edge_mean_cap[e])
        if key not in pair_info:
            pair_info[key] = dict(vis=vis_val, cap=cap_val, count=1, ports=[(int(u % 2), int(v % 2))])
        else:
            pair_info[key]["vis"] = max(pair_info[key]["vis"], vis_val)
            pair_info[key]["cap"] += cap_val
            pair_info[key]["count"] += 1
            pair_info[key]["ports"].append((int(u % 2), int(v % 2)))

    for (i, j), info in pair_info.items():
        if slot is None or info["vis"] > 0:
            G.add_edge(i, j, **info)

    deg = np.array([G.degree(s) for s in range(tr.num_satellites)])
    isolated = [s for s in range(tr.num_satellites) if deg[s] == 0]
    connected = [s for s in range(tr.num_satellites) if deg[s] > 0]

    # Lay out each connected component independently so multi-component graphs never bunch up
    pos: dict[int, np.ndarray] = {}
    comps = sorted([sorted(c) for c in nx.connected_components(G) if len(c) > 1], key=len, reverse=True)
    # Place largest component in the center-left, smaller components neatly around/below it
    centers: list[tuple[float, float, float]] = []
    if len(comps) == 1:
        centers = [(0.0, 0.0, 1.0)]
    else:
        # Largest component gets top-left/top region; remaining components arranged in a row below
        centers.append((0.0, 0.65, 0.95))
        n_small = len(comps) - 1
        xs = np.linspace(-0.85, 0.85, n_small) if n_small > 1 else [0.0]
        for x in xs:
            centers.append((float(x), -0.65, 0.42))

    for comp, (cx, cy, rad) in zip(comps, centers):
        sub = G.subgraph(comp)
        if len(comp) == 2:
            sub_pos = {comp[0]: np.array([-0.5, 0.0]), comp[1]: np.array([0.5, 0.0])}
        else:
            sub_pos = nx.kamada_kawai_layout(sub)
        pts = np.array(list(sub_pos.values()), dtype=float)
        pts = pts - pts.mean(axis=0)
        scale = max(1e-6, np.abs(pts).max())
        for node, pt in zip(sub_pos.keys(), pts):
            pos[node] = np.array([cx, cy]) + (pt / scale) * rad

    if isolated:
        xs = np.linspace(-0.55, 0.55, len(isolated)) if len(isolated) > 1 else [0.0]
        ymin = min((p[1] for p in pos.values()), default=0.0) - 0.55
        for x, s in zip(xs, isolated):
            pos[s] = np.array([float(x), ymin])

    fig = plt.figure(figsize=(15, 7.5), dpi=160)
    gs = fig.add_gridspec(2, 2, width_ratios=[1.35, 1.0], height_ratios=[1.25, 1.0], wspace=0.25, hspace=0.35)
    ax_g = fig.add_subplot(gs[:, 0])
    ax_hm = fig.add_subplot(gs[0, 1])
    ax_deg = fig.add_subplot(gs[1, 1])

    # --- Panel 1: Satellite Graph ---
    edges = list(G.edges(data=True))
    if edges:
        widths = [1.0 + 0.32 * d["cap"] for _, _, d in edges]
        vis_vals = [d["vis"] for _, _, d in edges]
        cmap = plt.cm.teal if hasattr(plt.cm, "teal") else plt.cm.viridis
        edge_colors = [cmap(0.2 + 0.75 * v) for v in vis_vals]
        nx.draw_networkx_edges(G, pos, ax=ax_g, width=widths, edge_color=edge_colors, alpha=0.85)
        if len(edges) <= 35:
            edge_labels = {
                (u, v): f"{d['cap']:.1f}G\n({int(round(100 * d['vis']))}%)"
                for u, v, d in edges
            }
            nx.draw_networkx_edge_labels(G, pos, edge_labels=edge_labels, font_size=6.5,
                                         bbox=dict(boxstyle="round,pad=0.12", fc="white", ec="none", alpha=0.75),
                                         ax=ax_g)

    gw_nodes = [s for s in range(tr.num_satellites) if gw_mask[s]]
    reg_nodes = [s for s in range(tr.num_satellites) if not gw_mask[s] and deg[s] > 0]
    iso_non_gw = [s for s in range(tr.num_satellites) if not gw_mask[s] and deg[s] == 0]

    if reg_nodes:
        nx.draw_networkx_nodes(G, pos, nodelist=reg_nodes, node_color="#0F766E",
                               node_size=520, edgecolors="#111827", linewidths=1.2, ax=ax_g)
    if gw_nodes:
        nx.draw_networkx_nodes(G, pos, nodelist=gw_nodes, node_color="#D97706",
                               node_shape="D", node_size=620, edgecolors="#111827", linewidths=1.6, ax=ax_g)
    if iso_non_gw:
        nx.draw_networkx_nodes(G, pos, nodelist=iso_non_gw, node_color="#D1D5DB",
                               node_size=460, edgecolors="#4B5563", linewidths=1.2, ax=ax_g)

    labels = {s: (f"GW {s}" if gw_mask[s] else f"S{s}") for s in range(tr.num_satellites)}
    nx.draw_networkx_labels(G, pos, labels=labels, font_size=8, font_weight="bold", font_color="white", ax=ax_g)

    legend_items = [
        Line2D([0], [0], marker="D", color="w", label="Gateway sat", markerfacecolor="#D97706",
               markeredgecolor="#111827", markersize=9),
        Line2D([0], [0], marker="o", color="w", label="Demand sat (connected)", markerfacecolor="#0F766E",
               markeredgecolor="#111827", markersize=9),
        Line2D([0], [0], marker="o", color="w", label="Isolated sat (deg=0)", markerfacecolor="#D1D5DB",
               markeredgecolor="#4B5563", markersize=9),
    ]
    ax_g.legend(handles=legend_items, loc="upper left", frameon=True, fontsize=8.5)
    mode_txt = f"slot t={slot}" if slot is not None else f"all {tr.horizon} slots (thickness=cap, label=cap & vis%)"
    ax_g.set_title(f"Topology: {tr.label}\nS={tr.num_satellites}, E={tr.num_edges} ({mode_txt})",
                   fontsize=11, fontweight="bold")
    ax_g.axis("off")

    # --- Panel 2: Visibility & Capacity Heatmap ---
    im = ax_hm.imshow(tr.capacity_gbps.T, aspect="auto", cmap="viridis", interpolation="nearest",
                      vmin=0.0, vmax=max(1.0, float(tr.capacity_gbps.max())))
    ax_hm.set_title("Link Capacity over Time (0 = not visible)", fontsize=10.5, fontweight="bold")
    ax_hm.set_xlabel("Time slot t")
    ax_hm.set_ylabel("Candidate link (sat_i:p - sat_j:p)")
    if tr.num_edges <= 32:
        ytick_labels = [
            f"e{e}: S{int(sat[u])}:{int(u%2)}-S{int(sat[v])}:{int(v%2)}"
            for e, (u, v) in enumerate(tr.edge_terminals)
        ]
        ax_hm.set_yticks(range(tr.num_edges))
        ax_hm.set_yticklabels(ytick_labels, fontsize=6.5)
    cbar = fig.colorbar(im, ax=ax_hm, pad=0.02)
    cbar.set_label("Capacity (Gbps)", fontsize=8.5)

    # --- Panel 3: Satellite Degree Bar Chart ---
    colors_bar = ["#D97706" if gw_mask[s] else ("#9CA3AF" if deg[s] == 0 else "#0F766E")
                  for s in range(tr.num_satellites)]
    ax_deg.bar(range(tr.num_satellites), deg, color=colors_bar, edgecolor="#111827", linewidth=0.7)
    ax_deg.set_xticks(range(tr.num_satellites))
    ax_deg.set_xticklabels([f"GW{s}" if gw_mask[s] else f"{s}" for s in range(tr.num_satellites)],
                           fontsize=8, rotation=0)
    ax_deg.set_xlabel("Satellite index")
    ax_deg.set_ylabel("Adjacent satellites (degree)")
    n_comp = nx.number_connected_components(G)
    ax_deg.set_title(f"Satellite Degree Distribution (components={n_comp}, isolated={len(isolated)})",
                     fontsize=10.5, fontweight="bold")
    ax_deg.grid(axis="y", linestyle="--", alpha=0.4)

    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, bbox_inches="tight")
    plt.close(fig)
    print(f"Saved graph visualization to {out}")
    print(f"Summary: S={tr.num_satellites}, E={tr.num_edges}, T={tr.horizon}, "
          f"components={n_comp}, isolated={isolated}, gateways={np.flatnonzero(gw_mask).tolist()}")
    return out


def main():
    p = argparse.ArgumentParser(description="Visualize LEO contact graph structure from a .npz Trace")
    p.add_argument("--trace", default="data/processed/starlink_2p_train.npz")
    p.add_argument("--out", default="results/starlink_2p_train_graph.png")
    p.add_argument("--slot", type=int, default=None, help="Optional single slot index to inspect")
    args = p.parse_args()
    visualize_trace(args.trace, args.out, slot=args.slot)


if __name__ == "__main__":
    main()
