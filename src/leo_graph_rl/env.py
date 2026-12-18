"""Gymnasium-compatible, snapshot-step, masked matching environment.

One RL action = a *whole* terminal matching for one 10 s (or configured) slot.
The actor samples that matching sequentially with a STOP token and masks.
Invalid raw MultiBinary actions are rejected (``action_mode='strict'``, the
default used for all training/evaluation), not repaired silently.
``action_mode='project'`` exists only for API checks such as Gymnasium
``check_env``: it maps any binary vector to a feasible matching and reports
``info['action_repaired']``.

State variables: previous reservation c_{t-1}, age h_t, LP shadow price at t-1
(for ready links) and its projection onto not-ready candidate links (dual
potential). Reward: serviced data AFTER ATP readiness + routing/LP.

Observation version 2 (v0.2) is scale-free: all rates are divided by a fixed
``rate_scale_gbps`` and global features use per-satellite means / ratios, so
the same network can be applied to 16 or 128 satellites. Checkpoints trained
with observation version 1 are NOT compatible.
"""
from __future__ import annotations
from dataclasses import dataclass
import numpy as np
from .compat import gym, spaces
from .scenario import Trace, synthetic_trace
from .atp import ATPState, validate_matching, project_to_matching, transition
from .routing import evaluate, candidate_potential

OBS_VERSION = 3
NODE_DIM = 5
EDGE_DIM = 11
GLOBAL_DIM = 5
# Edge feature column order (kept here so baselines/tests can index by name).
EDGE_FEATURES = ('visible', 'capacity', 'atp_progress', 'previous', 'delay',
                 'price', 'price_observed', 'future_visible', 'ready_if_kept',
                 'dual_potential', 'edge_load')


@dataclass
class ExportedState:
    t: int
    atp: ATPState
    price: np.ndarray
    price_observed: np.ndarray
    potential: np.ndarray | None = None
    edge_load: np.ndarray | None = None

    def copy(self):
        return ExportedState(self.t, self.atp.copy(), self.price.copy(), self.price_observed.copy(),
                             None if self.potential is None else self.potential.copy(),
                             None if self.edge_load is None else self.edge_load.copy())


class ATPLaserEnv(gym.Env):
    """Partial snapshot view with known *geometry* lookahead, no future traffic.

    Observation contains edge_index (immutable for each trace), plus node/edge
    features and visibility. State is Markov for deterministic supplied traces;
    observation is partial if future demand is stochastic.
    """
    metadata = {'render_modes': ['ansi']}

    def __init__(self, trace: Trace | None = None, *, num_satellites: int = 8,
                 horizon: int = 24, atp_seconds: float = 20.0,
                 slot_seconds: float = 10.0, extra_chords: bool = True,
                 chord_delay_reduction: bool = False, topology: str = 'ring',
                 reward_reference_gbps: float = 20.0,
                 rate_scale_gbps: float | None = None,
                 setup_penalty: float = 0.0, unmet_penalty: float = 0.0,
                 preview_slots: int = 3, hide_dual: bool = False, hide_atp: bool = False,
                 hide_atp_progress: bool = False, hide_recent_use: bool = False,
                 hide_lp_load: bool = False, action_mode: str = 'strict', seed: int = 0):
        super().__init__()
        if reward_reference_gbps <= 0 or preview_slots < 1:
            raise ValueError('Reward reference > 0 and preview slots >= 1 required')
        if action_mode not in ('strict', 'project'):
            raise ValueError("action_mode must be 'strict' or 'project'")
        self._fixed_trace = trace
        self._synthetic_kwargs = dict(num_satellites=num_satellites, horizon=horizon,
                                      atp_seconds=atp_seconds, slot_seconds=slot_seconds,
                                      extra_chords=extra_chords,
                                      chord_delay_reduction=chord_delay_reduction,
                                      topology=topology)
        self._seed_source = np.random.default_rng(seed)
        self.reward_reference_gbps = reward_reference_gbps
        # Fixed feature scale (Gbps); NEVER recomputed from the test trace.
        self.rate_scale_gbps = float(rate_scale_gbps or reward_reference_gbps)
        if self.rate_scale_gbps <= 0:
            raise ValueError('rate_scale_gbps must be > 0')
        self.setup_penalty = setup_penalty
        self.unmet_penalty = unmet_penalty
        self.preview_slots = preview_slots
        self.hide_dual = hide_dual
        self.hide_atp = hide_atp
        self.hide_atp_progress = bool(hide_atp_progress)
        self.hide_recent_use = bool(hide_recent_use)
        self.hide_lp_load = hide_lp_load
        self.action_mode = action_mode
        self.trace = trace if trace is not None else synthetic_trace(seed=seed, **self._synthetic_kwargs)
        self._build_spaces()
        self._clear_state()
        self.last_info = {}

    def _build_spaces(self):
        tr = self.trace
        self.action_space = spaces.MultiBinary(tr.num_edges)
        big = np.float32(1e6)
        self.observation_space = spaces.Dict({
            'node_features': spaces.Box(-big, big, (tr.num_terminals, NODE_DIM), np.float32),
            'edge_features': spaces.Box(-big, big, (tr.num_edges, EDGE_DIM), np.float32),
            'edge_index': spaces.Box(0, tr.num_terminals - 1, (2, tr.num_edges), np.int64),
            'terminal_satellite': spaces.Box(0, max(1, tr.num_satellites - 1), (tr.num_terminals,), np.int64),
            'global_features': spaces.Box(-big, big, (GLOBAL_DIM,), np.float32),
            'action_mask': spaces.Box(0, 1, (tr.num_edges,), np.int8),
        })

    def _clear_state(self):
        e = self.trace.num_edges
        self.state = ATPState.fresh(e)
        self.price = np.zeros(e, dtype=float)
        self.price_observed = np.zeros(e, dtype=np.int8)
        self.potential = np.zeros(e, dtype=float)
        self.edge_load = np.zeros(e, dtype=float)
        self.t = 0

    def reset(self, *, seed=None, options=None):
        super().reset(seed=seed)
        options = {} if options is None else options
        if self._fixed_trace is None:
            trace_seed = int(seed) if seed is not None else int(self._seed_source.integers(2**31))
            self.trace = synthetic_trace(seed=trace_seed, **self._synthetic_kwargs)
        else:
            self.trace = self._fixed_trace
        if self.trace.num_edges != self.action_space.n:
            self._build_spaces()
        initial = options.get('initial_state')
        if initial is None:
            self._clear_state()
        else:
            if not isinstance(initial, ExportedState) or not 0 <= initial.t < self.trace.horizon:
                raise ValueError('initial_state requires ExportedState with valid time index')
            self.t = initial.t
            self.state = initial.atp.copy()
            self.price = initial.price.copy()
            self.price_observed = initial.price_observed.copy()
            self.potential = (np.zeros(self.trace.num_edges) if initial.potential is None
                              else initial.potential.copy())
            self.edge_load = (np.zeros(self.trace.num_edges) if initial.edge_load is None
                              else initial.edge_load.copy())
            if any(x.shape != (self.trace.num_edges,) for x in
                   (self.state.previous, self.state.age, self.price, self.price_observed,
                    self.potential, self.edge_load)):
                raise ValueError('initial_state does not match trace edges')
        self.last_info = {}
        return self._observe(), {'trace_id': self.trace.label, 'time_index': self.t}

    def export_state(self):
        return ExportedState(self.t, self.state.copy(), self.price.copy(),
                             self.price_observed.copy(), self.potential.copy(),
                             self.edge_load.copy())

    def _observe(self):
        tr = self.trace
        # At t == horizon (time-limit truncation) we keep the LAST slot's geometry
        # so V(next_obs) used for bootstrapping is evaluated on an in-distribution
        # observation (only the time feature reaches 1.0). No step is allowed then.
        slot = min(self.t, tr.horizon - 1)
        scale = self.rate_scale_gbps
        sat = tr.terminal_satellite
        port_index = np.zeros(tr.num_terminals, dtype=float)
        for s in range(tr.num_satellites):
            ids = np.flatnonzero(sat == s)
            if ids.size > 1:
                port_index[ids] = np.linspace(-1, 1, len(ids))
        gateway = tr.gateway_gbps[slot]
        demand = tr.demand_gbps[slot]
        cap = tr.capacity_gbps[slot]
        visible = tr.visible[slot]
        vis_deg = np.bincount(tr.edge_terminals[visible > 0].reshape(-1), minlength=tr.num_terminals).astype(float) / 4.0
        nodes = np.column_stack([gateway[sat] / scale, demand[sat] / scale,
                                 port_index, vis_deg,
                                 (gateway[sat] > 0).astype(float)]).astype(np.float32)
        d = tr.delay_slots
        next_end = min(tr.horizon, slot + self.preview_slots)
        future_fraction = tr.visible[slot:next_end].mean(axis=0)
        # Proposal Sec. III: h_{e,t} / (d_e + 1) in [0, d/(d+1)].
        atp_progress = self.state.age / (d + 1.0)
        prev = self.state.previous.astype(float)
        price = self.price.copy()
        obs_flag = self.price_observed.astype(float)
        potential = self.potential.copy()
        ready_if_kept = self.state.age >= d  # a_{e,t}=1 if c_{e,t}=1 (eq. ready)
        delay_feat = d / 5.0
        if self.hide_dual:
            price[:] = 0.0; obs_flag[:] = 0.0; potential[:] = 0.0
        if self.hide_atp_progress:
            atp_progress[:] = 0.0; ready_if_kept[:] = False
        if self.hide_recent_use:
            prev[:] = 0.0; obs_flag[:] = 0.0
            delay_feat = np.zeros_like(delay_feat)
        if self.hide_atp:
            atp_progress[:] = 0.0; prev[:] = 0.0; ready_if_kept[:] = False; obs_flag[:] = 0.0
            delay_feat = np.zeros_like(delay_feat)
        lp_load = (np.zeros_like(self.edge_load)
                   if (self.hide_lp_load or self.hide_dual or self.hide_atp or self.hide_recent_use)
                   else self.edge_load)
        edges = np.column_stack([
            visible.astype(float), cap / scale, atp_progress, prev,
            delay_feat, price, obs_flag, future_fraction.astype(float),
            ready_if_kept.astype(float), potential, lp_load / scale,
        ]).astype(np.float32)
        total_gw = float(gateway.sum())
        load = float(demand.sum()) / total_gw if total_gw > 0 else 0.0
        global_feat = np.array([self.t / tr.horizon,
                                float(gateway.mean()) / scale,
                                float(demand.mean()) / scale,
                                min(load, 10.0) / 10.0,
                                float(visible.mean())], dtype=np.float32)
        return dict(node_features=nodes, edge_features=edges,
                    edge_index=tr.edge_terminals.T.copy(),
                    terminal_satellite=tr.terminal_satellite.astype(np.int64).copy(),
                    global_features=global_feat, action_mask=visible.astype(np.int8).copy())

    def step(self, action):
        if self.t >= self.trace.horizon:
            raise RuntimeError('Call reset before stepping after done')
        tr = self.trace
        raw = np.asarray(action)
        repaired = False
        if self.action_mode == 'project':
            c = project_to_matching(tr.edge_terminals, tr.visible[self.t], raw,
                                    priority=tr.capacity_gbps[self.t])
            repaired = bool(raw.shape != c.shape or np.any((raw > 0.5).astype(np.int8) != c))
        else:
            validate_matching(tr.edge_terminals, tr.visible[self.t], raw)
            c = raw.astype(np.int8)
        prev_reserved = self.state.previous.copy()
        self.state, started, ready = transition(self.state, c, tr.delay_slots)
        if np.any(ready > c) or np.any(started > c):
            raise AssertionError('ATP state consistency')
        lp = evaluate(tr, self.t, ready)
        total_demand = float(tr.demand_gbps[self.t].sum())
        ratio = float(lp.throughput_gbps / total_demand) if total_demand > 0 else 1.0
        amount = tr.slot_seconds * lp.throughput_gbps
        b0 = tr.slot_seconds * self.reward_reference_gbps
        reward = (amount / b0 - self.setup_penalty * int(started.sum())
                  - self.unmet_penalty * (1.0 - ratio if total_demand > 0 else 0.0))
        sat = tr.terminal_satellite
        si = sat[tr.edge_terminals[:, 0]]; sj = sat[tr.edge_terminals[:, 1]]
        price_map = lp.congestion_price
        load_map = lp.arc_load_gbps
        self.price = np.array([max(price_map.get((int(i), int(j)), 0.0), price_map.get((int(j), int(i)), 0.0))
                               if ready[e] else 0.0 for e, (i, j) in enumerate(zip(si, sj))], dtype=float)
        self.edge_load = np.array([(load_map.get((int(i), int(j)), 0.0) + load_map.get((int(j), int(i)), 0.0))
                                   if ready[e] else 0.0 for e, (i, j) in enumerate(zip(si, sj))], dtype=float)
        self.price_observed = ready.astype(np.int8).copy()
        self.potential = candidate_potential(tr, self.t, ready, lp)
        dropped = int(np.sum((prev_reserved > 0) & (c == 0)))
        self.last_info = dict(time_index=int(self.t), throughput_gbps=lp.throughput_gbps,
            delivered_gbit=amount, total_demand_gbps=total_demand,
            served_demand_ratio=ratio, starts=int(started.sum()), drops=dropped,
            occupied=int(c.sum()), ready=int(ready.sum()),
            atp_occupancy=int((c - ready).sum()),
            connected_commodities=lp.connected_commodities,
            candidate_commodities=lp.candidate_commodities,
            served_by_source_gbps=lp.served_by_source.copy(),
            served_by_target_gbps=lp.served_by_target.copy(),
            dual_nonzero=int(np.sum(self.price > 0)),
            potential_nonzero=int(np.sum(self.potential > 0)),
            action_repaired=repaired,
            max_arc_violation_gbps=max([0.0] + [lp.arc_load_gbps[a] - v for a, v in lp.arc_capacity_gbps.items()]))
        self.t += 1
        # Finite trace window = time limit, not an absorbing physical state.
        truncated = self.t >= tr.horizon
        return self._observe(), float(reward), False, truncated, self.last_info.copy()

    def render(self):
        return f't={self.t}/{self.trace.horizon}; ' + str(self.last_info)
