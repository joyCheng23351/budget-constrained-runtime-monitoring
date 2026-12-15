#!/usr/bin/env python3
"""Normalize and visualize Valg's full 46-project evolution corpus.

The artifact's ``data/rq4.csv`` contains the 1,472 passing revisions cited in
the proposal.  Project names are only written on the first row of each project,
so this script first forward-fills them, parses all compound measurement cells,
and then derives per-revision and per-project preservation/time-reduction
metrics.  The original file is never modified.
"""

from __future__ import annotations

import argparse
import csv
import math
import re
from collections import defaultdict
from pathlib import Path

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt


CELL = re.compile(
    r"^\s*(?P<milliseconds>\d+)\s*ms"
    r"(?:\s*\((?P<count>\d+)(?:,\s*(?P<preservation>[\d.]+)%)?\))?\s*$"
)


def parse_cell(value: str) -> tuple[int, int | None, float | None]:
    match = CELL.match(value)
    if not match:
        raise ValueError(f"unrecognized rq4 cell: {value!r}")
    count = match.group("count")
    preservation = match.group("preservation")
    return (
        int(match.group("milliseconds")),
        int(count) if count is not None else None,
        float(preservation) / 100 if preservation is not None else None,
    )


def percentile(values: list[float], q: float) -> float:
    return float(np.percentile(np.asarray(values, dtype=float), q))


def summarize(values: list[float], prefix: str) -> dict[str, str]:
    if not values:
        return {f"{prefix}_{key}": "" for key in ("mean", "median", "q1", "q3")}
    return {
        f"{prefix}_mean": f"{float(np.mean(values)):.6f}",
        f"{prefix}_median": f"{percentile(values, 50):.6f}",
        f"{prefix}_q1": f"{percentile(values, 25):.6f}",
        f"{prefix}_q3": f"{percentile(values, 75):.6f}",
    }


def load_rows(path: Path) -> list[dict[str, object]]:
    normalized: list[dict[str, object]] = []
    current_project = ""
    with path.open(newline="", encoding="utf-8-sig") as handle:
        for source in csv.DictReader(handle):
            if source["project"].strip():
                current_project = source["project"].strip()
            if not current_project:
                raise ValueError("first evolution row has no project name")

            test_ms, _, _ = parse_cell(source["test_time"])
            java_ms, java_count, _ = parse_cell(source["javamop"])
            vjd_ms, vjd_count, vjd_pres = parse_cell(source["ValgJ_default"])
            vjo_ms, vjo_count, vjo_pres = parse_cell(source["ValgJ_optimal"])
            trace_ms, trace_count, _ = parse_cell(source["tracemop"])
            vtd_ms, vtd_count, vtd_pres = parse_cell(source["ValgT_default"])
            vto_ms, vto_count, vto_pres = parse_cell(source["ValgT_optimal"])

            normalized.append(
                {
                    "project": current_project,
                    "revision_index": int(source["index"]),
                    "sha": source["sha"],
                    "test_ms": test_ms,
                    "javamop_ms": java_ms,
                    "valgj_default_ms": vjd_ms,
                    "valgj_optimal_ms": vjo_ms,
                    "tracemop_ms": trace_ms,
                    "valgt_default_ms": vtd_ms,
                    "valgt_optimal_ms": vto_ms,
                    "javamop_outcomes": java_count,
                    "valgj_default_outcomes": vjd_count,
                    "valgj_optimal_outcomes": vjo_count,
                    "tracemop_outcomes": trace_count,
                    "valgt_default_outcomes": vtd_count,
                    "valgt_optimal_outcomes": vto_count,
                    "valgj_default_preservation": vjd_pres,
                    "valgj_optimal_preservation": vjo_pres,
                    "valgt_default_preservation": vtd_pres,
                    "valgt_optimal_preservation": vto_pres,
                    "valgj_default_time_reduction": 1 - vjd_ms / java_ms,
                    "valgj_optimal_time_reduction": 1 - vjo_ms / java_ms,
                    "valgt_default_time_reduction": 1 - vtd_ms / trace_ms,
                    "valgt_optimal_time_reduction": 1 - vto_ms / trace_ms,
                }
            )
    return normalized


def write_csv(path: Path, rows: list[dict[str, object]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def project_summaries(rows: list[dict[str, object]]) -> list[dict[str, str]]:
    groups: dict[str, list[dict[str, object]]] = defaultdict(list)
    for row in rows:
        groups[str(row["project"])].append(row)
    output: list[dict[str, str]] = []
    metrics = (
        "valgj_default_time_reduction",
        "valgj_optimal_time_reduction",
        "valgt_default_time_reduction",
        "valgt_optimal_time_reduction",
        "valgj_default_preservation",
        "valgj_optimal_preservation",
        "valgt_default_preservation",
        "valgt_optimal_preservation",
    )
    for project, project_rows in sorted(groups.items()):
        summary: dict[str, str] = {"project": project, "revisions": str(len(project_rows))}
        for metric in metrics:
            values = [float(row[metric]) for row in project_rows if row[metric] is not None]
            summary.update(summarize(values, metric))
        output.append(summary)
    return output


def global_summary(rows: list[dict[str, object]]) -> list[dict[str, str]]:
    configurations = (
        ("ValgJ default", "valgj_default_time_reduction", "valgj_default_preservation"),
        ("ValgJ tuned", "valgj_optimal_time_reduction", "valgj_optimal_preservation"),
        ("ValgT default", "valgt_default_time_reduction", "valgt_default_preservation"),
        ("ValgT tuned", "valgt_optimal_time_reduction", "valgt_optimal_preservation"),
    )
    output = []
    for label, time_metric, preservation_metric in configurations:
        times = [float(row[time_metric]) for row in rows]
        preservation = [float(row[preservation_metric]) for row in rows if row[preservation_metric] is not None]
        result = {
            "configuration": label,
            "projects": str(len({str(row['project']) for row in rows})),
            "revisions": str(len(rows)),
            "preservation_observations": str(len(preservation)),
        }
        result.update(summarize(times, "time_reduction"))
        result.update(summarize(preservation, "outcome_preservation"))
        output.append(result)
    return output


def set_style() -> None:
    plt.rcParams.update(
        {
            "figure.dpi": 160,
            "savefig.dpi": 200,
            "font.size": 10,
            "axes.spines.top": False,
            "axes.spines.right": False,
        }
    )


def save_distribution(rows: list[dict[str, object]], output: Path) -> None:
    labels = ["ValgJ\ndefault", "ValgJ\ntuned", "ValgT\ndefault", "ValgT\ntuned"]
    metrics = [
        "valgj_default_time_reduction",
        "valgj_optimal_time_reduction",
        "valgt_default_time_reduction",
        "valgt_optimal_time_reduction",
    ]
    values = [[100 * float(row[metric]) for row in rows] for metric in metrics]
    fig, ax = plt.subplots(figsize=(8.2, 4.8))
    plot = ax.boxplot(values, tick_labels=labels, showfliers=False, patch_artist=True)
    for patch, color in zip(plot["boxes"], ("#4C78A8", "#72B7B2", "#F58518", "#E45756")):
        patch.set_facecolor(color)
        patch.set_alpha(0.78)
    ax.axhline(0, color="#555555", linewidth=0.8)
    ax.set_ylabel("End-to-end time reduction vs. full monitoring (%)")
    ax.set_title("Evolution corpus: time reduction across 1,472 passing revisions")
    ax.grid(axis="y", alpha=0.25)
    fig.tight_layout()
    fig.savefig(output)
    plt.close(fig)


def save_preservation(rows: list[dict[str, object]], output: Path) -> None:
    labels = ["ValgJ\ndefault", "ValgJ\ntuned", "ValgT\ndefault", "ValgT\ntuned"]
    metrics = [
        "valgj_default_preservation",
        "valgj_optimal_preservation",
        "valgt_default_preservation",
        "valgt_optimal_preservation",
    ]
    values = [
        [100 * float(row[metric]) for row in rows if row[metric] is not None]
        for metric in metrics
    ]
    fig, ax = plt.subplots(figsize=(8.2, 4.8))
    parts = ax.violinplot(values, showmedians=True, showextrema=False)
    for body, color in zip(parts["bodies"], ("#4C78A8", "#72B7B2", "#F58518", "#E45756")):
        body.set_facecolor(color)
        body.set_alpha(0.8)
    ax.set_xticks(range(1, len(labels) + 1), labels)
    ax.set_ylim(-2, 102)
    ax.set_ylabel("Full-monitoring outcome preservation (%)")
    ax.set_title("Evolution corpus: outcome preservation across passing revisions")
    ax.grid(axis="y", alpha=0.25)
    fig.tight_layout()
    fig.savefig(output)
    plt.close(fig)


def save_project_tradeoff(projects: list[dict[str, str]], output: Path) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.8), sharex=False, sharey=True)
    pairs = (
        ("Java mode", "valgj_default_time_reduction_median", "valgj_default_preservation_median"),
        ("Trace mode", "valgt_default_time_reduction_median", "valgt_default_preservation_median"),
    )
    for ax, (title, time_key, preservation_key) in zip(axes, pairs):
        available = [row for row in projects if row[preservation_key]]
        x = [100 * float(row[time_key]) for row in available]
        y = [100 * float(row[preservation_key]) for row in available]
        sizes = [18 + 2.0 * math.sqrt(int(row["revisions"])) for row in available]
        ax.scatter(x, y, s=sizes, alpha=0.72, color="#4C78A8" if title == "Java mode" else "#F58518")
        ax.axvline(0, color="#666666", linewidth=0.8)
        ax.set_title(title)
        ax.set_xlabel("Median time reduction per project (%)")
        ax.grid(alpha=0.22)
    axes[0].set_ylabel("Median outcome preservation per project (%)")
    axes[0].set_ylim(-2, 102)
    fig.suptitle("Project-level evolution trade-off (46 projects, default Valg)")
    fig.tight_layout()
    fig.savefig(output)
    plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)

    rows = load_rows(args.input)
    projects = project_summaries(rows)
    global_rows = global_summary(rows)
    if len(rows) != 1472 or len(projects) != 46:
        raise ValueError(f"expected 1,472 revisions from 46 projects, got {len(rows)} and {len(projects)}")

    write_csv(args.output / "evolution_revisions_normalized.csv", rows)
    write_csv(args.output / "evolution_project_summary.csv", projects)
    write_csv(args.output / "evolution_global_summary.csv", global_rows)
    set_style()
    save_distribution(rows, args.output / "evolution_time_reduction.png")
    save_preservation(rows, args.output / "evolution_outcome_preservation.png")
    save_project_tradeoff(projects, args.output / "evolution_project_tradeoff.png")
    print(f"Validated {len(rows)} passing revisions across {len(projects)} projects")


if __name__ == "__main__":
    main()
