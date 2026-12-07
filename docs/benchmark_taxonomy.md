# Benchmark Taxonomy and Task Formulation

## Three tracks

### NUM — Numerical consensus optimization
Continuous black-box functions organized by local-objective structure:
- homogeneous: agents optimize equivalent local objective structures;
- heterogeneous: local functions, parameters, shifts, or rotations differ;
- dimension-hybrid: agents own different coordinate subsets, with explicit overlap or coupling rules.

Candidate sources: the existing CDO-F28 benchmark, the project-generated DCBO-128 suite, and COCO/BBOB functions after adaptation. COCO/BBOB is a source of base functions, not a native distributed-consensus benchmark.

### APP — Application-driven consensus optimization
Tasks derived from real measurements, engineering models, or simulators:
- UTIAS MRCLAM: multi-robot localization and cooperative mapping;
- DPLib/PGLib: regional power-system optimization;
- multi-UAV: project-built dynamic mission, allocation, and trajectory scenarios.

Every application adapter must document the local observation partition, local objective, physical constraints, shared variables, and ground-truth access policy.

### MAC — Multi-agent interactive consensus optimization
Tasks whose agents make local decisions coupled by shared variables, constraints, or coordination rules:
- FRODO/DCOP: distributed constraint optimization; consensus semantics must be added explicitly;
- VMAS: simulator for building continuous cooperative-control tasks;
- TAPAS and Moving AI/MAPF: candidate sources for task allocation and path coordination, not consensus benchmarks without adaptation.

## Consensus semantics

**Global-variable consensus:** agents hold local copies of a common vector and seek agreement.

**Partial/shared-variable consensus:** agents retain private variables and agree only on shared variables or boundary quantities.

Do not label mere collision avoidance, conflict-free schedules, or coordinated behavior as consensus. Each task must state what quantity is agreed upon and how agreement is measured.

## Admission checklist

A task can be admitted to a consensus track only when it specifies:
1. agent identities and local information;
2. local objective/oracle and constraints;
3. decision-variable ownership;
4. consensus mode and consensus variables;
5. communication graph and allowed messages;
6. evaluation budget and termination;
7. independent scoring procedure;
8. source, version, license, and reproducibility notes.
