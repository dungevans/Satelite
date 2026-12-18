"""Exact Myopic and Rolling-Horizon MILP benchmarks via SciPy/HiGHS.

Formulation
-----------
Given current slot ``t0`` and causal initial ATP state ``(previous, age)``,
``solve_window_milp`` solves the joint LCT Matching + Causal ATP + Source-Based
Multi-Commodity Flow (MCF) Mixed-Integer Linear Program over window
``tau = 0, ..., W - 1`` (``W = min(horizon_w, T - t0)``):

* Binary variables ``c[e, tau] in {0, 1}`` enforce per-LCT matching and link
  visibility ``c[e, tau] <= visible[t0 + tau, e]``.
* Exact causal ATP readiness ``a[e, tau] in [0, 1]``:
  - ``a[e, tau] = 0`` if ``tau < d_e - age[e]``,
  - ``a[e, tau] <= c[e, l]`` for all ``l in [max(0, tau - d_e), tau]`` otherwise.
  Because ``c`` is binary and the objective is non-decreasing in ``a``, ``a``
  integrally equals ``prod_l c[e, l]`` without extra binary branching.
* Source-aggregated multi-commodity flow ``f[g, (i, j), tau] >= 0`` and served
  demand ``y[g, v, tau] >= 0`` enforce exact flow conservation, gateway supply,
  satellite demand, and bidirectional LISL capacity ``sum_g f <= sum_e C_e * a``.

Modes exposed in ``baselines.py``:
- ``myopic_milp``: 1-slot instantaneous MCF MILP (``W=1, ignore_atp=True``)
  followed by the environment's causal ATP + LP replay. Exact snapshot upper
  bound when ``d_e = 0``; tests whether exact per-slot optimization suffices
  without temporal ATP lookahead when ``d_e > 0``.
- ``rolling_milp``: causal receding-horizon ATP-aware MILP (default ``W=4``,
  ``forecast_mode='hold'`` — holds current observed ``gateway_gbps[t0]`` and
  ``demand_gbps[t0]`` constant across the lookahead window, ZERO future traffic
  leakage; uses known orbital geometry lookahead).
- ``clairvoyant_rolling_milp``: offline receding-horizon reference (``W=4``,
  ``forecast_mode='clairvoyant'`` — uses true future traffic in window).
"""
from __future__ import annotations
from dataclasses import dataclass
import time
import numpy as np
from scipy import sparse
from scipy.optimize import Bounds, LinearConstraint, milp
from .atp import ATPState
from .scenario import Trace

_EPS = 1e-10


@dataclass
class MILPResult:
    first_action: np.ndarray
    window_actions: np.ndarray
    flow_gbit: float
    status: int
    message: str
    mip_gap: float = float("nan")
    solve_ms: float = 0.0
    failed: bool = False


def solve_window_milp(
    trace: Trace,
    t0: int,
    horizon_w: int = 4,
    initial_state: ATPState | None = None,
    *,
    ignore_atp: bool = False,
    forecast_mode: str = "hold",
    setup_penalty: float = 0.0,
    reward_reference_gbps: float = 20.0,
    time_limit: float = 0.5,
    mip_rel_gap: float = 1e-3,
    tie_break_scale: float = 1e-6,
) -> MILPResult:
    """Solve the joint Matching + ATP + MCF MILP on ``[t0, min(T, t0 + horizon_w))``."""
    if not (0 <= t0 < trace.horizon):
        raise ValueError("Invalid start slot t0")
    if horizon_w < 1:
        raise ValueError("horizon_w must be >= 1")
    if forecast_mode not in {"hold", "clairvoyant"}:
        raise ValueError("forecast_mode must be 'hold' or 'clairvoyant'")

    w_len = min(int(horizon_w), trace.horizon - t0)
    state = ATPState.fresh(trace.num_edges) if initial_state is None else initial_state
    s_num = trace.num_satellites
    n_term = trace.num_terminals
    n_edge = trace.num_edges
    sat = trace.terminal_satellite
    edge_terms = trace.edge_terminals
    edge_sat = sat[edge_terms]
    delays = np.zeros(n_edge, dtype=np.int64) if ignore_atp else trace.delay_slots

    # --- Index variables cleanly ---
    # 1. Binary c[tau, e] for visible positive-capacity links
    c_var: dict[tuple[int, int], int] = {}
    obj_list: list[float] = []
    lb_list: list[float] = []
    ub_list: list[float] = []
    integ_list: list[int] = []

    def add_var(cost: float, lb: float, ub: float, is_int: bool) -> int:
        idx = len(obj_list)
        obj_list.append(float(cost))
        lb_list.append(float(lb))
        ub_list.append(float(ub))
        integ_list.append(1 if is_int else 0)
        return idx

    for tau in range(w_len):
        t = t0 + tau
        vis = trace.visible[t]
        caps = trace.capacity_gbps[t]
        for e in range(n_edge):
            if vis[e] and caps[e] > _EPS:
                # Tiny tie-break (<= 1e-6 Gbit) prefers keeping active links & high-rate links
                # when multiple matchings achieve identical flow (or during pure acquisition).
                held_bonus = 1.5 if (tau == 0 and state.previous[e] > 0) else 1.0
                tie = float(tie_break_scale) * float(caps[e]) * held_bonus
                c_var[(tau, e)] = add_var(-tie, 0.0, 1.0, True)

    # 2. Readiness variables / mapping a_var[(tau, e)] -> var index
    a_var: dict[tuple[int, int], int] = {}
    atp_rows_r: list[int] = []
    atp_rows_c: list[int] = []
    atp_rows_v: list[float] = []
    atp_ub: list[float] = []
    row_cursor = 0

    def add_le_row(cols: list[int], vals: list[float], rhs: float):
        nonlocal row_cursor
        for col_i, val_i in zip(cols, vals):
            atp_rows_r.append(row_cursor)
            atp_rows_c.append(col_i)
            atp_rows_v.append(val_i)
        atp_ub.append(rhs)
        row_cursor += 1

    # LCT matching constraints: sum_{e incident to term} c[tau, e] <= 1
    for tau in range(w_len):
        for term in range(n_term):
            inc = [
                c_var[(tau, e)]
                for e in range(n_edge)
                if (tau, e) in c_var and (edge_terms[e, 0] == term or edge_terms[e, 1] == term)
            ]
            if len(inc) > 1:
                add_le_row(inc, [1.0] * len(inc), 1.0)
            # Note: if len(inc) == 1, variable upper bound 1.0 already enforces <= 1.

    # Causal ATP readiness constraints
    for tau in range(w_len):
        for e in range(n_edge):
            if (tau, e) not in c_var:
                continue
            d_e = int(delays[e])
            if d_e <= 0:
                a_var[(tau, e)] = c_var[(tau, e)]
                continue
            if tau < d_e - int(state.age[e]):
                continue  # Physically impossible to complete ATP by step tau
            l_start = max(0, tau - d_e)
            req_steps = list(range(l_start, tau + 1))
            if any((l_step, e) not in c_var for l_step in req_steps):
                continue  # Link invisible on a required acquisition slot
            if len(req_steps) == 1:
                # e.g. tau == 0 and state.age[e] >= d_e: ready iff c[0, e] == 1
                a_var[(tau, e)] = c_var[(tau, e)]
            else:
                a_idx = add_var(0.0, 0.0, 1.0, False)
                a_var[(tau, e)] = a_idx
                for l_step in req_steps:
                    # a[tau, e] - c[l_step, e] <= 0
                    add_le_row([a_idx, c_var[(l_step, e)]], [1.0, -1.0], 0.0)

    # Optional setup penalty b[tau, e] >= c[tau, e] - c[tau-1, e]
    if setup_penalty > 0.0:
        pen_gbit = setup_penalty * trace.slot_seconds * reward_reference_gbps
        for tau in range(w_len):
            for e in range(n_edge):
                c_cur = c_var.get((tau, e))
                if c_cur is None:
                    continue
                if tau == 0:
                    if state.previous[e] == 0:
                        obj_list[c_cur] += pen_gbit  # Minimize -Gbit + pen_gbit * b
                else:
                    c_prev = c_var.get((tau - 1, e))
                    if c_prev is None:
                        obj_list[c_cur] += pen_gbit
                    else:
                        b_idx = add_var(pen_gbit, 0.0, 1.0, False)
                        # c[tau, e] - c[tau-1, e] - b[tau, e] <= 0
                        add_le_row([c_cur, c_prev, b_idx], [1.0, -1.0, -1.0], 0.0)

    # 3. Source-aggregated Multi-Commodity Flow variables & constraints per step tau
    eq_rows_r: list[int] = []
    eq_rows_c: list[int] = []
    eq_rows_v: list[float] = []
    eq_rhs: list[float] = []
    eq_cursor = 0

    def add_eq_row(cols: list[int], vals: list[float], rhs: float = 0.0):
        nonlocal eq_cursor
        for col_i, val_i in zip(cols, vals):
            eq_rows_r.append(eq_cursor)
            eq_rows_c.append(col_i)
            eq_rows_v.append(val_i)
        eq_rhs.append(rhs)
        eq_cursor += 1

    y_vars: list[int] = []
    slot_sec = float(trace.slot_seconds)

    for tau in range(w_len):
        t_geom = t0 + tau
        t_traf = t0 if forecast_mode == "hold" else (t0 + tau)
        supply = trace.gateway_gbps[t_traf]
        demand = trace.demand_gbps[t_traf]
        caps = trace.capacity_gbps[t_geom]

        gateways = [int(g) for g in np.flatnonzero(supply > _EPS)]
        targets = [int(v) for v in np.flatnonzero(demand > _EPS)]
        if not gateways or not targets:
            continue

        # Ready-eligible edges grouped by directed satellite arc (i, j)
        arc_edges: dict[tuple[int, int], list[tuple[int, float]]] = {}
        for e in range(n_edge):
            a_idx = a_var.get((tau, e))
            if a_idx is None:
                continue
            i, j = int(edge_sat[e, 0]), int(edge_sat[e, 1])
            r = float(caps[e])
            arc_edges.setdefault((i, j), []).append((a_idx, r))
            arc_edges.setdefault((j, i), []).append((a_idx, r))
        if not arc_edges:
            continue

        dir_arcs = sorted(arc_edges.keys())
        arc_max_cap = {arc: sum(r for _, r in arc_edges[arc]) for arc in dir_arcs}

        # Flow f[g, arc] and delivered rate y[g, v]
        f_var: dict[tuple[int, tuple[int, int]], int] = {}
        y_step: dict[tuple[int, int], int] = {}
        target_set = set(targets)

        for g in gateways:
            q_g = float(supply[g])
            for arc in dir_arcs:
                if arc[1] == g:
                    continue  # Never route gateway g's own commodity back into g
                ub_f = min(q_g, arc_max_cap[arc])
                f_var[(g, arc)] = add_var(0.0, 0.0, ub_f, False)
            for v in targets:
                if v == g:
                    continue
                ub_y = min(q_g, float(demand[v]))
                y_idx = add_var(-slot_sec, 0.0, ub_y, False)  # Minimize -slot_sec * y
                y_step[(g, v)] = y_idx
                y_vars.append(y_idx)

            # Gateway supply bound: sum_{v != g} y[g, v] <= supply[g]
            g_ys = [y_step[(g, v)] for v in targets if v != g]
            if g_ys:
                add_le_row(g_ys, [1.0] * len(g_ys), q_g)

            # Flow conservation at every non-gateway node v != g:
            # sum_u f[g, (u, v)] - sum_w f[g, (v, w)] - y[g, v] == 0
            for v in range(s_num):
                if v == g:
                    continue
                cols_fc: list[int] = []
                vals_fc: list[float] = []
                for arc in dir_arcs:
                    if arc[1] == v and (g, arc) in f_var:
                        cols_fc.append(f_var[(g, arc)])
                        vals_fc.append(1.0)
                    elif arc[0] == v and (g, arc) in f_var:
                        cols_fc.append(f_var[(g, arc)])
                        vals_fc.append(-1.0)
                if v in target_set and (g, v) in y_step:
                    cols_fc.append(y_step[(g, v)])
                    vals_fc.append(-1.0)
                if cols_fc:
                    add_eq_row(cols_fc, vals_fc, 0.0)

        # Target demand bound: sum_{g != v} y[g, v] <= demand[v]
        for v in targets:
            v_ys = [y_step[(g, v)] for g in gateways if (g, v) in y_step]
            if len(v_ys) > 1:
                add_le_row(v_ys, [1.0] * len(v_ys), float(demand[v]))

        # Directed arc capacity coupling: sum_g f[g, arc] - sum_e C_e * a[tau, e] <= 0
        for arc in dir_arcs:
            f_cols = [f_var[(g, arc)] for g in gateways if (g, arc) in f_var]
            if not f_cols:
                continue
            cols_cap = list(f_cols)
            vals_cap = [1.0] * len(f_cols)
            for a_idx, r in arc_edges[arc]:
                cols_cap.append(a_idx)
                vals_cap.append(-r)
            add_le_row(cols_cap, vals_cap, 0.0)

    n_vars = len(obj_list)
    window_actions = np.zeros((w_len, n_edge), dtype=np.int8)
    if n_vars == 0:
        return MILPResult(window_actions[0].copy(), window_actions, 0.0, 0, "No visible links")

    constraints = []
    if row_cursor > 0:
        A_le = sparse.csc_matrix((atp_rows_v, (atp_rows_r, atp_rows_c)), shape=(row_cursor, n_vars))
        constraints.append(LinearConstraint(A_le, -np.inf, np.asarray(atp_ub, dtype=float)))
    if eq_cursor > 0:
        A_eq = sparse.csc_matrix((eq_rows_v, (eq_rows_r, eq_rows_c)), shape=(eq_cursor, n_vars))
        rhs_arr = np.asarray(eq_rhs, dtype=float)
        constraints.append(LinearConstraint(A_eq, rhs_arr, rhs_arr))

    t_solve0 = time.perf_counter()
    res = milp(
        c=np.asarray(obj_list, dtype=float),
        integrality=np.asarray(integ_list, dtype=np.int8),
        bounds=Bounds(np.asarray(lb_list, dtype=float), np.asarray(ub_list, dtype=float)),
        constraints=constraints,
        options={"time_limit": float(time_limit), "mip_rel_gap": float(mip_rel_gap)},
    )
    solve_ms = (time.perf_counter() - t_solve0) * 1000.0
    raw_gap = getattr(res, "mip_gap", None)
    mip_gap = float(raw_gap) if raw_gap is not None else float("nan")
    if res.x is None:
        return MILPResult(
            first_action=window_actions[0].copy(),
            window_actions=window_actions,
            flow_gbit=0.0,
            status=int(res.status),
            message=str(res.message),
            mip_gap=mip_gap,
            solve_ms=solve_ms,
            failed=True,
        )

    x = np.asarray(res.x, dtype=float)
    for (tau, e), idx in c_var.items():
        if x[idx] > 0.5:
            window_actions[tau, e] = 1
    flow_gbit = float(slot_sec * sum(x[idx] for idx in y_vars)) if y_vars else 0.0
    return MILPResult(
        first_action=window_actions[0].copy(),
        window_actions=window_actions,
        flow_gbit=flow_gbit,
        status=int(res.status),
        message=str(res.message),
        mip_gap=mip_gap,
        solve_ms=solve_ms,
        failed=False,
    )


def choose_myopic_milp(env, *, time_limit: float = 0.15, mip_rel_gap: float = 1e-2) -> np.ndarray:
    """1-slot Joint Matching + MCF MILP (instantaneous capacity) + common ATP replay."""
    out = solve_window_milp(
        env.trace,
        env.t,
        horizon_w=1,
        initial_state=env.state,
        ignore_atp=True,
        forecast_mode="hold",
        setup_penalty=env.setup_penalty,
        reward_reference_gbps=env.reward_reference_gbps,
        time_limit=time_limit,
        mip_rel_gap=mip_rel_gap,
    )
    return out.first_action


def choose_rolling_milp(
    env,
    *,
    horizon_w: int | None = None,
    forecast_mode: str = "hold",
    time_limit: float = 0.25,
    mip_rel_gap: float = 1e-2,
    tie_break_scale: float = 1e-6,
) -> np.ndarray:
    """Receding-horizon ATP-aware Joint Matching + MCF MILP."""
    if horizon_w is None:
        max_d = int(np.max(env.trace.delay_slots)) if env.trace.num_edges else 2
        horizon_w = min(max(4, max_d + 2), max(4, int(env.preview_slots)))
        horizon_w = min(horizon_w, 4)  # Keep per-slot solve crisp for 16-24 satellites
    out = solve_window_milp(
        env.trace,
        env.t,
        horizon_w=horizon_w,
        initial_state=env.state,
        ignore_atp=False,
        forecast_mode=forecast_mode,
        setup_penalty=env.setup_penalty,
        reward_reference_gbps=env.reward_reference_gbps,
        time_limit=time_limit,
        mip_rel_gap=mip_rel_gap,
        tie_break_scale=tie_break_scale,
    )
    env.last_milp_result = out
    return out.first_action
