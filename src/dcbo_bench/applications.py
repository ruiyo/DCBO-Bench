"""Organizer-side application tasks. No third-party datasets bundled."""
from hashlib import sha256
import json
from pathlib import Path
import re

import numpy as np

from .problem import Problem, ring


def _raw(root, max_gap):
    pairs = np.loadtxt(root / "Barcodes.dat", ndmin=2)
    if pairs.shape[1] != 2 or not np.array_equal(pairs, pairs.astype(int)):
        raise ValueError("invalid barcode table")
    mapping = {code: int(subject)-6 for subject, code in pairs}
    if len(mapping) != len(pairs) or len(set(mapping.values())) != len(pairs):
        raise ValueError("ambiguous barcode table")
    for i in range(1, 6):
        t, x, y, angle = np.loadtxt(root / f"Robot{i}_Groundtruth.dat", ndmin=2).T
        if not np.isfinite(t).all() or len(t) < 2 or np.any(np.diff(t) <= 0):
            raise ValueError("expected strictly increasing pose timestamps")
        time, code, r, b = np.loadtxt(root / f"Robot{i}_Measurement.dat", ndmin=2).T
        idx = np.array([mapping.get(c, -1) for c in code])
        right = np.searchsorted(t, time).clip(1, len(t)-1)
        matched = ((t[right] == time) | (t[right-1] == time)
                   | (t[right] - t[right-1] <= max_gap))
        keep = ((idx >= 0) & (idx < 15) & (r >= .02) & np.isfinite(r)
                & np.isfinite(b) & (time >= t[0]) & (time <= t[-1]) & matched)
        pose = np.column_stack([np.interp(time[keep], t, v)
                                for v in (x, y, np.unwrap(angle))])
        yield idx[keep], r[keep], b[keep], pose


def _processed(root):
    for i in range(1, 6):
        with np.load(root / "nodes" / f"robot_{i}.npz", allow_pickle=False) as z:
            if z["robot_id"].item() != i:
                raise ValueError("robot ID mismatch")
            yield z["landmark_idx"], z["range_m"], z["bearing_rad"], z["robot_pose"]


def mrclam(root, *, bearing=True, max_gap=.2):
    """Five robots estimate a shared map of 15 landmarks with given robot poses."""
    root = Path(root)
    if not 0 < max_gap < np.inf:
        raise ValueError("invalid interpolation gap")
    if (root / "nodes").is_dir():
        meta = json.loads((root / "metadata.json").read_text(encoding="utf8"))
        kind = meta["data_kind"]
        nodes = list(_processed(root))
    else:
        kind = "synthetic_demo" if (root / "SYNTHETIC_NOT_UTIAS.txt").exists() else "raw"
        nodes = list(_raw(root, max_gap))
    digest = sha256()
    for idx, r, b, pose in nodes:
        if (idx.ndim != 1 or not idx.size or idx.dtype.kind not in "iu"
                or idx.min() < 0 or idx.max() >= 15 or r.shape != idx.shape
                or b.shape != idx.shape or pose.shape != (len(idx), 3)
                or np.any(r < .02) or not np.isfinite(np.c_[r, b, pose]).all()):
            raise ValueError("invalid local observations")
        digest.update(np.c_[idx, r, b, pose].astype("<f8").tobytes())
    if len(np.unique(np.concatenate([n[0] for n in nodes]))) != 15:
        raise ValueError("incomplete joint landmark coverage")

    def huber(z):
        a = np.abs(z)
        return np.where(a <= 2., .5*a*a, 2.*(a-1.))

    def local(i, batch):
        idx, r, b, pose = nodes[i]
        delta = batch.reshape(-1, 15, 2)[:, idx] - pose[:, :2]
        distance = np.maximum(np.linalg.norm(delta, axis=-1), 1e-10)
        loss = huber((distance-r)/.15)
        if bearing:
            angle = np.arctan2(delta[..., 1], delta[..., 0]) - pose[:, 2] - b
            loss += huber(((angle + np.pi) % (2*np.pi) - np.pi)/.10)
        return loss.mean(axis=1)

    mode = "rb" if bearing else "r"
    return Problem(f"mrclam-{kind}-{mode}-{digest.hexdigest()[:16]}", 30,
                   (-20., 20.), ring(5), local, track="APP")


def landmark_rmse(solutions, truth):
    """Organizer diagnostic in meters. Never included in the local oracle."""
    x, ref = np.asarray(solutions, float), np.asarray(truth, float)
    if (x.shape != (5, 30) or ref.shape != (15, 2)
            or not np.isfinite(x).all() or not np.isfinite(ref).all()):
        raise ValueError("invalid map or reference")
    delta = x.mean(axis=0).reshape(15, 2) - ref
    return float(np.sqrt(np.mean(np.sum(delta**2, axis=1))))


CASE_SHA = "4c4be0e3a40c2e99edf476b0ce71053e48a1811a878d764d33b163a9df5b51ae"


CASE_URL = ("https://raw.githubusercontent.com/LSU-RAISE-LAB/DPLib/"
            "adf4dbc156fbca8ca054e1efc4f1fa4f26700c28/"
            "pglib_opf_case5_pjm/pglib_opf_case5_pjm_2regions.m")


def prepare_dplib(path):
    """Download and verify the official file once. Never replace existing data."""
    from urllib.request import urlopen
    path = Path(path)
    if not path.exists():
        with urlopen(CASE_URL, timeout=60) as response:
            data = response.read(100_000)
        if sha256(data).hexdigest() != CASE_SHA:
            raise ValueError("DPLib download integrity error")
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as out:
            out.write(data)
    return dplib(path)


def dplib(path):
    """Read only the pinned two-region PJM case as numeric data."""
    data = Path(path).read_bytes().replace(b"\r\n", b"\n")
    if sha256(data).hexdigest() != CASE_SHA:
        raise ValueError("expected pinned DPLib case5_pjm_2regions.m")
    text = re.sub(r"%[^\n]*", "", data.decode())

    def table(region, name):
        block = re.search(rf"mpc_regionR{region}\.{name}\s*=\s*\[([^]]+)\]", text)
        return np.array([s.split() for s in block[1].split(";") if s.strip()], float)

    regions = []
    for region in [1, 2]:
        load = table(region, "bus")[:, 2].sum()
        gen, cost = table(region, "gen"), table(region, "gencost")
        if np.any(gen[:, 7] != 1) or np.any(cost[:, [0, 3, 4]] != [2, 3, 0]):
            raise ValueError("expected online generators and linear cost")
        regions.append((load, gen[:, 9], gen[:, 8], cost[:, 5], cost[:, 6]))
    ties = re.findall(r"\[([^]]+)\]", text.split("interregional_tielines_total =")[1])
    limit = sum(float(row.split()[5]) for row in ties if float(row.split()[10]) == 1)
    return _dispatch(regions, limit)


def _dispatch(regions, limit):
    # Shared x denotes R1 net exports in MW. Each region clears by merit order.
    low, high = -limit, limit
    stacks = []
    for sign, (load, lower, upper, slope, offset) in zip((1, -1), regions):
        a, b = sorted([sign*(lower.sum()-load), sign*(upper.sum()-load)])
        low, high = max(low, a), min(high, b)
        order = np.argsort(slope)
        capacity = (upper - lower)[order]
        stacks.append((sign, load-lower.sum(), lower @ slope + offset.sum(),
                       capacity, slope[order]))

    def local(i, batch):
        sign, base, fixed, cap, slope = stacks[i]
        remaining = base + sign*batch - (np.cumsum(cap)-cap)
        return fixed + np.clip(remaining, 0, cap) @ slope

    def total(x):
        return sum(local(i, x[None])[0] for i in range(2))

    return Problem("dplib-pjm5-2region-dispatch", 1, (float(low), float(high)),
                   np.full((2, 2), .5), local, total, "APP")


def rendezvous(n=5, seed=2026, epoch=0):
    """Synthetic planar fleet. The shared vector is (east, north, arrival time)."""
    if type(epoch) is not int or epoch < 0:
        raise ValueError("expected nonnegative epoch")
    weights = ring(n)
    rng = np.random.default_rng(seed)
    starts = rng.uniform(-1, 1, (n, 2))
    airspeed = rng.uniform(.8, 1.2, n)
    phase = rng.uniform(-np.pi, np.pi, n) + epoch*np.pi/3
    wind = .25*np.column_stack((np.cos(phase), np.sin(phase)))

    def local(i, batch):
        # Normalized time coordinate maps to [0.5, 3.5] time units.
        t = 2 + 1.5*batch[:, 2]
        velocity = (batch[:, :2]-starts[i])/t[:, None] - wind[i]
        speed = np.linalg.norm(velocity, axis=1)
        return t*(.2 + speed**2) + 100*np.maximum(0, speed-airspeed[i])**2

    return Problem(f"uav-rendezvous-{n}-{seed}-{epoch}", 3, (-1., 1.),
                   weights, local, track="APP")
