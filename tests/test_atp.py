import numpy as np
import pytest
from leo_graph_rl.atp import ATPState,transition,validate_matching
from leo_graph_rl.scenario import Trace
from leo_graph_rl.env import ATPLaserEnv


def simple_trace(delay=2,horizon=6):
    return Trace(num_satellites=2,
      terminal_satellite=np.array([0,1]),edge_terminals=np.array([[0,1]]),
      visible=np.ones((horizon,1),dtype=np.int8),
      capacity_gbps=np.full((horizon,1),5.),
      gateway_gbps=np.tile(np.array([[5.,0.]]),(horizon,1)),
      demand_gbps=np.tile(np.array([[0.,5.]]),(horizon,1)),
      delay_slots=np.array([delay]),slot_seconds=10.)


def test_causal_atp_two_slot_delay():
    st=ATPState.fresh(1)
    b=[];a=[]
    for _ in range(4):
        st,new,ready=transition(st,np.array([1]),np.array([2]))
        b.append(int(new[0]));a.append(int(ready[0]))
    assert a==[0,0,1,1]
    assert b==[1,0,0,0]


def test_drop_reacquire_resets():
    st=ATPState.fresh(1);steps=[]
    for c in [1,1,0,1,1,1]:
        st,_,ready=transition(st,np.array([c]),np.array([2]))
        steps.append(int(ready[0]))
    assert steps==[0,0,0,0,0,1]


def test_zero_delay_usable_immediately():
    env=ATPLaserEnv(simple_trace(delay=0))
    env.reset()
    _,_,_,_,info=env.step(np.array([1]))
    assert info['ready']==1
    assert info['throughput_gbps']==pytest.approx(5)


def test_correct_lp_after_two_slots():
    env=ATPLaserEnv(simple_trace(delay=2))
    env.reset()
    flows=[]
    for t in range(4):
        _,_,_,_,info=env.step(np.array([1]))
        flows.append(info['throughput_gbps'])
    assert flows==pytest.approx([0,0,5,5])


def test_reject_conflict_and_invisible():
    edges=np.array([[0,1],[0,2]])
    with pytest.raises(ValueError):
        validate_matching(edges,np.ones(2),np.ones(2))
    with pytest.raises(ValueError):
        validate_matching(edges,np.array([1,0]),np.array([0,1]))


def test_rolling_state_carries_acquisition():
    tr=simple_trace(delay=2)
    env=ATPLaserEnv(tr);env.reset()
    env.step(np.array([1]))
    saved=env.export_state()
    env2=ATPLaserEnv(tr);env2.reset(options={'initial_state':saved})
    _,_,_,_,info_a=env.step(np.array([1]))
    _,_,_,_,info_b=env2.step(np.array([1]))
    assert info_a['throughput_gbps']==info_b['throughput_gbps']
    assert env2.state.age.tolist()==env.state.age.tolist()
    env2.step(np.array([1]))
    assert env2.last_info['ready']==1


def test_invalid_action_rejected_before_state_changes():
    tr=simple_trace()
    env=ATPLaserEnv(tr);env.reset()
    with pytest.raises(ValueError):env.step(np.array([0,1]))
    assert env.t==0
