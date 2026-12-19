# DCBO-Bench

**A Unified Benchmark Platform for Distributed Consensus Black-Box Optimization**

DCBO-Bench is an open benchmark initiative for evaluating black-box optimizers that operate over multiple agents with local objective access and neighbor-limited communication. It is designed to cover numerical optimization, application-driven optimization, and multi-agent interactive consensus tasks under both static and open dynamic environments.

[![tests](https://github.com/ruiyo/DCBO-Bench/actions/workflows/tests.yml/badge.svg)](https://github.com/ruiyo/DCBO-Bench/actions/workflows/tests.yml)

**Research preview · 研究预览版**　[中文使用指南](docs/quickstart.zh.md) · [验证记录](docs/validation.zh.md) · [开发路线](docs/roadmap.md)

Run a first experiment from this repository with Python 3.11.

```bash
python -m pip install -e .
dcbo describe --case sphere
dcbo run --case sphere --budget 1000 --backend process --stop-on-consensus --stable-window 5
dcbo run --case slots --budget 1000
dcbo paired --case uav --manifest configs/mixed_open.json --output work/uav.json
python -m dcbo_bench.study --config configs/three_tracks.json --output work/study
```

These commands need no external datasets. Use a new output filename on each run. Both local backends assume trusted code.

## 1. Benchmark scope

DCBO-Bench organizes tasks into three complementary tracks.

| Track | Scope | Representative resources |
|---|---|---|
| **NUM — Numerical consensus optimization** | Continuous black-box functions with homogeneous, heterogeneous, or dimension-hybrid local objectives | CDO-F28, DCBO-128, COCO/BBOB |
| **APP — Application-driven consensus optimization** | Engineering tasks grounded in real measurements, physical models, or application simulators | UTIAS MRCLAM, DPLib/PGLib, multi-UAV scenarios |
| **MAC — Multi-agent interactive consensus optimization** | Local decisions coupled through shared variables, constraints, or coordination requirements | FRODO/DCOP, VMAS, TAPAS, Moving AI/MAPF |

The three tracks are classified by their **primary task source and evaluation purpose**, not by mutually exclusive application domains. For example, multi-UAV coordination is an application scenario and may also instantiate a multi-agent consensus task.

### Consensus problem types

DCBO-Bench distinguishes two problem structures rather than forcing every task into a single shared-vector formulation.

1. **Global-variable consensus:** agents maintain local copies of a common decision vector and seek agreement while optimizing an aggregate objective.
2. **Partial/shared-variable consensus:** agents retain private decision variables and agree only on variables or constraints shared across neighboring agents.

Discrete task allocation, graph coloring, and path planning are not automatically global-variable consensus problems. They must be explicitly modeled with shared variables, coupling constraints, or a well-defined agreement criterion before being admitted as consensus benchmarks.

## 2. Common benchmark dimensions

Each benchmark instance should describe:

- problem family, source, version, and license/provenance;
- agent count and local information partition;
- decision domain, dimensions, and variable ownership;
- local objective and local constraints;
- consensus mode and consensus variables;
- communication graph and allowed neighbor interactions;
- evaluation budget and termination rule;
- static or dynamic environment configuration;
- public metadata and platform-private evaluation metadata.

Dynamic scenarios may include node join/exit, topology changes, communication disturbances, and objective/task drift. Each event must specify its trigger, timing, magnitude, duration, and recovery semantics.

## 3. Evaluation principles

**Common metrics**

- global objective quality or task utility;
- consensus residual and consensus success rate;
- objective-function evaluations (FEs);
- communication messages and bytes;
- runtime and termination status.

**Dynamic-environment metrics**

- performance degradation after an event;
- recovery time and post-event tracking error;
- consensus maintenance or re-establishment.

**Task-specific metrics**

Examples include localization RMSE, power-system operating cost, task completion rate, collision/constraint violations, and motion coordination error.

Metrics must be interpreted within each task family. Raw objective values from unrelated tasks must not be averaged into a single leaderboard without a documented normalization and aggregation protocol.

## 4. Available components

| Component | Implementation and limits |
|---|---|
| [NUM](benchmarks/numerical/README.md) | Pinned public CDO-F28 loader, COCO/BBOB adaptation and optional external DCBO-128 generator and static solver bridges |
| [APP](benchmarks/applications/README.md) | MRCLAM pose-assisted mapping checked on synthetic observations and a Dataset 1 mirror, DPLib two-region economic dispatch and simulated UAV rendezvous |
| [MAC](benchmarks/multi_agent/README.md) | Discrete slot allocation, partial sensor calibration and VMAS navigation rollouts |
| [Runtime](docs/evaluation_protocol.md) | Serial and child-process agents, local oracle, neighbor messaging, strict FE accounting and independent scoring |
| [Dynamic](docs/dynamic.md) | Paired runs, compound events, consensus and objective recovery |
| [Meta-optimization](docs/meta.md) | Offline configuration selection and held-out evaluation |
| [Competition](docs/competition.md) | Example participant ZIP, local SDK integration and trusted per-case scoring |

## 5. Development and testing

```bash
python -m pip install -e ".[bbob]" -r requirements-dev.txt
python -m pytest -q -rs
dcbo prepare-f28
dcbo run --case F1 --budget 200
```

External data, VMAS, original generators and competition SDK checks are conditional. See [validation notes](docs/validation.zh.md) for reproducible commands. The [source registry](docs/source_registry.md) separates available tasks from future integrations. See [taxonomy](docs/benchmark_taxonomy.md) and [metadata](docs/instance_spec.md) for the public contract. Private inputs and third-party datasets are not distributed here.

## 6. Related project

The existing [CDO Competition Benchmark](https://github.com/ruiyo/cdo-competition-benchmark) contains the earlier CDO-F28 competition implementation, agent SDK, baseline adapters, and Codabench-related work. DCBO-Bench is a broader research benchmark project; the participant example targets the linked public SDK. No live competition is managed by this repository.

## 7. Contributing

Please open an issue before adding a new benchmark family or importing an external dataset. Every contribution should document the source, license, task formulation, agent information boundaries, consensus semantics, and reproducibility procedure.

## 8. License

A repository-wide license has not yet been selected. Until one is added, do not assume that code or third-party datasets in this repository may be redistributed or reused. Each external resource remains subject to its original license and terms.
