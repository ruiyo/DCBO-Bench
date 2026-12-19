# Candidate Benchmark Source Registry

This registry distinguishes candidate sources from integrated adapters. Listing a resource does not imply that it has been downloaded, validated, adapted, or approved for redistribution.

| Track | Resource | Intended use | Status |
|---|---|---|---|
| NUM | CDO-F28 | Existing distributed consensus numerical benchmark | Pinned public adapter, regression-tested |
| NUM | DCBO-128 | Homogeneous, heterogeneous, and dimension-hybrid task families | Bridge to external Open-CDO V10.5.3.1, checked 640 instances |
| NUM | COCO/BBOB | Standard base functions and external validation | Distributed wrapper tested with COCO 2.8.4 |
| APP | UTIAS MRCLAM | Multi-robot localization / cooperative mapping | Pose-assisted mapping, verified on synthetic fixtures and a Dataset 1 mirror |
| APP | DPLib / PGLib-OPF | Regional power-system optimization | PJM case5 two-region economic dispatch only |
| APP | Multi-UAV scenarios | Dynamic mission allocation and trajectory optimization | Synthetic wind-dependent rendezvous |
| MAC | FRODO / DCOP | Distributed constraint optimization | Native graph coloring DCOP. FRODO reader pending |
| MAC | VMAS | Continuous multi-agent simulation | Navigation controller on VMAS 1.5.2 |
| MAC | TAPAS | Multi-robot task and motion planning | Candidate source; adapt to distributed task variables |
| MAC | Moving AI / MAPF | Multi-agent path-finding instances | Candidate source; conflict resolution is not automatically consensus |

## Source links

- CDO competition benchmark: https://github.com/ruiyo/cdo-competition-benchmark
- COCO platform: https://coco-platform.org/
- UTIAS MRCLAM: https://www.sr.utias.utoronto.ca/datasets/mrclam/index.html
- DPLib: https://github.com/LSU-RAISE-LAB/DPLib
- PGLib-OPF: https://github.com/power-grid-lib/pglib-opf
- FRODO: https://frodo-ai.tech/
- VMAS: https://github.com/proroklab/VectorizedMultiAgentSimulator
- TAPAS: https://tapas-dataset.github.io/
- Moving AI MAPF: https://movingai.com/benchmarks/mapf.html

## Required provenance record

For every imported source, record the canonical URL, citation, release or commit, download date, license, redistribution permission, checksum, preprocessing steps, and any generated derivative data. Do not commit third-party data until its license and redistribution conditions have been reviewed.
