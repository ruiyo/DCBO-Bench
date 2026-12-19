import numpy as np
import pytest

from dcbo_bench.dynamic import Event, paired
from dcbo_bench.multi_agent import allocation
from dcbo_bench.problem import shifted_sphere
from dcbo_bench.runtime import run


class Check:
    def __init__(self, node):
        self.i = node.index
        self.t = 0

    def ask(self, weights, inbox, remaining):
        self.t += 1
        if self.t == 2:
            assert len(inbox) == 2
            assert sum(weights.values()) == pytest.approx(2/3)
            assert all(np.all(v == 0) for v in inbox.values()) or all(
                np.all(v == 1) for v in inbox.values())
        self.value = [float(inbox[min(inbox)][0]) if inbox else 1.]
        return [self.value]

    def tell(self, values):
        return self.value


def test_static_and_loss():
    p = shifted_sphere(5, 1)
    a = paired(p, [Event("loss", 2, 1, magnitude=1.)], rounds=4,
               budget=4, factory=Check, window=2, quality_margin=0.)
    assert a["static"]["solutions"]["0"] == [1.]
    assert a["dynamic"]["solutions"]["0"] == [0.]
    assert a["dynamic"]["messages"] == 30 and a["dynamic"]["dropped"] == 10
    assert a["transitions"][0]["censored"]
    assert a["transitions"][1]["stable_after_rounds"] == 2
    assert a["transitions"][1]["joint_censored"] == (
        a["dynamic"]["trace"][-1]["fitness_gap"] > 0)


def test_parity():
    p = shifted_sphere()
    r = run(p, budget=100)
    a = paired(p, [], rounds=r["rounds"], budget=100)
    for k in ("static", "dynamic"):
        assert list(a[k]["solutions"].values()) == r["solutions"]
        assert a[k]["messages"] == r["messages"]
    assert all(row["fitness_gap"] == 0 for row in a["dynamic"]["trace"])


def test_mixed_replay():
    events = [Event("join", 3, 4, 4), Event("exit", 2, 2, 1),
              Event("topology", 2, 5), Event("drift", 1, 4, magnitude=.1),
              Event("loss", 2, 4, magnitude=.6)]
    p = shifted_sphere()
    a = paired(p, events, rounds=7, budget=100)
    assert a == paired(p, events, rounds=7, budget=100)
    assert a["dynamic"]["fes"] == [56, 40, 56, 56, 32]
    assert a["static"]["fes"] == [56]*4 + [0]
    assert [len(r["active"]) for r in a["dynamic"]["trace"]] == [4, 3, 4, 5, 5, 5, 4]
    assert a["dynamic"]["dropped"] > 0


def test_invalid():
    p = shifted_sphere()
    for events in ([Event("loss", 1, 1, magnitude=2)], [Event("unknown", 1, 1)],
                   [Event("join", 1, 2, 0), Event("exit", 1, 1, 0)], []):
        with pytest.raises(ValueError):
            paired(p, events, rounds=2, budget=1)
    with pytest.raises(ValueError, match="mean-local"):
        paired(allocation(), [], rounds=1, budget=1)
