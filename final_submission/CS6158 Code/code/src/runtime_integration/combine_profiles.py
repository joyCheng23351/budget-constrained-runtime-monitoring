#!/usr/bin/env python3
"""Combine monitor-profile CSVs with schema and duplicate validation."""
import argparse,csv
from pathlib import Path

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("inputs",nargs="+",type=Path);p.add_argument("--output",type=Path,required=True);a=p.parse_args()
    fields=None; rows=[]; keys=set()
    for source in a.inputs:
        with source.open(newline="",encoding="utf-8-sig") as handle:
            reader=csv.DictReader(handle)
            if fields is None: fields=reader.fieldnames
            if reader.fieldnames != fields: raise ValueError(f"schema mismatch: {source}")
            for row in reader:
                key=(row["project"],row["source_location"],row["monitor_specification"])
                if key in keys: raise ValueError(f"duplicate candidate: {key}")
                keys.add(key);rows.append(row)
    a.output.parent.mkdir(parents=True,exist_ok=True)
    with a.output.open("w",newline="",encoding="utf-8") as handle:
        writer=csv.DictWriter(handle,fieldnames=fields);writer.writeheader();writer.writerows(rows)
    print(f"Wrote {len(rows)} candidates across {len({r['project'] for r in rows})} projects")
if __name__=="__main__":main()
