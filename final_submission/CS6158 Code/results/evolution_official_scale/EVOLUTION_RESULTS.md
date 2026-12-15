# Software-Evolution Results at the Original Proposal Scale

## Scope and provenance

**English.** This analysis uses the Valg artifact's `data/rq4.csv`, the exact
corpus cited by the original proposal: **1,472 passing revisions from 46 Java
projects**. The 1,695 SHA entries under `data/shas/` are candidate revisions;
they must not all be described as passing. The script
`src/runtime_integration/analyze_official_evolution.py` validates the 46/1,472
cardinality, forward-fills project identifiers, parses every compound result
cell, and produces revision-level and project-level CSV files without changing
the artifact source data.

## Figure 1: End-to-end time reduction

![Evolution time reduction](evolution_time_reduction.png)

**English.** Relative to full monitoring, the median end-to-end reduction is
27.28% for default ValgJ and 25.57% for tuned ValgJ. In trace mode, the median
reduction is 44.44% for default ValgT and 43.29% for tuned ValgT. The boxes are
wide and extend below zero, showing that selective monitoring is not uniformly
faster on every revision. This is why a single aggregate mean is insufficient:
results must retain revision- and project-level variation.

## Figure 2: Outcome preservation

![Evolution outcome preservation](evolution_outcome_preservation.png)

**English.** For the 981 revisions with a non-zero Java-mode outcome
denominator, all four quartiles for ValgJ preservation are 100%; the mean is
99.95% for default and 99.94% for tuned ValgJ. Revisions whose full-monitoring
outcome count is zero are treated as “not applicable,” not as artificial 100%
recall. Trace-mode preservation is more variable: default ValgT has median
88.20% and mean 76.15%, while tuned ValgT improves these to median 96.15% and
mean 88.76%.

## Figure 3: Per-project trade-off

![Project-level evolution trade-off](evolution_project_tradeoff.png)

**English.** Each point is one project's median across its passing revisions;
point size reflects revision count. Java-mode outcomes remain almost entirely
at 100% while time reduction varies substantially. Trace mode exposes the more
important trade-off: several projects achieve high time reduction and high
preservation, but a non-trivial subset loses many outcomes. This motivates the
proposal's budget-aware, history-based location selection rather than assuming
one fixed Valg policy transfers equally well to every evolving project.

## Reproducible outputs

- `evolution_revisions_normalized.csv`: all 1,472 normalized revision records.
- `evolution_project_summary.csv`: robust summaries for all 46 projects.
- `evolution_global_summary.csv`: mean, median, Q1, and Q3 for four Valg modes.
- Three PNG figures above, generated directly from the normalized CSV.

These artifact-scale results are reported separately from our own instrumented
budget-selection runs. They establish the original proposal's evolution scale;
our own held-out revision experiments test whether the new location-selection
algorithms transfer under the same monitoring interface.

