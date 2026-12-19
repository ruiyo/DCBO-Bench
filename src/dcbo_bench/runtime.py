"""Synchronous logical P2P runner for trusted research code."""
from contextlib import ExitStack
import multiprocessing as mp
from time import monotonic

import numpy as np

from .agents import LocalSearch, Node
from .problem import points
from .partial import Partial


def _child(conn, factory, node):
    try:
        agent = factory(node)
        while True:
            op, args = conn.recv()
            if op == "close":
                return
            conn.send((True, getattr(agent, op)(*args)))
    except EOFError:
        pass
    except Exception as exc:
        conn.send((False, repr(exc)))
    finally:
        conn.close()


class _Worker:
    def __init__(self, factory, node, timeout):
        ctx = mp.get_context("spawn")
        self.conn, other = ctx.Pipe()
        self.timeout = timeout
        self.process = ctx.Process(target=_child, args=(other, factory, node), daemon=True)
        self.process.start()
        other.close()

    def call(self, op, *args):
        self.conn.send((op, args))
        if not self.conn.poll(self.timeout):
            raise TimeoutError("agent call timed out")
        ok, value = self.conn.recv()
        if not ok:
            raise RuntimeError(value)
        return value

    def close(self):
        self.conn.close()
        self.process.join(timeout=.5)
        if self.process.is_alive():
            self.process.kill()
            self.process.join()
        self.process.close()


def _start(stack, factory, node, backend, timeout):
    if backend == "process":
        worker = _Worker(factory, node, timeout)
        stack.callback(worker.close)
        return worker.call
    agent = factory(node)
    return lambda op, *args: getattr(agent, op)(*args)


def run(problem, *, factory=LocalSearch, seed=1001, budget=1000, tol=1e-3,
        backend="serial", timeout=60., stop_on_consensus=False, trace_every=0, stable_window=1):
    """Give each node a local batch and one vector per neighbor per round."""
    if type(budget) is not int or budget <= 0 or backend not in ("serial", "process"):
        raise ValueError("invalid budget or backend")
    if type(trace_every) is not int or trace_every < 0 or not 0 < timeout < float("inf"):
        raise ValueError("invalid trace interval or timeout")
    if type(stable_window) is not int or stable_window < 1 or not 0 < tol < np.inf:
        raise ValueError("invalid stability window or tolerance")
    streak = 0
    start = monotonic()
    n = problem.n
    weights = [{int(j): float(row[j]) for j in np.flatnonzero(row) if j != i}
               for i, row in enumerate(problem.weights)]
    routes = problem.routes() if isinstance(problem, Partial) else None
    if routes is not None:
        weights = [{j: weights[i][j] for j in route} for i, route in enumerate(routes)]
    sent, fes = [0]*n, [0]*n
    payload_bytes = 0
    trace, current = [], {}
    rounds = 0
    active = set()
    with ExitStack() as stack:
        call = [_start(stack, factory, Node(i, problem.d, problem.bounds,
                       int(s.generate_state(1)[0]), budget), backend, timeout)
                for i, s in enumerate(np.random.SeedSequence(seed).spawn(n))]
        reason = "budget"
        while min(fes) < budget:
            following = current.copy()
            updated = set()
            for i in range(n):
                left = budget - fes[i]
                if not left:
                    continue
                inbox = {}
                for j in weights[i]:
                    if j not in active:
                        continue
                    if routes is None:
                        inbox[j] = current[j].copy()
                    else:
                        inbox[j] = {k: float(current[j][source])
                                    for k, source in routes[i][j]}
                    payload_bytes += 8*len(inbox[j])
                    sent[j] += 1
                batch = points(call[i]("ask", weights[i].copy(), inbox, left),
                               problem.d, problem.bounds)
                if len(batch) > left:
                    raise ValueError("agent exceeded FE budget")
                values = problem.local(i, batch)
                fes[i] += len(values)
                out = call[i]("tell", values.copy())
                updated.add(i)
                following[i] = points([out], problem.d, problem.bounds)[0]
            active = updated
            current = following
            rounds += 1
            if stop_on_consensus or (trace_every and rounds % trace_every == 0):
                metrics = problem.score([current[i] for i in range(n)], tol)
                if trace_every and rounds % trace_every == 0:
                    trace.append(dict(round=rounds, evaluations=sum(fes), **metrics))
                success = metrics["consensus"] and metrics.get("feasible", True)
                streak = streak+1 if success else 0
                if stop_on_consensus and streak >= stable_window:
                    reason = "consensus"
                    break
    solutions = np.stack([current[i] for i in range(n)])
    return dict(problem=problem.key, seed=seed, budget=budget, backend=backend,
                tolerance=tol, stable_window=stable_window, stop_on_consensus=stop_on_consensus,
                rounds=rounds, termination=reason, fes=fes, evaluations=sum(fes),
                sent=sent, messages=sum(sent), individuals=sum(sent),
                payload_bytes=payload_bytes, communication=2*sum(sent)/n,
                seconds=monotonic()-start, solutions=solutions.tolist(), trace=trace,
                **problem.score(solutions, tol))
