import numpy as np
import pytest
from leo_graph_rl.scenario import synthetic_trace,Trace
from leo_graph_rl.orbits import earth_line_of_sight


def test_reproducible_and_serializable(tmp_path):
    a=synthetic_trace(num_satellites=8,horizon=8,seed=123)
    b=synthetic_trace(num_satellites=8,horizon=8,seed=123)
    assert np.array_equal(a.visible,b.visible)
    assert np.array_equal(a.capacity_gbps,b.capacity_gbps)
    dst=tmp_path/'trace.npz';a.save(dst)
    c=Trace.load(dst)
    assert np.array_equal(a.edge_terminals,c.edge_terminals)
    assert c.label==a.label


def test_earth_occlusion_geometry():
    assert not earth_line_of_sight([7000,0,0],[-7000,0,0])
    assert earth_line_of_sight([7000,0,0],[7000,1000,0])
