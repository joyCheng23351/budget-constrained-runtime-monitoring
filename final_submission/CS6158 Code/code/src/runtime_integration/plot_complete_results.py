#!/usr/bin/env python3
"""Create publication-style figures from evaluated final experiment metrics."""

import argparse
import csv
import math
import os
from collections import defaultdict
from pathlib import Path
from statistics import mean, median, stdev


LABELS={
    "random":"Random", "frequency":"Frequency", "utility_cost":"Utility / cost",
    "redundancy_greedy":"Redundancy greedy", "knapsack_additive":"Knapsack",
    "learned_value":"Learned value", "transfer_utility20":"Transferred utility (20%)",
    "transfer_explore_one":"Transfer + one explored location",
    "full":"Full", "none":"No RV", "valg":"Valg",
}
COLORS={
    "random":"#7A7A7A", "frequency":"#4C78A8", "utility_cost":"#F58518",
    "redundancy_greedy":"#54A24B", "knapsack_additive":"#E45756",
    "learned_value":"#B279A2", "transfer_utility20":"#F58518",
    "transfer_explore_one":"#4C78A8", "valg":"#72B7B2", "full":"#111827", "none":"#CBD5E1",
}


def number(value):
    if value in (None,""): return None
    result=float(value)
    return result if math.isfinite(result) else None


def percentile(values,fraction):
    ordered=sorted(values)
    position=(len(ordered)-1)*fraction
    lower=math.floor(position);upper=math.ceil(position)
    if lower==upper:return ordered[lower]
    return ordered[lower]+(ordered[upper]-ordered[lower])*(position-lower)


def aggregate(rows,field,center="median"):
    groups=defaultdict(list)
    for row in rows:
        value=number(row.get(field))
        if value is not None:
            groups[(row["project"],row["algorithm"],row["budget_pct"])].append(value)
    result={}
    for key,values in groups.items():
        if center=="mean":
            result[key]=(mean(values),stdev(values) if len(values)>1 else 0.0,len(values))
        else:
            middle=median(values)
            half_iqr=(percentile(values,.75)-percentile(values,.25))/2 if len(values)>1 else 0.0
            result[key]=(middle,half_iqr,len(values))
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--metrics",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--center",choices=("median","mean"),default="median",
        help="central statistic; median uses half-IQR error bars")
    a=p.parse_args(); a.output.mkdir(parents=True,exist_ok=True)
    os.environ.setdefault("MPLCONFIGDIR",str(a.output/".mplconfig"))
    os.environ.setdefault("XDG_CACHE_HOME",str(a.output/".cache"))
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    rows=list(csv.DictReader(a.metrics.open(newline="",encoding="utf-8-sig")))
    projects=sorted({r["project"] for r in rows})
    methods=[m for m in LABELS if m not in {"none","full","valg"}]

    for metric,ylabel,name in [
        ("trace_recall","Unique-trace recall (%)","trace_recall_by_budget.png"),
        ("violation_recall","Unique-violation recall (%)","violation_recall_by_budget.png"),
        ("time_saved_vs_full_pct","Time saved vs. full monitoring (%)","time_saved_by_budget.png"),
        ("memory_overhead_pct","Peak-memory overhead vs. no RV (%)","memory_overhead_by_budget.png"),
        ("monitor_creation_rate","Created monitor attempts (%)","realized_monitor_rate_by_budget.png"),
    ]:
        stats=aggregate(rows,metric,a.center)
        fig,axes=plt.subplots(1,len(projects),figsize=(6.2*len(projects),4.4),squeeze=False)
        for ax,project in zip(axes[0],projects):
            project_budgets=sorted({int(float(r["budget_pct"])) for r in rows
                if r["project"]==project and r["budget_pct"] not in ("", "0", "100")})
            for method in methods:
                points=[]
                for budget in project_budgets:
                    key=(project,method,str(budget))
                    if key in stats: points.append((budget,*stats[key]))
                if not points: continue
                scale=100 if metric in {"trace_recall","violation_recall","monitor_creation_rate"} else 1
                ax.errorbar([x[0] for x in points],[scale*x[1] for x in points],
                    yerr=[scale*x[2] for x in points],marker="o",capsize=3,lw=1.8,
                    color=COLORS[method],label=LABELS[method])
            ax.set(title=project,xlabel="Historical proxy budget (%)",ylabel=ylabel,xticks=project_budgets)
            ax.grid(alpha=.25); ax.axhline(0,color="#94A3B8",lw=.8)
        handles,labels=axes[0][0].get_legend_handles_labels()
        if handles: fig.legend(handles,labels,loc="upper center",ncol=3,frameon=False)
        fig.tight_layout(rect=(0,0,1,.86)); fig.savefig(a.output/name,dpi=220); plt.close(fig)

    # Cost-effectiveness frontier: actual monitor creation fraction, not nominal proxy budget.
    trace=aggregate(rows,"trace_recall",a.center); violation=aggregate(rows,"violation_recall",a.center)
    rate=aggregate(rows,"monitor_creation_rate",a.center); saved=aggregate(rows,"time_saved_vs_full_pct",a.center)
    for outcome,source,ylabel,name in [
        ("trace",trace,"Unique-trace recall (%)","realized_cost_trace_frontier.png"),
        ("violation",violation,"Unique-violation recall (%)","realized_cost_violation_frontier.png"),
    ]:
        fig,axes=plt.subplots(1,len(projects),figsize=(6.2*len(projects),4.5),squeeze=False)
        for ax,project in zip(axes[0],projects):
            project_budgets=sorted({int(float(r["budget_pct"])) for r in rows
                if r["project"]==project and r["budget_pct"] not in ("", "0", "100")})
            for method in methods:
                xs=[];ys=[]
                for budget in project_budgets:
                    key=(project,method,str(budget))
                    if key in rate and key in source:
                        xs.append(100*rate[key][0]);ys.append(100*source[key][0])
                if xs: ax.plot(xs,ys,"o-",lw=1.7,color=COLORS[method],label=LABELS[method])
            ax.set(title=project,xlabel="Realized monitor creation rate (%)",ylabel=ylabel,xlim=(-2,102),ylim=(-2,102))
            ax.grid(alpha=.25)
        handles,labels=axes[0][0].get_legend_handles_labels()
        if handles: fig.legend(handles,labels,loc="upper center",ncol=3,frameon=False)
        fig.tight_layout(rect=(0,0,1,.86));fig.savefig(a.output/name,dpi=220);plt.close(fig)

    # Direct baseline comparison requested in the evaluation design.  Timing
    # and memory use the same robust center as the budget plots.
    baseline_methods=["none","full","valg"]
    for metric,ylabel,name,scale in [
        ("wall_seconds","End-to-end wall time (s)","baseline_wall_time.png",1),
        ("peak_rss_bytes","Peak process-tree RSS (MiB)","baseline_peak_memory.png",1/(1024*1024)),
    ]:
        stats=aggregate(rows,metric,a.center)
        fig,ax=plt.subplots(figsize=(max(7,2.2*len(projects)),4.8))
        width=.24; x=list(range(len(projects)))
        for index,method in enumerate(baseline_methods):
            values=[];errors=[]
            for project in projects:
                candidates=[value for key,value in stats.items()
                    if key[0]==project and key[1]==method]
                if candidates:
                    center,error,_=candidates[0]
                    values.append(scale*center);errors.append(scale*error)
                else:
                    values.append(float("nan"));errors.append(0)
            positions=[v+(index-1)*width for v in x]
            ax.bar(positions,values,width,yerr=errors,capsize=3,
                color=COLORS[method],label=LABELS[method])
        ax.set(xticks=x,xticklabels=projects,ylabel=ylabel)
        ax.grid(axis="y",alpha=.25);ax.legend(frameon=False,ncol=3)
        fig.tight_layout();fig.savefig(a.output/name,dpi=220);plt.close(fig)

    print(f"Wrote figures to {a.output}")


if __name__=="__main__": main()
