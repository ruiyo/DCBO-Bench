"""Organizer-only map diagnostics. Never pass landmark truth to the optimizer."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from .applications import _raw, landmark_rmse, mrclam
from .problem import points


def _truth(root):
    table = np.loadtxt(root/"Landmark_Groundtruth.dat", ndmin=2)
    if table.shape[1] < 3 or not np.isfinite(table).all():
        raise ValueError("invalid ground truth")
    ordered = table[np.argsort(table[:, 0])]
    if not np.array_equal(ordered[:, 0], np.arange(6, 21)):
        raise ValueError("expected landmarks 6 through 20")
    return ordered[:, 1:3]


def audit(root, result=None):
    root = Path(root)
    if (root/"nodes").is_dir():
        raise ValueError("expected raw MRCLAM directory")
    truth = _truth(root)
    nodes = list(_raw(root, .2))
    counts = [len(n[0]) for n in nodes]
    idx, r, b, pose = [np.concatenate(c) for c in zip(*nodes)]
    angle = pose[:, 2]+b
    xy = pose[:, :2] + r[:, None]*np.column_stack((np.cos(angle), np.sin(angle)))
    diagnostics = []
    for label in range(15):
        projected = xy[idx == label]
        if not len(projected):
            raise ValueError("missing landmark observations")
        errors = np.linalg.norm(projected[:, None] - truth, axis=-1)
        medians = np.median(errors, axis=0)
        diagnostics.append(dict(subject=label+6, observations=len(projected),
                                nearest=int(medians.argmin())+6,
                                median_error_m=float(medians[label])))
    suspect = [d["subject"] for d in diagnostics if d["nearest"] != d["subject"]]
    report = dict(barcode_sha256=sha256((root/"Barcodes.dat").read_bytes()).hexdigest(),
                  retained=sum(counts), per_robot=counts, check_subjects=suspect,
                  landmarks=diagnostics)
    if result is not None:
        key = result["problem"]
        p = mrclam(root, bearing="-rb-" in key)
        if p.key != key:
            raise ValueError("result and observations differ")
        x = points(result["solutions"], p.d, p.bounds)
        score = p.score(x, tol=result.get("tolerance", .001))
        report.update(problem=p.key, rmse_m=landmark_rmse(x, truth), **score)
    return report


def main():
    cli = argparse.ArgumentParser(description="Inspect MRCLAM raw observations and score maps")
    cli.add_argument("--root", type=Path, required=True)
    cli.add_argument("--result", type=Path)
    args = cli.parse_args()
    row = json.loads(args.result.read_text(encoding="utf8")) if args.result else None
    print(json.dumps(audit(args.root, row), indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
