"""Local interoperability checks with the companion CDO agent harness."""
import asyncio
import math
from pathlib import Path
from statistics import mean
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from .submission import Oracle, pack


def check_example(problem, *, budget=200, seed=1001, transport="binary",
                  timeout=120, tol=1e-3, window=2, scale=.12, mix=.65):
    """Run only a locally generated example under the external process harness."""
    import rpc_competition as rpc

    if transport not in ("binary", "jsonl") or type(budget) is not int or budget < 1:
        raise ValueError("invalid harness configuration")
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        pack(root/"example.zip", scale=scale, mix=mix)
        with ZipFile(root/"example.zip") as z:
            z.extractall(root/"example")
        stage, submission = rpc.load_submission(root/"example")
        session = rpc.Session(Oracle(problem), seed, budget, "consensus_or_budget",
                              max_fes_overrun=0, consensus_tolerance=tol,
                              consensus_stable_window=window)
        asyncio.run(rpc.execute(session, stage, submission, None, "process",
                                root/"logs", timeout, transport))
        if not all(0 < n <= budget for n in session.fes):
            raise ValueError("unexpected evaluation counters")
        messages, individuals = sum(session.events), sum(session.population)
        return dict(problem=problem.key, seed=seed, budget=budget, transport=transport,
                    nodes=problem.n, fes=session.fes, evaluations=sum(session.fes),
                    messages=messages, individuals=individuals,
                    communication=(messages+individuals)/problem.n,
                    termination=session.termination_reason,
                    **problem.score(session.final, tol))


def _eligible(row, problem, seed, budget, tol, cost_limit):
    """Input records must be generated and retained by the organizer."""
    if row is None:
        return False
    n = row["nodes"]
    if (row["problem"] != problem or row["seed"] != seed or row["budget"] != budget
            or type(n) is not int or n < 2 or len(row["fes"]) != n
            or any(type(v) is not int or v <= 0 or v > budget for v in row["fes"])
            or any(type(row[k]) is not int or row[k] < 0 for k in ("messages", "individuals"))
            or row["evaluations"] != sum(row["fes"])):
        raise ValueError("inconsistent organizer record")
    if not all(type(row[k]) in (int, float) and math.isfinite(row[k])
               for k in ("fitness", "disagreement")) or row["disagreement"] < 0:
        raise ValueError("invalid scores")
    return (row["disagreement"] < tol
            and row["messages"]+row["individuals"] <= n*cost_limit)


def rank_case(records, problem, seeds, *, budget, tol=.001, cost_limit=3_000_000):
    """One continuous case. Each entrant maps optimizer seeds to trusted rows."""
    if (len(seeds) != 2 or len(set(seeds)) != 2 or type(budget) is not int
            or budget < 1 or not 0 < tol < math.inf or not 0 <= cost_limit < math.inf):
        raise ValueError("invalid scoring protocol")
    valid, result = {}, {}
    nodes = set()
    for name, runs in records.items():
        if set(runs) - set(seeds):
            raise ValueError("unexpected optimizer seed")
        accepted = [_eligible(runs.get(s), problem, s, budget, tol, cost_limit) for s in seeds]
        nodes.update(r["nodes"] for r in runs.values() if r is not None)
        result[name] = dict(eligible=all(accepted), points=0., rank=None, fitness=None)
        if all(accepted):
            valid[name] = mean(runs[s]["fitness"] for s in seeds)
    if len(nodes) > 1:
        raise ValueError("inconsistent node counts")
    for name, cost in valid.items():
        rank = 1 + sum(v < cost for v in valid.values()) + .5*(list(valid.values()).count(cost)-1)
        result[name].update(fitness=cost, rank=rank, points=len(valid)-rank+1)
    return result


def main():
    from argparse import ArgumentParser
    import json
    from .f28 import F28
    from .problem import shifted_sphere

    cli = ArgumentParser(description="Check generated participant with public CDO SDK")
    cli.add_argument("--case", default="sphere")
    cli.add_argument("--root", default="work/f28")
    cli.add_argument("--transport", choices=("binary", "jsonl"), default="binary")
    cli.add_argument("--budget", type=int, default=200)
    cli.add_argument("--seed", type=int, default=1001)
    args = cli.parse_args()
    p = shifted_sphere() if args.case == "sphere" else F28(args.root).problem(args.case)
    print(json.dumps(check_example(p, budget=args.budget, seed=args.seed,
                                   transport=args.transport), allow_nan=False))


if __name__ == "__main__":
    main()
