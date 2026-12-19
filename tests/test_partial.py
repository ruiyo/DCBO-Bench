import numpy as np
import pytest

from dcbo_bench.partial import Partial, sensor_ring
from dcbo_bench.problem import ring
from dcbo_bench.runtime import run
from dcbo_bench.spec import describe
from dcbo_bench.submission import Oracle


class Sentinel:
    def __init__(self, node):
        self.i = node.index
        self.x = [-2.5, (self.i-1) % 5 / 2, self.i / 2]

    def ask(self, weights, inbox, remaining):
        if remaining < 3:
            left, right = (self.i-1) % 5, (self.i+1) % 5
            assert inbox == {left: {1: self.x[1]}, right: {2: self.x[2]}}
        return [self.x]

    def tell(self, values):
        return self.x


@pytest.mark.parametrize("backend", ["serial", "process"])
def test_partial_channels(backend):
    p = sensor_ring()
    out = run(p, factory=Sentinel, budget=3, backend=backend)
    assert out["messages"] == 20 and out["payload_bytes"] == 160
    assert out["consensus"] and out["shared_variables"] == 5
    assert describe(p, 3, "sensors")["consensus_mode"] == "partial_shared"
    with pytest.raises(ValueError):
        Oracle(p)


def test_private_values_and_max_gate():
    p = sensor_ring()
    x = np.zeros((5, 3))
    x[:, 0] = np.linspace(-1, 1, 5)
    assert p.score(x)["consensus"]
    x[0, 2] = .004
    r = p.score(x)
    assert r["disagreement"] < .001 and r["max_disagreement"] == .002
    assert not r["consensus"] and x[1, 1] == 0
    x[0, 2] = x[1, 1] = .002
    assert p.score(x)["fitness"] == pytest.approx(r["fitness"])


def test_ownership():
    with pytest.raises(ValueError, match="disconnected owners"):
        Partial("x", 1, (0, 1), ring(4), None, labels=((0,), (1,), (0,), (2,)))
    with pytest.raises(ValueError, match="distinct"):
        Partial("x", 2, (0, 1), ring(2), None, labels=((0, 0), (0, 1)))
