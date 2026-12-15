# CS6158 Budget-Constrained Runtime Monitoring: Final Experiment Handoff

## 1. Package Contents and Completion Status

This package contains the project source code, frozen experiment configurations, historical profiling data, runtime-policy manifests, raw evidence from both final experiment suites, computed metrics, validation reports, result figures, and course reports. Every final run included in this package completed successfully and passed status validation.

| Experiment | Actual executions | Unique result records | Status | Mapping validation |
|---|---:|---:|---|---:|
| Five-project proposal-scale main study | 835 | 825 | All `ok` | 775/775 passed |
| Five-revision software-evolution study | 235 | 200 | All `ok` | 150/150 passed |
| **Total** | **1,070** | **1,025** | **All `ok`** | **925/925 passed** |

The main study covers `javadbf`, `jlemmagen`, `almson-refcount`, `functional-utils`, and `route53-infima`. For each project, it compares no RV, full monitoring, Valg, and six budgeted policies: Random, Frequency, Utility/Cost, Redundancy-aware Greedy, Additive Knapsack, and Learned Value. The historical proxy budgets are 20%, 50%, and 80%. Java-mode wall time and peak RSS were measured in five repetitions.

The evolution study covers five later revisions of `javadbf`. Each revision compares no RV, full monitoring, Valg, a transferred historical 20% Utility policy, and four configurations that add one exploratory location to the transferred policy. Java mode was repeated five times, and one trace run was collected for every monitored configuration.

## 2. Directory Structure

```text
code/
  src/                         Experiment, instrumentation, validation, analysis, and plotting code
  requirements.txt             Python dependencies
configs/                       Project, revision, and frozen experiment plans
data/valg_profiles/            Historical location/specification profiles
manifests/
  proposal_scale/              Main-study selections and candidate registries
  evolution_multi_revision/    Five-revision evolution selections
results/
  proposal_scale/              Main-study raw logs, decision logs, CSV files, and mapping validation
  proposal_scale_evaluation/   Main-study row-level and aggregate metrics
  proposal_scale_figures/      Nine final main-study figures
  evolution_multi_revision/    Evolution raw logs, decision logs, CSV files, and mapping validation
  evolution_multi_revision_evaluation/
  evolution_multi_revision_figures/
  evolution_official_scale/    Reanalysis of Valg's official 46-project, 1,472-revision dataset
reports/                       Protocols, reports, presentation files, and handoff documentation
SHA256SUMS                     SHA-256 checksums for files in this package
```

## 3. Canonical Data Entry Points

- Main-study raw summary: `results/proposal_scale/runtime_runs.csv`
- Main-study row-level metrics: `results/proposal_scale_evaluation/metrics_raw.csv`
- Main-study grouped statistics: `results/proposal_scale_evaluation/metrics_summary.csv`
- Evolution-study raw summary: `results/evolution_multi_revision/runtime_runs.csv`
- Evolution-study row-level metrics: `results/evolution_multi_revision_evaluation/metrics_raw.csv`
- Evolution-study grouped statistics: `results/evolution_multi_revision_evaluation/metrics_summary.csv`

Each canonical raw directory also contains:

- `wall-milliseconds.txt`: end-to-end execution time;
- `peak-rss-bytes.txt`: peak RSS of the complete process tree;
- `selection-decisions.tsv`: create/skip decisions for every monitor-creation attempt;
- `violation-counts/`: observed violation output;
- `all-traces*/`: sharded TraceMOP/ValgT traces;
- `mapping_validation/`: semantic validation of policy entries against runtime keys.

## 4. Reproduction Commands

From the repository root, create a Python environment and install the dependencies. The experiments require an installed and patched `valg-repro` Docker container.

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

Main study:

```bash
.venv/bin/python src/runtime_integration/run_online_matrix.py \
  --plan configs/proposal_scale_experiment_plan.csv \
  --container valg-repro \
  --manifests results/online/manifests_proposal_scale \
  --output results/final_experiments/proposal_scale
```

Five-revision evolution study:

```bash
.venv/bin/python src/runtime_integration/run_online_matrix.py \
  --plan configs/evolution_multi_revision_plan.csv \
  --container valg-repro \
  --manifests results/evolution/manifests_multi_revision \
  --output results/final_experiments/evolution_multi_revision
```

The runner reads `exit-status.txt` for completed jobs and resumes from the last checkpoint without repeating successful tasks.

Recompute main-study metrics:

```bash
.venv/bin/python src/evaluate_online.py \
  --input results/final_experiments/proposal_scale/runtime_runs.csv \
  --manifests results/online/manifests_proposal_scale \
  --output results/final_experiments/proposal_scale_evaluation
```

Regenerate main-study figures:

```bash
.venv/bin/python src/runtime_integration/plot_complete_results.py \
  --metrics results/final_experiments/proposal_scale_evaluation/metrics_raw.csv \
  --output results/final_experiments/proposal_scale_figures \
  --center median
```

Use the same evaluation and plotting commands for the evolution study, replacing the input, manifest, and output paths with their `evolution_multi_revision` counterparts.

## 5. Metric Definitions

- `trace_recall`: fraction of unique traces retained relative to the matched full TraceMOP run;
- `violation_recall`: fraction of distinct violations retained relative to the matched full JavaMOP run;
- `time_saved_vs_full_pct`: end-to-end time saved relative to full monitoring;
- `memory_overhead_pct`: peak process-tree RSS overhead relative to no RV;
- `monitor_creation_rate`: created monitors divided by monitor-creation attempts;
- `unexpected_trace_ids` and `unexpected_violation_ids`: signatures observed in a selective run but absent from the matched full reference.

## 6. Important Experimental Notes

1. A historical proxy budget is not the same as the realized monitor-creation rate in a fresh execution. Both values are retained in the reports and figures; actual cost must not be inferred from the 20%, 50%, or 80% label alone.
2. In the main study, Route53 ValgT produced 123 trace signatures that were absent from the matched full TraceMOP run. This does not change the successful execution status, and the number of unexpected violations is zero. It nevertheless indicates run-to-run trace nondeterminism for this subject and must be disclosed separately rather than silently counted toward recall.
3. The five-revision evolution study produced no unexpected traces or unexpected violations.
4. The official 46-project, 1,472-revision results are a large-scale reanalysis of Valg's published artifact. The five-revision evolution study consists of fresh instrumented executions of this project's algorithms and runtime switch. These two sources of evidence must be described separately.

## 7. Verification

`SHA256SUMS` at the package root contains SHA-256 checksums for all packaged files. After extraction, run:

```bash
shasum -a 256 -c SHA256SUMS
```

Run the automated tests with:

```bash
PYTHONPATH=src:src/runtime_integration \
  .venv/bin/python -m unittest \
  src/runtime_integration/test_manifest_and_canonicalization.py \
  src/test_evaluate_online.py
```

Both tests passed during final acceptance (2/2).
