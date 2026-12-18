"""Mathematical invariant & oracle verification tests for DuJo and MILP benchmarks."""
import numpy as np
import pytest

from leo_graph_rl.atp import validate_matching
from leo_graph_rl.baselines import choose
from leo_graph_rl.dujo import solve_dujo_snapshot
from leo_graph_rl.env import ATPLaserEnv
from leo_graph_rl.evaluate import play
from leo_graph_rl.milp import solve_window_milp
from leo_graph_rl.oracle import solve_exact_tiny
from leo_graph_rl.scenario import synthetic_trace


@pytest.mark.parametrize("seed,topo", [(3, "ring"), (7, "dynamic_mesh"), (19, "dynamic_mesh")])
def test_weak_duality_sandwich_between_dujo_and_myopic_milp(seed, topo):
    """At d_e = 0, DuJo Primal <= Exact 1-Slot MCF MILP <= DuJo Dual Bound g(lambda*)."""
    tr = synthetic_trace(num_satellites=8, horizon=4, seed=seed, atp_seconds=0.0, topology=topo)
    for t in range(2):
        dujo_diag = solve_dujo_snapshot(tr, t, steps=80, eval_mode="best")
        milp_res = solve_window_milp(tr, t, horizon_w=1, ignore_atp=True, mip_rel_gap=0.0, time_limit=2.0)
        milp_gbps = milp_res.flow_gbit / tr.slot_seconds
        # 1. Primal single-path LP on DuJo matching cannot exceed exact multi-path MCF MILP
        assert dujo_diag.best_primal_gbps <= milp_gbps + 1e-5
        # 2. Weak Lagrangian duality: exact MCF MILP cannot exceed DuJo dual bound g(lambda*)
        assert milp_gbps <= dujo_diag.best_dual_bound_gbps + 1e-5
        # 3. DuJo matching is strictly valid and maximal
        validate_matching(tr.edge_terminals, tr.visible[t], dujo_diag.matching)


def test_full_horizon_milp_matches_exhaustive_dp_oracle():
    """On a 4-satellite 2-slot-ATP trace, full-window MILP equals exact DP oracle."""
    tr = synthetic_trace(num_satellites=4, horizon=4, seed=11, atp_seconds=20.0, extra_chords=False)
    oracle = solve_exact_tiny(tr, max_edges=4, max_slots=4)
    milp_full = solve_window_milp(
        tr, t0=0, horizon_w=tr.horizon, ignore_atp=False,
        forecast_mode="clairvoyant", mip_rel_gap=0.0, time_limit=5.0,
    )
    assert milp_full.flow_gbit == pytest.approx(oracle["delivered_gbit"], abs=1e-4)
    # Replay MILP's full action sequence through ATPLaserEnv to verify physical consistency
    env = ATPLaserEnv(tr)
    env.reset()
    replayed = 0.0
    for act in milp_full.window_actions:
        _, _, _, _, info = env.step(act)
        replayed += info["delivered_gbit"]
    assert replayed == pytest.approx(oracle["delivered_gbit"], abs=1e-4)


def test_rolling_milp_hold_mode_is_strictly_causal():
    """Causal rolling_milp ('hold') must not peek at future traffic demand."""
    tr_a = synthetic_trace(num_satellites=8, horizon=6, seed=5, topology="dynamic_mesh")
    tr_b = synthetic_trace(num_satellites=8, horizon=6, seed=5, topology="dynamic_mesh")
    tr_b.demand_gbps[1:] *= 500.0
    tr_b.gateway_gbps[1:] *= 500.0

    env_a = ATPLaserEnv(tr_a, preview_slots=4); env_a.reset()
    env_b = ATPLaserEnv(tr_b, preview_slots=4); env_b.reset()
    act_a = choose(env_a, "rolling_milp")
    act_b = choose(env_b, "rolling_milp")
    assert np.array_equal(act_a, act_b)


@pytest.mark.parametrize("method", ["dujo", "dujo_last", "myopic_milp", "rolling_milp"])
def test_new_benchmarks_produce_valid_maximal_episodes(method):
    tr = synthetic_trace(num_satellites=8, horizon=8, seed=21, topology="dynamic_mesh")
    row, _ = play(tr, method, preview_slots=4)
    assert row["delivered_gbit"] > 0.0
    if method in ("dujo", "dujo_last", "myopic_milp"):
        assert row["nonmaximal_decision_fraction"] == 0.0
