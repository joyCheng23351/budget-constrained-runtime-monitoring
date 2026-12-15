#!/usr/bin/env python3
"""Build a compact, auditable handoff bundle from completed experiment data."""

import csv
import json
import shutil
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
PARTIAL = ROOT / "results/final_experiments/proposal_scale/runtime_runs.partial.csv"
PLAN = ROOT / "configs/proposal_scale_experiment_plan.csv"
MANIFESTS = ROOT / "results/online/manifests_proposal_scale"
OUT = ROOT / "results/team_handoff_2026-12-06"

csv.field_size_limit(sys.maxsize)


def read_csv(path):
    with path.open(newline="", encoding="utf-8-sig") as handle:
        return list(csv.DictReader(handle))


def write_csv(path, rows, fields=None):
    path.parent.mkdir(parents=True, exist_ok=True)
    if fields is None:
        fields = list(rows[0]) if rows else []
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def copy_file(source, destination):
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, destination)


def copy_tree(source, destination):
    if source.exists():
        shutil.copytree(source, destination, dirs_exist_ok=True)


def directory_size(path):
    return sum(item.stat().st_size for item in path.rglob("*") if item.is_file())


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)

    runs = read_csv(PARTIAL)
    plan = read_csv(PLAN)
    manifests = {}
    for path in MANIFESTS.glob("*.json"):
        manifest = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(manifest, dict) and "config_id" in manifest:
            manifests[manifest["config_id"]] = manifest

    expected = set()
    plan_meta = {}
    for row in plan:
        config = row["config_id"]
        if config == "valg":
            algorithm, budget, trial = "valg", "", "0"
        else:
            manifest = manifests[config]
            algorithm = manifest["algorithm"]
            budget = str(manifest["budget_pct"])
            trial = str(manifest["trial"])
        plan_meta[(row["project"], config)] = (algorithm, budget, trial)
        for repeat in range(1, int(row["repeats"]) + 1):
            expected.add((row["project"], str(repeat), config))

    observed = {(row["project"], row["repeat"], row["config_id"]) for row in runs}
    missing = []
    for project, repeat, config in sorted(expected - observed):
        algorithm, budget, trial = plan_meta[(project, config)]
        missing.append(dict(project=project, config_id=config, algorithm=algorithm,
                            budget_pct=budget, trial=trial, repeat=repeat))
    write_csv(OUT / "tables/missing_runs.csv", missing)

    coverage = []
    for project in sorted({key[0] for key in expected}):
        planned = {key for key in expected if key[0] == project}
        completed = planned & observed
        project_rows = [row for row in runs if row["project"] == project]
        coverage.append(dict(
            project=project,
            planned_unique_records=len(planned),
            completed_unique_records=len(completed),
            missing_unique_records=len(planned-completed),
            completion_pct=f"{100*len(completed)/len(planned):.2f}",
            successful_records=sum(row["status"] == "ok" for row in project_rows),
            failed_records=sum(row["status"] != "ok" for row in project_rows),
            actual_full_trace=int(any(row["trace_provenance"] == "actual-full-sharded" for row in project_rows)),
            actual_valgt_trace=int(any(row["trace_provenance"] == "actual-valgt-sharded" for row in project_rows)),
        ))
    write_csv(OUT / "tables/coverage_by_project.csv", coverage)

    groups = defaultdict(list)
    for row in runs:
        algorithm, budget, trial = plan_meta[(row["project"], row["config_id"])]
        groups[(row["project"], algorithm, budget, trial)].append(row)
    partial_summary = []
    for (project, algorithm, budget, trial), rows in sorted(groups.items()):
        walls = [float(row["wall_seconds"]) for row in rows if row["wall_seconds"]]
        memories = [float(row["peak_rss_bytes"]) for row in rows if row["peak_rss_bytes"]]
        rates = []
        for row in rows:
            attempts = int(row["monitor_attempts"]) if row["monitor_attempts"] else 0
            created = int(row["monitors_created"]) if row["monitors_created"] else 0
            if attempts:
                rates.append(created/attempts)
        partial_summary.append(dict(
            project=project, algorithm=algorithm, budget_pct=budget, trial=trial,
            completed_records=len(rows), successful_records=sum(row["status"] == "ok" for row in rows),
            wall_seconds_n=len(walls), wall_seconds_mean=f"{statistics.mean(walls):.6f}" if walls else "",
            wall_seconds_median=f"{statistics.median(walls):.6f}" if walls else "",
            peak_rss_bytes_n=len(memories), peak_rss_bytes_mean=f"{statistics.mean(memories):.3f}" if memories else "",
            peak_rss_bytes_median=f"{statistics.median(memories):.3f}" if memories else "",
            realized_creation_rate_n=len(rates),
            realized_creation_rate_mean=f"{statistics.mean(rates):.8f}" if rates else "",
        ))
    write_csv(OUT / "tables/partial_runtime_summary.csv", partial_summary)

    trace_rows = []
    for row in runs:
        if row["trace_provenance"].startswith("actual"):
            trace_rows.append(dict(project=row["project"], config_id=row["config_id"],
                provenance=row["trace_provenance"], observed_unique_traces=row["trace_observed_count"]))
    write_csv(OUT / "tables/actual_trace_runs.csv", trace_rows)

    inventory = []
    raw_roots = [
        ROOT / "results/final_experiments/proposal_scale/raw",
        ROOT / "results/final_experiments/main/raw",
        ROOT / "results/final_experiments/evolution/raw",
        ROOT / "results/final_experiments/expanded_history",
    ]
    for path in raw_roots:
        if path.exists():
            inventory.append(dict(path=str(path.relative_to(ROOT)), bytes=directory_size(path),
                                  files=sum(1 for item in path.rglob("*") if item.is_file())))
    write_csv(OUT / "tables/raw_data_inventory.csv", inventory)

    copy_file(PARTIAL, OUT / "data/proposal_scale_runtime_runs_partial.csv")
    for source in [
        ROOT / "results/final_experiments/evaluation/metrics_raw.csv",
        ROOT / "results/final_experiments/evaluation/metrics_summary.csv",
        ROOT / "results/final_experiments/evolution_evaluation/metrics_raw.csv",
        ROOT / "results/final_experiments/evolution_evaluation/metrics_summary.csv",
        ROOT / "results/final_experiments/evolution_official_scale/evolution_global_summary.csv",
        ROOT / "results/final_experiments/evolution_official_scale/evolution_project_summary.csv",
        ROOT / "data/valg_profiles/monitor_profile_proposal_scale.csv",
        ROOT / "configs/proposal_scale_experiment_plan.csv",
        ROOT / "configs/runtime_projects_proposal_scale.csv",
    ]:
        copy_file(source, OUT / "data" / source.name)

    copy_tree(ROOT / "results/final_experiments/figures_robust", OUT / "figures/main_three_project")
    copy_tree(ROOT / "results/final_experiments/evolution_figures_robust", OUT / "figures/local_evolution_poc")
    copy_tree(ROOT / "results/final_experiments/evolution_official_scale", OUT / "figures/official_evolution_scale")
    deprecated = OUT / "figures/deprecated_uncorrected_memory"
    for directory in (OUT / "figures/main_three_project", OUT / "figures/local_evolution_poc"):
        for pattern in ("*memory*.png",):
            for source in directory.glob(pattern):
                deprecated.mkdir(parents=True, exist_ok=True)
                source.replace(deprecated / f"{directory.name}__{source.name}")
    if deprecated.exists():
        (deprecated / "DO_NOT_USE_AS_FINAL.md").write_text(
            "# Deprecated memory figures\n\n"
            "These plots were generated before the peak-RSS sampler was corrected to include "
            "Surefire child JVMs. They are retained only for audit history and must not be used "
            "as final evidence. The partial five-project matrix uses the corrected process-tree "
            "RSS sampler.\n", encoding="utf-8")

    for source in [
        ROOT / "reports/FINAL_EXPERIMENT_PROTOCOL.md",
        ROOT / "reports/TEAM_HANDOFF_STATUS_2026-12-06.md",
        ROOT / "reports/TEAM_HANDOFF_README.md",
        ROOT / "reports/EXPERIMENTAL_RESULTS_REPORT.md",
        ROOT / "src/ONLINE_EVALUATION.md",
        ROOT / "src/evaluate_online.py",
        ROOT / "src/runtime_integration/run_online_matrix.py",
        ROOT / "src/runtime_integration/import_valg_trace_profile.py",
        ROOT / "src/runtime_integration/generate_final_plan.py",
        ROOT / "src/runtime_integration/analyze_official_evolution.py",
        ROOT / "src/runtime_integration/container_measure.sh",
        ROOT / "src/runtime_integration/process_tree_rss.py",
    ]:
        copy_file(source, OUT / "reproducibility" / source.name)

    copy_file(
        ROOT / "reports/TEAM_HANDOFF_STATUS_2026-12-06.md",
        OUT / "TEAM_HANDOFF_STATUS_2026-12-06.md",
    )
    copy_file(ROOT / "reports/TEAM_HANDOFF_README.md", OUT / "README.md")

    archive = shutil.make_archive(str(OUT), "zip", OUT.parent, OUT.name)
    print(json.dumps({
        "bundle": str(OUT), "archive": archive, "records": len(runs),
        "successful": sum(row["status"] == "ok" for row in runs),
        "missing": len(missing), "coverage": coverage, "inventory": inventory,
    }, indent=2))


if __name__ == "__main__":
    main()
