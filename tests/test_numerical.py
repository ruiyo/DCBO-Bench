import json
import os
from pathlib import Path

import numpy as np
import pytest

from dcbo_bench.f28 import F28, prepare
from dcbo_bench.numerical import bbob
from dcbo_bench.problem import Problem, shifted_sphere


def test_domain_and_disagreement():
    p = shifted_sphere(2, 1)
    s = p.score([[1], [-1]])
    assert s["disagreement"] == 1 and not s["consensus"]
    assert s["fitness"] == p.score([[0], [0]])["fitness"]
    for bad in ([[0]], [[0], [np.inf]], [[6], [2]], [[0], [np.nan]], [[1j], [2j]]):
        with pytest.raises(ValueError):
            p.score(bad)
    with pytest.raises(ValueError):
        Problem("bad", 1, (0, 1), np.eye(2), None)


def test_fail_closed(tmp_path):
    (tmp_path/"default_config.json").write_text("{}")
    with pytest.raises(ValueError, match="integrity"):
        prepare(tmp_path)


@pytest.mark.parametrize("function", range(1, 25))
def test_coco(function):
    pytest.importorskip("cocoex")
    p = bbob(function)
    x = np.zeros((p.n, p.d))
    assert p.score(x)["consensus"]
    assert p.local(0, x[:2])[0] != p.local(1, x[:2])[0]


@pytest.mark.skipif("CDO_ROOT" not in os.environ, reason="requires public CDO files")
def test_f28_against_companion():
    suite = F28(os.environ["CDO_ROOT"])
    expected = json.loads(Path(__file__).with_name("f28_expected.json").read_text())
    assert len(expected) == len(suite.config) == 28
    for name, row in expected.items():
        p = suite.problem(name)
        x = np.tile(np.linspace(-2, 3, 100), (p.n, 1))
        actual = [p.score(x)["fitness"], p.local(0, x[:1])[0], p.local(p.n-1, x[:1])[0]]
        np.testing.assert_allclose(actual, row, rtol=1e-9, atol=1e-7)
