#!/usr/bin/env python3
"""Merge resumed/runtime and trace CSV fragments by experiment identity.

Later inputs supersede status/provenance while blank cells never erase an
earlier measurement.  This is useful when an expensive trace run is resumed
separately from the five Java timing repetitions.
"""

import argparse
import csv
import sys
from pathlib import Path


KEY = ("project", "workload", "repeat", "config_id")
csv.field_size_limit(sys.maxsize)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs", nargs="+", type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    records = {}
    fields = None
    for source in args.inputs:
        with source.open(newline="", encoding="utf-8-sig") as handle:
            reader = csv.DictReader(handle)
            fields = fields or reader.fieldnames
            if reader.fieldnames != fields:
                raise ValueError(f"CSV schema mismatch in {source}")
            for row in reader:
                key = tuple(row[name] for name in KEY)
                target = records.setdefault(key, {name: "" for name in fields})
                for name, value in row.items():
                    if value != "":
                        target[name] = value
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(records.values())
    print(f"Merged {len(args.inputs)} files into {len(records)} experiment records")


if __name__ == "__main__":
    main()
