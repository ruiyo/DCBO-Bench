import numpy as np
import pytest
from dcbo_bench.applications import rendezvous
from dcbo_bench.multi_agent import allocation, navigation
from dcbo_bench.runtime import run


def test_discrete():
    p = allocation(4, 2, costs=np.ones((4, 2)))
    valid = np.tile([0, 1, 0, 1], (4, 1)).astype(float)
    valid[0] = [.4, .8, .3, .9]
    r = p.score(valid)
    assert r["feasible"] and r["consensus"] and r["fitness"] == 4
    valid[1, 0] = .5
    r = p.score(valid)
    assert not r["consensus"] and r["disagreement"] == 1/16
    assert r["feasible"]
    r = p.score(np.ones((4, 4)))
    assert r["consensus"] and not r["feasible"] and r["conflicts"] == 4
    assert r["fitness"] == 4 + 5*4
    assert len(run(p, budget=100)["plan"]) == 4


def test_uav():
    p = rendezvous()
    x = np.zeros((5, 3))
    assert p.score(x) == rendezvous().score(x)
    assert p.score(x) != rendezvous(epoch=1).score(x)
    assert run(p, budget=100)["evaluations"] == 500


def test_vmas():
    pytest.importorskip("vmas")
    p = navigation(horizon=3)
    x = np.array([[0., 0., 0., 0.], [2., 0., 0., 2.]])
    y = p.local(0, x)
    assert y[0] != y[1]
    np.testing.assert_array_equal(y, navigation(horizon=3).local(0, x[::-1])[::-1])
    assert run(p, budget=8)["evaluations"] == 24
