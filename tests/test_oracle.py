from leo_graph_rl.scenario import synthetic_trace
from leo_graph_rl.oracle import solve_exact_tiny,matchings
from leo_graph_rl.atp import validate_matching
from leo_graph_rl.env import ATPLaserEnv
import numpy as np


def test_exact_oracle_consistent_with_environment():
    trace=synthetic_trace(num_satellites=4,horizon=3,seed=11,extra_chords=False)
    result=solve_exact_tiny(trace,max_edges=4,max_slots=3)
    env=ATPLaserEnv(trace);env.reset();achieved=0.0
    for action in result['actions']:
        _,_,_,_,info=env.step(action)
        achieved+=info['delivered_gbit']
    assert abs(achieved-result['delivered_gbit'])<1e-7
    assert result['state_count']>0
