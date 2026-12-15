"""Evaluate paired fresh executions; never infer violations from selected groups."""
import argparse
import csv
import json
import math
import os
import sys
from collections import defaultdict
from pathlib import Path
from statistics import mean, median, stdev


# Canonical trace arrays can exceed the csv module's conservative 128 KiB
# default on real TraceMOP projects (for example, jlemmagen).
csv.field_size_limit(sys.maxsize)


def ids(value):
    result = json.loads(value)
    if not isinstance(result, list) or any(not isinstance(x, str) or not x for x in result):
        raise ValueError('Expected JSON array of nonempty canonical identifiers')
    return set(result)


def recall(observed, reference):
    return len(observed & reference) / len(reference) if reference else None


def percentile(values, fraction):
    """Linearly interpolated percentile for small repeated-run samples."""
    ordered = sorted(values)
    if not ordered:
        return None
    position = (len(ordered) - 1) * fraction
    lower = math.floor(position)
    upper = math.ceil(position)
    if lower == upper:
        return ordered[lower]
    return ordered[lower] + (ordered[upper] - ordered[lower]) * (position - lower)


def evaluate(input_path, output, manifest_dir):
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    manifests = {}
    with (Path(manifest_dir) / 'manifest_index.csv').open(newline='') as f:
        for row in csv.DictReader(f):
            m = json.loads((Path(manifest_dir) / row['manifest']).read_text())
            manifests[m['config_id']] = m
    # Keep only compact scalar metadata in memory.  Real TraceMOP trace sets can
    # make runtime_runs.csv several gigabytes; retaining every parsed set at
    # once needlessly multiplies that footprint and can exhaust RAM.  The first
    # streaming pass validates rows and retains only the three full-monitoring
    # reference sets.  The second pass evaluates one row at a time.
    runs = {}
    full_traces = {}
    full_violations = {}
    with open(input_path, newline='', encoding='utf-8-sig') as f:
        for row in csv.DictReader(f):
            key = (row['project'], row['workload'], row['repeat'], row['config_id'])
            if key in runs:
                raise ValueError(f'Duplicate run: {key}')
            if row['status'] != 'ok':
                raise ValueError(f'Unsuccessful run; report and rerun before analysis: {key}')
            for field in ('wall_seconds', 'peak_rss_bytes'):
                v = float(row[field])
                if not math.isfinite(v) or v <= 0:
                    raise ValueError(f'Invalid {field}: {key}')
                row[field] = v
            if row['config_id'] not in ('valg',):
                m = manifests[row['config_id']]
                if m['project'] != row['project']:
                    raise ValueError(f'Manifest project mismatch: {key}')
                row.update(algorithm=m['algorithm'], budget_pct=m['budget_pct'], trial=m['trial'])
                if ids(row['enabled_ids']) != set(m['selected_ids']):
                    raise ValueError(f'Enabled candidates differ from requested set: {key}')
            else:
                row.update(algorithm='valg', budget_pct='', trial=0)
            for field in ('monitor_attempts','monitors_created','monitors_skipped'):
                row[field] = int(row[field]) if row.get(field, '').strip() else None
            compact = {name: row[name] for name in (
                'project','workload','repeat','config_id','algorithm','budget_pct','trial',
                'wall_seconds','peak_rss_bytes','monitor_attempts','monitors_created',
                'monitors_skipped')}
            runs[key] = compact
            if row['config_id'].endswith('__full__100__0'):
                ref_key = (row['project'], row['workload'], row['repeat'])
                full_traces[ref_key] = ids(row['trace_ids']) if row['trace_ids'].strip() else None
                full_violations[ref_key] = ids(row['violation_ids']) if row['violation_ids'].strip() else None
            if row['config_id'].endswith('__none__0__0'):
                none_traces = ids(row['trace_ids']) if row['trace_ids'].strip() else None
                none_violations = ids(row['violation_ids']) if row['violation_ids'].strip() else None
                if none_traces not in (None,set()) or none_violations not in (None,set()):
                    raise ValueError('No-monitor baseline emitted monitoring results')
    if not runs:
        raise ValueError('No runtime measurements')
    raw = []
    with open(input_path, newline='', encoding='utf-8-sig') as f:
        for csv_row in csv.DictReader(f):
            project, workload, repeat, config = (csv_row[name] for name in
                ('project','workload','repeat','config_id'))
            key = (project, workload, repeat, config)
            row = runs[key]
            none = runs[(project, workload, repeat, f'{project}__none__0__0')]
            full = runs[(project, workload, repeat, f'{project}__full__100__0')]
            ref_key = (project, workload, repeat)
            traces = ids(csv_row['trace_ids']) if csv_row['trace_ids'].strip() else None
            violations = ids(csv_row['violation_ids']) if csv_row['violation_ids'].strip() else None
            # Trace collection is intentionally run once per configuration,
            # while Java timing/violations are repeated five times.  The
            # matrix builder may attach a deterministic full-trace replay to
            # the other timing rows for mapping diagnostics.  Those replays
            # are not independent trace observations and must not inflate n.
            actual_trace_observation = (
                csv_row.get('trace_provenance','').startswith('actual') or
                csv_row.get('trace_provenance','') == 'heldout-full-replay-counts' or
                (config.endswith('__none__0__0') and repeat == '1'))
            reference_traces = full_traces[ref_key]
            reference_violations = full_violations[ref_key]
            t, m = row['wall_seconds'], row['peak_rss_bytes']
            compact_trace_recall = None
            compact_unexpected = None
            if actual_trace_observation and csv_row.get('trace_reference_count','').strip():
                reference_count=int(csv_row['trace_reference_count'])
                intersection_count=int(csv_row['trace_intersection_count'])
                compact_trace_recall=(intersection_count/reference_count) if reference_count else None
                compact_unexpected=int(csv_row['unexpected_trace_count'])
            raw.append(dict(project=project, workload=workload, repeat=repeat, config_id=config,
                algorithm=row['algorithm'], budget_pct=row['budget_pct'], trial=row['trial'],
                wall_seconds=t, peak_rss_bytes=m,
                time_overhead_pct=100*(t/none['wall_seconds']-1),
                time_saved_vs_full_pct=100*(1-t/full['wall_seconds']),
                memory_overhead_pct=100*(m/none['peak_rss_bytes']-1),
                monitor_attempts=row['monitor_attempts'],monitors_created=row['monitors_created'],
                monitors_skipped=row['monitors_skipped'],
                monitor_creation_rate=(row['monitors_created']/row['monitor_attempts'])
                    if row['monitor_attempts'] else None,
                trace_recall=compact_trace_recall if compact_trace_recall is not None else
                    (recall(traces,reference_traces)
                    if actual_trace_observation and traces is not None and reference_traces is not None else None),
                violation_recall=recall(violations, reference_violations)
                    if violations is not None and reference_violations is not None else None,
                unexpected_trace_ids=compact_unexpected if compact_unexpected is not None else
                    (len(traces-reference_traces)
                    if actual_trace_observation and traces is not None and reference_traces is not None else None),
                unexpected_violation_ids=len(violations-reference_violations)
                    if violations is not None and reference_violations is not None else None))
    groups = defaultdict(list)
    for row in raw:
        groups[(row['project'],row['workload'],row['algorithm'],row['budget_pct'],row['trial'])].append(row)
    summary = []
    fields = ('wall_seconds','peak_rss_bytes','time_overhead_pct','time_saved_vs_full_pct',
              'memory_overhead_pct','monitor_creation_rate','trace_recall','violation_recall')
    for key, rows in groups.items():
        result = dict(zip(('project','workload','algorithm','budget_pct','trial'),key))
        result['repeats'] = len(rows)
        for field in fields:
            values = [r[field] for r in rows if r[field] is not None]
            result[field+'_n'] = len(values)
            result[field+'_mean'] = mean(values) if values else None
            result[field+'_sd'] = stdev(values) if len(values)>1 else None
            result[field+'_median'] = median(values) if values else None
            result[field+'_q1'] = percentile(values, .25)
            result[field+'_q3'] = percentile(values, .75)
        summary.append(result)
    for name, rows in [('metrics_raw.csv',raw),('metrics_summary.csv',summary)]:
        with (output/name).open('w', newline='') as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
    plot(summary, output)
    return summary


def plot(summary, output):
    cache = Path(__file__).resolve().parents[1] / '.plot-cache'
    cache.mkdir(parents=True, exist_ok=True)
    os.environ.setdefault('MPLCONFIGDIR', str(cache))
    os.environ.setdefault('XDG_CACHE_HOME', str(cache))
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    groups = defaultdict(list)
    for row in summary:
        groups[(row['project'],row['workload'])].append(row)
    for i, ((project, workload), rows) in enumerate(groups.items()):
        for cost in ('time_overhead_pct','memory_overhead_pct'):
            for metric in ('trace_recall','violation_recall'):
                fig, ax = plt.subplots(figsize=(8,5))
                for method in sorted({r['algorithm'] for r in rows}):
                    points = [r for r in rows if r['algorithm']==method and r[metric+'_mean'] is not None]
                    if not points:
                        continue
                    ax.errorbar([r[cost+'_mean'] for r in points],
                        [100*r[metric+'_mean'] for r in points],
                        xerr=[r[cost+'_sd'] or 0 for r in points],
                        yerr=[100*(r[metric+'_sd'] or 0) for r in points],
                        fmt='o', capsize=2, label=method)
                ax.set(xlabel=cost.replace('_',' '), ylabel=metric.replace('_',' ')+' (%)',
                       title=f'{project}: {workload}', ylim=(-3,103))
                if ax.has_data():
                    ax.legend(fontsize=8)
                    ax.grid(alpha=.25)
                    fig.tight_layout()
                    fig.savefig(output/f'{i}_{cost}_{metric}.png',dpi=180)
                plt.close(fig)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--input', required=True)
    p.add_argument('--manifests', default='results/online/manifests')
    p.add_argument('--output', default='results/online/evaluation')
    a = p.parse_args()
    evaluate(a.input, a.output, a.manifests)
