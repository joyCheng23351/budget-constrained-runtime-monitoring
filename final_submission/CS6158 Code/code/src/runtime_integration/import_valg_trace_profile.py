#!/usr/bin/env python3
"""Build a location/spec historical profile from a successful ValgT trace DB."""

import argparse
import csv
import re
from collections import defaultdict
from pathlib import Path

from canonicalize_results import EVENT, TRACE, load_events, load_locations
from export_policy import stable_location


SPEC_FREQUENCY = re.compile(r"^\s*(?P<id>\d+)\s+\{(?P<entries>.*)\}\s*$")


def load_spec_frequencies(path: Path) -> dict[str, dict[str, int]]:
    """Load TraceDB trace-id -> specification -> monitor-instance count."""
    result: dict[str, dict[str, int]] = {}
    if not path.exists():
        return result
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        match = SPEC_FREQUENCY.match(line)
        if not match:
            continue
        counts: dict[str, int] = {}
        entries = match.group("entries").strip()
        if entries:
            for entry in entries.split(","):
                specification, separator, count = entry.strip().rpartition("=")
                if separator and count.isdigit():
                    counts[specification.strip()] = int(count)
        result[match.group("id")] = counts
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--project",required=True)
    p.add_argument(
        "--trace-dir",
        type=Path,
        action="append",
        default=[],
        help="TraceDB directory; repeat this option for per-test-class shards",
    )
    p.add_argument(
        "--trace-root",
        type=Path,
        help="Measurement directory containing all-traces*/ TraceDB shards",
    )
    p.add_argument("--event-map",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args(); events=load_events(a.event_map)
    trace_dirs=list(a.trace_dir)
    if a.trace_root:
        trace_dirs.extend(sorted(path.parent for path in a.trace_root.glob("all-traces*/unique-traces.txt")))
    trace_dirs=list(dict.fromkeys(trace_dirs))
    if not trace_dirs:
        p.error("provide at least one --trace-dir or a non-empty --trace-root")
    stats=defaultdict(lambda:{"frequency":0,"cost":0,"traces":set(),"location_ids":set()})
    for shard_index,trace_dir in enumerate(trace_dirs,1):
        locations=load_locations(trace_dir/"locations.txt")
        spec_frequencies=load_spec_frequencies(trace_dir/"specs-frequency.csv")
        trace_number=0
        for line in (trace_dir/"unique-traces.txt").read_text(encoding="utf-8",errors="replace").splitlines():
            match=TRACE.match(line)
            if not match: continue
            trace_number += 1
            # With COLLECT_MONITORS=1 the artifact emits ``trace_id [trace]``
            # and stores per-spec monitor counts in specs-frequency.csv.  Some
            # older outputs instead emit ``frequency [trace]`` or
            # ``trace_id frequency [trace]``.  Presence of the sidecar map is
            # the unambiguous discriminator.
            if spec_frequencies:
                artifact_trace_id=match.group("id") or match.group("frequency")
                fallback_frequency=1
            else:
                artifact_trace_id=match.group("id") or str(trace_number)
                fallback_frequency=int(match.group("frequency"))
            trace_id=f"{a.project}:shard-{shard_index}:trace:{artifact_trace_id}"
            trace_spec_counts=spec_frequencies.get(artifact_trace_id,{})
            seen={}
            for token in EVENT.finditer(match.group("trace")):
                mapped=events.get(token.group("event"),f"Unknown:event-{token.group('event')}")
                specification=mapped.split(":",1)[0]+"Monitor"
                frequency=trace_spec_counts.get(specification,fallback_frequency)
                if frequency <= 0:
                    continue
                location_id=token.group("location")
                location=stable_location(locations.get(location_id,f"location-{location_id}"))
                # Runtime selection is keyed by stable source location and
                # specification. Numeric TraceDB location IDs are local to a
                # JVM shard and must not split one runtime candidate.
                key=(location,specification)
                multiplicity=int((token.group("repeat") or "x1")[1:])
                stats[key]["cost"] += frequency*multiplicity
                stats[key]["location_ids"].add(location_id)
                seen[key]=max(seen.get(key,0),frequency)
            for key,frequency in seen.items():
                stats[key]["frequency"] += frequency
                stats[key]["traces"].add(trace_id)
    fields=["project","baseline_tool","creation_location_id_assumed","source_location",
            "monitor_specification","monitor_frequency","unique_trace_count","cost_proxy_event_checks",
            "exact_runtime_cost_ms","cost_status","project_spec_violation_occurrences",
            "project_spec_unique_violation_sites","violation_at_this_location","trace_ids","tests","location_assumption"]
    rows=[]
    for (location,spec),value in sorted(stats.items(),key=lambda item:(item[0][0],item[0][1])):
        location_ids="|".join(sorted(value["location_ids"],key=lambda item:int(item)))
        rows.append({"project":a.project,"baseline_tool":"ValgT","creation_location_id_assumed":location_ids,
            "source_location":location,"monitor_specification":spec,"monitor_frequency":value["frequency"],
            "unique_trace_count":len(value["traces"]),"cost_proxy_event_checks":value["cost"],
            "exact_runtime_cost_ms":"","cost_status":"event-check proxy",
            "project_spec_violation_occurrences":"","project_spec_unique_violation_sites":"",
            "violation_at_this_location":"unknown","trace_ids":"|".join(sorted(value["traces"])),
            "tests":"","location_assumption":"stable source location/specification merged across TraceDB JVM shards"})
    a.output.parent.mkdir(parents=True,exist_ok=True)
    with a.output.open("w",newline="",encoding="utf-8") as handle:
        writer=csv.DictWriter(handle,fieldnames=fields);writer.writeheader();writer.writerows(rows)
    print(f"Wrote {len(rows)} location/specification candidates to {a.output}")


if __name__=="__main__": main()
