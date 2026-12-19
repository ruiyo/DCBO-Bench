import numpy as np
import pytest
from dcbo_bench.agents import LocalSearch
from dcbo_bench.problem import shifted_sphere
from dcbo_bench.runtime import run


class Inspect(LocalSearch):
    def ask(self, weights, inbox, remaining):
        i = self.node.index
        assert set(weights) == {(i+1)%5, (i-1)%5}
        assert set(inbox) == (set() if remaining == self.node.budget else set(weights))
        for j, x in inbox.items():
            assert np.all(x == j)
            x[:] = 0
        return [[float(i)]]

    def tell(self, values):
        assert values.shape == (1,)
        return [float(self.node.index)]


class Overspend(LocalSearch):
    def ask(self, *args):
        return [[0], [1]]


def test_communication():
    r = run(shifted_sphere(5, 1), factory=Inspect, budget=3)
    assert r["messages"] == r["individuals"] == 20
    assert r["communication"] == 8 and r["payload_bytes"] == 160
    assert r["fes"] == [3]*5


def test_process_parity():
    p = shifted_sphere(3, 2)
    a = run(p, budget=100, trace_every=4)
    b = run(p, budget=100, trace_every=4, backend="process")
    for k in ("solutions", "fes", "trace", "fitness", "messages"):
        assert a[k] == b[k]
    assert a["evaluations"] == 300 and a["consensus"]
    assert run(p, budget=100, stop_on_consensus=True)["termination"] == "consensus"


def test_budget():
    with pytest.raises(ValueError, match="FE budget"):
        run(shifted_sphere(2, 1), factory=Overspend, budget=1)


def test_stability_and_conflicts():
    from dcbo_bench.multi_agent import allocation

    class AlwaysZero:
        def __init__(self, node):
            self.x = np.zeros(node.dimension)

        def ask(self, *args):
            return [self.x]

        def tell(self, values):
            return self.x

    params = dict(factory=AlwaysZero, budget=10, stable_window=3, stop_on_consensus=True)
    assert run(shifted_sphere(), **params)["rounds"] == 3
    r = run(allocation(), **params)
    assert r["consensus"] and not r["feasible"] and r["termination"] == "budget"
