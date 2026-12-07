# Candidate Benchmark Source Registry

This registry distinguishes candidate sources from integrated adapters. Listing a resource does not imply that it has been downloaded, validated, adapted, or approved for redistribution.

| Track | Resource | Intended use | Status |
|---|---|---|---|
| NUM | CDO-F28 | Existing distributed consensus numerical benchmark | Candidate for migration from the companion repository |
| NUM | DCBO-128 | Homogeneous, heterogeneous, and dimension-hybrid task families | Project-defined; specification and generator to be versioned |
| NUM | COCO/BBOB | Standard base functions and external validation | Requires distributed adaptation |
| APP | UTIAS MRCLAM | Multi-robot localization / cooperative mapping | Candidate; build local observation and pose-consensus tasks |
| APP | DPLib / PGLib-OPF | Regional power-system optimization | Candidate; define boundary variables and operating constraints |
| APP | Multi-UAV scenarios | Dynamic mission allocation and trajectory optimization | To be built in this project |
| MAC | FRODO / DCOP | Distributed constraint optimization | Candidate; define explicit agreement semantics |
| MAC | VMAS | Continuous multi-agent simulation | Candidate simulator; build local black-box objectives |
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
