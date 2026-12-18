"""Explicitly synthetic, reproducible LEO-style contact/traffic traces.

This is NOT a Starlink orbital simulation. TLE-generated traces are supported
separately by scripts/make_tle_trace.py (optional dependency sgp4).
"""
from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
import numpy as np


@dataclass
class Trace:
    num_satellites: int
    terminal_satellite: np.ndarray  # [N]
    edge_terminals: np.ndarray      # [E,2], undirected physical LCT pairs
    visible: np.ndarray             # [T,E] binary
    capacity_gbps: np.ndarray       # [T,E]
    gateway_gbps: np.ndarray        # [T,S]
    demand_gbps: np.ndarray         # [T,S]
    delay_slots: np.ndarray         # [E] non-negative ints
    slot_seconds: float = 10.0
    label: str = "synthetic"

    def __post_init__(self):
        self.terminal_satellite = np.asarray(self.terminal_satellite, dtype=np.int64)
        self.edge_terminals = np.asarray(self.edge_terminals, dtype=np.int64)
        self.visible = np.asarray(self.visible, dtype=np.int8)
        self.capacity_gbps = np.asarray(self.capacity_gbps, dtype=np.float64)
        self.gateway_gbps = np.asarray(self.gateway_gbps, dtype=np.float64)
        self.demand_gbps = np.asarray(self.demand_gbps, dtype=np.float64)
        self.delay_slots = np.asarray(self.delay_slots, dtype=np.int64)
        self.validate()

    @property
    def horizon(self):
        return int(self.visible.shape[0])

    @property
    def num_edges(self):
        return int(self.edge_terminals.shape[0])

    @property
    def num_terminals(self):
        return int(self.terminal_satellite.size)

    def validate(self):
        s, n, e = self.num_satellites, self.terminal_satellite.size, self.edge_terminals.shape[0]
        if s < 2 or n < 2 or e < 1 or self.visible.ndim != 2 or self.visible.shape[0] < 1:
            raise ValueError("Need >=2 satellites, >=2 terminals, >=1 edge and >=1 slot")
        t = self.visible.shape[0]
        if self.edge_terminals.shape != (e, 2) or self.visible.shape != (t, e):
            raise ValueError("Invalid edge/visibility shape")
        if self.capacity_gbps.shape != (t,e) or self.delay_slots.shape != (e,):
            raise ValueError("Invalid capacity/delay shape")
        if self.gateway_gbps.shape != (t,s) or self.demand_gbps.shape != (t,s):
            raise ValueError("Invalid gateway/demand shape")
        if not np.all((self.visible == 0) | (self.visible == 1)):
            raise ValueError("Visibility must be binary")
        if np.any(self.edge_terminals < 0) or np.any(self.edge_terminals >= n):
            raise ValueError("Edge endpoints out of bounds")
        if np.any(self.terminal_satellite < 0) or np.any(self.terminal_satellite >= s):
            raise ValueError("Terminal satellite indices invalid")
        if np.any(self.edge_terminals[:,0] == self.edge_terminals[:,1]):
            raise ValueError("Cannot link a terminal to itself")
        su = self.terminal_satellite[self.edge_terminals[:,0]]
        sv = self.terminal_satellite[self.edge_terminals[:,1]]
        if np.any(su == sv):
            raise ValueError("Inter-satellite link cannot connect terminals on same satellite")
        pairs = [tuple(sorted(map(int,p))) for p in self.edge_terminals]
        if len(pairs) != len(set(pairs)):
            raise ValueError("Duplicate undirected link")
        if np.any(self.delay_slots < 0) or self.slot_seconds <= 0:
            raise ValueError("Invalid ATP/slot time")
        if any(np.any(~np.isfinite(x)) or np.any(x < 0) for x in (self.capacity_gbps,self.gateway_gbps,self.demand_gbps)):
            raise ValueError("Rates must be finite and nonnegative")
        if np.any((self.visible == 0) & (self.capacity_gbps > 0)):
            raise ValueError("Invisible link cannot have positive capacity")

    def save(self, path: str | Path):
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(path, num_satellites=self.num_satellites,
            terminal_satellite=self.terminal_satellite, edge_terminals=self.edge_terminals,
            visible=self.visible, capacity_gbps=self.capacity_gbps,
            gateway_gbps=self.gateway_gbps, demand_gbps=self.demand_gbps,
            delay_slots=self.delay_slots, slot_seconds=self.slot_seconds, label=self.label)

    @classmethod
    def load(cls, path: str | Path):
        with np.load(path, allow_pickle=False) as data:
            return cls(num_satellites=int(data['num_satellites']),
                terminal_satellite=data['terminal_satellite'], edge_terminals=data['edge_terminals'],
                visible=data['visible'], capacity_gbps=data['capacity_gbps'],
                gateway_gbps=data['gateway_gbps'], demand_gbps=data['demand_gbps'],
                delay_slots=data['delay_slots'], slot_seconds=float(data['slot_seconds']),
                label=str(data['label']))


def _dynamic_mesh_trace(num_satellites: int, horizon: int, seed: int,
                        slot_seconds: float, atp_seconds: float,
                        extra_chords: bool) -> Trace:
    """Two-plane dynamic mesh with intra-plane outages, inter-plane handovers, and moving hotspots.

    Designed so static ring-holding heuristics cannot saturate the network:
    every LCT has competing intra-plane and inter-plane candidates with
    asymmetric contact durations and shifting traffic hotspots.
    """
    if num_satellites < 6 or horizon < 1:
        raise ValueError("dynamic_mesh requires >=6 satellites and >=1 slot")
    rng = np.random.default_rng(seed)
    s = num_satellites
    p = s // 2
    p1 = s - p
    terminal_sat = np.repeat(np.arange(s), 2)
    seen: set[tuple[int, int]] = set()
    edge_pairs: list[tuple[int, int]] = []
    kinds: list[str] = []

    def add_edge(u: int, v: int, kind: str):
        if terminal_sat[u] == terminal_sat[v]:
            return
        key = (min(u, v), max(u, v))
        if key in seen:
            return
        seen.add(key)
        edge_pairs.append((u, v))
        kinds.append(kind)

    # 1. Intra-plane rings (plane 0: 0..p-1, plane 1: p..s-1)
    for k in range(p):
        add_edge(2 * k + 1, 2 * ((k + 1) % p), 'intra')
    for k in range(p1):
        a = p + k
        b = p + ((k + 1) % p1)
        add_edge(2 * a + 1, 2 * b, 'intra')

    # 2. Inter-plane cross-links competing for the same LCTs
    for k in range(p):
        b0 = p + (k % p1)
        b1 = p + ((k + 1) % p1)
        add_edge(2 * k + 1, 2 * b0 + 1, 'inter')
        add_edge(2 * k, 2 * b1, 'inter')

    # 3. Optional skip-2 chords inside each plane
    if extra_chords and p >= 4:
        for k in range(p):
            add_edge(2 * k + 1, 2 * ((k + 2) % p), 'chord')
        if p1 >= 4:
            for k in range(p1):
                a = p + k
                b = p + ((k + 2) % p1)
                add_edge(2 * a + 1, 2 * b, 'chord')

    edges = np.array(edge_pairs, dtype=np.int64)
    e = len(edges)
    time = np.arange(horizon)
    visible = np.zeros((horizon, e), dtype=np.int8)
    rates = np.zeros((horizon, e), dtype=np.float64)
    for j, kind in enumerate(kinds):
        phase = int(rng.integers(0, 16))
        if kind == 'intra':
            # Half the intra-plane links experience periodic eclipse/handover outages
            vis = ((time + phase) % 20 < 14) if (j % 2 == 1) else np.ones(horizon, dtype=bool)
            base_rate = float(rng.uniform(6.0, 9.5))
        elif kind == 'inter':
            vis = ((time + phase) % 16 < 11)
            base_rate = float(rng.uniform(9.0, 14.0))
        else:
            vis = ((time + phase) % 18 < 10)
            base_rate = float(rng.uniform(10.0, 15.0))
        visible[:, j] = vis.astype(np.int8)
        rate_mod = 1.0 + 0.15 * np.sin(2 * np.pi * (time + phase) / max(12, horizon))
        rates[:, j] = np.where(vis, base_rate * rate_mod, 0.0)

    supply = np.zeros((horizon, s), dtype=np.float64)
    demand = np.zeros((horizon, s), dtype=np.float64)
    gateways = sorted({0, p})
    for sat_id in gateways:
        supply[:, sat_id] = 22.0 + 2.0 * np.sin(2 * np.pi * (time + sat_id) / max(horizon, 12))
    hotspot_offset = int(rng.integers(0, s))
    for t in range(horizon):
        center = (hotspot_offset + 3 * (t // 15)) % s
        hot = {center, (center + 1) % s, (center - 1) % s}
        for i in range(s):
            if i in gateways:
                continue
            base_d = 1.8 + 0.6 * np.sin(2 * np.pi * t / max(12, horizon) + i)
            demand[t, i] = base_d + (6.5 if i in hot else 0.0)

    delays = np.full(e, int(np.ceil(atp_seconds / slot_seconds - 1e-12)), dtype=np.int64)
    return Trace(s, terminal_sat, edges, visible, rates, supply, demand, delays,
                 slot_seconds=slot_seconds, label=f'dynamic_mesh_seed_{seed}')


def synthetic_trace(num_satellites: int = 8, horizon: int = 24, seed: int = 0,
                    slot_seconds: float = 10.0, atp_seconds: float = 20.0,
                    extra_chords: bool = True, chord_delay_reduction: bool = False,
                    topology: str = 'ring') -> Trace:
    """Synthetic reproducible LEO contact/traffic trace.

    Supported ``topology`` values:
    * ``'ring'``: ring + optional skip-2 chords (original v0.1/v0.2 benchmark).
    * ``'dynamic_mesh'``: two-plane mesh with competing intra/inter-plane links,
      periodic outages, and moving traffic hotspots.
    """
    if topology == 'dynamic_mesh':
        return _dynamic_mesh_trace(num_satellites, horizon, seed, slot_seconds, atp_seconds, extra_chords)
    if topology != 'ring':
        raise ValueError(f"Unknown topology: {topology!r} (expected 'ring' or 'dynamic_mesh')")
    if num_satellites < 4 or horizon < 1:
        raise ValueError("Synthetic trace needs >=4 satellites and >=1 slot")
    rng = np.random.default_rng(seed)
    s = num_satellites
    terminal_sat = np.repeat(np.arange(s), 2)
    edge_pairs, is_chord = [], []
    for i in range(s):
        edge_pairs.append((2*i+1, 2*((i+1)%s)))  # outbound i to inbound i+1
        is_chord.append(False)
    if extra_chords:
        for i in range(s):
            edge_pairs.append((2*i+1, 2*((i+2)%s)))
            is_chord.append(True)
    edges = np.array(edge_pairs, dtype=np.int64)
    e = len(edges)
    time = np.arange(horizon)
    visible = np.zeros((horizon,e),dtype=np.int8)
    rates = np.zeros((horizon,e),dtype=np.float64)
    for j, chord in enumerate(is_chord):
        phase = int(rng.integers(0,12))
        if chord:
            vis = ((time + phase) % 18 < 11)
            base_rate = float(rng.uniform(5,12))
        else:
            vis = np.ones(horizon, dtype=bool)
            # brief, unsynchronized outages on some long-lived ring edges
            if j % 4 == 3:
                vis = ((time + phase) % 26 < 23)
            base_rate = float(rng.uniform(7,11))
        visible[:,j] = vis.astype(np.int8)
        rate_mod = 1.0 + 0.12 * np.sin(2*np.pi*(time+phase)/max(12,horizon))
        rates[:,j] = np.where(vis,base_rate*rate_mod,0.0)
    supply = np.zeros((horizon,s),dtype=np.float64)
    demand = np.zeros((horizon,s),dtype=np.float64)
    gateways = sorted(set([0,s//2]))
    for sat in gateways:
        supply[:,sat] = 16.0 + 2*np.sin(2*np.pi*(time+sat)/max(horizon,12))
    for i in range(s):
        if i in gateways: continue
        phase = rng.uniform(0, 2*np.pi)
        block = ((time//6 + i//2) % 3 == 0).astype(float)
        demand[:,i] = 2.5 + 3*block + 1.0*np.sin(2*np.pi*time/max(12,horizon)+phase)
    delays = np.full(e, int(np.ceil(atp_seconds/slot_seconds-1e-12)), dtype=np.int64)
    if extra_chords and chord_delay_reduction:
        delays[s:] = np.maximum(0,delays[s:]-1)
    return Trace(s, terminal_sat,edges,visible,rates,supply,demand,delays,
        slot_seconds=slot_seconds,label=f'synthetic_seed_{seed}')
