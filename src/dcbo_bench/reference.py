"""Trusted offline bridge for the original Open-CDO static reference solvers."""
import numpy as np


def evaluate(source, problem, algorithm, seed=1001, tol=1e-3):
    from cdo_baselines.algorithms.masoie import MASOIE
    from cdo_baselines.algorithms.ccsa_des import CCSA_DES
    from cdo_baselines.algorithms.des import DES

    solvers = {"MASOIE": MASOIE, "CCSA-DES": CCSA_DES, "DES": DES}
    if algorithm not in solvers:
        raise ValueError("unknown reference solver")
    result = solvers[algorithm]().run(source, seed=seed)
    x = np.asarray(result.final_solutions, dtype=float)
    fes = [int(v) for v in result.metadata["fes_per_node"]]
    budget = int(source.MaxFEs)
    if len(fes) != problem.n or min(fes) < 1 or max(fes) > budget:
        raise ValueError("invalid reference FE counters")
    m = result.final_metrics
    # MASOIE logs a final uncommunicated step only if max(fes) changes.
    # Other nodes may finish more batches while the fastest node is done.
    gap = sum(fes) - int(m["total_fes"])
    if gap and not (algorithm == "MASOIE" and gap > 0
                    and int(m["max_fes"]) == max(fes)
                    and gap % int(result.metadata["config"]["swarm_size"]) == 0):
        raise ValueError("reference accounting mismatch")
    return dict(problem=problem.key, algorithm=algorithm, seed=seed,
                architecture="server" if algorithm == "DES" else "simulated_neighbors",
                backend="legacy", history_fe_gap=gap, fes=fes, budget=budget, evaluations=sum(fes),
                messages=int(m["comm_messages"]), floats=int(m["comm_floats"]),
                rounds=int(m["comm_rounds"]), solutions=x.tolist(),
                **problem.score(x, tol))


def inventory(splits):
    """Public index only. Do not serialize objectives, offsets or node data."""
    for split, rows in splits.items():
        for index, row in enumerate(rows):
            kind, family, budget, problem = row[:4]
            yield dict(split=split, index=index, problem=problem.key, kind=kind,
                       family=str(family), agents=problem.n, dimension=problem.d,
                       budget=budget)


def main():
    import argparse
    import json
    from pathlib import Path
    from .numerical import dcbo128

    parser = argparse.ArgumentParser(description="Index or evaluate original DCBO-128 cases")
    parser.add_argument("--expand", type=int, default=5)
    parser.add_argument("--dataset-seed", type=int, default=2026)
    parser.add_argument("--split", choices=("train", "test"), default="test")
    parser.add_argument("--indices", nargs="+", type=int)
    parser.add_argument("--seeds", nargs="+", type=int, default=[1001, 1002, 1003])
    parser.add_argument("--algorithms", nargs="+", choices=("MASOIE", "CCSA-DES", "DES"),
                        default=["MASOIE", "CCSA-DES"])
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    splits = dcbo128(args.dataset_seed, args.expand, references=True)
    rows = splits[args.split]
    if args.indices and any(i < 0 or i >= len(rows) for i in args.indices):
        parser.error("index outside split")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf8") as out:
        def save(record):
            print(json.dumps(record, allow_nan=False), file=out, flush=True)

        if not args.indices:
            for record in inventory(splits):
                save(record)
            return
        for index in args.indices:
            kind, family, _, _, solve = rows[index]
            for seed in args.seeds:
                for name in args.algorithms:
                    result = solve(name, seed)
                    result.pop("solutions")
                    save(dict(result, kind=kind, family=str(family), index=index,
                              split=args.split))


if __name__ == "__main__":
    main()
