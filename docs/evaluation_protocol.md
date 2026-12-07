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
