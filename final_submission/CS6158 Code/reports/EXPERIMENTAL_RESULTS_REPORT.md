# Budget-Constrained Runtime Monitoring: Bilingual Experimental Results

## 1. Scope and reporting rules

**English.** This report presents the completed proof of concept on three main subjects (`almson-refcount`, `javadbf`, and `jlemmagen`) plus one later `javadbf` revision. The main matrix includes no RV, full monitoring, Valg, Random, Frequency, Utility/Cost, Redundancy-aware Greedy, 0-1 Knapsack, and Learned Value. Static methods are evaluated at 20%, 50%, and 80% historical proxy budgets. Time, peak memory, and violations use five independent Java runs; trace recall uses one actual trace run per configuration. Performance centers are medians and error bars are half-IQR; Random trace variation is across five independently sampled selections.

### Completion against the original plan

| Item | Status | Evidence |
|---|---|---|
| Real location-by-specification switch | Complete | 495 mapping reports; every checked decision is valid |
| Historical selection and held-out evaluation | Complete | Manifests are generated before fresh executions |
| 20/50/80% budgets and six selection methods | Complete | All main configurations executed |
| no-RV, full, and Valg baselines | Complete | Five timing/memory repetitions plus trace measurements |
| Runtime, memory, monitor count, trace recall, and violation recall | Complete | All metrics are visualized below |
| Software-evolution proof of concept | Complete at one revision | One later `javadbf` revision and five transfer/exploration policies |
| Five-to-ten initial projects | Not yet at the time of this report | This historical report covers three projects; the final package later expanded the study to five |
| 46-project, 1,472-revision evolution corpus | Not yet at the time of this report | This historical report covers one project and one later revision; the official corpus was analyzed separately later |
| Monitoring-only time | Not isolated | The reliable measurement is end-to-end wall time |

## 2. Execution completeness

![Execution and mapping completeness](experiment_coverage.png)

**English explanation.** The left panel shows that all 591 main-matrix runs and all 47 evolution runs completed with exit status 0, for 638 real executions. The right panel shows that all 465 main and 30 evolution location/specification decision reports passed semantic validation. This figure answers whether the experiments actually completed and whether the switch controlled the intended monitoring locations.

## 3. Main experiment

### Figure M1. Baseline end-to-end time

![Baseline wall time](figures_robust/baseline_wall_time.png)

**English explanation.** Gray is no RV, black is full monitoring, and teal is Valg. Median times for `javadbf` are about 2.97s, 35.67s, and 26.02s: Valg is faster than full but still much slower than no RV. For `jlemmagen`, the values are 2.32s, 46.13s, and 71.93s, so Valg is slower than full. For `almson-refcount`, they are 2.21s, 5.15s, and 4.98s. Valg's speed benefit is therefore project-dependent.

### Figure M2. Baseline peak memory

![Baseline peak memory](figures_robust/baseline_peak_memory.png)

**English explanation.** Peak process-tree RSS is similar across baselines: roughly 212-217 MiB for `javadbf`, 286-290 MiB for `jlemmagen`, and 221-235 MiB for `almson-refcount`. Selection strongly changes time and monitoring work, but fixed JVM, Maven, and test-framework memory dominates peak RSS, so memory does not necessarily fall linearly with budget.

### Figure M3. Unique-trace recall by budget

![Trace recall by budget](figures_robust/trace_recall_by_budget.png)

**English explanation.** On `javadbf`, information-driven methods clearly outperform Frequency: at 20%, Learned Value, Redundancy Greedy, and Utility/Cost retain about 98.7%, Knapsack retains 92.7%, while Frequency retains only 63.8%. At 80%, several methods reach about 99.7%-100%. `jlemmagen` is harder: Utility/Cost, Knapsack, Learned Value, and Greedy generally retain about 89%-92%, while Frequency at 20/50% retains only about 73%. Most methods reach 100% on `almson-refcount`, indicating concentrated trace information; Greedy retains about 88.5%. Large Random error bars show that which locations are selected matters substantially.

### Figure M4. Unique-violation recall by budget

![Violation recall by budget](figures_robust/violation_recall_by_budget.png)

**English explanation.** All principal selection methods preserve 100% violation recall on `javadbf` at all three budgets. On `jlemmagen`, information-driven methods also preserve 100%; Frequency preserves only 33.3% at 20% and 50%, reaching 100% at 80%. The `almson-refcount` full run contains no violations, so violation recall is undefined there; missing points must not be interpreted as failures.

### Figure M5. Time saved relative to full monitoring

![Time saved by budget](figures_robust/time_saved_by_budget.png)

**English explanation.** Positive values mean faster than full monitoring; negative values mean slower. `javadbf` shows the clearest benefit: median savings are 31.9% for 50% Knapsack, 30.1% for 80% Utility/Cost, and 34.6% for 80% Learned Value. Most `jlemmagen` values are negative, meaning policy/agent overhead offsets the reduced monitoring work. `almson-refcount` has a short, noisy workload, so results fluctuate around zero. Performance must be interpreted jointly with recall rather than from nominal budget alone.

### Figure M6. Peak-memory overhead by budget

![Memory overhead by budget](figures_robust/memory_overhead_by_budget.png)

**English explanation.** Most peak-memory changes relative to no RV are only a few percentage points and are not monotonic in budget. Some `jlemmagen` configurations are slightly below no RV because of measurement variation and JVM heap behavior, not because monitoring has negative memory cost. In this study, budget primarily changes monitor creation and time; peak RSS is comparatively insensitive.

### Figure M7. Realized monitor-creation rate

![Realized monitor rate](figures_robust/realized_monitor_rate_by_budget.png)

**English explanation.** The x-axis is historical proxy budget; the y-axis is the fraction of monitor-creation attempts actually created in the fresh execution. They differ substantially. For example, `javadbf` Knapsack realizes about 2.3%, 5.4%, and 52.7% at nominal 20%, 50%, and 80%; `jlemmagen` Utility/Cost realizes about 30.7%, 48.0%, and 82.6%. Most `almson-refcount` strategies approach 100%, showing poor transfer from historical proxy budget to actual activity. Fair comparisons must therefore use realized cost rather than nominal budget alone.

### Figure M8. Realized-cost versus trace-recall frontier

![Realized cost trace frontier](figures_robust/realized_cost_trace_frontier.png)

**English explanation.** This figure replaces nominal budget with realized monitor-creation rate. Upper-left is better: fewer monitor creations with higher trace preservation. On `javadbf`, information-driven strategies form a frontier clearly better than Frequency, demonstrating value from historical trace and overlap information. On `jlemmagen`, several methods preserve about 90% of traces at roughly 31%-83% creation rates, with limited gains from higher rates. Most `almson-refcount` points cluster at the upper-right, exposing failed budget transfer.

### Figure M9. Realized-cost versus violation-recall frontier

![Realized cost violation frontier](figures_robust/realized_cost_violation_frontier.png)

**English explanation.** This is the central comparison requested by the instructor: at comparable realized cost, which method preserves more violations? On `javadbf`, several information-driven methods preserve 100% of violations at very low realized creation rates. On `jlemmagen`, low-budget Frequency misses two violation types, whereas Utility/Cost, Greedy, Knapsack, and Learned Value preserve 100%. This supports using historical usefulness rather than frequency alone for violation preservation.

## 4. Valg comparison

**English.** Valg is not controlled by fixed 20/50/80% budgets, so it should not be forced onto nominal-budget curves. It is compared separately through the baseline and realized-cost results. On `javadbf`, Valg achieves 99.21% trace recall, 100% violation recall, and a 26.02s median time versus 35.67s for full. On `jlemmagen`, Valg achieves only 35.22% trace recall and 100% violation recall, while its 71.93s median is slower than full's 46.13s. On `almson-refcount`, Valg preserves 100% of traces and has time close to full.

## 5. Software-evolution experiment

### Figure E1. Evolution baseline wall time

![Evolution baseline wall time](evolution_figures_robust/baseline_wall_time.png)

**English explanation.** On the later `javadbf` revision, median no-RV, full, and Valg times are approximately 2.92s, 25.70s, and 25.12s. Valg is only about 2.1% faster than full, so its timing advantage is limited on this revision.

### Figure E2. Evolution baseline peak memory

![Evolution baseline peak memory](evolution_figures_robust/baseline_peak_memory.png)

**English explanation.** Median peak memory for no RV, full, and Valg is about 213.7, 225.9, and 211.3 MiB. The small differences again show that peak RSS is dominated by fixed execution-environment costs.

### Figure E3. Transferred-policy trace recall

![Evolution trace recall](evolution_figures_robust/trace_recall_by_budget.png)

**English explanation.** Directly transferring the historical 20% Utility policy preserves 89.27% of traces on the later revision. Four policies that add one explored location reach roughly 89.27%-89.53%, only a small improvement. Historical selections transfer reasonably well, but one explored location is insufficient to recover the remaining 10% of traces.

### Figure E4. Transferred-policy violation recall

![Evolution violation recall](evolution_figures_robust/violation_recall_by_budget.png)

**English explanation.** The directly transferred policy and every one-location exploration policy preserve 100% violation recall. At least for this revision, the locations responsible for specification violations remain stable across evolution.

### Figure E5. Evolution time saved

![Evolution time saved](evolution_figures_robust/time_saved_by_budget.png)

**English explanation.** The transferred 20% Utility policy saves about 1.49% median time; the four exploration variants save about 0.92%-1.54%. These differences are small and should not be presented as a substantial speedup. The main value here is preservation rather than performance.

### Figure E6. Evolution memory overhead

![Evolution memory overhead](evolution_figures_robust/memory_overhead_by_budget.png)

**English explanation.** Median memory overhead for transferred policies is approximately -1% to +4%, with no consistent trend. As in the main experiment, peak memory is not the metric most sensitive to these selection policies.

### Figure E7. Evolution realized monitor rate

![Evolution realized monitor rate](evolution_figures_robust/realized_monitor_rate_by_budget.png)

**English explanation.** The historical 20% Utility policy realizes only about 1.97% monitor creation on the later revision. Some one-location exploration variants remain near 1.97%, while others jump to about 49.28%. Newly explored locations can have radically different dynamic frequencies, motivating explicit uncertainty modeling in evolution-aware selection.

### Figure E8. Evolution realized-cost trace frontier

![Evolution trace frontier](evolution_figures_robust/realized_cost_trace_frontier.png)

**English explanation.** The direct transfer preserves 89.27% of traces at only about 1.97% realized creation, a strong upper-left point. Exploration variants that jump to about 49.28% creation improve trace recall by only about 0.26 percentage points and are not cost-effective.

### Figure E9. Evolution realized-cost violation frontier

![Evolution violation frontier](evolution_figures_robust/realized_cost_violation_frontier.png)

**English explanation.** Every transferred configuration achieves 100% violation recall, so the lowest-realized-cost transfer is preferable. On this revision, extra exploration provides no violation-preservation benefit.

## 6. Threats and interpretation

**English.** The completed proof of concept is supported by real instrumentation, fresh executions, logs, and repeated measurements, and directly supplies the trace preservation, violation preservation, and time-saved metrics requested by the instructor. External validity remains limited: there are three main subjects and one evolution revision; trace is executed once per configuration; `jlemmagen` exhibits trace nondeterminism; monitoring-only time is not isolated; and one successful 2,196s run was identified as a system outlier. Its extra rerun completed in 45.7s with identical semantic results, so performance plots use median/IQR while retaining both raw records.

## 7. Main conclusion

**English.** The strongest conclusion is not that a lower budget always makes the program faster. Rather, historical trace, violation, cost, and overlap information can identify more valuable locations than Frequency and, on some subjects, preserve all violations and nearly all traces at very low realized monitor-creation rates. Performance benefit and budget transfer remain strongly project-dependent. `javadbf` shows clear gains, `jlemmagen` shows high preservation without speedup, `almson-refcount` exposes proxy-budget mismatch, and the evolution study shows stable violations but shifting dynamic frequencies.
