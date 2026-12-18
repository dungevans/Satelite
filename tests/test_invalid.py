import numpy as np
import pytest
from leo_graph_rl.env import ATPLaserEnv
from leo_graph_rl.scenario import synthetic_trace


def test_fractional_action_rejected_not_truncated():
    env=ATPLaserEnv(synthetic_trace(num_satellites=4,horizon=2,seed=2))
    env.reset()
    with pytest.raises(ValueError):env.step(np.full(env.trace.num_edges,0.5))
    assert env.t==0


def test_frozen_trace_observation_has_no_future_traffic():
    trace=synthetic_trace(num_satellites=4,horizon=3,seed=2)
    env=ATPLaserEnv(trace);obs,_=env.reset()
    original=obs['edge_features'].copy()
    trace.demand_gbps[2] *= 999
    new,_=env.reset()
    assert np.array_equal(original,new['edge_features'])
    assert np.array_equal(obs['node_features'],new['node_features'])
