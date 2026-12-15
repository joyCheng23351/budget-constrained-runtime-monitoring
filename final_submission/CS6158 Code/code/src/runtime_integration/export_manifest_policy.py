#!/usr/bin/env python3
"""Export an online JSON manifest to the exact Valg runtime-key allowlist."""

import argparse
import json
from collections import defaultdict
from pathlib import Path

from export_policy import stable_location


def export_manifest(manifest_path: Path, output_path: Path):
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    candidates = manifest.get("selected_candidates", [])
    by_key = defaultdict(list)
    for candidate in candidates:
        key = (candidate["spec"], stable_location(candidate["location"]))
        by_key[key].append(candidate["id"])
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8", newline="") as handle:
        handle.write("# specification\tstable_creation_location\n")
        if manifest.get("algorithm") == "full":
            handle.write("*\t*\n")
        for specification, location in sorted(by_key):
            handle.write(f"{specification}\t{location}\n")
    requested = set(manifest.get("selected_ids", []))
    emitted = {item for values in by_key.values() for item in values}
    collisions = [
        {"specification": key[0], "location": key[1], "candidate_ids": sorted(values)}
        for key, values in sorted(by_key.items()) if len(values) > 1
    ]
    report = {
        "config_id": manifest["config_id"],
        "project": manifest["project"],
        "requested_candidate_count": len(requested),
        "emitted_runtime_key_count": len(by_key),
        "missing_candidate_ids": sorted(requested - emitted),
        "unexpected_candidate_ids": sorted(emitted - requested),
        "runtime_key_collisions": collisions,
        "exact_candidate_set": requested == emitted,
        "one_to_one_mapping": requested == emitted and not collisions,
        "policy_file": str(output_path),
    }
    output_path.with_suffix(".mapping.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8"
    )
    if not report["one_to_one_mapping"]:
        raise ValueError(f"Manifest does not map one-to-one: {report}")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    print(json.dumps(export_manifest(args.manifest, args.output), indent=2))


if __name__ == "__main__":
    main()
