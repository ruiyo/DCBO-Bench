"""Adapters for externally installed benchmark generators."""
from collections import Counter

import numpy as np

from .problem import Problem, ring


def bbob(function=1, dimension=5, agents=5, first=1):
    """Distribute distinct COCO instances of one function over a ring."""
    import cocoex

    if (any(type(i) is not int for i in (function, dimension, agents, first))
            or not 1 <= function <= 24 or dimension not in (2, 3, 5, 10, 20, 40)
            or agents < 2 or first < 1 or first + agents > 16):
        raise ValueError("invalid BBOB function, dimension or instance range")
    suite = cocoex.Suite("bbob", f"instances: {first}-{first+agents-1}",
                         f"dimensions: {dimension} function_indices: {function}")
    nodes = [suite.get_problem(j) for j in range(agents)]
    for j, problem in enumerate(nodes):
        if problem.id != f"bbob_f{function:03d}_i{first+j:02d}_d{dimension:02d}":
            raise ValueError("unexpected COCO problem ordering")

    def evaluate(i, batch):
        return np.array([nodes[i](row) for row in batch])

    return Problem(f"bbob-{function}-{dimension}-{first}-{agents}",
                   dimension, (-5., 5.), ring(agents), evaluate)


def dcbo128(seed=2026, expand=5, *, references=False):
    """Use the installed Open-CDO generator. Keep its random state local."""
    from open_cdo.dataset import BENCHMARK_128, make_dataset, profile_with_expand

    if type(expand) is not int or expand < 1:
        raise ValueError("expand must be a positive integer")
    state = np.random.get_state()
    try:
        train, test = make_dataset(profile_with_expand(BENCHMARK_128, expand), seed=seed)
    finally:
        np.random.set_state(state)
    families = {}
    splits = {}
    for split, dataset, sizes in (("train", train, (24, 36, 36)), ("test", test, (8, 12, 12))):
        rows = []
        counts = Counter()
        for index, p in enumerate(dataset.data):
            family = (p.benchmark_type, p.family_id)
            if families.setdefault(family, split) != split:
                raise ValueError("overlap between training and test families")
            counts[family] += 1
            key = f"dcbo128-{seed}-x{expand}-{split}-{index:05d}"
            def active_view(ids, p=p):
                active = np.asarray(ids, dtype=int)
                return (lambda i, x: p.local_eval(x, i, normalized=True, active_nodes=active),
                        lambda x: p.global_eval(x, normalized=True, active_nodes=active))

            problem = Problem(key, int(p.dim), (float(p.lb), float(p.ub)), p.mix_matrix,
                              lambda i, x, p=p: p.local_eval(x, i, normalized=True),
                              lambda x, p=p: p.global_eval(x, normalized=True),
                              active_view=active_view)
            row = (p.benchmark_type, p.family_id, int(p.MaxFEs), problem)
            if references:
                from functools import partial
                from .reference import evaluate
                row += (partial(evaluate, p, problem),)
            rows.append(row)
        expected = dict(zip(("homogeneous", "heterogeneous", "dimension_hybrid"), sizes))
        if Counter(t for t, _ in counts) != expected or set(counts.values()) != {expand}:
            raise ValueError("unexpected DCBO-128 profile")
        splits[split] = rows
    return splits
