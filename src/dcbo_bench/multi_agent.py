"""Joint discrete assignments and simulator-backed common controller search."""
from functools import lru_cache

import numpy as np

from .problem import Problem, points, ring


class Allocation(Problem):
    """Each decision is a replica of a complete agent-to-slot assignment."""

    def decode(self, x):
        return np.floor(points(x, self.d, self.bounds) + .5).astype(int)

    def score(self, solutions, tol=1e-3):
        plans = self.decode(solutions)
        if len(plans) != self.n or not 0 < tol < np.inf:
            raise ValueError("invalid solutions or tolerance")
        # Plurality per variable, ties go to the smallest slot number.
        plan = np.array([np.bincount(c).argmax() for c in plans.T])
        disagreement = float(np.mean(plans != plan))
        edges = np.triu(self.weights > 0, 1)
        conflicts = int(np.sum(edges & (plan[:, None] == plan)))
        cost = sum(self.local(i, plan[None])[0] for i in range(self.n))
        return dict(fitness=float(cost), disagreement=disagreement,
                    consensus=disagreement == 0, conflicts=conflicts,
                    feasible=conflicts == 0, plan=plan.tolist())


def allocation(n=6, slots=3, seed=2026, *, costs=None, links=None):
    """Weighted graph coloring DCOP. One slot per agent, distinct across edges."""
    if type(slots) is not int or slots < 2 or type(n) is not int or n < 2:
        raise ValueError("invalid assignment dimensions")
    if costs is None:
        costs = np.random.default_rng(seed).uniform(0, 1, (n, slots))
    costs = np.array(costs, float, copy=True)
    if costs.shape != (n, slots) or not np.isfinite(costs).all() or costs.min() < 0:
        raise ValueError("invalid costs")
    if links is None:
        links = ring(n) > 0
    links = np.array(links, bool, copy=True)
    if links.shape != (n, n) or not np.array_equal(links, links.T):
        raise ValueError("expected undirected links")
    np.fill_diagonal(links, True)
    weights = links / links.sum(axis=1, keepdims=True)
    np.fill_diagonal(links, False)
    penalty = 1 + costs.max(axis=1).sum()

    def local(i, x):
        plans = np.floor(x + .5).astype(int)
        own = plans[:, i]
        conflicts = (plans[:, links[i]] == own[:, None]).sum(axis=1)
        return costs[i, own] + .5*penalty*conflicts

    from hashlib import sha256
    key = sha256(costs.astype("<f8").tobytes() + links.tobytes()).hexdigest()[:16]
    return Allocation(f"slot-{n}-{slots}-{key}", n, (0., float(slots-1)),
                      weights, local, track="MAC")


def navigation(n=3, horizon=10, seed=2026):
    """VMAS navigation with a common 2x2 feedback gain and physical interactions."""
    import torch
    import vmas

    if type(horizon) is not int or horizon < 1 or type(n) is not int or not 2 <= n <= 6:
        raise ValueError("invalid rollout dimensions")
    env = vmas.make_env(scenario="navigation", num_envs=1, device="cpu",
                        n_agents=n, collisions=True, seed=seed, shared_rew=False)

    @lru_cache(maxsize=256)
    @torch.no_grad()
    def simulate(candidate):
        env.reset(seed=seed)
        gain = torch.tensor(candidate, dtype=torch.float32).reshape(2, 2)
        agents = env.agents
        hits = torch.zeros(n)
        energy = torch.zeros(n)

        def error():
            return torch.cat([a.goal.state.pos-a.state.pos for a in agents])

        radii = torch.tensor([a.shape.radius for a in agents])
        contact = radii[:, None] + radii
        contact.fill_diagonal_(0)
        for _ in range(horizon):
            action = torch.clamp(error() @ gain.T, -1, 1)
            energy += action.square().sum(dim=1)
            env.step([a[None].clone() for a in action])
            pos = torch.cat([a.state.pos for a in agents])
            hits += (torch.cdist(pos, pos) < contact).sum(dim=1)
        return tuple((error().norm(dim=1) + (hits + .01*energy)/horizon).tolist())

    def local(i, x):
        return np.array([simulate(tuple(row))[i] for row in x])

    return Problem(f"vmas-navigation-{n}-{horizon}-{seed}", 4, (-3., 3.),
                   ring(n), local, track="MAC")
