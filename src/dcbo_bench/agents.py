"""Trusted example agents. Each instance belongs to exactly one node."""
from dataclasses import dataclass
import numpy as np


@dataclass(frozen=True)
class Node:
    index: int
    dimension: int
    bounds: tuple
    seed: int
    budget: int


class LocalSearch:
    """Greedy local random search interleaved with weighted neighbor mixing."""
    def __init__(self, node, scale=0.12, mix=0.65):
        if not (0 < scale <= 1 and 0 < mix <= 1):
            raise ValueError("invalid policy")
        self.node = node
        self.rng = np.random.default_rng(node.seed)
        self.x = self.rng.uniform(*node.bounds, node.dimension)
        self.scale, self.mix = scale, mix

    def ask(self, weights, inbox, remaining):
        lo, hi = self.node.bounds
        progress = 1 - remaining / self.node.budget
        if inbox:
            rate = self.mix if progress < .75 else 1.
            update = np.zeros_like(self.x)
            for j, message in inbox.items():
                if isinstance(message, dict):
                    for k, value in message.items():
                        update[k] += weights[j] * (value - self.x[k])
                else:
                    update += weights[j] * (message - self.x)
            self.x = np.clip(self.x + rate * update, lo, hi)
        size = min(remaining, 8)
        batch = np.tile(self.x, (size, 1))
        radius = (hi - lo) * self.scale * max(0., 1 - progress / .75)**2
        if radius:
            batch[1:] += self.rng.normal(0, radius, batch[1:].shape)
        else:
            # During agreement, evaluate the mixed vector just once.
            batch = batch[:1]
        self.batch = np.clip(batch, lo, hi)
        return self.batch

    def tell(self, values):
        self.x = self.batch[np.argmin(values)].copy()
        return self.x
