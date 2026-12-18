"""Unit tests locking ICISN 2027 revision controls (Mục 4, Mục 5, Mục 7)."""
from __future__ import annotations
import csv
import dataclasses
from pathlib import Path
import sys
import numpy as np
import pytest
import torch
from leo_graph_rl.config import load
from leo_graph_rl.env import ATPLaserEnv, EDGE_FEATURES
from leo_graph_rl.evaluate import load_checkpoint, env_settings
from leo_graph_rl.orbits import _select_gateways
from leo_graph_rl.policy import GraphActorCritic
from leo_graph_rl.scenario import Trace, synthetic_trace
from leo_graph_rl.train import _save

SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from build_tle_dataset import build_suite
from run_icisn_checks import (
    SEEDS,
    _load_seed_matrix,
    _validate_cached_checkpoint,
    compute_2x2_bootstrap,
    replay_two_branches,
)


def _synthetic_mask_trace(horizon: int = 12, visible_slots: tuple[int, ...] = (0, 3)) -> Trace:
    num_sats = 4
    sat_of_term = np.repeat(np.arange(num_sats), 2)
    edge_terms = np.asarray([(0, 2), (1, 4), (3, 6)], dtype=np.int64)
    vis = np.zeros((horizon, 3), dtype=np.int8)
    for t in visible_slots:
        vis[t, 0] = 1
    vis[:, 1] = 1
    vis[:, 2] = 1
    caps = vis.astype(float) * 10.0
    supply = np.zeros((horizon, num_sats), dtype=float)
    supply[:, 0] = 20.0
    demand = np.zeros((horizon, num_sats), dtype=float)
    demand[:, 2] = 10.0
    demand[:, 3] = 10.0
    delays = np.full(3, 2, dtype=np.int64)
    return Trace(num_sats, sat_of_term, edge_terms, vis, caps, supply, demand, delays, 10.0, "unit_preview")


def test_hide_recent_use_masks_exact_four_columns_and_roundtrips(tmp_path):
    tr = synthetic_trace(seed=50000, topology="dynamic_mesh", num_satellites=8, horizon=12, atp_seconds=20.0)
    env = ATPLaserEnv(tr, rate_scale_gbps=20.0, preview_slots=12)
    env.reset()
    # Reserve all feasible edges for 3 slots so price_observed and edge_load become non-zero.
    for _ in range(3):
        used = set()
        act = np.zeros(tr.num_edges, dtype=np.int8)
        for e in np.flatnonzero(tr.visible[env.t]):
            u, v = map(int, tr.edge_terminals[e])
            if u not in used and v not in used:
                act[e] = 1
                used.update((u, v))
        env.step(act)
    assert np.any(env.price_observed > 0)
    assert np.any(env.edge_load > 0)
    st = env.export_state()

    full_env = ATPLaserEnv(tr, rate_scale_gbps=20.0, preview_slots=12)
    rec_env = ATPLaserEnv(tr, rate_scale_gbps=20.0, preview_slots=12, hide_recent_use=True)
    both_env = ATPLaserEnv(tr, rate_scale_gbps=20.0, preview_slots=12, hide_atp_progress=True, hide_recent_use=True)
    atp_all_env = ATPLaserEnv(tr, rate_scale_gbps=20.0, preview_slots=12, hide_atp=True)

    o_full, _ = full_env.reset(options={"initial_state": st.copy()})
    o_rec, _ = rec_env.reset(options={"initial_state": st.copy()})
    o_both, _ = both_env.reset(options={"initial_state": st.copy()})
    o_all, _ = atp_all_env.reset(options={"initial_state": st.copy()})

    masked_cols = [EDGE_FEATURES.index(k) for k in ("previous", "delay", "price_observed", "edge_load")]
    kept_cols = [i for i in range(len(EDGE_FEATURES)) if i not in masked_cols]
    np.testing.assert_allclose(o_rec["edge_features"][:, masked_cols], 0.0)
    np.testing.assert_allclose(o_rec["edge_features"][:, kept_cols], o_full["edge_features"][:, kept_cols])
    np.testing.assert_allclose(o_both["edge_features"], o_all["edge_features"])

    cfg = load("configs/dynamic_mesh.yaml")
    net = GraphActorCritic(hidden=int(cfg["network"]["hidden"]), encoder="graph", layers=3)
    ckpt = tmp_path / "recent_use.pt"
    _save(ckpt, net, 64, 3, "graph", False, False, cfg, 2026, 1, "synthetic", hide_recent_use=True)
    _, meta = load_checkpoint(ckpt)
    assert bool(meta["hide_recent_use"]) is True
    assert bool(meta["hide_atp_progress"]) is False
    assert bool(meta["hide_atp"]) is False
    reloaded = ATPLaserEnv(tr, **env_settings(cfg["environment"], meta),
                           hide_dual=bool(meta["hide_dual"]),
                           hide_atp=bool(meta["hide_atp"]),
                           hide_atp_progress=bool(meta["hide_atp_progress"]),
                           hide_recent_use=bool(meta["hide_recent_use"]))
    o_rel, _ = reloaded.reset(options={"initial_state": st.copy()})
    np.testing.assert_allclose(o_rel["edge_features"], o_rec["edge_features"])


def test_preview_slots_3_4_12_distinguish_slot3_visibility(tmp_path):
    tr = _synthetic_mask_trace(horizon=12, visible_slots=(3,))
    f_idx = EDGE_FEATURES.index("future_visible")
    vals = {}
    for p in (3, 4, 12):
        env = ATPLaserEnv(tr, rate_scale_gbps=20.0, preview_slots=p)
        obs, _ = env.reset()
        vals[p] = float(obs["edge_features"][0, f_idx])
    np.testing.assert_allclose(vals[3], 0.0, atol=1e-7)
    np.testing.assert_allclose(vals[4], 1.0 / 4.0, atol=1e-7)
    np.testing.assert_allclose(vals[12], 1.0 / 12.0, atol=1e-7)

    cfg = load("configs/dynamic_mesh.yaml")
    cfg4 = {**cfg, "environment": {**cfg["environment"], "preview_slots": 4}}
    net = GraphActorCritic(hidden=64, encoder="graph", layers=3)
    ckpt = tmp_path / "p4.pt"
    _save(ckpt, net, 64, 3, "graph", False, False, cfg4, 2026, 1, "synthetic")
    _, meta = load_checkpoint(ckpt)
    assert env_settings(cfg["environment"], meta)["preview_slots"] == 4


def test_slot0_degree_ignores_future_edges_and_connectivity():
    # Two edge sets identical at slot 0, completely different in future slots & edges.
    e_a = np.asarray([(0, 2), (4, 6), (2, 8)], dtype=np.int64)
    vis_a = np.zeros((10, 3), dtype=np.int8)
    vis_a[0, :] = 1
    vis_a[1:, 2] = 1  # satellite 1 and 4 dominate future slots

    e_b = np.asarray([(0, 2), (4, 6), (2, 8), (6, 8), (6, 10)], dtype=np.int64)
    vis_b = np.zeros((10, 5), dtype=np.int8)
    vis_b[0, :3] = 1
    vis_b[1:, 3:] = 1  # different future edges and adjacency

    gw_a = _select_gateways(e_a, vis_a, s=6, gateway_mode="slot0_degree", num_gateways=2)
    gw_b = _select_gateways(e_b, vis_b, s=6, gateway_mode="slot0_degree", num_gateways=2)
    assert gw_a == gw_b
    # At slot 0, sat 1 (terminals 2,3) connects to sat 0 and sat 4 (highest degree=2);
    # non-adjacent candidate to sat 1 is sat 2 (terminals 4,5) -> [1, 2].
    assert gw_a == [1, 2]


def test_2x2_bootstrap_known_interaction():
    # Construct 5x10 matrices with exact known contrasts and zero within-cell noise first,
    # plus a structured perturbation verifying shared-seed vs independent-seed distinction.
    mats = {
        "Y00": np.full((5, 10), 100.0, dtype=float),
        "Y10": np.full((5, 10), 130.0, dtype=float),  # +30 when recent-use OFF
        "Y01": np.full((5, 10), 110.0, dtype=float),  # +10 from recent-use when ATP OFF
        "Y11": np.full((5, 10), 120.0, dtype=float),  # +10 when recent-use ON -> interaction = 10 - 30 = -20
    }
    res = compute_2x2_bootstrap(mats, reps=2000, seed=0)
    assert res["main_direct_atp"]["point_mean_gbit"] == pytest.approx(20.0)
    assert res["main_recent_use"]["point_mean_gbit"] == pytest.approx(0.0)
    assert res["interaction"]["point_mean_gbit"] == pytest.approx(-20.0)
    assert res["Y10_minus_Y00_direct_atp_given_recent_off"]["ci_2way_indep_seed"] == pytest.approx([30.0, 30.0])
    assert res["Y11_minus_Y01_direct_atp_given_recent_on"]["ci_2way_shared_seed"] == pytest.approx([10.0, 10.0])
    assert res["interaction"]["ci_2way_indep_seed"] == pytest.approx([-20.0, -20.0])

    # Add shared per-seed offset: shared-seed CI stays tight while indep-seed widens.
    seed_shift = np.asarray([-20.0, -10.0, 0.0, 10.0, 20.0])[:, None]
    noisy = {k: v + seed_shift for k, v in mats.items()}
    res_noisy = compute_2x2_bootstrap(noisy, reps=2000, seed=0)
    sh_ci = res_noisy["interaction"]["ci_2way_shared_seed"]
    ind_ci = res_noisy["interaction"]["ci_2way_indep_seed"]
    assert sh_ci[1] - sh_ci[0] < 1e-6
    assert ind_ci[1] - ind_ci[0] > 5.0


def test_two_branch_replay_added_edge_ready_at_t_plus_2():
    num_sats = 4
    horizon = 4
    sat_of_term = np.repeat(np.arange(num_sats), 2)
    edge_terms = np.asarray([(0, 2), (1, 4)], dtype=np.int64)
    vis = np.ones((horizon, 2), dtype=np.int8)
    caps = np.tile(np.asarray([10.0, 5.0], dtype=float), (horizon, 1))
    supply = np.zeros((horizon, num_sats), dtype=float)
    supply[:, 0] = 20.0
    demand = np.zeros((horizon, num_sats), dtype=float)
    demand[:, 1] = 10.0
    demand[:, 2] = 10.0
    delays = np.full(2, 2, dtype=np.int64)
    tr = Trace(num_sats, sat_of_term, edge_terms, vis, caps, supply, demand, delays, 10.0, "unit_replay")

    # Branch A selects only edge 0 across all 4 slots; edge 1 on free terminals (1, 4) is omitted.
    actions_a = [np.asarray([1, 0], dtype=np.int8) for _ in range(horizon)]
    rep = replay_two_branches(tr, actions_a, {"rate_scale_gbps": 20.0, "preview_slots": 4})

    # Edge 0 becomes ready at t=2 (slots 2,3 -> 2 * 10*10 = 200 Gbit in A).
    # Edge 1 completed at t=0 waits at t=0,1 and becomes ready only at t=2 (slots 2,3 -> +2 * 5*10 = +100 Gbit).
    assert rep["added_edges"] == 4
    assert rep["added_ready_edge_slots"] == 2
    assert rep["path_changed_slots"] == 2
    assert rep["gbit_a"] == pytest.approx(200.0)
    assert rep["gbit_b"] == pytest.approx(300.0)


def test_build_tle_overwrite_guard_and_cache_validation(tmp_path):
    # 1) build_suite must refuse to overwrite an existing non-empty split directory unless overwrite=True.
    suite_dir = tmp_path / "tle_guard"
    (suite_dir / "test").mkdir(parents=True, exist_ok=True)
    (suite_dir / "test" / "dummy.npz").write_bytes(b"existing")
    with pytest.raises(FileExistsError):
        build_suite(out_dir=suite_dir, overwrite=False)

    # 2) _validate_cached_checkpoint must reject mask/preview/seed mismatch even on matching filename.
    cfg = load("configs/dynamic_mesh.yaml")
    net = GraphActorCritic(hidden=int(cfg["network"]["hidden"]), encoder="graph", layers=3)
    ckpt = tmp_path / "best_model.pt"
    _save(ckpt, net, 64, 3, "graph", False, False, cfg, 2026, 1, "synthetic", hide_recent_use=True)

    good_flags = {"hide_dual": False, "hide_atp": False, "hide_atp_progress": False, "hide_recent_use": True}
    bad_flags = {"hide_dual": False, "hide_atp": False, "hide_atp_progress": False, "hide_recent_use": False}
    assert _validate_cached_checkpoint(ckpt, good_flags, expected_preview=12, expected_seed=2026) is True
    assert _validate_cached_checkpoint(ckpt, bad_flags, expected_preview=12, expected_seed=2026) is False
    assert _validate_cached_checkpoint(ckpt, good_flags, expected_preview=4, expected_seed=2026) is False
    assert _validate_cached_checkpoint(ckpt, good_flags, expected_preview=12, expected_seed=2027) is False

    # 3) _load_seed_matrix must reject duplicate trace IDs and non-finite entries.
    dup_root = tmp_path / "dup_eval"
    for s in SEEDS:
        ev = dup_root / f"eval_seed_{s}"
        ev.mkdir(parents=True, exist_ok=True)
        with open(ev / "per_trace.csv", "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=["trace", "delivered_gbit"])
            w.writeheader()
            for idx in range(10):
                t_name = "dup_trace" if (s == SEEDS[0] and idx == 9) else f"t_{idx}"
                w.writerow({"trace": t_name, "delivered_gbit": "100.0"})
    with pytest.raises(AssertionError):
        _load_seed_matrix(dup_root, expected_traces=10)

    nan_root = tmp_path / "nan_eval"
    for s in SEEDS:
        ev = nan_root / f"eval_seed_{s}"
        ev.mkdir(parents=True, exist_ok=True)
        with open(ev / "per_trace.csv", "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=["trace", "delivered_gbit"])
            w.writeheader()
            for idx in range(10):
                val = "nan" if (s == SEEDS[-1] and idx == 0) else "100.0"
                w.writerow({"trace": f"t_{idx}", "delivered_gbit": val})
    with pytest.raises(AssertionError):
        _load_seed_matrix(nan_root, expected_traces=10)
