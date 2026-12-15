#!/usr/bin/env python3
"""Freeze a resumable multi-revision policy-transfer experiment."""

import argparse
import csv
import json
import subprocess
import sys
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--revisions", type=Path, required=True)
    parser.add_argument("--source-manifests", type=Path, required=True)
    parser.add_argument("--manifests", type=Path, required=True)
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument("--runtime-repeats", type=int, default=5)
    parser.add_argument("--trace-repeats", type=int, default=1)
    args = parser.parse_args()

    revisions = list(csv.DictReader(args.revisions.open(newline="", encoding="utf-8-sig")))
    args.manifests.mkdir(parents=True, exist_ok=True)
    generator = Path(__file__).with_name("generate_evolution_manifests.py")

    for revision in revisions:
        subprocess.run(
            [
                sys.executable,
                str(generator),
                "--source-manifests",
                str(args.source_manifests),
                "--source-project",
                "javadbf",
                "--target-project",
                revision["project"],
                "--base-config",
                "javadbf__utility_cost__20__0",
                "--output",
                str(args.manifests),
            ],
            check=True,
        )

    manifests = []
    revision_projects = {row["project"] for row in revisions}
    for path in sorted(args.manifests.glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        if data.get("project") not in revision_projects or path.name.endswith("__registry.json"):
            continue
        manifests.append(
            {
                "config_id": data["config_id"],
                "project": data["project"],
                "algorithm": data["algorithm"],
                "budget_pct": data["budget_pct"],
                "trial": data["trial"],
                "proxy_cost": data["proxy_cost"],
                "proxy_total": data["proxy_total"],
                "selected_count": len(data["selected_ids"]),
                "manifest": path.name,
            }
        )
    index_fields = list(manifests[0])
    with (args.manifests / "manifest_index.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=index_fields)
        writer.writeheader()
        writer.writerows(manifests)

    by_project = {}
    for manifest in manifests:
        by_project.setdefault(manifest["project"], []).append(manifest["config_id"])
    plan = []
    for revision in revisions:
        configs = sorted(by_project[revision["project"]]) + ["valg"]
        for config in configs:
            plan.append({**revision, "config_id": config, "measurement": "java", "repeats": args.runtime_repeats})
            if not config.endswith("__none__0__0"):
                plan.append({**revision, "config_id": config, "measurement": "trace", "repeats": args.trace_repeats})
    fields = ["project", "repository", "revision", "revision_date", "sequence", "workload", "config_id", "measurement", "repeats"]
    args.plan.parent.mkdir(parents=True, exist_ok=True)
    with args.plan.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(plan)
    print(f"Wrote {len(manifests)} manifests and {sum(int(row['repeats']) for row in plan)} executions")


if __name__ == "__main__":
    main()
