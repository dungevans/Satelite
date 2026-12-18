"""Faithful port of DuJo snapshot Lagrangian solver to the common Trace interface.

Reference source inspected directly in ``leo-sat-flow``:
- ``sim_mld/solver.py`` (``mr_solver``, ``price_graph``, ``greedy_max_weight_matching``)
- ``sim_alg_v1_res/tcom_revision_common.py`` (``RevisionLpdSolver``, ``SnapshotDualSimulation``)
- ``sim_alg_v1_res/test_tcom_atp_transition.py`` (chronological ATP replay)

Key properties preserved from ``leo-sat-flow``:
1. Directed satellite-pair dual prices ``lambda[i, j] >= 0`` initialized at 0.
2. Dual matching weight ``(lambda[i, j] + lambda[j, i]) * capacity_e`` solved by
   maximal greedy LCT matching (including zero-weight edges when ``lambda == 0``,
   breaking ties by link capacity so no free visible LCT pairs are left idle).
3. Dual routing solves shortest paths over directed candidate satellite pairs
   weighted by ``lambda[i, j]``, followed by the decoupled source/target rate LP
   ``max sum_f (1 - cost_f(lambda)) * r_f``.
4. Dual objective ``g(lambda) = sum_f (1 - cost_f) * r_f + sum_{e in M} (lam_ij + lam_ji) * C_e``
   is a valid upper bound on the single-snapshot joint matching + MCF optimum
   for every ``lambda >= 0``.
5. Because ``lambda`` is dimensionless (path cost compared against 1.0) while
   subgradient ``q - C`` is in Gbps, step size scales by ``1 / rate_scale`` (or
   Polyak step size using ``g(lambda)`` and best primal lower bound), ensuring
   convergence across arbitrary constellation traffic scales without bang-bang
   oscillation.
"""
from __future__ import annotations
from dataclasses import dataclass
import numpy as np
from scipy import sparse
from scipy.optimize import linprog
from scipy.sparse.csgraph import dijkstra, connected_components
from .routing import evaluate as eval_routing
from .scenario import Trace

_EPS = 1e-10


@dataclass
class DuJoDiagnostics:
    matching: np.ndarray
    dual_prices: np.ndarray
    best_dual_bound_gbps: float
    last_dual_bound_gbps: float
    best_primal_gbps: float
    dual_history: list[float]


def _maximal_lct_matching(edges: np.ndarray, visible: np.ndarray,
                          weights: np.ndarray, tie_rates: np.ndarray) -> np.ndarray:
    """Faithful port of ``sim_mld/solver.py:greedy_max_weight_matching``.

    Crucially, zero-weight visible links are STILL eligible (unlike v0.1's
    ``weights <= 0`` skip), with ties broken by physical link capacity.
    """
    vis_idx = np.flatnonzero(visible & (tie_rates > 0))
    chosen = np.zeros(len(edges), dtype=np.int8)
    if vis_idx.size == 0:
        return chosen
    # Sort descending by (weight, tie_rates), stable on edge index.
    order = vis_idx[np.lexsort((-tie_rates[vis_idx], -weights[vis_idx]))]
    used: set[int] = set()
    for e in order:
        u, v = int(edges[e, 0]), int(edges[e, 1])
        if u in used or v in used:
            continue
        chosen[e] = 1
        used.add(u)
        used.add(v)
    return chosen


def _walk_path(pred_row: np.ndarray, src: int, dst: int) -> list[int] | None:
    if src == dst:
        return [src]
    if pred_row[dst] < 0:
        return None
    path = [dst]
    cur = dst
    while cur != src:
        cur = int(pred_row[cur])
        if cur < 0:
            return None
        path.append(cur)
    return path[::-1]


def solve_dujo_snapshot(
    trace: Trace,
    t: int,
    *,
    steps: int = 80,
    alpha0: float = 0.1,
    beta: float = 0.5,
    step_rule: str = "polyak",
    eval_mode: str = "best",
    top_k_gateways: int = 5,
) -> DuJoDiagnostics:
    """Run DuJo Lagrangian optimization on snapshot ``t`` of ``trace``.

    Parameters
    ----------
    steps : int
        Number of dual subgradient iterations on snapshot ``t``.
    alpha0, beta : float
        Step-size schedule parameters matching ``mr_solver`` (``ALPHA=0.1, BETA=0.5``).
    step_rule : {'polyak', 'normalized'}
        ``'polyak'`` uses ``gamma_k * (g(lam) - p_low) / ||q - rc||^2``;
        ``'normalized'`` uses ``(alpha0 / k**beta) / rate_scale``.
    eval_mode : {'best', 'last'}
        ``'best'`` returns the matching from the iteration with the smallest
        dual-primal surrogate gap / highest matched flow bound (cf.
        ``SnapshotDualSimulation.best_result``); ``'last'`` returns the final
        iteration's dual matching (cf. ``DEFAULT_DUJO_EVAL_MODE='last'``).
    """
    if step_rule not in {"polyak", "normalized"}:
        raise ValueError("step_rule must be 'polyak' or 'normalized'")
    if eval_mode not in {"best", "last"}:
        raise ValueError("eval_mode must be 'best' or 'last'")

    s_num = trace.num_satellites
    sat = trace.terminal_satellite
    edges = trace.edge_terminals
    edge_sat = sat[edges]
    visible = trace.visible[t].astype(bool)
    rates = trace.capacity_gbps[t]
    vis_edges = np.flatnonzero(visible & (rates > _EPS))

    if vis_edges.size == 0:
        return DuJoDiagnostics(
            matching=np.zeros(trace.num_edges, dtype=np.int8),
            dual_prices=np.zeros((s_num, s_num), dtype=float),
            best_dual_bound_gbps=0.0,
            last_dual_bound_gbps=0.0,
            best_primal_gbps=0.0,
            dual_history=[0.0],
        )

    # Candidate directed satellite pairs & max single-link capacity (for tiny 0-price tie-break)
    pair_max_cap: dict[tuple[int, int], float] = {}
    for e in vis_edges:
        i, j = int(edge_sat[e, 0]), int(edge_sat[e, 1])
        r = float(rates[e])
        if r > pair_max_cap.get((i, j), 0.0):
            pair_max_cap[(i, j)] = r
            pair_max_cap[(j, i)] = r
    dir_arcs = sorted(pair_max_cap.keys())
    arc_rows = np.array([a[0] for a in dir_arcs], dtype=np.int64)
    arc_cols = np.array([a[1] for a in dir_arcs], dtype=np.int64)
    arc_tie = np.array([1e-9 / pair_max_cap[a] for a in dir_arcs], dtype=float)

    # Filter reachable (source, target) pairs and retain top-K gateways per target
    # (mirrors mr_solver._remove_non_connected_s_t_pairs in sim_mld/solver.py).
    adj_hop = sparse.csr_array(
        (np.ones(len(dir_arcs)), (arc_rows, arc_cols)), shape=(s_num, s_num)
    )
    _, comp = connected_components(adj_hop, directed=False)
    sources = np.flatnonzero(trace.gateway_gbps[t] > _EPS)
    targets = np.flatnonzero(trace.demand_gbps[t] > _EPS)

    valid_pairs: list[tuple[int, int]] = []
    if sources.size and targets.size:
        dist_hop = dijkstra(adj_hop, directed=True, indices=sources)
        src_by_row = {int(src): r for r, src in enumerate(sources)}
        for tgt in targets:
            tgt_i = int(tgt)
            cands = []
            for src in sources:
                src_i = int(src)
                if src_i == tgt_i or comp[src_i] != comp[tgt_i]:
                    continue
                d_val = float(dist_hop[src_by_row[src_i], tgt_i])
                if np.isfinite(d_val):
                    cands.append((d_val, src_i, tgt_i))
            cands.sort(key=lambda x: (x[0], x[1]))
            for _, src_i, tgt_i in cands[: max(1, int(top_k_gateways))]:
                valid_pairs.append((src_i, tgt_i))

    if not valid_pairs:
        m0 = _maximal_lct_matching(edges, visible, np.zeros(trace.num_edges), rates)
        return DuJoDiagnostics(m0, np.zeros((s_num, s_num)), 0.0, 0.0, 0.0, [0.0])

    # Prebuild static source/target constraint structure for get_rates_dual
    uniq_sources = sorted({p[0] for p in valid_pairs})
    uniq_targets = sorted({p[1] for p in valid_pairs})
    src_map = {s_i: r for r, s_i in enumerate(uniq_sources)}
    tgt_map = {t_i: r for r, t_i in enumerate(uniq_targets)}
    n_src, n_tgt, n_pairs = len(uniq_sources), len(uniq_targets), len(valid_pairs)
    lp_rows = ([src_map[s_i] for s_i, _ in valid_pairs]
               + [n_src + tgt_map[t_i] for _, t_i in valid_pairs])
    lp_cols = list(range(n_pairs)) + list(range(n_pairs))
    A_st = sparse.csc_matrix(
        (np.ones(2 * n_pairs), (lp_rows, lp_cols)),
        shape=(n_src + n_tgt, n_pairs),
    )
    b_st = np.concatenate([
        trace.gateway_gbps[t, uniq_sources],
        trace.demand_gbps[t, uniq_targets],
    ]).astype(float)

    rate_scale = max(1.0, float(rates[vis_edges].max()), float(b_st.max()))
    lam = np.zeros((s_num, s_num), dtype=float)
    dual_hist: list[float] = []
    best_dual = float("inf")
    best_primal = -1.0
    best_matching: np.ndarray | None = None
    best_lam = lam.copy()
    seen_primal: dict[bytes, float] = {}

    dijkstra_sources = np.asarray(uniq_sources, dtype=np.int64)

    for k in range(1, int(steps) + 1):
        # 1. Dual matching: (lam[i,j] + lam[j,i]) * rate_e
        ei = edge_sat[:, 0]
        ej = edge_sat[:, 1]
        pair_w = (lam[ei, ej] + lam[ej, ei]) * rates
        matching = _maximal_lct_matching(edges, visible, pair_w, rates)
        m_key = matching.tobytes()
        if m_key not in seen_primal:
            seen_primal[m_key] = eval_routing(trace, t, matching).throughput_gbps
        p_val = seen_primal[m_key]
        if p_val > best_primal:
            best_primal = p_val
            best_matching = matching.copy()
            best_lam = lam.copy()

        # 2. Dual shortest-path routing weighted by lam[i, j]
        arc_weights = lam[arc_rows, arc_cols] + arc_tie
        cost_graph = sparse.csr_array((arc_weights, (arc_rows, arc_cols)), shape=(s_num, s_num))
        _, pred = dijkstra(cost_graph, directed=True, indices=dijkstra_sources,
                           return_predecessors=True)

        path_costs = np.empty(n_pairs, dtype=float)
        paths_arcs: list[list[tuple[int, int]]] = []
        for idx_p, (s_i, t_i) in enumerate(valid_pairs):
            p_nodes = _walk_path(pred[src_map[s_i]], s_i, t_i)
            if p_nodes is None:
                path_costs[idx_p] = 1e6
                paths_arcs.append([])
            else:
                p_arcs = list(zip(p_nodes[:-1], p_nodes[1:]))
                # Exact dual path cost uses unperturbed lam
                path_costs[idx_p] = sum(float(lam[a, b]) for a, b in p_arcs)
                paths_arcs.append(p_arcs)

        # 3. Dual rate subproblem: max sum_f (1 - cost_f) * r_f
        net_gain = 1.0 - path_costs
        pos_mask = net_gain > 1e-12
        flow = np.zeros(n_pairs, dtype=float)
        if np.any(pos_mask):
            pos_idx = np.flatnonzero(pos_mask)
            res = linprog(-net_gain[pos_idx], A_ub=A_st[:, pos_idx], b_ub=b_st,
                          bounds=(0.0, None), method="highs")
            if res.success:
                flow[pos_idx] = np.asarray(res.x, dtype=float)

        # 4. Dual objective g(lam) (exact upper bound on snapshot MCF MILP)
        matched_term = float(np.sum(pair_w[matching.astype(bool)]))
        rate_term = float(np.sum(net_gain[pos_mask] * flow[pos_mask]))
        g_val = rate_term + matched_term
        dual_hist.append(g_val)

        if g_val < best_dual:
            best_dual = g_val

        # 5. Subgradient qx - rc on candidate directed satellite pairs
        qx = np.zeros((s_num, s_num), dtype=float)
        for q_val, p_arcs in zip(flow, paths_arcs):
            if q_val > _EPS:
                for a, b in p_arcs:
                    qx[a, b] += q_val

        rc = np.zeros((s_num, s_num), dtype=float)
        for e in np.flatnonzero(matching):
            i, j = int(ei[e]), int(ej[e])
            rc[i, j] += rates[e]
            rc[j, i] += rates[e]

        # Restrict subgradient to candidate directed satellite pairs (as in price_graph)
        diff = np.zeros((s_num, s_num), dtype=float)
        diff[arc_rows, arc_cols] = qx[arc_rows, arc_cols] - rc[arc_rows, arc_cols]
        norm_sq = float(np.sum(diff[arc_rows, arc_cols] ** 2))
        if norm_sq < 1e-12 or g_val - best_primal <= 1e-6:
            break

        if step_rule == "polyak":
            gamma_k = min(1.5, float(alpha0) * 10.0 / (k ** float(beta)))
            step = gamma_k * max(0.0, g_val - best_primal) / (norm_sq + 1e-9)
        else:
            step = (float(alpha0) / (k ** float(beta))) / rate_scale

        lam = np.maximum(0.0, lam + step * diff)

    final_lam = best_lam if eval_mode == "best" else lam
    final_w = (final_lam[edge_sat[:, 0], edge_sat[:, 1]]
               + final_lam[edge_sat[:, 1], edge_sat[:, 0]]) * rates
    final_matching = (
        best_matching
        if (eval_mode == "best" and best_matching is not None)
        else _maximal_lct_matching(edges, visible, final_w, rates)
    )
    return DuJoDiagnostics(
        matching=final_matching,
        dual_prices=final_lam,
        best_dual_bound_gbps=float(best_dual),
        last_dual_bound_gbps=float(dual_hist[-1]),
        best_primal_gbps=float(max(0.0, best_primal)),
        dual_history=dual_hist,
    )


def choose_dujo(env, *, steps: int = 50, eval_mode: str = "best") -> np.ndarray:
    """Return DuJo snapshot matching for current slot ``env.t``."""
    diag = solve_dujo_snapshot(env.trace, env.t, steps=steps, eval_mode=eval_mode)
    return diag.matching
