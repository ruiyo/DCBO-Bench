"""Offline configuration and held-out evaluation with paired instance ranks."""
from functools import partial
from itertools import product
from statistics import mean

from .agents import LocalSearch
from .numerical import bbob, dcbo128
from .problem import shifted_sphere
from .runtime import run


def suite(name, seed=2026, budget=500, expand=5):
    """Return (family, original per-node budget, problem) tuples."""
    if name == "dcbo128":
        return {k: [(f"{t}-{f}", b, p) for t, f, b, p in rows]
                for k, rows in dcbo128(seed, expand).items()}
    if name == "bbob":
        return {k: [(f"f{i}", budget, bbob(i)) for i in ids]
                for k, ids in (("train", range(1, 19)), ("test", range(19, 25)))}
    if name == "scale":
        return {k: [(f"n{n}", budget, shifted_sphere(n, 10, seed+i)) for i in range(4)]
                for k, n in (("train", 5), ("test", 9))}
    raise ValueError("unsupported split")


def _check(rows, seeds):
    if (not rows or not seeds or len(set(seeds)) != len(seeds)
            or any(type(x) is not int or x < 0 for x in seeds)):
        raise ValueError("need instances and distinct optimizer seeds")
    if len({p.key for _, _, p in rows}) != len(rows):
        raise ValueError("duplicate instance")


def _trial(row, seed, params):
    family, budget, problem = row
    result = run(problem, factory=partial(LocalSearch, **params), seed=seed, budget=budget)
    return dict(family=family, **{k: result[k] for k in
                ("problem", "seed", "budget", "evaluations", "communication",
                 "fitness", "disagreement", "consensus")})


def fit(rows, seeds=(1001, 1002, 1003), scales=(.04, .12), mixes=(.5, .9)):
    """Only training rows enter selection. No tuning on held-out objectives."""
    _check(rows, seeds)
    params = [dict(scale=s, mix=m) for s, m in product(scales, mixes)]
    if not params:
        raise ValueError("empty grid")
    totals = [[] for _ in params]
    for row, seed in product(rows, seeds):
        results = [_trial(row, seed, c) for c in params]
        keys = [(not r["consensus"], 0 if r["consensus"] else r["disagreement"],
                 r["fitness"], r["communication"]) for r in results]
        for i, key in enumerate(keys):
            totals[i].append(1 + sum(v < key for v in keys) + .5*(keys.count(key)-1))
    ranks = list(map(mean, totals))
    return dict(schema="dcbo.local-search.v1", params=params[ranks.index(min(ranks))],
                train_families=sorted({r[0] for r in rows}),
                train_keys=[r[2].key for r in rows], train_seeds=list(seeds),
                train_budgets=[r[1] for r in rows], trials=len(rows)*len(seeds)*len(params),
                grid=params, mean_ranks=ranks)


def test_frozen(model, rows, seeds=(2001, 2002, 2003)):
    _check(rows, seeds)
    if model["schema"] != "dcbo.local-search.v1":
        raise ValueError("unsupported model")
    if (set(model["train_families"]).intersection(r[0] for r in rows)
            or set(model["train_keys"]).intersection(r[2].key for r in rows)
            or set(model["train_seeds"]).intersection(seeds)):
        raise ValueError("training and testing overlap")
    trials = [_trial(row, seed, model["params"]) for row, seed in product(rows, seeds)]
    return dict(params=model["params"], trials=trials,
                consensus_rate=mean(r["consensus"] for r in trials))


def main():
    from argparse import ArgumentParser
    import json
    from pathlib import Path
    cli = ArgumentParser(description="Train or test a fixed local-search configuration")
    cli.add_argument("stage", choices=("train", "test"))
    cli.add_argument("--suite", choices=("scale", "bbob", "dcbo128"), default="scale")
    cli.add_argument("--model", type=Path, required=True)
    cli.add_argument("--report", type=Path)
    args = cli.parse_args()
    splits = suite(args.suite)
    if args.stage == "train":
        output = args.model
        payload = dict(suite=args.suite, **fit(splits["train"]))
    else:
        if not args.report:
            cli.error("--report required for testing")
        output = args.report
        model = json.loads(args.model.read_text(encoding="utf8"))
        if model["suite"] != args.suite:
            cli.error("model and test suite differ")
        payload = dict(suite=args.suite, **test_frozen(model, splits["test"]))
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("x", encoding="utf8") as out:
        json.dump(payload, out, allow_nan=False, indent=2)
    print(args.stage, payload["params"], output)


if __name__ == "__main__":
    main()
