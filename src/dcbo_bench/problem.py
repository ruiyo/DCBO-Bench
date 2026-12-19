"""Organizer-side continuous, replicated-vector problem contract."""
from dataclasses import dataclass
from typing import Callable, Optional

import numpy as np


def ring(n):
    if type(n) is not int or n < 2:
        raise ValueError("need at least two nodes")
    eye = np.eye(n)
    return (eye + np.roll(eye, 1, axis=0) + np.roll(eye, -1, axis=0)) / 3


def points(x, d, bounds):
    a = np.asarray(x)
    if a.dtype.kind not in "iuf" or a.ndim != 2 or a.shape[1] != d or not len(a):
        raise ValueError(f"expected a nonempty real matrix with {d} columns")
    a = a.astype(float, copy=True)
    if not np.isfinite(a).all() or a.min() < bounds[0] or a.max() > bounds[1]:
        raise ValueError("nonfinite or out of bounds")
    return a


@dataclass(frozen=True)
class Problem:
    key: str
    d: int
    bounds: tuple
    weights: np.ndarray
    oracle: Callable
    objective: Optional[Callable] = None
    track: str = "NUM"
    active_view: Optional[Callable] = None

    def __post_init__(self):
        w = np.array(self.weights, dtype=float, copy=True)
        if (type(self.d) is not int or self.d <= 0 or len(self.bounds) != 2
                or not np.isfinite(self.bounds).all() or self.bounds[0] >= self.bounds[1]):
            raise ValueError("invalid domain")
        if (w.ndim != 2 or len(w) < 2 or w.shape[1] != len(w) or np.any(w < 0)
                or not np.allclose(w.sum(axis=1), 1, atol=1e-8, rtol=0)
                or not np.array_equal(w > 0, w.T > 0)):
            raise ValueError("expected row-stochastic weights and reciprocal links")
        seen, stack = {0}, [0]
        while stack:
            new = set(np.flatnonzero(w[stack.pop()])) - seen
            stack.extend(new)
            seen.update(new)
        if len(seen) < len(w):
            raise ValueError("disconnected graph")
        w.setflags(write=False)
        object.__setattr__(self, "weights", w)

    @property
    def n(self):
        return len(self.weights)

    def local(self, i, x):
        if type(i) is not int or not 0 <= i < self.n:
            raise ValueError("invalid node")
        batch = points(x, self.d, self.bounds)
        y = np.asarray(self.oracle(i, batch), dtype=float)
        if y.shape != (len(batch),) or not np.isfinite(y).all():
            raise ValueError("invalid oracle response")
        return y

    def score(self, solutions, tol=1e-3):
        x = points(solutions, self.d, self.bounds)
        if len(x) != self.n or not np.isfinite(tol) or tol <= 0:
            raise ValueError("invalid solution count or tolerance")
        center = np.clip(x.mean(axis=0), *self.bounds)
        disagreement = float(np.linalg.norm(x - center, axis=1).mean())
        if self.objective is None:
            value = np.mean([self.local(i, center[None])[0] for i in range(self.n)])
        else:
            value = self.objective(center)
        if not np.isfinite([disagreement, value]).all():
            raise ValueError("nonfinite score")
        return dict(fitness=float(value), disagreement=disagreement,
                    consensus=disagreement < tol)


def shifted_sphere(n=5, d=10, seed=2026):
    offsets = np.random.default_rng(seed).uniform(-3, 3, (n, d))
    return Problem(f"sphere-{n}-{d}-{seed}", d, (-5., 5.), ring(n),
                   lambda i, x: np.sum((x - offsets[i])**2, axis=1))
