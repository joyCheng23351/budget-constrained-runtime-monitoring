# Final Experiment Protocol

## Experimental unit and run definitions

Every runtime observation is one fresh Maven Surefire execution at a fixed
project revision. A configuration is the tuple `(project, algorithm,
budget_pct, random_seed)`. The five runtime repeats differ only in randomized
execution order and JVM/process noise; the workload, revision, policy, agent,
and measurement boundary are fixed. Times in the final tables are never summed
across projects. They are summarized per project and configuration as the mean
and sample standard deviation of five end-to-end wall-clock measurements.

The experiment uses three explicit controls:

- **no-RV**: the Java agent is disabled with `ADD_AGENT=0`;
- **full**: every switchable monitor-creation key is allowed;
- **Valg**: the original feedback-guided ValgJ/ValgT agents run without a
  static allowlist.

Static configurations cover random, frequency, utility/cost,
redundancy-aware greedy, additive knapsack, and leave-one-project-out learned
value selection at 20%, 50%, and 80% historical event-check proxy budgets.
Random selection uses five fixed seeds; deterministic methods use one policy.

## Historical selection and fresh evaluation

Policies are generated only from `data/valg_profiles/monitor_profile.csv`.
Stable candidate IDs hash the project, source location, and monitor
specification. Deployment converts each selected candidate to the exact
`(specification, stable creation location)` key used by the runtime policy.
Every manifest must pass a one-to-one export check. A second validation compares
the deployed policy with the decision log from a real test run and fails on an
incorrect create or skip decision.

The final evaluation does not infer violations from historical labels.
Violation signatures come from fresh Java-mode executions and are canonicalized
as specification plus reported site. Trace signatures come from fresh
TraceMOP/ValgT executions. Because TraceDB exceeds the local 3.8 GiB Docker VM
when one JVM retains the whole suite, trace collection uses one Surefire fork
per test class and unions all canonical trace shards. Full, ValgT, and every
selected configuration use the identical sharding rule. Trace-mode time is not
used in runtime comparisons; Java-mode remains unsharded and is repeated five
times.

## Metrics

- end-to-end wall time and time overhead relative to no-RV;
- time saved relative to matched full monitoring;
- process-tree peak RSS and memory overhead relative to no-RV;
- actual monitor attempts, created monitors, skipped monitors, and realized
  creation rate from `selection-decisions.tsv`;
- unique-trace recall relative to matched full TraceMOP;
- unique-violation recall relative to matched full JavaMOP;
- unexpected trace or violation signatures, which must be investigated rather
  than silently counted as recall.

Nominal proxy budget and realized monitor-creation rate are reported
separately. Comparisons with Valg use comparable Java or trace modes and the
nearest realized creation rate; equal nominal labels are not treated as equal
cost.

## Reproducibility artifacts

`configs/final_experiment_plan.csv` freezes every planned execution.
`results/final_experiments/raw/` stores console logs, wall-clock values,
process-tree RSS samples, violation counts, trace shards, and selection
decision logs. `runtime_runs.csv` is the canonical row-level interface.
`src/evaluate_online.py` produces raw and summarized metrics, and
`src/runtime_integration/plot_complete_results.py` produces the final figures.
The runner writes `runtime_runs.partial.csv` after every job and resumes only
from successful raw results.
