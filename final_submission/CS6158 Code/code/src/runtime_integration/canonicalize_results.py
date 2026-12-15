#!/usr/bin/env python3
"""Convert Valg/TraceMOP raw files into stable trace and violation signatures."""

import argparse
import csv
import json
import re
from pathlib import Path

from export_policy import stable_location


VIOLATION = re.compile(
    r"^\s*(?P<count>\d+)\s+Specification\s+(?P<spec>\S+)\s+has been violated on line\s+"
    r"(?P<site>.+?)\.\s+Documentation"
)
# Artifact versions emit either ``frequency [trace]`` or
# ``trace_id frequency [trace]``.  The trace id is run-local and intentionally
# discarded; frequency and the canonical event/location sequence are stable.
TRACE = re.compile(r"^\s*(?:(?P<id>\d+)\s+)?(?P<frequency>\d+)\s+(?P<trace>\[.*\])\s*$")
EVENT = re.compile(r"e(?P<event>\d+)~(?P<location>\d+)(?P<repeat>x\d+)?")


def violation_signatures(path: Path):
    signatures=[]; occurrences={}
    if not path.exists(): return signatures, occurrences
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        match=VIOLATION.match(line)
        if not match: continue
        signature=f"{match.group('spec')}|{match.group('site').strip()}"
        signatures.append(signature); occurrences[signature]=int(match.group('count'))
    return sorted(set(signatures)), occurrences


def load_locations(path: Path):
    result={}
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if not line or line.startswith("==="): continue
        number, _, location=line.partition(" ")
        if number.isdigit(): result[number]=location.strip()
    return result


def load_events(path: Path):
    result={}
    with path.open(newline="", encoding="utf-8") as handle:
        for row in csv.reader(handle):
            if len(row) >= 3: result[row[2]] = f"{row[0]}:{row[1]}"
    return result


def trace_signatures(trace_dir: Path, event_map_path: Path):
    unique=trace_dir / "unique-traces.txt"
    locations=trace_dir / "locations.txt"
    if not unique.exists() or not locations.exists(): return [], {}
    loc=load_locations(locations); events=load_events(event_map_path)
    signatures=[]; frequencies={}
    for line in unique.read_text(encoding="utf-8", errors="replace").splitlines():
        match=TRACE.match(line)
        if not match: continue
        def replace(token):
            event=events.get(token.group("event"), f"event-{token.group('event')}")
            location=loc.get(token.group("location"), f"location-{token.group('location')}")
            return f"{event}@{location}{token.group('repeat') or ''}"
        canonical=EVENT.sub(replace, match.group("trace"))
        signatures.append(canonical); frequencies[canonical]=int(match.group("frequency"))
    return sorted(set(signatures)), frequencies


def replay_trace_signatures(trace_dir: Path, event_map_path: Path, policy_path: Path):
    """Replay a policy against held-out full traces using each trace's creator.

    TraceMOP encodes the event and source location for every trace.  A monitor's
    first event is its creation event, so matching that stable
    ``(specification, location)`` key to the deployed allowlist gives the trace
    set that the policy would retain without rerunning unstable selective trace
    collection.
    """
    policy=set()
    with policy_path.open(encoding="utf-8") as handle:
        for line in handle:
            if not line.strip() or line.startswith("#"): continue
            spec,location=line.rstrip("\n").split("\t",1)
            policy.add((spec.removesuffix("Monitor"),stable_location(location)))
    allow_all=("*","*") in policy
    unique=trace_dir/"unique-traces.txt"; locations=trace_dir/"locations.txt"
    if not unique.exists() or not locations.exists(): return [],{},[]
    loc=load_locations(locations); events=load_events(event_map_path)
    all_ids,all_frequencies=trace_signatures(trace_dir,event_map_path)
    selected=[]; missing=[]
    for line in unique.read_text(encoding="utf-8",errors="replace").splitlines():
        match=TRACE.match(line)
        if not match: continue
        token=EVENT.search(match.group("trace"))
        if not token: continue
        event=events.get(token.group("event"),"")
        spec=event.split(":",1)[0].removesuffix("Monitor")
        location=stable_location(loc.get(token.group("location"),f"location-{token.group('location')}"))
        def replace(item):
            mapped=events.get(item.group("event"),f"event-{item.group('event')}")
            site=loc.get(item.group("location"),f"location-{item.group('location')}")
            return f"{mapped}@{site}{item.group('repeat') or ''}"
        canonical=EVENT.sub(replace,match.group("trace"))
        if allow_all or (spec,location) in policy: selected.append(canonical)
        else: missing.append({"trace":canonical,"creator_spec":spec,"creator_location":location})
    selected=sorted(set(selected))
    return selected,{key:all_frequencies[key] for key in selected},missing


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--violation-counts", type=Path)
    parser.add_argument("--trace-dir", type=Path)
    parser.add_argument("--event-map", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args=parser.parse_args()
    violations, violation_occurrences = violation_signatures(args.violation_counts) if args.violation_counts else ([], {})
    traces, trace_frequencies = trace_signatures(args.trace_dir, args.event_map) if args.trace_dir else ([], {})
    result={"trace_ids":traces,"violation_ids":violations,
            "trace_frequencies":trace_frequencies,"violation_occurrences":violation_occurrences}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({"unique_traces":len(traces),"unique_violations":len(violations)}))


if __name__ == "__main__": main()
