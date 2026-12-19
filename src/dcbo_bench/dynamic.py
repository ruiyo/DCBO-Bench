"""Round-indexed disturbances for trusted, continuous research runs."""
from dataclasses import asdict, dataclass
from typing import Optional

import numpy as np

from .agents import LocalSearch, Node
from .problem import Problem, points


@dataclass(frozen=True)
class Event:
    kind: str
    start: int
    duration: int
    target: Optional[int] = None
    magnitude: Optional[float] = None

    @property
    def end(self):
        return self.start + self.duration

    def validate(self, n, rounds):
        if (any(type(v) is not int or v < 1 for v in (self.start, self.duration))
                or self.end > rounds+1):
            raise ValueError("event outside horizon")
        if self.kind in ("join", "exit"):
            if type(self.target) is not int or not 0 <= self.target < n or self.magnitude is not None:
                raise ValueError("invalid membership event")
        elif self.kind in ("loss", "drift"):
            if (self.target is not None or type(self.magnitude) not in (int, float)
                    or not 0 < self.magnitude <= 1):
                raise ValueError("invalid intensity")
        elif self.kind != "topology" or self.magnitude is not None or self.target is not None:
            raise ValueError("unknown event or fields")


def _schedule(events, n, rounds):
    members = set()
    for i, e in enumerate(events):
        e.validate(n, rounds)
        if e.target is not None:
            if e.target in members:
                raise ValueError("one membership interval per node")
            members.add(e.target)
        elif any(a.kind == e.kind and e.start < a.end and a.start < e.end
                 for a in events[:i]):
            raise ValueError("overlapping events of the same kind")
    return set(range(n)) - {e.target for e in events if e.kind == "join"}


def _network(problem, ids, changed):
    if changed:
        # An equal-weight path over active IDs.
        return {i: {j: 1/(2 + int(0 < k < len(ids)-1))
                    for j in ids[max(0, k-1):k+2] if i != j}
                for k, i in enumerate(ids)}
    if len(ids) != problem.n:
        # Keep the network connected when nodes are temporarily absent.
        return {i: {j: 1/min(3, len(ids))
                    for j in (ids[k-1], ids[(k+1) % len(ids)])}
                for k, i in enumerate(ids)}
    return {i: {int(j): float(w[j]) for j in np.flatnonzero(w) if j != i}
            for i, w in enumerate(problem.weights)}


def _summaries(trace, events, window, quality_margin):
    changes = sorted({r for e in events for r in (e.start, e.end) if r <= len(trace)})
    out = []
    for start, end in zip(changes, changes[1:] + [len(trace)+1]):
        segment = trace[start-1:end-1]

        def stable(predicate):
            streak = 0
            for r in segment:
                streak = streak+1 if predicate(r) else 0
                if streak == window:
                    return r["round"]-start+1
            return None

        def quality(r):
            return r["fitness_gap"] <= quality_margin*max(1., abs(r["static_on_live"]))

        recovery = stable(lambda r: r["consensus"])
        joint = stable(lambda r: r["consensus"] and quality(r))
        out.append(dict(start=start, last=end-1, events=segment[0]["events"],
                        pre_consensus=trace[start-2]["consensus"] if start > 1 else None,
                        peak_disagreement=max(x["disagreement"] for x in segment),
                        consensus_rate=sum(x["consensus"] for x in segment)/len(segment),
                        mean_fitness_gap=float(np.mean([x["fitness_gap"] for x in segment])),
                        quality_after_rounds=stable(quality), joint_after_rounds=joint,
                        joint_censored=joint is None, stable_after_rounds=recovery,
                        censored=recovery is None))
    return out


def paired(problem, events, *, rounds, budget, seed=1001, event_seed=2026,
           factory=LocalSearch, tol=1e-3, window=5, quality_margin=.05):
    """Compare trajectories under matched seeds and score on each live objective.

    Use mean-local scoring or an explicit active-set view. Each active node takes
    exactly one ask/tell step per round. A budget shortfall invalidates the pair.
    """
    if type(problem) is not Problem or (problem.objective is not None and problem.active_view is None):
        raise ValueError("requires continuous mean-local scoring or an active view")
    if (any(type(x) is not int or x < 1 for x in (rounds, budget, window))
            or not 0 < tol < np.inf or not 0 <= quality_margin < np.inf):
        raise ValueError("invalid protocol")
    events = tuple(events)
    initial = _schedule(events, problem.n, rounds)
    if len(initial) < 2:
        raise ValueError("need at least two initial agents")
    seeds = np.random.SeedSequence(seed).spawn(problem.n)
    lo, hi = problem.bounds
    direction = np.random.default_rng([event_seed, 0]).choice([-1., 1.], problem.d)

    def simulate(schedule, reference=None):
        agents, current, trace, centers = {}, {}, [], []
        fes, sent = [0]*problem.n, [0]*problem.n
        generation = [0]*problem.n
        for t in range(1, rounds+1):
            selected = [k for k, e in enumerate(schedule) if e.start <= t < e.end]
            members, loss, drift, changed = initial.copy(), 0., 0., False
            for k in selected:
                e = schedule[k]
                if e.kind == "exit":
                    members.remove(e.target)
                elif e.kind == "join":
                    members.add(e.target)
                elif e.kind == "loss":
                    loss = e.magnitude
                elif e.kind == "topology":
                    changed = True
                else:
                    drift = e.magnitude
            ids = sorted(members)
            if len(ids) < 2:
                raise ValueError("need at least two active agents")
            for i in set(agents)-members:
                del agents[i]
            weights = _network(problem, ids, changed)
            rng = np.random.default_rng([event_seed, t])
            offset = direction*drift*(hi-lo)
            dropped, following = 0, {}

            oracle, objective = (problem.active_view(ids) if problem.active_view
                                 else (problem.local, None))

            def query(i, x):
                y = np.asarray(oracle(i, np.clip(x-offset, lo, hi)), dtype=float)
                if y.shape != (len(x),) or not np.isfinite(y).all():
                    raise ValueError("invalid live observations")
                return y

            for i in ids:
                remaining = budget-fes[i]
                if remaining <= 0:
                    raise ValueError("budget exhausted before the scheduled horizon")
                if i not in agents:
                    source = seeds[i] if not generation[i] else seeds[i].spawn(1)[0]
                    generation[i] += 1
                    node = Node(i, problem.d, problem.bounds,
                                int(source.generate_state(1)[0]), remaining)
                    agents[i] = factory(node)
                inbox = {}
                for j in weights[i]:
                    if j in current:
                        sent[j] += 1
                        if rng.random() < loss:
                            inbox[j] = np.zeros(problem.d)
                            dropped += 1
                        else:
                            inbox[j] = current[j].copy()
                batch = points(agents[i].ask(weights[i].copy(), inbox, remaining),
                               problem.d, problem.bounds)
                if len(batch) > remaining:
                    raise ValueError("agent exceeded FE budget")
                fes[i] += len(batch)
                out = agents[i].tell(query(i, batch))
                following[i] = points([out], problem.d, problem.bounds)[0]
            current = following
            x = np.stack([current[i] for i in ids])
            center = np.clip(x.mean(axis=0), lo, hi)
            centers.append(center)
            residual = float(np.linalg.norm(x-center, axis=1).mean())

            def score(z):
                if objective is not None:
                    result = float(objective(np.clip(z-offset, lo, hi)))
                    if not np.isfinite(result):
                        raise ValueError("invalid live score")
                    return result
                return float(np.mean([query(i, z[None])[0] for i in ids]))

            value = score(center)
            row = dict(round=t, active=ids, events=selected, dropped=dropped,
                       evaluations=sum(fes), messages=sum(sent), fitness=value,
                       disagreement=residual, consensus=residual < tol)
            if reference is not None:
                row["static_on_live"] = score(reference[t-1])
                row["fitness_gap"] = value - row["static_on_live"]
            trace.append(row)
        return dict(trace=trace, sent=sent, fes=fes, messages=sum(sent),
                    individuals=sum(sent), payload_bytes=8*problem.d*sum(sent),
                    dropped=sum(row["dropped"] for row in trace),
                    solutions={str(i): current[i].tolist() for i in ids}), centers

    static, reference = simulate(())
    dynamic, _ = simulate(events, reference)
    return dict(problem=problem.key, budget=budget, rounds=rounds, seed=seed,
                event_seed=event_seed, events=[asdict(e) for e in events],
                window=window, tolerance=tol, quality_margin=quality_margin,
                static=static, dynamic=dynamic,
                transitions=_summaries(dynamic["trace"], events, window, quality_margin))
