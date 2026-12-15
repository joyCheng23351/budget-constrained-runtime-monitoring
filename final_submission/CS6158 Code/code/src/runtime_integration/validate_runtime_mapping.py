#!/usr/bin/env python3
"""Validate that a manifest policy controls the observed runtime key space."""

import argparse
import csv
import json
from pathlib import Path

from export_policy import stable_location


def norm(specification, location):
    return specification.removesuffix("Monitor"), stable_location(location)


def policy_keys(path):
    keys=set()
    with path.open(encoding="utf-8") as handle:
        for line in handle:
            if not line.strip() or line.startswith("#"): continue
            spec,location=line.rstrip("\n").split("\t",1)
            keys.add(norm(spec,location))
    return keys


def decisions(path):
    rows={}
    with path.open(newline="",encoding="utf-8") as handle:
        for row in csv.DictReader(handle,delimiter="\t"):
            if row["specification"] == "__TOTAL__": continue
            key=norm(row["specification"],row["location"])
            rows[key]={"created":int(row["created"]),"skipped":int(row["skipped"])}
    return rows


def validate(policy_path, decision_path, full_decision_path):
    allowed=policy_keys(policy_path)
    allow_all=("*","*") in allowed
    explicit_allowed=allowed-{("*","*")}
    observed=decisions(decision_path)
    full_observed=set(decisions(full_decision_path))
    observed_keys=set(observed)
    wrong_create=sorted(f"{s}\t{l}" for (s,l),v in observed.items()
                        if v["created"] and not allow_all and (s,l) not in explicit_allowed)
    wrong_skip=sorted(f"{s}\t{l}" for (s,l),v in observed.items()
                      if v["skipped"] and (allow_all or (s,l) in explicit_allowed))
    report={
        "policy_runtime_keys":len(explicit_allowed),
        "allow_all":allow_all,
        "full_observed_runtime_keys":len(full_observed),
        "run_observed_runtime_keys":len(observed_keys),
        "selected_keys_exercised":len(observed_keys) if allow_all else len(explicit_allowed & observed_keys),
        "selected_keys_not_exercised":sorted(f"{s}\t{l}" for s,l in explicit_allowed-observed_keys),
        "observed_keys_outside_full_reference":sorted(f"{s}\t{l}" for s,l in observed_keys-full_observed),
        "incorrect_creates":wrong_create,
        "incorrect_skips":wrong_skip,
        "decision_semantics_valid":not wrong_create and not wrong_skip,
    }
    return report


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--policy",type=Path,required=True)
    p.add_argument("--decisions",type=Path,required=True)
    p.add_argument("--full-decisions",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args(); report=validate(a.policy,a.decisions,a.full_decisions)
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(report,indent=2))
    if not report["decision_semantics_valid"]: raise SystemExit(1)


if __name__=="__main__": main()
