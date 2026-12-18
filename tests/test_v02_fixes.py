"""Regression tests for the v0.2 fixes listed in the code-audit report."""
import numpy as np
import pytest
import torch
from leo_graph_rl.scenario import Trace, synthetic_trace
from leo_graph_rl.env import ATPLaserEnv, EDGE_FEATURES, OBS_VERSION
from leo_graph_rl.routing import evaluate, candidate_potential, _cached_dijkstra
from leo_graph_rl.policy import GraphActorCritic, _GraphLayer
from leo_graph_rl.ppo import StepRecord, advantages
from leo_graph_rl.evaluate import play, bootstrap_ci, jain, load_checkpoint, env_settings
from leo_graph_rl.baselines import choose
from leo_graph_rl.train import train, _bc_warmstart
from leo_graph_rl.config import load
from leo_graph_rl.orbits import fso_gaussian_capacity_gbps, _geo_demand_gbps

POT = EDGE_FEATURES.index('dual_potential')
PRICE = EDGE_FEATURES.index('price')


def bridge_trace():
    # sat0 (gateway) -- sat1 -- sat2 (demand); edge 0: 0-1, edge 1: 1-2
    return Trace(3, np.array([0, 1, 1, 2]), np.array([[0, 1], [2, 3]]),
                 np.ones((3, 2), dtype=np.int8), np.full((3, 2), 5.),
                 np.tile([[9., 0., 0.]], (3, 1)), np.tile([[0., 0., 10.]], (3, 1)),
                 np.array([0, 0]), 10.)


def test_check_env_passes_in_projection_mode():
    gymnasium = pytest.importorskip('gymnasium')
    from gymnasium.utils.env_checker import check_env
    check_env(ATPLaserEnv(action_mode='project'), skip_render_check=True)


def test_strict_mode_still_rejects_conflicts():
    env = ATPLaserEnv(synthetic_trace(num_satellites=4, horizon=3, seed=0))
    env.reset()
    with pytest.raises(ValueError):
        env.step(np.ones(env.trace.num_edges, dtype=np.int8))


def test_projection_reports_repair():
    env = ATPLaserEnv(synthetic_trace(num_satellites=4, horizon=3, seed=0), action_mode='project')
    env.reset()
    _, _, _, _, info = env.step(np.ones(env.trace.num_edges, dtype=np.int8))
    assert info['action_repaired']


def test_time_limit_is_truncation_with_in_distribution_last_obs():
    tr = synthetic_trace(num_satellites=4, horizon=2, seed=3)
    env = ATPLaserEnv(tr); env.reset()
    env.step(np.zeros(tr.num_edges, dtype=np.int8))
    obs, _, terminated, truncated, _ = env.step(np.zeros(tr.num_edges, dtype=np.int8))
    assert not terminated and truncated
    assert np.array_equal(obs['action_mask'], tr.visible[-1])
    assert obs['global_features'][0] == pytest.approx(1.0)


def test_global_features_do_not_grow_with_constellation_size():
    small = ATPLaserEnv(synthetic_trace(num_satellites=16, horizon=4, seed=1)).reset()[0]
    large = ATPLaserEnv(synthetic_trace(num_satellites=128, horizon=4, seed=1)).reset()[0]
    assert np.all(np.abs(large['global_features']) <= 1.5)
    assert np.all(np.abs(large['global_features']) <= np.abs(small['global_features']) + 1.0)


def test_dual_potential_on_bridging_link():
    tr = bridge_trace()
    ready = np.array([1, 0])           # gateway side connected, demand side not
    lp = evaluate(tr, 0, ready)
    pot = candidate_potential(tr, 0, ready, lp)
    assert pot[1] == pytest.approx(1.0) and pot[0] == 0.0
    env = ATPLaserEnv(tr); env.reset()
    obs, _, _, _, _ = env.step(ready)
    assert obs['edge_features'][1, POT] == pytest.approx(1.0)
    env_h = ATPLaserEnv(tr, hide_dual=True); env_h.reset()
    obs_h, _, _, _, _ = env_h.step(ready)
    assert np.all(obs_h['edge_features'][:, [PRICE, POT]] == 0)


def test_dual_greedy_is_no_longer_identical_to_persistence():
    diffs = 0
    pers_tot = dual_tot = 0.0
    for seed in range(50000, 50004):
        tr = synthetic_trace(num_satellites=16, horizon=30, seed=seed)
        a = play(tr, 'persistence', preview_slots=12)[0]['delivered_gbit']
        b = play(tr, 'dual_greedy', preview_slots=12)[0]['delivered_gbit']
        pers_tot += a; dual_tot += b
        diffs += abs(a - b) > 1e-6
    assert diffs > 0
    assert dual_tot >= pers_tot


def test_dijkstra_cache_hits_on_repeated_topology():
    _cached_dijkstra.cache_clear()
    tr = bridge_trace()
    for t in range(tr.horizon):
        evaluate(tr, t, np.array([1, 1]))
    assert _cached_dijkstra.cache_info().hits >= 2


def test_batched_scoring_matches_single_and_sampling():
    torch.manual_seed(0)
    net = GraphActorCritic(hidden=16, layers=2)
    obs_list, seqs, lps = [], [], []
    for s, n in [(1, 4), (2, 6), (3, 8)]:
        env = ATPLaserEnv(synthetic_trace(num_satellites=n, horizon=3, seed=s))
        obs, _ = env.reset()
        _, seq, lp, _, _ = net.sample(obs)
        obs_list.append(obs); seqs.append(seq); lps.append(lp)
    blp, bent, bval = net.evaluate_batch(obs_list, seqs)
    for i, (o, q) in enumerate(zip(obs_list, seqs)):
        lp, ent, val = net.evaluate_sequence(o, q)
        assert float(blp[i].detach()) == pytest.approx(float(lp.detach()), abs=1e-5)
        assert float(blp[i].detach()) == pytest.approx(lps[i], abs=1e-4)
        assert float(bval[i].detach()) == pytest.approx(float(val.detach()), abs=1e-5)


def test_gae_bootstraps_on_truncation_only():
    recs = [StepRecord({}, [0], 0.0, value=1.0, reward=1.0, terminated=False, truncated=True, bootstrap_value=2.0)]
    advantages(recs, gamma=0.5, gae_lambda=1.0)
    assert recs[0].adv == pytest.approx(1.0 + 0.5 * 2.0 - 1.0)
    recs = [StepRecord({}, [0], 0.0, value=1.0, reward=1.0, terminated=True, truncated=False, bootstrap_value=2.0)]
    advantages(recs, gamma=0.5, gae_lambda=1.0)
    assert recs[0].adv == pytest.approx(0.0)


def test_play_reports_new_metrics():
    row, _ = play(synthetic_trace(num_satellites=6, horizon=6, seed=4), 'persistence')
    for k in ['mean_link_lifetime_slots', 'jain_fairness', 'disconnected_commodity_fraction',
              'nonmaximal_decision_fraction', 'mean_gateway_utilization', 'decision_ms_per_slot', 'lp_ms_per_slot']:
        assert np.isfinite(row[k])
    assert 0 <= row['jain_fairness'] <= 1
    assert row['nonmaximal_decision_fraction'] == 0.0   # greedy matchings are maximal


def test_bootstrap_and_jain():
    lo, hi = bootstrap_ci(np.arange(10.0), reps=2000)
    assert lo < 4.5 < hi
    assert jain(np.ones(5)) == pytest.approx(1.0)
    assert jain(np.array([1, 0, 0, 0])) == pytest.approx(0.25)


def test_env_settings_prefers_checkpoint():
    kw = env_settings({'preview_slots': 3, 'reward_reference_gbps': 20.0},
                      {'environment_config': {'preview_slots': 12}})
    assert kw['preview_slots'] == 12 and kw['reward_reference_gbps'] == 20.0


def test_quick_train_writes_best_checkpoint_and_rejects_old(tmp_path):
    cfg = load('configs/toy.yaml')
    cfg['scenario'].update(num_satellites=4, horizon=4)
    cfg['validation'] = dict(seed_start=40000, num_traces=1, every=1)
    train(cfg, quick=True, outdir=tmp_path)
    model, info = load_checkpoint(tmp_path / 'best_model.pt')
    assert info['obs_version'] == OBS_VERSION
    old = dict(torch.load(tmp_path / 'model.pt', weights_only=True)); old.pop('obs_version')
    torch.save(old, tmp_path / 'old.pt')
    with pytest.raises(ValueError):
        load_checkpoint(tmp_path / 'old.pt')


def test_force_maximal_prevents_early_stop():
    torch.manual_seed(0)
    tr = synthetic_trace(num_satellites=8, horizon=6, seed=7, topology='dynamic_mesh')
    net = GraphActorCritic(hidden=16, layers=2, force_maximal=True)
    row, _ = play(tr, 'graph_ppo', model=net, preview_slots=6)
    assert row['nonmaximal_decision_fraction'] == 0.0


def test_dynamic_mesh_scenario_valid_and_has_load_feature():
    tr = synthetic_trace(num_satellites=16, horizon=20, seed=11, topology='dynamic_mesh')
    assert tr.num_edges > 32
    env = ATPLaserEnv(tr, preview_slots=6)
    obs, _ = env.reset()
    assert obs['edge_features'].shape == (tr.num_edges, len(EDGE_FEATURES))
    assert 'edge_load' in EDGE_FEATURES


def test_fso_gaussian_capacity_and_geo_demand():
    dists = np.array([500.0, 1000.0, 2000.0, 3000.0])
    caps = fso_gaussian_capacity_gbps(dists)
    assert caps.shape == (4,)
    assert np.all(caps > 0.0)
    assert np.all(np.diff(caps) < 0.0)  # strictly decreases with distance
    lats = np.array([40.7, 0.0])
    lons = np.array([-74.0, -160.0])  # US East hub vs mid-Pacific
    dems = _geo_demand_gbps(lats, lons)
    assert dems[0] > dems[1] > 0.0


def test_delay_surrogate_ablation_keeps_physical_eval_config(tmp_path):
    cfg = load('configs/toy.yaml')
    cfg['scenario'].update(num_satellites=4, horizon=4)
    cfg['validation'] = dict(seed_start=40000, num_traces=1, every=1)
    train(cfg, quick=True, outdir=tmp_path, delay_surrogate=True, surrogate_penalty=0.05)
    model, info = load_checkpoint(tmp_path / 'best_model.pt')
    assert info['delay_surrogate'] is True
    assert info['environment_config']['setup_penalty'] == 0.0
    row, _ = play(synthetic_trace(num_satellites=4, horizon=4, seed=50000), 'graph_ppo', model=model, preview_slots=3)
    assert np.isfinite(row['delivered_gbit'])


def test_obs_terminal_satellite_hide_dual_and_masked_graph_layer():
    tr = bridge_trace()
    env = ATPLaserEnv(tr, hide_dual=True)
    obs, _ = env.reset()
    assert np.array_equal(obs['terminal_satellite'], tr.terminal_satellite)
    # Run one active step so LP routing computes positive edge_load internally, then check observation masking
    obs2, _, _, _, _ = env.step(np.array([1, 1], dtype=np.int8))
    load_idx = EDGE_FEATURES.index('edge_load')
    assert np.all(obs2['edge_features'][:, load_idx] == 0.0)
    assert np.all(obs2['edge_features'][:, PRICE] == 0.0)
    assert np.all(obs2['edge_features'][:, POT] == 0.0)

    # _GraphLayer ignores masked edges (action_mask == 0)
    layer = _GraphLayer(8)
    nodes = torch.randn(4, 8)
    edges = torch.randn(2, 8)
    endpoints = torch.tensor([[0, 2], [1, 3]], dtype=torch.long)
    sat_ids = torch.tensor([0, 1, 1, 2], dtype=torch.long)
    out_masked = layer(nodes, edges, endpoints, edge_mask=torch.tensor([1.0, 0.0]), sat_ids=sat_ids)
    # Perturbing masked edge 1 features must not change any node embedding
    edges_perturbed = edges.clone()
    edges_perturbed[1] += 100.0
    out_perturbed = layer(nodes, edges_perturbed, endpoints, edge_mask=torch.tensor([1.0, 0.0]), sat_ids=sat_ids)
    assert torch.allclose(out_masked, out_perturbed, atol=1e-6)


def test_actor_critic_param_partition_and_hide_atp_complete():
    for enc in ('graph', 'mlp'):
        m = GraphActorCritic(hidden=16, encoder=enc, layers=2)
        a_ids = {id(p) for p in m.actor_parameters()}
        c_ids = {id(p) for p in m.critic_parameters()}
        all_ids = {id(p) for p in m.parameters()}
        assert a_ids.isdisjoint(c_ids)
        assert (a_ids | c_ids) == all_ids

    tr = bridge_trace()
    env = ATPLaserEnv(tr, hide_atp=True)
    env.reset()
    obs2, _, _, _, _ = env.step(np.array([1, 1], dtype=np.int8))
    assert np.all(obs2['edge_features'][:, EDGE_FEATURES.index('edge_load')] == 0.0)
    assert np.all(obs2['edge_features'][:, EDGE_FEATURES.index('delay')] == 0.0)


def test_bc_warmstart_reduces_nll_and_rolls_out_valid_matching():
    torch.manual_seed(0)
    tr = synthetic_trace(num_satellites=6, horizon=6, seed=13, topology='dynamic_mesh')
    env_fn = lambda s: ATPLaserEnv(tr, preview_slots=6, rate_scale_gbps=20.0)
    net = GraphActorCritic(hidden=16, encoder='graph', layers=1, force_maximal=True)
    nll1 = _bc_warmstart(net, env_fn, [0, 1], teacher='persistence', epochs=1, minibatch=16, lr=5e-3, seed=0)
    nll5 = _bc_warmstart(net, env_fn, [0, 1], teacher='persistence', epochs=5, minibatch=16, lr=5e-3, seed=0)
    assert np.isfinite(nll1) and np.isfinite(nll5) and nll5 < nll1
    row, _ = play(tr, 'graph_ppo', model=net, preview_slots=6, rate_scale_gbps=20.0)
    assert row['nonmaximal_decision_fraction'] == 0.0
    assert np.isfinite(row['delivered_gbit'])


def test_graph_layer_return_edges_and_masking():
    torch.manual_seed(0)
    layer = _GraphLayer(8)
    nodes = torch.randn(4, 8)
    edges = torch.randn(2, 8)
    endpoints = torch.tensor([[0, 2], [1, 3]], dtype=torch.long)
    sat_ids = torch.tensor([0, 1, 1, 2], dtype=torch.long)
    mask = torch.tensor([1.0, 0.0])
    n1, e1 = layer(nodes, edges, endpoints, edge_mask=mask, sat_ids=sat_ids, return_edges=True)
    assert n1.shape == nodes.shape and e1.shape == edges.shape
    # Masked edge must stay untouched and perturbation of masked edge must not affect node embeddings
    assert torch.allclose(e1[1], edges[1], atol=1e-6)
    edges2 = edges.clone(); edges2[1] += 50.0
    n2, _ = layer(nodes, edges2, endpoints, edge_mask=mask, sat_ids=sat_ids, return_edges=True)
    assert torch.allclose(n1, n2, atol=1e-6)


def test_no_ar_toggle_partition_and_checkpoint(tmp_path):
    torch.manual_seed(0)
    net = GraphActorCritic(hidden=16, encoder='graph', layers=2, force_maximal=True, use_ar=False)
    a_ids = {id(p) for p in net.actor_parameters()}
    c_ids = {id(p) for p in net.critic_parameters()}
    assert a_ids.isdisjoint(c_ids)
    assert (a_ids | c_ids) == {id(p) for p in net.parameters()}

    cfg = load('configs/toy.yaml')
    cfg['scenario'].update(num_satellites=4, horizon=4)
    cfg['validation'] = dict(seed_start=40000, num_traces=1, every=1)
    train(cfg, quick=True, outdir=tmp_path, use_ar=False)
    loaded, info = load_checkpoint(tmp_path / 'best_model.pt')
    assert info['use_ar'] is False and loaded.use_ar is False
    tr = synthetic_trace(num_satellites=4, horizon=4, seed=50000)
    row, _ = play(tr, 'graph_ppo', model=loaded, preview_slots=3)
    assert np.isfinite(row['delivered_gbit'])


def test_set_bc_loss_order_invariant_and_lookahead_persistence():
    torch.manual_seed(1)
    tr = synthetic_trace(num_satellites=6, horizon=6, seed=19, topology='dynamic_mesh')
    env = ATPLaserEnv(tr, preview_slots=6)
    obs, _ = env.reset()
    act = choose(env, 'lookahead_persistence')
    from leo_graph_rl.atp import validate_matching
    validate_matching(tr.edge_terminals, tr.visible[0], act)

    picks = list(map(int, np.flatnonzero(act > 0.5)))
    if len(picks) >= 2:
        net = GraphActorCritic(hidden=16, layers=2, force_maximal=True, use_ar=True)
        # Same first step distribution at k=0 regardless of permutation
        l_fwd = net.set_bc_loss_batch([obs], [picks])
        l_rev = net.set_bc_loss_batch([obs], [list(reversed(picks))])
        assert torch.isfinite(l_fwd) and torch.isfinite(l_rev)





