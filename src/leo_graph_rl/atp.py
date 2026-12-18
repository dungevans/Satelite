"""Causal discrete ATP: reserve now, transmit only after d previous slots.

c[e,t]: reservation (occupies terminals), b[e,t]: acquisition begins,
a[e,t]: ready-to-transmit; before t, h[e] counts consecutive c=1 slots.
"""
from __future__ import annotations
from dataclasses import dataclass
import numpy as np


@dataclass
class ATPState:
    previous: np.ndarray
    age: np.ndarray

    @classmethod
    def fresh(cls, e: int):
        return cls(np.zeros(e,dtype=np.int8),np.zeros(e,dtype=np.int64))

    def copy(self):
        return ATPState(self.previous.copy(),self.age.copy())


def validate_matching(edge_terminals: np.ndarray, visible: np.ndarray, choice: np.ndarray) -> None:
    edges = np.asarray(edge_terminals,dtype=int)
    c = np.asarray(choice)
    v = np.asarray(visible)
    if c.shape != (len(edges),) or not np.all((c==0)|(c==1)):
        raise ValueError("Action must be one binary decision per physical link")
    if v.shape != c.shape or np.any(c > v):
        raise ValueError("Action contains invisible links")
    picked = edges[c.astype(bool)].reshape(-1)
    if len(picked)!=len(set(map(int,picked))):
        raise ValueError("One LCT cannot be reserved by two links")


def project_to_matching(edge_terminals: np.ndarray, visible: np.ndarray, choice: np.ndarray,
                        priority: np.ndarray | None = None) -> np.ndarray:
    """Deterministically map ANY 0/1 vector to a feasible matching.

    Used only for API-compatibility mode (e.g. Gymnasium ``check_env``); the
    research pipeline keeps strict validation. Invisible links are dropped and
    terminal conflicts are resolved in descending ``priority`` (ties: lower
    edge index first).
    """
    edges = np.asarray(edge_terminals, dtype=int)
    raw = np.asarray(choice)
    if raw.shape != (len(edges),):
        raise ValueError("Action must be one decision per physical link")
    want = (raw > 0.5) & (np.asarray(visible) > 0)
    order = np.flatnonzero(want)
    if priority is not None and order.size:
        order = order[np.argsort(-np.asarray(priority)[order], kind='stable')]
    used = set()
    out = np.zeros(len(edges), dtype=np.int8)
    for e in order:
        u, v = int(edges[e, 0]), int(edges[e, 1])
        if u in used or v in used:
            continue
        out[e] = 1
        used.update((u, v))
    return out


def transition(state: ATPState, choice: np.ndarray, delay_slots: np.ndarray):
    c = np.asarray(choice,dtype=np.int8)
    d = np.asarray(delay_slots,dtype=np.int64)
    if c.shape != d.shape or state.age.shape != d.shape or state.previous.shape != d.shape:
        raise ValueError("ATP shapes inconsistent")
    if np.any(d<0) or not np.all((c==0)|(c==1)):
        raise ValueError("ATP requires binary decisions and nonnegative delays")
    b = (c.astype(bool) & ~state.previous.astype(bool)).astype(np.int8)
    a = (c.astype(bool) & (state.age >= d)).astype(np.int8)
    age_next = np.where(c==1,np.minimum(d,state.age+1),0)
    return ATPState(c.copy(),age_next.astype(np.int64)),b,a
