# Benchmark Instance Specification

This document defines the initial metadata contract. It is not yet a complete runtime protocol.

## Required fields

| Field | Meaning |
|---|---|
| schema_version | Version of this specification |
| instance_id | Stable unique identifier |
| track | NUM, APP, or MAC |
| source | Dataset / simulator provenance |
| agent_count | Number of participating agents |
| consensus_mode | global_variable or partial_shared |
| decision_domain | continuous, discrete, or mixed |
| local_objectives | Description and identifiers of local objective oracles |
| variable_ownership | Private and shared decision variables |
| communication_graph | Agent adjacency / permitted communication |
| evaluation_budget | Per-agent or global budget with explicit accounting |
| environment | Static or dynamic scenario configuration |
| scoring | Metrics and independent scoring references |

## Example metadata (illustrative only)

```yaml
schema_version: dcbo.instance.v0
instance_id: num-demo-001
track: NUM
source:
  name: project-generated
  version: 0.1.0
agent_count: 5
consensus_mode: global_variable
decision_domain: continuous
decision:
  dimension: 10
  bounds: [-5.0, 5.0]
variable_ownership:
  mode: replicated_common_vector
local_objectives:
  access: local_oracle_only
communication_graph:
  type: ring
  access: neighbor_only
evaluation_budget:
  unit: function_evaluations
  scope: per_agent
  maximum: 10000
environment:
  mode: static
scoring:
  global_objective: evaluator_only
  consensus_residual: evaluator_only
```

The example is a schema illustration, not a published benchmark instance or recommended experimental setting.

## Information boundaries

Public metadata may expose task family, dimensions, agent count, allowed communication semantics, and budget. Platform-private metadata may contain global objective composition, hidden test instances, ground truth, reference solutions, and scoring secrets.

Algorithm processes must not receive private metadata. The runtime must enforce this boundary; documentation alone is not a security mechanism.

## Runtime export

`dcbo describe --case slots --budget 1000 --output work/slots.json` emits public static metadata. The same case selectors and data roots are accepted by `dcbo run`. The exporter selects fields explicitly and excludes local functions, weights, raw measurements, ground truth and executable objects. No optimizer receives the metadata object. Use `python -m dcbo_bench.reference` for the lighter DCBO-128 split index.

The JSON Schema and Python loader validate the example in CI. The Python loader also checks ordered finite bounds and rejects blank IDs and implicit type conversions. The static runtime supports global replicas and equal-length local vectors with shared coordinates. See the sensor task in the multi-agent guide.
