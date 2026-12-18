import numpy as np
import pytest
from leo_graph_rl.scenario import Trace
from leo_graph_rl.routing import evaluate


def two_hop_trace():
    return Trace(3,np.array([0,1,1,2]),np.array([[0,1],[2,3]]),
                 np.ones((1,2),dtype=np.int8),np.array([[7.,5.]]),
                 np.array([[9.,0.,0.]]),np.array([[0.,0.,10.]]),
                 np.array([0,0]),10.)


def test_throughput_capped_by_bottleneck():
    tr=two_hop_trace()
    out=evaluate(tr,0,np.array([1,1]))
    assert out.throughput_gbps==pytest.approx(5.0)
    assert out.arc_load_gbps[(1,2)]<=out.arc_capacity_gbps[(1,2)]+1e-8
    assert all(p>=0 for p in out.congestion_price.values())
    assert out.connected_commodities==1


def test_disconnected_zero():
    tr=two_hop_trace()
    out=evaluate(tr,0,np.array([1,0]))
    assert out.throughput_gbps==pytest.approx(0.0)


def test_invalid_ready_rejected():
    tr=two_hop_trace()
    with pytest.raises(ValueError):evaluate(tr,0,np.array([1,0,1]))
