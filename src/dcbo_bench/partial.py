"""Equal-length local vectors with different coordinate ownership."""
from dataclasses import dataclass

import numpy as np

from .problem import Problem, points, ring


@dataclass(frozen=True)
class Partial(Problem):
    """Matching integer labels denote copies of the same scalar variable."""
    labels: tuple = ()

    def __post_init__(self):
        super().__post_init__()
        if self.objective is not None or self.active_view is not None:
            raise ValueError("partial tasks use local costs at reconciled decisions")
        labels = tuple(tuple(row) for row in self.labels)
        if (len(labels) != self.n or any(len(row) != self.d or len(set(row)) != self.d
                or any(type(v) is not int for v in row) for row in labels)):
            raise ValueError("expected distinct integer labels within each node")
        groups = {}
        for i, row in enumerate(labels):
            for k, label in enumerate(row):
                groups.setdefault(label, []).append((i, k))
        shared = [members for members in groups.values() if len(members) > 1]
        if not shared:
            raise ValueError("no shared variables")
        for members in shared:
            owners = {i for i, _ in members}
            seen = {members[0][0]}
            while True:
                reached = seen | {j for i in seen for j in owners if self.weights[i, j] > 0}
                if reached == seen:
                    break
                seen = reached
            if seen != owners:
                raise ValueError("disconnected owners of shared coordinate")
        object.__setattr__(self, "labels", labels)
        object.__setattr__(self, "_groups", tuple(tuple(g) for g in shared))

    def routes(self):
        """For each receiver, map sender IDs to (receiver index, sender index)."""
        routes = []
        for i, own in enumerate(self.labels):
            incoming = {}
            for j, peer in enumerate(self.labels):
                if i != j and self.weights[i, j] > 0:
                    pairs = tuple((k, peer.index(label)) for k, label in enumerate(own)
                                  if label in peer)
                    if pairs:
                        incoming[j] = pairs
            routes.append(incoming)
        return routes

    def score(self, solutions, tol=1e-3):
        x = points(solutions, self.d, self.bounds)
        if len(x) != self.n or not 0 < tol < np.inf:
            raise ValueError("invalid solutions or tolerance")
        errors = []
        for group in self._groups:
            i, k = zip(*group)
            copies = x[i, k]
            center = float(np.clip(copies.mean(), *self.bounds))
            errors.extend(abs(copies-center))
            x[i, k] = center
        residual = float(np.mean(errors))
        worst = float(max(errors))
        fitness = float(np.mean([self.local(i, x[i:i+1])[0] for i in range(self.n)]))
        return dict(fitness=fitness, disagreement=residual, max_disagreement=worst,
                    shared_variables=len(self._groups), consensus=worst < tol)


def sensor_ring(n=5, seed=2026):
    """Synthetic calibration. One private bias and two shared endpoint signals."""
    if type(n) is not int or n < 3:
        raise ValueError("need at least three sensors")
    rng = np.random.default_rng(seed)
    signal = rng.uniform(-2, 2, n)
    bias = rng.uniform(-.5, .5, n)
    design = np.ones((n, 32, 3))
    design[:, :, 1:] = rng.uniform(-1, 1, (n, 32, 2))
    truth = np.column_stack((bias, np.roll(signal, 1), signal))
    observed = (design * truth[:, None]).sum(axis=2) + rng.normal(0, .03, (n, 32))
    labels = tuple((n+i, (i-1) % n, i) for i in range(n))

    def local(i, batch):
        return ((batch @ design[i].T - observed[i])**2).mean(axis=1)

    return Partial(f"sensor-ring-{n}-{seed}", 3, (-3., 3.), ring(n), local,
                   track="MAC", labels=labels)
