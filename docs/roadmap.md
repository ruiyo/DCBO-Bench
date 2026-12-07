# Development Roadmap

## Phase 0 — Repository bootstrap
- [x] Define three benchmark tracks and consensus semantics.
- [x] Register candidate external sources and provenance requirements.
- [x] Define initial instance metadata and evaluation principles.
- [ ] Add automated schema validation and CI.

## Phase 1 — Numerical benchmark migration
- [ ] Audit the companion CDO-F28 implementation and identify reusable code.
- [ ] Specify and reproduce the DCBO-128 generation procedure.
- [ ] Add COCO/BBOB adapters without redistributing upstream data.
- [ ] Add deterministic fixtures and regression tests.

## Phase 2 — Common runtime
- [ ] Define local-oracle API and agent lifecycle.
- [ ] Implement neighbor-only message transport and accounting.
- [ ] Separate public instance metadata from evaluator-private state.
- [ ] Add independent global scoring and protocol compliance tests.

## Phase 3 — Application and multi-agent adapters
- [ ] MRCLAM cooperative localization task.
- [ ] DPLib regional power-system task.
- [ ] VMAS cooperative-control task.
- [ ] DCOP / task-allocation adapter with explicit agreement semantics.
- [ ] Multi-UAV dynamic scenario generator.

## Phase 4 — Dynamic environments and evaluation
- [ ] Node join/exit, topology changes, communication disturbance, task drift.
- [ ] Event manifests with timing, magnitude, duration, and seeds.
- [ ] Recovery and consensus-maintenance metrics.
- [ ] Cross-family, cross-topology, and cross-scale generalization protocols.

## Phase 5 — Baselines and platform integration
- [ ] Port MASOIE, CCSA-DES, and DES after interface and license review.
- [ ] Add MetaBBO training / testing adapters.
- [ ] Integrate Codabench submission and scoring packages.
- [ ] Publish benchmark version, baseline reports, and reproducibility artifacts.

A phase is complete only after documentation, tests, provenance, and reproducibility checks pass. Candidate sources are not considered integrated merely because they appear in the registry.
