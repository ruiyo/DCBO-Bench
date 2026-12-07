# DCBO-Bench

**A Unified Benchmark Platform for Distributed Consensus Black-Box Optimization**

DCBO-Bench is an open benchmark initiative for evaluating black-box optimizers that operate over multiple agents with local objective access and neighbor-limited communication. It is designed to cover numerical optimization, application-driven optimization, and multi-agent interactive consensus tasks under both static and open dynamic environments.

> **Development status:** bootstrap stage. This repository currently defines the benchmark taxonomy, instance specification, and evaluation principles. Dataset adapters, execution runtimes, baseline implementations, and hidden evaluation services are being developed incrementally. A resource listed below is not necessarily integrated or redistributed in this repository.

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

## 4. Repository layout

```text
DCBO-Bench/
├── benchmarks/
│   ├── numerical/
│   ├── applications/
│   └── multi_agent/
├── configs/
├── docs/
├── src/dcbo_bench/
├── baselines/
├── environments/
├── evaluation/
├── codabench/
└── tests/
```

Directories will be populated as adapters and runtime components are implemented. Large, licensed, private, or externally hosted datasets should not be committed without checking redistribution terms.

## 5. Getting started

The software package and executable benchmark adapters are not yet released. The initial development documents are:

- [Benchmark taxonomy and task modeling](docs/benchmark_taxonomy.md)
- [Candidate dataset/source registry](docs/source_registry.md)
- [Instance specification](docs/instance_spec.md)
- [Evaluation protocol](docs/evaluation_protocol.md)
- [Development roadmap](docs/roadmap.md)

## 6. Related project

The existing [CDO Competition Benchmark](https://github.com/ruiyo/cdo-competition-benchmark) contains the earlier CDO-F28 competition implementation, agent SDK, baseline adapters, and Codabench-related work. DCBO-Bench is a broader research benchmark project; components will be reused only after interface, license, and security review.

## 7. Contributing

Please open an issue before adding a new benchmark family or importing an external dataset. Every contribution should document the source, license, task formulation, agent information boundaries, consensus semantics, and reproducibility procedure.

## 8. License

A repository-wide license has not yet been selected. Until one is added, do not assume that code or third-party datasets in this repository may be redistributed or reused. Each external resource remains subject to its original license and terms.
