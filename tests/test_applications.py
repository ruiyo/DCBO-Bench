import os
import numpy as np
import pytest
from dcbo_bench.applications import dplib, landmark_rmse, mrclam


def test_raw(tmp_path):
    np.savetxt(tmp_path/"Barcodes.dat", [[j, 100+j] for j in range(1, 21)])
    for i in range(1, 6):
        np.savetxt(tmp_path/f"Robot{i}_Groundtruth.dat",
                   [[0, 0, 0, 3.1], [.1, 0, 0, -3.1], [1, 0, 0, 0]])
        np.savetxt(tmp_path/f"Robot{i}_Measurement.dat",
                   [[.05, j, 1, 0] for j in range(106, 121)]
                   + [[.5, 106, 5, 0], [.05, 101, 8, 1], [.05, 999, 40, -2]])
    p = mrclam(tmp_path)
    x = np.tile([-1, 0], (5, 15))
    assert p.score(x)["fitness"] == pytest.approx(0)
    assert landmark_rmse(x, np.tile([-1, 1], (15, 1))) == 1
    assert p.local(0, -x)[0] > 10
    assert mrclam(tmp_path, bearing=False).local(0, -x)[0] == 0
    with pytest.raises(ValueError, match="invalid local"):
        mrclam(tmp_path, max_gap=.01)


def test_unknown_matpower(tmp_path):
    f = tmp_path/"case.m"
    f.write_text("unknown")
    with pytest.raises(ValueError, match="pinned"):
        dplib(f)


@pytest.mark.skipif("DPLIB_CASE" not in os.environ, reason="external PJM case")
def test_pjm():
    p = dplib(os.environ["DPLIB_CASE"])
    assert p.bounds == (-600., -80.)
    x = np.arange(-600, -79)[:, None]
    y = p.local(0, x) + p.local(1, x)
    assert x[y.argmin(), 0] == -410
    assert y.min() == p.score([[-410], [-410]])["fitness"] == 14810


def test_reject_download(tmp_path, monkeypatch):
    import io
    from dcbo_bench.applications import prepare_dplib
    monkeypatch.setattr("urllib.request.urlopen", lambda *a, **kw: io.BytesIO(b"unknown"))
    path = tmp_path/"case.m"
    with pytest.raises(ValueError, match="integrity"):
        prepare_dplib(path)
    assert not path.exists()
    path.write_text("local file")
    with pytest.raises(ValueError, match="pinned"):
        prepare_dplib(path)
    assert path.read_text() == "local file"


def test_map_audit(tmp_path):
    from dcbo_bench.mrclam_audit import audit
    codes = [[j, 100+j] for j in range(6, 21)]
    np.savetxt(tmp_path/"Barcodes.dat", codes)
    truth = [[j, j-5, 0] for j in range(6, 21)]
    np.savetxt(tmp_path/"Landmark_Groundtruth.dat", truth[::-1])
    for i in range(1, 6):
        np.savetxt(tmp_path/f"Robot{i}_Groundtruth.dat", [[0, 0, 0, 0], [.1, 0, 0, 0]])
        np.savetxt(tmp_path/f"Robot{i}_Measurement.dat",
                   [[.05, j+100, j-5, 0] for j in range(6, 21)])
    p = mrclam(tmp_path)
    row = dict(problem=p.key, solutions=np.tile(np.array(truth)[:, 1:].ravel(), (5, 1)))
    report = audit(tmp_path, row)
    assert report["check_subjects"] == [] and report["rmse_m"] == 0
    codes[5][1], codes[11][1] = codes[11][1], codes[5][1]
    np.savetxt(tmp_path/"Barcodes.dat", codes)
    assert audit(tmp_path)["check_subjects"] == [11, 17]
    with pytest.raises(ValueError, match="differ"):
        audit(tmp_path, row)
