# Evaluation Protocol

## Evaluation layers

### Common metrics
- objective quality / task utility;
- consensus residual and consensus success rate;
- objective-function evaluations (FEs);
- message count and transmitted bytes;
- runtime, timeout, and termination status.

### Dynamic metrics
- performance change after an event;
- recovery time under a declared recovery criterion;
- tracking error for time-varying targets;
- consensus maintenance or re-establishment time.

### Task-specific metrics
Examples: localization RMSE, power-system operating cost and constraint violations, mission completion rate, path length, collision rate, and motion coordination error.

## Consensus residual

For global-variable consensus with local copies x_i, a common residual is:

`r_c = (1 / N) * sum_i ||x_i - x_bar||_2`, where `x_bar = (1/N) * sum_i x_i`.

For partial/shared-variable consensus, compute residuals only over the shared coordinates or boundary variables defined by that task. Discrete tasks require task-appropriate agreement and conflict metrics; do not apply a Euclidean residual blindly.

## Fair comparison
1. Fix instance sets, seeds, budgets, stopping rules, and hardware/runtime constraints before evaluation.
2. Count objective evaluations consistently; report per-agent and aggregate budgets.
3. Separate algorithm execution from global scoring.
4. Report repeated-run statistics and uncertainty, not only a best run.
5. Compare objective values only within compatible task families unless a documented normalization is used.
6. Report failures, invalid outputs, constraint violations, and budget overruns.

## Security and isolation
The global evaluator must not provide optimization-time global information. Each agent receives only its local oracle and allowed neighbor messages. A shared process or shared filesystem is not a secure isolation boundary. Any public competition deployment requires a threat model, sandbox review, resource limits, and tests for information leakage.

## Local research runner

The runner supports continuous global consensus, discrete slot decoding and partial ownership on static graphs. Pass a picklable factory accepting a Node to `dcbo_bench.runtime.run`. An agent implements two methods.

* `ask(weights, inbox, remaining)` receives positive off-diagonal weights, the last round's received vectors keyed by neighbor ID, and the node's remaining budget. Return a real matrix of candidates. An empty first inbox is normal.
* `tell(values)` receives the corresponding local objective values only. Return a bounded decision vector. Each active neighbor can receive a copy next round. An exhausted node no longer updates or receives.

The runner counts one FE per row, enforces a strict per-agent budget and rejects overruns. At termination it scores all submitted vectors independently. Optional trace and stopping checks are evaluator calls outside the FE budget. Use the same stopping rule for all methods. The default runs through the budget. Early stopping tests mean distance to the centroid strictly below the tolerance, which defaults to 0.001.

A delivered directed vector costs one message plus one individual. Report their sum divided by the node count and separately the vector payload in float64 bytes. The last outputs are scored without an extra exchange. Simulated communication excludes local service calls, serialization and transport headers.

The serial backend runs trusted callbacks in one interpreter. The process backend spawns a child per node and dispatches calls in order through Python pipes. It sends node-specific inputs and collects outputs. It does not implement concurrent multi-host communication. Both backends require trusted code. Python object serialization, shared files and process permissions preclude using this runner for untrusted submissions. Timeouts apply to individual child responses.

The example LocalSearch uses random proposals, greedy local selection and weighted mixing. It reserves the last quarter of the budget for mixing and checking the resulting point. It is a reference for the protocol. No convergence or performance claim is implied.

Use `--trace-every 10` with `--output` to retain periodic diagnostics. With `--stop-on-consensus --stable-window 5 --tol 0.001`, every round is checked independently of the trace interval and five consecutive successful rounds are required. For discrete slots, success requires exact agreement after decoding and a conflict-free plan. The final consensus flag describes the last round, even if the stability window was not reached.
