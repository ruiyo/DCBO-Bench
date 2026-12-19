import pytest
from dcbo_bench.numerical import dcbo128
from dcbo_bench.problem import shifted_sphere
from dcbo_bench.reference import inventory


def test_index():
    row = ("homogeneous", 7, 1000, shifted_sphere())
    info, = inventory({"train": [row]})
    assert info["family"] == "7" and info["index"] == 0
    assert info["budget"] == 1000 and info["dimension"] == 10


def test_external_profile():
    pytest.importorskip("open_cdo")
    splits = dcbo128(expand=1, references=True)
    assert len(list(inventory(splits))) == 128
    _, _, budget, p, solve = splits["test"][0]
    for name in ("MASOIE", "CCSA-DES", "DES"):
        r = solve(name)
        assert r["fitness"] == p.score(r["solutions"])["fitness"]
        assert max(r["fes"]) <= budget
        assert (r["architecture"] == "server") == (name == "DES")
