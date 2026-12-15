# CS6158 Experiment Handoff and Progress Report (December 6, 2026)

> Historical status note: this document records the project state on December 6, 2026. The experiments listed as incomplete here were subsequently completed. See the package-level `README.md` and the canonical result directories for final status.

## 1. Executive Summary

At this checkpoint, the project had a real, reproducible three-project proof of concept, while the five-project matrix proposed for the final study was still in progress.

- **Completed primary evidence:** `almson-refcount`, `javadbf`, and `jlemmagen`; all 591 real executions succeeded, and all 465 runtime-mapping reports passed validation. The results included runtime, monitor counts, trace recall, violation recall, time saved, and realized-cost frontiers.
- **Completed five-project infrastructure:** `route53-infima` and `functional-utils` were added, yielding 1,139 stable location-by-specification candidates. The pipeline generated 260 policy manifests and passed one-to-one export checks.
- **Five-project progress at this checkpoint:** 547 real executions had succeeded, producing 542 unique evaluation records. Based on unique records, the matrix was 65.7% complete, with no failed runs and all 409 generated online-mapping reports passing validation.
- **Evolution experiments:** the budget-constrained policy had completed a transfer/exploration proof of concept on one later `javadbf` revision. Separately, the project reanalyzed Valg's official artifact across 46 projects and 1,472 revisions. These are distinct sources of evidence; the latter is not a large-scale experiment of this project's algorithms.
- **Claims that were not yet supported at this checkpoint:** completion of the five-project matrix; validation of this project's algorithms across 1,472 revisions; or use of the early three-project peak-memory figure as a final memory result.

## 2. Response to Instructor Feedback

The instructor identified four major gaps: the absence of a convincing proof of concept; missing trace preservation, violation preservation, and time-saved metrics; unclear differences among runs; and unclear aggregation of the reported times.

| Instructor concern | Status at this checkpoint | Available evidence | Remaining action at the time |
|---|---|---|---|
| Missing proof of concept | Resolved for three projects | 591 real instrumented executions; 465/465 mapping checks passed | Extend the same design to all five projects |
| Missing trace preservation | Resolved for three projects | Held-out trace measurements for each configuration; trace-recall and realized-cost figures | Complete the remaining five-project trace pairs and redraw the final figures |
| Missing violation preservation | Resolved for three projects | Canonical violation signatures from fresh JavaMOP executions | Complete all five-project repetitions and recompute summaries |
| Missing time saved | Resolved for three projects | Time saved relative to matched full monitoring | Complete the balanced five-project matrix and report median/IQR or mean/SD |
| Differences among runs unclear | Clarified | Each runtime run is a fresh Maven Surefire execution with a fixed revision, workload, and policy; repeats vary only in execution order and JVM/process noise | Preserve this definition in the final report and exclude trace-mode time from runtime comparisons |
| Time aggregation unclear | Clarified | Time is never summed across projects; results are grouped by project, algorithm, budget, and trial; median and IQR are primary, while mean and SD remain available | Continue reporting each project separately and state the sample size |

## 3. Progress Against the Original Proposal

### 3.1 Completed at This Checkpoint

1. **Real monitor-creation switch**
   - Stable candidate IDs combine project, source location, and specification.
   - Each policy is deployed as an allowlist of `(specification, stable creation location)` runtime keys.
   - All 465 main-study mapping reports and all 409 then-generated five-project mapping reports passed.

2. **Separation of historical profiling and held-out evaluation**
   - Selection manifests are generated from historical TraceMOP/Valg profiles.
   - Runtime, violation, and trace measurements come from later fresh executions rather than being inferred from historical labels.

3. **Three budgets and six selection methods**
   - Budgets: 20%, 50%, and 80%.
   - Methods: Random, Frequency, Utility/Cost, Redundancy-aware Greedy, 0-1 Knapsack, and Learned Value.
   - Baselines: no RV, full monitoring, and Valg.
   - Random uses five fixed trials; deterministic methods use one policy per budget.

4. **Core metrics**
   - End-to-end wall time.
   - Time saved relative to matched full monitoring.
   - Monitor attempts, created monitors, skipped monitors, and realized monitor-creation rate.
   - Unique-trace recall.
   - Unique-violation recall.
   - Unexpected trace and violation signatures.

5. **Complete three-project matrix**
   - Three projects, 33 configurations, five Java repetitions, and trace runs produced 591 real executions.
   - Every exit status was zero.
   - Results, figures, and explanations were stored in the handoff package.

6. **Software-evolution proof of concept**
   - On one later `javadbf` revision, the experiment ran no RV, full monitoring, Valg, the historical 20% Utility policy, and four variants that add one exploratory location.
   - All 47 real executions succeeded, and all 30 mapping checks passed.
   - Direct transfer retained approximately 89.27% of traces and 100% of violations, with a realized monitor rate of approximately 1.97% and median time saving of approximately 1.49%.

7. **Large-scale reanalysis of official Valg evolution data**
   - Coverage: 46 projects and 1,472 revisions.
   - ValgJ default: 27.28% median time reduction and 100% median outcome preservation.
   - ValgJ tuned: 25.57% median time reduction and 100% median outcome preservation.
   - ValgT default: 44.44% median time reduction and 88.20% median outcome preservation.
   - ValgT tuned: 43.29% median time reduction and 96.15% median outcome preservation.
   - This is a reanalysis of the published artifact and must not be described as validation of this project's five budgeted algorithms across 1,472 revisions.

### 3.2 Partially Completed at This Checkpoint

1. **Expansion from three projects to the proposed five-to-ten projects**
   - Five projects had been prepared: `almson-refcount`, `functional-utils`, `javadbf`, `jlemmagen`, and `route53-infima`.
   - Their historical profiles contained 1,139 candidates: 53, 396, 244, 102, and 344, respectively.
   - The five-project plan required 835 real executions and 825 unique evaluation records.
   - At this checkpoint, 547 real executions and 542/825 unique records were complete (65.7%), leaving 288 executions and 283 unique records.

2. **Five-project trace pairs**
   - Full and ValgT were complete for `almson-refcount`, `functional-utils`, and `javadbf`.
   - Full was complete but ValgT was outstanding for `jlemmagen`.
   - ValgT was complete but full TraceMOP was outstanding for `route53-infima`.

3. **Corrected five-project peak memory**
   - The new runner sampled total RSS across the Maven and Surefire process tree through `/proc` parent-process relationships.
   - The partial five-project runs used this corrected method, but the repetition matrix was not yet balanced enough for a final comparison.

### 3.3 Outstanding Work at This Checkpoint

1. Complete the remaining 288 five-project executions.
2. Complete the `jlemmagen/ValgT` and `route53-infima/full TraceMOP` trace runs.
3. Run compact trace replay for static policies against each project's held-out full trace.
4. Generate balanced five-project metrics and final figures.
5. Extend this project's evolution experiment beyond one later revision.
6. Isolate monitoring-only time; at this point, only end-to-end wall time was reliable.
7. Regenerate memory results with the corrected process-tree RSS measurement.
8. Report sample sizes and median/IQR while retaining mean/SD and Random-trial variation.

## 4. Exact Five-Project Status at This Checkpoint

| Project | Completed/planned records | Completion | Failures | Full trace | ValgT trace |
|---|---:|---:|---:|---|---|
| almson-refcount | 114/165 | 69.09% | 0 | Complete | Complete |
| functional-utils | 108/165 | 65.45% | 0 | Complete | Complete |
| javadbf | 106/165 | 64.24% | 0 | Complete | Complete |
| jlemmagen | 110/165 | 66.67% | 0 | Complete | Outstanding |
| route53-infima | 104/165 | 63.03% | 0 | Outstanding | Complete |
| **Total** | **542/825** | **65.70%** | **0** | **4/5** | **4/5** |

The 542 count refers to unique evaluation records. There were 547 actual executions because Java-mode and trace-mode executions for the same full or Valg configuration merge into one evaluation record.

## 5. Interpretation of the Available Results

### 5.1 `javadbf`

- Information-driven methods clearly outperformed Frequency.
- At the 20% budget, Learned Value, Redundancy Greedy, and Utility/Cost retained approximately 98.7% of traces, while Frequency retained approximately 63.8%.
- The main selection methods preserved 100% violation recall at all three budgets.
- Some configurations achieved approximately 30% median time savings relative to full monitoring.
- This was the strongest example of high preservation combined with real speedup.

### 5.2 `jlemmagen`

- Utility/Cost, Knapsack, Learned Value, and Greedy generally retained approximately 89% to 92% of traces.
- Low-budget Frequency retained only 33.3% of violations, while the information-driven methods retained 100%.
- Most selective configurations were not faster than full monitoring, and Valg was also slower than full.
- This project showed that fewer monitor creations do not automatically yield end-to-end speedup.

### 5.3 `almson-refcount`

- Most methods achieved 100% trace recall; the full run produced no violations, so violation recall was undefined.
- Most policies approached a 100% realized creation rate in fresh executions, showing that the historical proxy budget transferred poorly.
- This project primarily exposed the difference between nominal budget and realized cost.

### 5.4 Software Evolution

- On one later `javadbf` revision, violation-relevant locations remained stable: all transfer and exploration policies preserved 100% violation recall.
- Adding one exploratory location produced only a small trace-recall improvement but could raise the realized creation rate from approximately 1.97% to approximately 49.28%.
- Evolution-aware methods therefore need to model dynamic frequency drift and exploration cost explicitly.

## 6. Measurement and Interpretation Rules

1. Never sum times across projects; compare each project independently.
2. Use Java mode for end-to-end time, memory, violations, and monitor decisions. Do not include trace-mode time in runtime comparisons.
3. Target five performance repetitions per configuration and one trace execution per configuration.
4. A nominal budget is a historical event-check proxy, not the realized monitor-creation rate in a fresh run.
5. Valg has no fixed 20/50/80 budget and should be treated as an independent baseline compared through realized cost.
6. If the full run contains no violation, violation recall is undefined rather than zero.
7. An unbalanced partial matrix may be reported as progress but must not be used for final algorithm rankings.

## 7. Recommended Execution Order at This Checkpoint

1. Resume the remaining 288 executions from the partial canonical CSV and raw output directory.
2. Prioritize `jlemmagen/ValgT` and `route53-infima/full TraceMOP`.
3. Run compact trace replay and produce the final `runtime_runs.csv`.
4. Run `evaluate_online.py` and check every project for unexpected IDs and failed states.
5. Regenerate the five-project time, memory, recall, and realized-cost figures using corrected process-tree RSS.
6. Keep the official 1,472-revision Valg reanalysis separate from this project's local evolution experiment in the final report.

## 8. Files in the Historical Handoff Package

- `tables/coverage_by_project.csv`: five-project completion by subject.
- `tables/missing_runs.csv`: the 283 missing unique evaluation records at this checkpoint.
- `tables/partial_runtime_summary.csv`: descriptive statistics for the then-unbalanced partial matrix.
- `tables/actual_trace_runs.csv`: the eight completed trace runs.
- `tables/raw_data_inventory.csv`: raw-data locations, file counts, and byte counts.
- `data/proposal_scale_runtime_runs_partial.csv`: canonical checkpoint at that date.
- `data/metrics_summary.csv`: complete three-project summary.
- `figures/main_three_project/`: complete three-project figures.
- `figures/local_evolution_poc/`: local single-revision evolution figures.
- `figures/official_evolution_scale/`: reanalysis of 46 projects and 1,472 revisions.
- `reproducibility/`: protocols, interface documentation, and essential runner/evaluator scripts.
