# Numerical benchmarks

Install with `python -m pip install -e ".[bbob]" -r requirements-dev.txt`.

## Public CDO-F28

Run `dcbo prepare-f28` to download the nine public inputs from [CDO 2025](https://github.com/iamrice/Proposal-for-Competition-on-Black-box-Consensus-based-Distributed-Optimization/tree/35d670dcbdeaeacb41d1a8df3ad111d591eb294e/Benchmarks). Alternatively point the loader to an unchanged copy of that Benchmarks directory. Input checksums are pinned. F11's typo is corrected in memory. Keep the original W matrices including their diagonals. Homogeneous problems score the base function at the mean decision. Heterogeneous ones average the local functions at that point. Transformed coordinates also enter the linear term.

```bash
CDO_ROOT=work/f28 python -m pytest -q
```

The F28 regression fixture contains three scores per function at linspace(-2,3,100), computed with the [companion reference](https://github.com/ruiyo/cdo-competition-benchmark/blob/7d38da7cd4b5c9af059197aaa45a9aaef9c19fbb/tools/audit.py) after the same correction. Offline tests skip this check when CDO_ROOT is unset.

## BBOB

`dcbo_bench.numerical.bbob(function=1, dimension=5, agents=5, first=1)` assigns successive COCO instances of one function to nodes of a ring. Minimize the mean raw value on the shared box. This distributed adaptation has its own optimum and cannot use single-instance COCO target hitting times.

## DCBO-128

The optional bridge needs the original Open-CDO V10.5.3.1 generator on PYTHONPATH and its dependencies. No original generator code or data is bundled. Run generation before spawning workers because the generator uses NumPy global state.

```python
from dcbo_bench.numerical import dcbo128
splits = dcbo128(seed=2026, expand=5)
kind, family, node_budget, problem = splits["test"][0]
```

Each split is checked for disjoint template identities and exact multiplicity. Training has 24/36/36 and testing has 8/12/12 homogeneous, heterogeneous and dimension-hybrid templates. Five instances per template give 480 training and 160 test instances. Family separation does not imply disjoint primitive functions. Keep the original normalized local objectives, global weighting, network, domain and per-node budgets.

### External reference algorithms

Use Python 3.11 with the original Open-CDO V10.5.3.1 project importable and its dependencies installed. The default command writes a JSONL index of both splits. Choose indices from that index before running a study.

```bash
python -m dcbo_bench.reference --output work/index.jsonl
python -m dcbo_bench.reference --split test --indices 0 40 100 \
  --algorithms MASOIE CCSA-DES DES --seeds 1001 1002 1003 --output work/reference.jsonl
```

Each row is flushed immediately. Use a fresh output path. The original single-process solvers retain their own batch sizes, topology handling and FE accounting. Unused FEs may remain after the final complete generation. The bridge checks counters and recomputes final fitness and mean Euclidean disagreement from the returned decisions. The original squared residual is not used. Messages and float counts come from the external simulator. Do not infer individual counts from floats. DES uses server aggregation, which enforces agreement by construction. Keep it separate from neighbor-based comparisons. This trusted offline bridge has no participant isolation and does not ship the original source.

For MASOIE, the maximum FE count can stay fixed while other nodes complete additional local batches after the last exchange. The original history may omit this tail. The bridge retains the final per-node counters and reports the difference from the history total as history_fe_gap. Unexpected discrepancies raise an error.
