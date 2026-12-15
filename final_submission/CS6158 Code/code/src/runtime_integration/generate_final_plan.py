#!/usr/bin/env python3
"""Generate the complete 20/50/80 experiment plan from manifests."""
import argparse,csv
from pathlib import Path

PRIMARY_BUDGETS={20,50,80}

def main():
    p=argparse.ArgumentParser();p.add_argument('--projects',type=Path,default=Path('configs/runtime_projects.csv'))
    p.add_argument('--index',type=Path,default=Path('results/online/manifests/manifest_index.csv'))
    p.add_argument('--output',type=Path,default=Path('configs/final_experiment_plan.csv'))
    p.add_argument('--runtime-repeats',type=int,default=5)
    p.add_argument('--trace-repeats',type=int,default=1)
    p.add_argument(
        '--all-selective-traces',
        action='store_true',
        help='Actually execute TraceMOP for every static policy instead of exact held-out-full replay',
    );a=p.parse_args()
    projects={r['project']:r for r in csv.DictReader(a.projects.open())}
    manifests=list(csv.DictReader(a.index.open()))
    rows=[]
    for project,meta in projects.items():
        chosen=[]
        for r in manifests:
            if r['project']!=project: continue
            algo=r['algorithm']; budget=int(r['budget_pct'])
            if algo in {'none','full'} or budget in PRIMARY_BUDGETS: chosen.append(r['config_id'])
        chosen.append('valg')
        for config in chosen:
            for measurement in ('java','trace'):
                # no-RV does not emit traces; all other configurations use the
                # same per-test-class sharding.  A static allowlist's retained
                # traces are an exact filter of the held-out full trace, so by
                # default only full and dynamic ValgT need an actual trace run.
                if measurement=='trace' and config.endswith('__none__0__0'): continue
                if (measurement=='trace' and not a.all_selective_traces
                        and config != 'valg' and '__full__100__0' not in config):
                    continue
                repeats=a.runtime_repeats if measurement=='java' else a.trace_repeats
                rows.append({**meta,'config_id':config,'measurement':measurement,'repeats':repeats})
    a.output.parent.mkdir(parents=True,exist_ok=True)
    with a.output.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=['project','repository','revision','workload','config_id','measurement','repeats'])
        w.writeheader();w.writerows(rows)
    print(f'Generated {len(rows)} plan rows and {sum(int(r["repeats"]) for r in rows)} executions')
if __name__=='__main__':main()
