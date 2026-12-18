"""Fixed deterministic shortest paths followed by HiGHS LP rate allocation.

This is a common evaluator for all policies, not joint path optimization.
HiGHS inequality marginals (for minimize -sum(q)) are nonpositive;
we define congestion prices as max(0, -marginal), separately from DuJo lambda.

v0.2 performance notes
----------------------
* Shortest paths use ``scipy.sparse.csgraph.dijkstra`` (one C call for all
  gateway sources) with an LRU cache keyed on active arc capacities + sources.
* The LP constraint matrix ``A_ub`` is built directly as ``scipy.sparse.csc_matrix``
  (native column-major format for HiGHS).
* Arc loads are computed as ``(A_ub @ q)[:n_arc]`` instead of nested Python loops.

``candidate_potential`` projects the LP dual information onto links that are
NOT ready, so the policy also gets a congestion signal for links it could
switch on (not only for links it already holds).
"""
from __future__ import annotations
from dataclasses import dataclass, field
from functools import lru_cache
import numpy as np
from scipy import sparse
from scipy.optimize import linprog
from scipy.sparse.csgraph import dijkstra, connected_components
from .scenario import Trace

_EPS = 1e-10


@dataclass
class RouteResult:
    throughput_gbps: float
    served_gbps: dict[tuple[int,int],float]
    paths: dict[tuple[int,int],list[int]]
    arc_load_gbps: dict[tuple[int,int],float]
    arc_capacity_gbps: dict[tuple[int,int],float]
    congestion_price: dict[tuple[int,int],float]
    connected_commodities: int
    candidate_commodities: int = 0
    served_by_source: np.ndarray = field(default_factory=lambda: np.zeros(0))
    served_by_target: np.ndarray = field(default_factory=lambda: np.zeros(0))


def _ready_capacity(trace: Trace, t: int, active: np.ndarray) -> dict[tuple[int,int],float]:
    sat = trace.terminal_satellite
    cap: dict[tuple[int,int],float] = {}
    for e in np.flatnonzero(active):
        u, v = trace.edge_terminals[e]
        i, j = int(sat[u]), int(sat[v])
        r = float(trace.capacity_gbps[t, e])
        if r <= 0:
            continue
        cap[i, j] = cap.get((i, j), 0.0) + r
        cap[j, i] = cap.get((j, i), 0.0) + r
    return cap


def _cost_matrix(num_sats: int, cap: dict[tuple[int,int],float]):
    if not cap:
        return sparse.csr_array((num_sats, num_sats))
    keys = np.array(list(cap.keys()), dtype=np.int64)
    vals = np.array([1.0 / cap[k] for k in cap], dtype=float)
    return sparse.csr_array((vals, (keys[:, 0], keys[:, 1])), shape=(num_sats, num_sats))


@lru_cache(maxsize=512)
def _cached_dijkstra(num_sats: int,
                     cap_items: tuple[tuple[tuple[int, int], float], ...],
                     sources: tuple[int, ...]) -> np.ndarray:
    """Cached multi-source shortest-path predecessor matrix."""
    keys = np.array([k for k, _ in cap_items], dtype=np.int64)
    vals = np.array([1.0 / v for _, v in cap_items], dtype=float)
    mat = sparse.csr_array((vals, (keys[:, 0], keys[:, 1])), shape=(num_sats, num_sats))
    _, pred = dijkstra(mat, directed=True, indices=np.asarray(sources, dtype=np.int64),
                       return_predecessors=True)
    pred.setflags(write=False)
    return pred


def _walk(pred_row: np.ndarray, source: int, target: int) -> list[int] | None:
    if source == target:
        return [source]
    if pred_row[target] < 0:
        return None
    path = [target]
    node = target
    while node != source:
        node = int(pred_row[node])
        if node < 0:
            return None
        path.append(node)
    return path[::-1]


def evaluate(trace: Trace, t: int, ready: np.ndarray) -> RouteResult:
    if t < 0 or t >= trace.horizon:
        raise ValueError("Invalid snapshot")
    active = np.asarray(ready)
    if active.shape != (trace.num_edges,) or not np.all((active==0)|(active==1)):
        raise ValueError("ready must have one binary bit per link")
    if np.any(active > trace.visible[t]):
        raise ValueError("An invisible link cannot transmit")
    s = trace.num_satellites
    cap = _ready_capacity(trace, t, active)
    source_sats = np.flatnonzero(trace.gateway_gbps[t] > _EPS)
    target_sats = np.flatnonzero(trace.demand_gbps[t] > _EPS)
    candidate = int(sum(1 for a in source_sats for b in target_sats if a != b))
    zeros_s = np.zeros(s)
    commodities: list[tuple[int,int,list[int],list[tuple[int,int]]]] = []
    if cap and source_sats.size and target_sats.size:
        cap_items = tuple(sorted(cap.items()))
        pred = _cached_dijkstra(s, cap_items, tuple(map(int, source_sats)))
        for row, source in enumerate(source_sats):
            for target in target_sats:
                if source == target:
                    continue
                path = _walk(pred[row], int(source), int(target))
                if path is None:
                    continue
                commodities.append((int(source), int(target), path, list(zip(path[:-1], path[1:]))))
    if not commodities:
        return RouteResult(0.0, {}, {}, {arc: 0.0 for arc in cap}, cap, {arc: 0.0 for arc in cap}, 0,
                           candidate, zeros_s.copy(), zeros_s.copy())
    k = len(commodities)
    arcs = sorted(cap)
    arc_index = {a: r for r, a in enumerate(arcs)}
    src_index = {int(x): r for r, x in enumerate(source_sats)}
    tgt_index = {int(x): r for r, x in enumerate(target_sats)}
    n_arc, n_src = len(arcs), len(source_sats)
    rows, cols = [], []
    for col, (src, tgt, _, path_arcs) in enumerate(commodities):
        for a in path_arcs:
            rows.append(arc_index[a]); cols.append(col)
        rows.append(n_arc + src_index[src]); cols.append(col)
        rows.append(n_arc + n_src + tgt_index[tgt]); cols.append(col)
    n_rows = n_arc + n_src + len(target_sats)
    A = sparse.csc_matrix((np.ones(len(rows)), (rows, cols)), shape=(n_rows, k))
    upper = np.concatenate([[cap[a] for a in arcs],
                            trace.gateway_gbps[t, source_sats],
                            trace.demand_gbps[t, target_sats]]).astype(float)
    result = linprog(-np.ones(k), A_ub=A, b_ub=upper, bounds=(0, None), method='highs')
    if not result.success:
        raise RuntimeError(f'Routing LP failure: {result.message}')
    x = np.asarray(result.x, dtype=float)
    flows = {(c[0], c[1]): float(q) for c, q in zip(commodities, x) if q > _EPS}
    paths = {(c[0], c[1]): c[2] for c in commodities}
    load_vec = (A @ x)[:n_arc]
    loads = {a: float(load_vec[r]) for r, a in enumerate(arcs)}
    marg = np.asarray(result.ineqlin.marginals, dtype=float)
    prices = {a: max(0.0, -float(marg[r])) for r, a in enumerate(arcs)}
    if np.any(load_vec > np.array([cap[a] for a in arcs]) + 1e-6):
        raise AssertionError('LP capacity violated')
    by_src = zeros_s.copy(); by_tgt = zeros_s.copy()
    for c, q in zip(commodities, x):
        by_src[c[0]] += q; by_tgt[c[1]] += q
    return RouteResult(float(x.sum()), flows, paths, loads, cap, prices, k,
                       candidate, by_src, by_tgt)


def candidate_potential(trace: Trace, t: int, ready: np.ndarray, lp: RouteResult) -> np.ndarray:
    """Dual-derived value of switching on each currently NOT-ready link.

    Units match the LP congestion price (extra delivered Gbps per extra Gbps
    of capacity, clipped to [0, 1]):

    * endpoints already connected through ready links: sum of the congestion
      prices along the current shortest path between them, i.e. the shadow
      value of a bypass around the bottleneck;
    * endpoints in different components: 1 if the link would join residual
      gateway supply on one side with unmet demand on the other, else 0.

    Ready links get 0 here (their own price is reported separately).
    """
    active = np.asarray(ready).astype(bool)
    s = trace.num_satellites
    sat = trace.terminal_satellite
    out = np.zeros(trace.num_edges, dtype=float)
    cand = np.flatnonzero(~active)
    if cand.size == 0:
        return out
    cap = lp.arc_capacity_gbps
    graph = _cost_matrix(s, cap)
    _, labels = connected_components(graph, directed=False)
    supply = trace.gateway_gbps[t]
    demand = trace.demand_gbps[t]
    by_src = lp.served_by_source if lp.served_by_source.size == s else np.zeros(s)
    by_tgt = lp.served_by_target if lp.served_by_target.size == s else np.zeros(s)
    residual = np.maximum(0.0, supply - by_src)
    unmet = np.maximum(0.0, demand - by_tgt)
    n_comp = int(labels.max()) + 1
    comp_res = np.bincount(labels, weights=residual, minlength=n_comp)
    comp_unmet = np.bincount(labels, weights=unmet, minlength=n_comp)
    ends_i = sat[trace.edge_terminals[cand, 0]]
    ends_j = sat[trace.edge_terminals[cand, 1]]
    same = labels[ends_i] == labels[ends_j]
    if np.any(same) and cap:
        sources = np.unique(ends_i[same])
        pred = _cached_dijkstra(s, tuple(sorted(cap.items())), tuple(map(int, sources)))
        row_of = {int(x): r for r, x in enumerate(sources)}
        price = lp.congestion_price
        cache: dict[tuple[int,int],float] = {}
        for idx in np.flatnonzero(same):
            i, j = int(ends_i[idx]), int(ends_j[idx])
            key = (i, j)
            if key not in cache:
                path = _walk(pred[row_of[i]], i, j)
                val = 0.0
                if path is not None:
                    for a, b in zip(path[:-1], path[1:]):
                        val += max(price.get((a, b), 0.0), price.get((b, a), 0.0))
                cache[key] = min(1.0, val)
            out[cand[idx]] = cache[key]
    diff = np.flatnonzero(~same)
    if diff.size:
        li, lj = labels[ends_i[diff]], labels[ends_j[diff]]
        bridge = ((comp_res[li] > _EPS) & (comp_unmet[lj] > _EPS)) | \
                 ((comp_res[lj] > _EPS) & (comp_unmet[li] > _EPS))
        out[cand[diff]] = bridge.astype(float)
    return out
