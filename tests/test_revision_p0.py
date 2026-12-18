"""Unit tests for P0 revision mechanisms (E01, E04, E05, E06)."""
from __future__ import annotations
import numpy as np
import torch

from leo_graph_rl.baselines import choose
from leo_graph_rl.config import load
from leo_graph_rl.env import ATPLaserEnv, EDGE_DIM, EDGE_FEATURES
from leo_graph_rl.evaluate import load_checkpoint
from leo_graph_rl.policy import GraphActorCritic
from leo_graph_rl.ppo import collect, update_ppo
from leo_graph_rl.scenario import synthetic_trace
from leo_graph_rl.train import train


def test_e01_hide_atp_progress_only_zeros_two_columns():
    tr = synthetic_trace(num_satellites=8, horizon=8, atp_seconds=20.0, slot_seconds=10.0, seed=123)
    env_full = ATPLaserEnv(tr, preview_slots=4, hide_atp_progress=False)
    env_prog = ATPLaserEnv(tr, preview_slots=4, hide_atp_progress=True)

    obs_f, _ = env_full.reset()
    obs_p, _ = env_prog.reset()
    assert obs_f['edge_features'].shape[1] == EDGE_DIM == 11
    assert obs_p['edge_features'].shape == obs_f['edge_features'].shape

    idx_prog = EDGE_FEATURES.index('atp_progress')
    idx_ready = EDGE_FEATURES.index('ready_if_kept')

    # Step 2 slots with identical persistent action so ATP age/readiness & dual prices become non-zero.
    for _ in range(3):
        act = choose(env_full, 'persistence')
        obs_f, rf, _, _, inf_f = env_full.step(act)
        obs_p, rp, _, _, inf_p = env_prog.step(act)
        assert rf == rp
        assert inf_f['delivered_gbit'] == inf_p['delivered_gbit']
        assert np.allclose(obs_f['node_features'], obs_p['node_features'])
        assert np.allclose(obs_f['global_features'], obs_p['global_features'])
        for col in range(EDGE_DIM):
            if col in (idx_prog, idx_ready):
                assert np.all(obs_p['edge_features'][:, col] == 0.0)
            else:
                assert np.allclose(obs_f['edge_features'][:, col], obs_p['edge_features'][:, col])
    assert np.any(obs_f['edge_features'][:, idx_prog] > 0.0)


def test_e04_empty_bc_loss_no_nan_and_checkpoints_saved(tmp_path):
    tr = synthetic_trace(num_satellites=6, horizon=6, atp_seconds=10.0, slot_seconds=10.0, seed=7)
    env = ATPLaserEnv(tr, preview_slots=3)
    obs, _ = env.reset()
    net = GraphActorCritic(hidden=16, encoder='graph', layers=1)

    loss = net.set_bc_loss_batch([obs, obs], [[], []])
    assert torch.isfinite(loss)
    assert float(loss.item()) == 0.0

    cfg = load('configs/dynamic_mesh.yaml')
    cfg = {
        **cfg,
        'scenario': {**cfg['scenario'], 'num_satellites': 6, 'horizon': 6},
        'network': {**cfg['network'], 'hidden': 16, 'layers': 1},
        'ppo': {**cfg['ppo'], 'updates': 2, 'episodes_per_update': 1, 'epochs': 1,
                'minibatch': 4, 'bc_epochs': 1, 'bc_teacher': 'persistence'},
        'validation': {'seed_start': 41000, 'num_traces': 1, 'every': 1},
    }
    train(cfg, quick=False, outdir=tmp_path, seed_override=11,
          hide_atp_progress=True, ratio_mode='joint')
    assert (tmp_path / 'bc_only.pt').exists()
    assert (tmp_path / 'best_ppo_model.pt').exists()
    assert (tmp_path / 'best_model.pt').exists()
    _, info = load_checkpoint(tmp_path / 'best_ppo_model.pt')
    assert info['hide_atp_progress'] is True
    assert info['ratio_mode'] == 'joint'


def test_e05_ratio_modes_return_finite_kls():
    cfg = load('configs/dynamic_mesh.yaml')
    tr = synthetic_trace(num_satellites=6, horizon=6, atp_seconds=20.0, slot_seconds=10.0, seed=5)
    env = ATPLaserEnv(tr, preview_slots=3)
    for mode in ('length_norm', 'joint'):
        net = GraphActorCritic(hidden=16, encoder='graph', layers=1)
        opt = torch.optim.Adam(net.parameters(), lr=1e-3)
        data, _ = collect(net, env, [1, 2], gamma=0.99, gae_lambda=0.95)
        res = update_ppo(net, opt, data, epochs=1, minibatch=4, seed=0, ratio_mode=mode)
        assert np.isfinite(res['loss'])
        assert np.isfinite(res['approx_kl'])
        assert np.isfinite(res['joint_approx_kl'])
        assert np.isfinite(res['clip_fraction'])


def test_e06_rolling_milp_horizons_and_telemetry():
    tr = synthetic_trace(num_satellites=8, horizon=8, atp_seconds=20.0, slot_seconds=10.0, seed=19)
    for method in ('rolling_milp_w4', 'rolling_milp_w6'):
        env = ATPLaserEnv(tr, preview_slots=12)
        env.reset()
        act = choose(env, method)
        assert act.shape == (tr.num_edges,)
        res = getattr(env, 'last_milp_result', None)
        assert res is not None
        assert res.failed is False
        assert np.isfinite(res.solve_ms) and res.solve_ms >= 0.0
