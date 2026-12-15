#!/usr/bin/env python3
"""Run the proposal's matched Java/trace experiment matrix in Valg Docker."""

import argparse
import csv
import json
import random
import shutil
import subprocess
import sys
from pathlib import Path

from canonicalize_results import replay_trace_signatures, trace_signatures, violation_signatures
from export_manifest_policy import export_manifest
from validate_runtime_mapping import validate as validate_mapping


ROOT = Path(__file__).resolve().parents[2]


def command(*args, check=True):
    return subprocess.run(args, text=True, check=check, capture_output=True)


def copy_from_container(container, source, destination):
    destination.parent.mkdir(parents=True, exist_ok=True)
    command("docker", "cp", f"{container}:{source}", str(destination))


def read_plan(path):
    with path.open(newline="", encoding="utf-8-sig") as handle:
        rows=list(csv.DictReader(handle))
    required={"project","repository","revision","workload","config_id","measurement","repeats"}
    if not rows or not required.issubset(rows[0]):
        raise ValueError(f"Plan requires {sorted(required)}")
    return rows


def manifest_ids(manifest_dir, config_id):
    if config_id == "valg": return []
    manifest=json.loads((manifest_dir/f"{config_id}.json").read_text())
    return manifest["selected_ids"]


def decision_totals(path):
    totals={"attempted":0,"created":0,"skipped":0}
    if not path.exists(): return totals
    with path.open(newline="",encoding="utf-8",errors="replace") as handle:
        for row in csv.DictReader(handle,delimiter="\t"):
            # The instrumentation appends an already-aggregated summary row.
            # Counting it alongside per-key rows doubles every absolute count.
            if row.get("specification") == "__TOTAL__":
                continue
            created=int(row.get("created") or 0)
            skipped=int(row.get("skipped") or 0)
            totals["created"] += created
            totals["skipped"] += skipped
            totals["attempted"] += created + skipped
    return totals


def mode_for(row):
    config=row["config_id"]; measurement=row["measurement"]
    if config.endswith("__none__0__0"): return "no_rv"
    if config == "valg": return f"valg_{'t' if measurement == 'trace' else 'j'}"
    prefix="full" if "__full__100__0" in config else "selected"
    return f"{prefix}_{'t' if measurement == 'trace' else 'j'}"


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument("--container", default="valg-repro")
    parser.add_argument("--manifests", type=Path, default=ROOT/"results/online/manifests")
    parser.add_argument("--output", type=Path, default=ROOT/"results/final_experiments")
    parser.add_argument("--seed", type=int, default=6158)
    args=parser.parse_args(); args.output.mkdir(parents=True,exist_ok=True)
    raw=args.output/"raw"; policies=args.output/"policies"; raw.mkdir(exist_ok=True); policies.mkdir(exist_ok=True)
    helper=Path(__file__).with_name("container_measure.sh")
    memory_helper=Path(__file__).with_name("process_tree_rss.py")
    command("docker","cp",str(helper),f"{args.container}:/home/Valg/Valg/scripts/container_measure.sh")
    command("docker","cp",str(memory_helper),f"{args.container}:/home/Valg/Valg/scripts/process_tree_rss.py")
    command("docker","exec",args.container,"mkdir","-p","/home/Valg/Valg/scripts/policies")
    event_map=args.output/"events_encoding_id.txt"
    if not event_map.exists():
        copy_from_container(args.container,"/home/Valg/Valg/scripts/events_encoding_id.txt",event_map)

    rows=read_plan(args.plan); jobs=[]; manifest_cache={}
    for row in rows:
        config=row["config_id"]
        policy=""
        if config != "valg" and not config.endswith("__none__0__0"):
            local_policy=policies/f"{config}.tsv"
            if config not in manifest_cache:
                manifest_cache[config]=export_manifest(args.manifests/f"{config}.json",local_policy)
                command("docker","cp",str(local_policy),f"{args.container}:/home/Valg/Valg/scripts/policies/{config}.tsv")
            policy=f"/home/Valg/Valg/scripts/policies/{config}.tsv"
        for repeat in range(1,int(row["repeats"])+1):
            jobs.append((row,repeat,policy))
    random.Random(args.seed).shuffle(jobs)

    records={}
    full_trace_cache={}

    def full_trace_set(project):
        """Return the canonical held-out full trace set once it is available."""
        if project in full_trace_cache:
            return full_trace_cache[project]
        full_config=f"{project}__full__100__0"
        full_dirs=sorted(p.parent for p in
            (raw/project/full_config/"trace-r1").glob("all-traces*/unique-traces.txt"))
        if not full_dirs:
            return None
        signatures=[]
        for full_dir in full_dirs:
            shard,_=trace_signatures(full_dir,event_map)
            signatures.extend(shard)
        full_trace_cache[project]=set(signatures)
        return full_trace_cache[project]

    def add_compact_trace_metrics(record, observed, reference):
        """Store exact recall inputs without duplicating large identifier arrays."""
        if observed is None:
            return
        record["trace_observed_count"]=len(observed)
        if reference is not None:
            record["trace_reference_count"]=len(reference)
            record["trace_intersection_count"]=len(observed & reference)
            record["unexpected_trace_count"]=len(observed-reference)

    for number,(row,repeat,policy) in enumerate(jobs,1):
        config=row["config_id"]; mode=mode_for(row)
        remote_root="/home/Valg/Valg/scripts/final-experiments"
        local=raw/row["project"]/config/f"{row['measurement']}-r{repeat}"
        completed=local/"exit-status.txt"
        print(f"[{number}/{len(jobs)}] {row['project']} {config} {row['measurement']} r{repeat}",flush=True)
        if completed.exists() and completed.read_text().strip() == "0":
            prior_status=int(completed.read_text().strip())
            result=subprocess.CompletedProcess([],prior_status)
            print("  [resume] using existing raw result",flush=True)
        else:
            if local.exists(): shutil.rmtree(local)
            result=subprocess.run(["docker","exec",args.container,"bash","/home/Valg/Valg/scripts/container_measure.sh",
                row["project"],row["repository"],row["revision"],mode,config,str(repeat),policy,
                remote_root,row["workload"]],text=True)
        remote=f"{remote_root}/{row['project']}/{config}/{row['measurement']}-r{repeat}"
        if not completed.exists():
            if local.exists(): shutil.rmtree(local)
            try:
                # Copy to the exact measurement directory.  Copying to its
                # parent is ambiguous in Docker: when the parent does not yet
                # exist, Docker flattens the source contents one level and the
                # trace collector can no longer find ``trace-rN/all-traces-*``.
                copy_from_container(args.container,remote,local)
            except subprocess.CalledProcessError as exc:
                print(f"[WARN] could not copy raw output: {exc.stderr}",file=sys.stderr)
        key=(row["project"],row["workload"],str(repeat),config)
        record=records.setdefault(key,{"project":row["project"],"workload":row["workload"],
            "repeat":str(repeat),"config_id":config,"enabled_ids":json.dumps(manifest_ids(args.manifests,config)),
            "status":"ok" if result.returncode == 0 else "failed","wall_seconds":"","peak_rss_bytes":"",
            "monitor_attempts":"","monitors_created":"","monitors_skipped":"",
            "trace_ids":"","trace_provenance":"","violation_ids":"",
            "trace_observed_count":"","trace_reference_count":"",
            "trace_intersection_count":"","unexpected_trace_count":""})
        if result.returncode != 0: record["status"]="failed"
        if row["measurement"] == "java":
            wall=local/"wall-milliseconds.txt"; peak=local/"peak-rss-bytes.txt"
            if wall.exists(): record["wall_seconds"]=str(int(wall.read_text())/1000)
            if peak.exists(): record["peak_rss_bytes"]=peak.read_text().strip()
            violations,_=violation_signatures(local/"violation-counts")
            record["violation_ids"]=json.dumps(violations)
            decisions=decision_totals(local/"selection-decisions.tsv")
            record["monitor_attempts"]=decisions["attempted"]
            record["monitors_created"]=decisions["created"]
            record["monitors_skipped"]=decisions["skipped"]
            if config.endswith("__none__0__0"):
                record["trace_ids"]="[]"; record["trace_provenance"]="none"
        else:
            trace_dirs=sorted(p.parent for p in local.glob("all-traces*/unique-traces.txt"))
            traces=[]
            for trace_dir in trace_dirs:
                trace_ids,_=trace_signatures(trace_dir,event_map)
                traces.extend(trace_ids)
            traces=sorted(set(traces))
            # Canonical identifiers remain in the copied raw trace shards.
            # A single real project can produce hundreds of MB of identifiers,
            # so the CSV stores exact cardinalities/intersections rather than
            # duplicating those identifiers.
            record["trace_ids"]=""
            if "__full__100__0" in config:
                record["trace_provenance"]="actual-full-sharded"
                add_compact_trace_metrics(record,set(traces),set(traces))
            elif config == "valg":
                record["trace_provenance"]="actual-valgt-sharded"
                record["trace_observed_count"]=len(set(traces))
            else:
                record["trace_provenance"]="actual-selective-sharded"
        if row["measurement"] == "java" and config != "valg" and not config.endswith("__none__0__0"):
            full_config=f"{row['project']}__full__100__0"
            full_decisions=raw/row["project"]/full_config/f"java-r{repeat}"/"selection-decisions.tsv"
            selected_decisions=local/"selection-decisions.tsv"
            policy_path=policies/f"{config}.tsv"
            if full_decisions.exists() and selected_decisions.exists() and policy_path.exists():
                report=validate_mapping(policy_path,selected_decisions,full_decisions)
                report_path=args.output/"mapping_validation"/row["project"]/f"{config}-r{repeat}.json"
                report_path.parent.mkdir(parents=True,exist_ok=True)
                report_path.write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
                if not report["decision_semantics_valid"]:
                    record["status"]="failed"
        fields=["project","workload","repeat","config_id","status","wall_seconds","peak_rss_bytes",
                "monitor_attempts","monitors_created","monitors_skipped","enabled_ids","trace_ids","trace_provenance","violation_ids"]
        fields += ["trace_observed_count","trace_reference_count",
                   "trace_intersection_count","unexpected_trace_count"]
        with (args.output/"runtime_runs.partial.csv").open("w",newline="") as handle:
            writer=csv.DictWriter(handle,fieldnames=fields);writer.writeheader();writer.writerows(records.values())
    # Final order-independent mapping sweep (the randomized matrix may execute
    # a selected run before its matched full reference).
    for candidate in records.values():
        config=candidate["config_id"]; project=candidate["project"]; repeat=candidate["repeat"]
        if config == "valg" or config.endswith("__none__0__0"): continue
        full_config=f"{project}__full__100__0"
        full_decisions=raw/project/full_config/f"java-r{repeat}"/"selection-decisions.tsv"
        selected_decisions=raw/project/config/f"java-r{repeat}"/"selection-decisions.tsv"
        policy_path=policies/f"{config}.tsv"
        if full_decisions.exists() and selected_decisions.exists() and policy_path.exists():
            report=validate_mapping(policy_path,selected_decisions,full_decisions)
            report_path=args.output/"mapping_validation"/project/f"{config}-r{repeat}.json"
            report_path.parent.mkdir(parents=True,exist_ok=True)
            report_path.write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
            if not report["decision_semantics_valid"]: candidate["status"]="failed"
    # Compute trace metrics after timing runs, one project at a time.  This
    # keeps very large canonical trace sets out of both the checkpoint CSV and
    # long-lived replay caches while preserving exact set-based recall.
    for project in sorted({candidate["project"] for candidate in records.values()}):
        reference=full_trace_set(project)
        if reference is None:
            continue
        for candidate in records.values():
            if candidate["project"] != project or candidate["repeat"] != "1":
                continue
            config=candidate["config_id"]
            if config.endswith("__none__0__0"):
                continue
            if config.endswith("__full__100__0"):
                add_compact_trace_metrics(candidate,reference,reference)
                continue
            if config == "valg":
                trace_dirs=sorted(p.parent for p in
                    (raw/project/"valg"/"trace-r1").glob("all-traces*/unique-traces.txt"))
                observed=[]
                for trace_dir in trace_dirs:
                    shard,_=trace_signatures(trace_dir,event_map)
                    observed.extend(shard)
                add_compact_trace_metrics(candidate,set(observed),reference)
                continue
            policy_path=policies/f"{config}.tsv"
            if not policy_path.exists():
                continue
            full_config=f"{project}__full__100__0"
            full_dirs=sorted(p.parent for p in
                (raw/project/full_config/"trace-r1").glob("all-traces*/unique-traces.txt"))
            retained=[]
            for full_dir in full_dirs:
                shard_retained,_,_=replay_trace_signatures(full_dir,event_map,policy_path)
                retained.extend(shard_retained)
            add_compact_trace_metrics(candidate,set(retained),reference)
            candidate["trace_provenance"]="heldout-full-replay-counts"
        full_trace_cache.pop(project,None)
    fields=["project","workload","repeat","config_id","status","wall_seconds","peak_rss_bytes",
            "monitor_attempts","monitors_created","monitors_skipped","enabled_ids","trace_ids","trace_provenance","violation_ids"]
    fields += ["trace_observed_count","trace_reference_count",
               "trace_intersection_count","unexpected_trace_count"]
    with (args.output/"runtime_runs.csv").open("w",newline="") as handle:
        writer=csv.DictWriter(handle,fieldnames=fields);writer.writeheader();writer.writerows(records.values())


if __name__ == "__main__": main()
