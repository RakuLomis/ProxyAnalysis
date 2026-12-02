"""Read-only descriptive analysis of the completed, frozen Stage2 predictions."""

from collections import defaultdict
from pathlib import Path
import json
from time import perf_counter

import numpy as np

from . import common as c


def main():
    started = perf_counter()
    home = c.OUT/'full/a01'
    completed = c.read(home/'complete.json')
    c.require(completed['passed'] and completed['stage'] == 'full-complete', 'completed full experiment')
    summary = c.read(completed['evaluation']['summary'])
    prediction_seal = c.read(completed['evaluation']['predictions'])
    predictions = c.read(prediction_seal['predictions'])
    models = c.read(completed['model_barrier'])
    pilot = c.read(c.OUT/'pilot/a01/P0-complete.json')
    book = c.read(pilot['inventory'])
    label_domain = {r['content_id']: r['domain'] for r in book['by_id'].values()}
    groups, phases = defaultdict(list), defaultdict(list)
    for row in predictions:
        scope = book['scopes'][row['scope']]
        visit = book['by_id'][row['session_id']]
        truth = visit['content_id'] if scope['task'] == 'URL' else visit['domain']
        p = np.asarray(row['probabilities'])
        target = scope['classes'].index(truth)
        predicted = int(p.argmax())
        groups[scope['task'], 'pooled' if scope['deployment'] == 'pooled' else 'single', row['arm']].append(
            dict(confidence=float(p.max()), wrong=predicted != target,
                 CE=float(-np.log(p[target])), same_domain_error=(scope['task'] == 'URL' and
                 predicted != target and label_domain[scope['classes'][predicted]] == visit['domain'])))
    confidence = []
    for key, rows in sorted(groups.items()):
        wrong = [r for r in rows if r['wrong']]
        confidence.append(dict(zip(('task', 'model', 'arm'), key), rows=len(rows), errors=len(wrong),
            mean_confidence=float(np.mean([r['confidence'] for r in rows])),
            wrong_mean_confidence=float(np.mean([r['confidence'] for r in wrong])),
            wrong_confident_90=sum(r['confidence'] >= .90 for r in wrong),
            wrong_confident_99=sum(r['confidence'] >= .99 for r in wrong),
            wrong_CE_median=float(np.median([r['CE'] for r in wrong])),
            wrong_CE_q90=float(np.quantile([r['CE'] for r in wrong], .9)),
            maximum_CE=max(r['CE'] for r in rows),
            same_domain_URL_errors=sum(r['same_domain_error'] for r in wrong)))
    for endpoint in models['endpoints']:
        meta = c.read(endpoint['metadata'])
        scope = book['scopes'][endpoint['role_id']]
        key = scope['task'], 'pooled' if scope['deployment'] == 'pooled' else 'single', endpoint['arm']
        phases[key].append(meta['audit']['phases'])
    phase_table = []
    for key, rows in sorted(phases.items()):
        phase_table.append(dict(zip(('task', 'model', 'arm'), key), endpoints=len(rows),
            stage1_initial=float(np.mean([r[0]['clean_initial_data'] for r in rows])),
            stage1_final=float(np.mean([r[0]['clean_final_data'] for r in rows])),
            task_CE_initial=float(np.mean([r[1]['clean_initial_data'] for r in rows])),
            task_CE_final=float(np.mean([r[1]['clean_final_data'] for r in rows])),
            stage1_post_changed=sum(r[0]['parameter_change']['post_'] > 0 for r in rows),
            stage2_post_changed=sum(r[1]['parameter_change']['post_'] > 0 for r in rows),
            stage2_head_changed=sum(r[1]['parameter_change']['head_'] > 0 for r in rows)))
    classes = defaultdict(list)
    for seed_row in summary['metrics_by_seed']:
        for row in seed_row['summary']['deployment']:
            for cls in row['by_class']:
                classes[row['task'], row['model'], seed_row['arm'], cls['label']].append(cls['F1'])
    per_class = [dict(zip(('task', 'model', 'arm', 'label'), key),
                      F1=float(np.mean(values)), seed_deployment_cells=len(values))
                 for key, values in sorted(classes.items())]
    flips = defaultdict(lambda: defaultdict(int))
    for row in summary['flips_by_seed']:
        for field in ('repaired', 'added_errors', 'changed', 'both_correct', 'both_wrong'):
            flips[row['task'], row['model'], row['reference']][field] += row[field]
    flip_table = [dict(zip(('task', 'model', 'reference'), key), **values)
                  for key, values in sorted(flips.items())]

    out = c.OUT/'analysis/a01'
    out.mkdir(parents=True, exist_ok=False)
    charts = c.DOC/'figures'
    charts.mkdir(parents=True, exist_ok=True)
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    order = ('Post-LR', 'Post-SUP', 'Post-PT', 'ProxyTracer-G', 'ProxyTracer-P')
    colors = ('#9aa5b1', '#425a78', '#6a91af', '#c09963', '#257d73')
    fig, axes = plt.subplots(2, 2, figsize=(11, 6.5), constrained_layout=True)
    all_rows = summary['overall'] + [dict(r, arm='Post-LR')
                                   for r in summary['registered_reference']['summary']['overall']]
    for ax, (task, mode) in zip(axes.flat, (('DOM', 'single'), ('DOM', 'pooled'),
                                          ('URL', 'single'), ('URL', 'pooled')), strict=True):
        rows = {r['arm']: r for r in all_rows if r['task'] == task and r['model'] == mode}
        values = [rows[arm]['macro_F1']*100 for arm in order]
        bars = ax.barh(order, values, color=colors)
        for bar, value in zip(bars, values, strict=True):
            ax.text(value+.45, bar.get_y()+bar.get_height()/2, f'{value:.2f}', va='center', fontsize=9)
        for i, arm in enumerate(order[1:], 1):
            r = rows[arm]
            ax.errorbar(values[i], i, xerr=[[values[i]-100*r['macro_F1_min']],
                                           [100*r['macro_F1_max']-values[i]]], color='#222', capsize=2)
        ax.invert_yaxis()
        ax.set_xlim(0, 88 if task == 'DOM' else 26)
        ax.set_title(f'{"Domain 5" if task == "DOM" else "URL 30"} / {mode}')
        ax.set_xlabel('Macro F1 (%)')
        ax.grid(axis='x', alpha=.2)
        ax.set_axisbelow(True)
    fig.suptitle('ProxyTracer Stage2: mean of 3 seeds; whiskers = seed range (not CI)')
    figure = charts/'stage2-F1-comparison.png'
    fig.savefig(figure, dpi=180)
    fig.savefig(figure.with_suffix('.pdf'))
    plt.close(fig)
    result = dict(passed=True, analysis_type='descriptive frozen-output review',
                  source_complete=c.desc(home/'complete.json'), source_summary=completed['evaluation']['summary'],
                  source_predictions=prediction_seal['predictions'], confidence=confidence,
                  training=phase_table, by_class=per_class, error_flips=flip_table,
                  logical_rows_per_arm_task_mode=1440, physical_visits_per_task_mode=480,
                  figure=c.desc(figure), model_refits=0, inference_reruns=0, pre_numeric_reads=0,
                  seconds=perf_counter()-started)
    receipt = c.put(out/'diagnostics.json', result)
    print(json.dumps(dict(receipt=receipt, confidence=confidence, training=phase_table,
                          error_flips=flip_table), ensure_ascii=False))


if __name__ == '__main__':
    main()
