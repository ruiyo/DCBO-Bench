import json
from pathlib import Path
import pytest
from dcbo_bench.study import execute, summary


def test_resume(tmp_path):
    config = {"cases": [{"case": "slots", "protocol": {"budget": 100}}],
              "seeds": [7, 8]}
    dest = tmp_path/"study"
    result = execute(config, dest)
    assert result[0]["repetitions"] == 2
    path = dest/"case-000-seed-7.json"
    original = path.read_bytes()
    (dest/"case-000-seed-8.json").unlink()
    assert execute(config, dest, resume=True) == result
    assert path.read_bytes() == original
    with pytest.raises(FileExistsError):
        execute(config, dest)
    with pytest.raises(ValueError, match="changed"):
        execute(dict(config, seeds=[7]), dest, resume=True)
    invalid = json.loads(original)
    invalid["result"]["fitness"] = 0
    path.write_text(json.dumps(invalid))
    with pytest.raises(ValueError, match="checkpoint"):
        execute(config, dest, resume=True)


def test_transitions(tmp_path):
    cfg = {"cases": [{"case": "sphere", "protocol": {
        "budget": 100, "rounds": 3, "window": 4,
        "events": [{"kind": "loss", "start": 1, "duration": 2, "magnitude": 1}]
    }}], "seeds": [11, 12]}
    out, = execute(cfg, tmp_path/"data")
    r = out["transitions"][0]["joint_after_rounds"]
    assert r == dict(confirmed=0, censored=2, mean_if_confirmed=None)
    with pytest.raises(ValueError):
        summary([{"problem": "one"}, {"problem": "two"}])


def test_manifest_matches():
    root = Path(__file__).resolve().parents[1]/"configs"
    assert (json.loads((root/"three_tracks.json").read_text())["cases"][-1]["protocol"]
            == json.loads((root/"mixed_open.json").read_text()))
