import numpy as np
import pytest
import torch
from leo_graph_rl.scenario import synthetic_trace
from leo_graph_rl.env import ATPLaserEnv
from leo_graph_rl.atp import validate_matching
from leo_graph_rl.policy import GraphActorCritic
from leo_graph_rl.baselines import choose


def test_graph_actor_mask_and_log_probability():
    torch.set_num_threads(1)
    torch.manual_seed(5)
    tr=synthetic_trace(num_satellites=6,horizon=4,seed=42)
    env=ATPLaserEnv(tr)
    obs,_=env.reset()
    net=GraphActorCritic(hidden=16,layers=1)
    for _ in range(5):
        bits,seq,old_lp,_,_=net.sample(obs)
        validate_matching(tr.edge_terminals,tr.visible[env.t],bits)
        lp,entropy,value=net.evaluate_sequence(obs,seq)
        assert float(lp.detach())==pytest.approx(old_lp,abs=1e-5)
        assert entropy.item()>=0
        net.zero_grad()
        (lp+value).backward()
        assert any(p.grad is not None for p in net.parameters())
    env.step(bits)


@pytest.mark.parametrize('method',['greedy','persistence','dual_greedy','exact_mwm','random'])
def test_baseline_feasible(method):
    tr=synthetic_trace(num_satellites=8,horizon=5,seed=111)
    env=ATPLaserEnv(tr);env.reset()
    for _ in range(tr.horizon):
        a=choose(env,method,np.random.default_rng(1))
        validate_matching(tr.edge_terminals,tr.visible[env.t],a)
        env.step(a)


def test_mlp_ablation_runs():
    tr=synthetic_trace(num_satellites=4,horizon=3,seed=1)
    env=ATPLaserEnv(tr,hide_atp=True,hide_dual=True)
    obs,_=env.reset()
    net=GraphActorCritic(hidden=16,encoder='mlp',layers=2)
    bits,seq,_,_,_=net.sample(obs)
    assert net.evaluate_sequence(obs,seq)[0].isfinite()
    env.step(bits)
