import numpy as np
import asyncio
import json
from zipfile import ZipFile
import pytest
from dcbo_bench.problem import shifted_sphere
from dcbo_bench.submission import Oracle, pack


def test_zip(tmp_path):
    a, b = tmp_path/"a.zip", tmp_path/"b.zip"
    pack(a)
    pack(b)
    assert a.read_bytes() == b.read_bytes()
    with ZipFile(a) as z:
        assert set(z.namelist()) == {"submission.json", "agent.py"}
        assert json.loads(z.read("submission.json"))["api"] == "cdo.agent.jsonl.v1"
        assert b"dcbo_bench" not in z.read("agent.py")
    with pytest.raises(ValueError):
        pack(tmp_path/"c.zip", mix=float("nan"))
    with pytest.raises(FileExistsError):
        pack(a)


def test_oracle():
    p = shifted_sphere(5, 1)
    o = Oracle(p)
    assert set(o.neighbor_weights(0)) == {1, 4}
    assert o.evaluate(0, [[0.]]) == p.local(0, [[0.]]).tolist()


def test_companion(tmp_path):
    rpc = pytest.importorskip("rpc_competition")
    p = shifted_sphere(3, 2)
    path = tmp_path/"submission.zip"
    pack(path)
    with ZipFile(path) as z:
        z.extractall(tmp_path/"submission")
    stage, manifest = rpc.load_submission(tmp_path/"submission")
    results = []
    for transport in ("jsonl", "binary"):
        for stop in (False, True):
            opts = dict(consensus_tolerance=1e-3, consensus_stable_window=2) if stop else {}
            session = rpc.Session(Oracle(p), 1001, 200,
                                  "consensus_or_budget" if stop else "budget",
                                  max_fes_overrun=0, **opts)
            asyncio.run(rpc.execute(session, stage, manifest, None, "process",
                                    tmp_path/f"{transport}{stop}", 60, transport))
            assert p.score(session.final)["consensus"]
            assert session.events == session.population
            assert sum(session.events) > 0
            assert session.consensus_stop == stop
            assert max(session.fes) < 200 if stop else min(session.fes) == 200
            results.append((np.asarray(session.final).tolist(), session.events, session.fes))
    assert results[:2] == results[2:]


def test_rank():
    from dcbo_bench.competition import rank_case

    def row(seed, value, cost=10, distance=.000999):
        return dict(problem="x", seed=seed, fitness=value, nodes=2, fes=[5, 5],
                    budget=5, evaluations=10, messages=cost,
                    individuals=cost, disagreement=distance)

    records = {"a": {1: row(1, 1), 2: row(2, 3)},
               "b": {1: row(1, 2), 2: row(2, 2)},
               "c": {1: row(1, 0), 2: row(2, 0)},
               "d": {1: row(1, -1), 2: row(2, -1, distance=.001)},
               "e": {1: row(1, -1), 2: row(2, -1, 11)},
               "f": {1: row(1, -1)}}
    scores = rank_case(records, "x", (1, 2), budget=5, cost_limit=10)
    assert [scores[k]["points"] for k in "abcdef"] == [1.5, 1.5, 3, 0, 0, 0]
    records["e"][2]["fitness"] = float("nan")
    with pytest.raises(ValueError):
        rank_case(records, "x", (1, 2), budget=5)
