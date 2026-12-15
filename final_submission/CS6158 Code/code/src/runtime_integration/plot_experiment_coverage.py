#!/usr/bin/env python3
"""Visualize execution and mapping-validation coverage for the final study."""

import argparse
import json
from pathlib import Path


def exit_counts(root):
    values=[p.read_text().strip() for p in root.glob("raw/**/exit-status.txt")]
    return len(values),sum(value=="0" for value in values)


def mapping_counts(root):
    files=list(root.glob("mapping_validation/**/*.json"))
    valid=0
    for path in files:
        if json.loads(path.read_text()).get("decision_semantics_valid"):
            valid+=1
    return len(files),valid


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root",type=Path,default=Path("results/final_experiments"))
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args();args.output.parent.mkdir(parents=True,exist_ok=True)

    main_total,main_ok=exit_counts(args.root/"main")
    evolution_total,evolution_ok=exit_counts(args.root/"evolution")
    main_maps,main_maps_ok=mapping_counts(args.root/"main")
    evolution_maps,evolution_maps_ok=mapping_counts(args.root/"evolution")

    import matplotlib;matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(1,2,figsize=(10.5,4.5))
    labels=["Main matrix","Evolution matrix"]
    totals=[main_total,evolution_total];passed=[main_ok,evolution_ok]
    axes[0].bar(labels,totals,color="#CBD5E1",label="Executed")
    axes[0].bar(labels,passed,color="#4C78A8",label="Exit status 0")
    for i,(total,ok) in enumerate(zip(totals,passed)):
        axes[0].text(i,ok+max(totals)*.02,f"{ok}/{total}",ha="center",fontweight="bold")
    axes[0].set(title="Execution completeness",ylabel="Runs",ylim=(0,max(totals)*1.12))
    axes[0].legend(frameon=False);axes[0].grid(axis="y",alpha=.2)

    map_totals=[main_maps,evolution_maps];map_valid=[main_maps_ok,evolution_maps_ok]
    axes[1].bar(labels,map_totals,color="#FDE2C5",label="Checked")
    axes[1].bar(labels,map_valid,color="#54A24B",label="Semantics valid")
    for i,(total,ok) in enumerate(zip(map_totals,map_valid)):
        axes[1].text(i,ok+max(map_totals)*.02,f"{ok}/{total}",ha="center",fontweight="bold")
    axes[1].set(title="Location/specification mapping validation",ylabel="Reports",
        ylim=(0,max(map_totals)*1.12))
    axes[1].legend(frameon=False);axes[1].grid(axis="y",alpha=.2)
    fig.tight_layout();fig.savefig(args.output,dpi=220);plt.close(fig)


if __name__=="__main__":main()
