"""Read-only B1-A confidence and inner-to-outer diagnostic on frozen outputs."""

from collections import Counter, defaultdict
from pathlib import Path
from time import perf_counter
import math

import numpy as np

from . import common as c


def review():
    started = perf_counter()
    home = c.OUT/'full/a01'
    completed = c.read(home/'complete.json')
    c.require(completed['passed'] and completed['stage'] == 'full-complete', 'finished B1-A required')
    measured = c.read(completed['evaluation']['summary'])
    seal = c.read(completed['evaluation']['predictions'])
    rows = c.read(seal['predictions'])
    p0 = c.read(c.HOME/'P0-complete.json')
    book = c.read(p0['inventory'])
    choices = c.read(completed['selection'])
    domains = {v['content_id']: v['domain'] for v in book['by_id'].values()}
    grouped, confidences = defaultdict(list), []
    worst_examples = []
    for row in rows:
        scope = book['scopes'][row['scope']]
        visit = book['by_id'][row['session_id']]
        truth = visit['content_id'] if scope['task'] == 'URL' else visit['domain']
        label = scope['classes'].index(truth)
        scores, probability = np.asarray(row['logits']), np.asarray(row['probabilities'])
        centered = scores-scores.max()
        nll = float(np.log(np.exp(centered).sum())-centered[label])
        predicted = int(probability.argmax())
        mode = 'pooled' if scope['deployment'] == 'pooled' else 'single'
        key = scope['task'], mode, row['representation'], row['arm']
        item = dict(scope=row['scope'], session_id=row['session_id'], seed=row['seed'],
                    protocol=visit['protocol'], content_id=visit['content_id'],
                    repetition=visit['repetition'], truth=truth, predicted=scope['classes'][predicted],
                    confidence=float(probability.max()), target_probability=float(probability[label]),
                    wrong=predicted != label, CE=nll,
                    same_domain_error=(scope['task']=='URL' and predicted != label and
                                       domains[scope['classes'][predicted]]==visit['domain']))
        grouped[key].append(item)
    lookup = {(r['task'],r['model'],r['representation'],r['arm']):r for r in measured['overall']}
    for key, items in sorted(grouped.items()):
        wrong = [r for r in items if r['wrong']]
        risk = sorted((r['CE'] for r in items),reverse=True)
        total = sum(risk)
        for count in (max(1,math.ceil(len(items)*.01)),):
            top1count=count
        top10count=max(1,math.ceil(len(items)*.1))
        official=lookup[key]
        c.require(abs(np.mean(risk)-official['CE']) < 1e-9, 'risk replay equals original seed/deployment mean')
        result=dict(zip(('task','model','representation','arm'),key),logical_rows=len(items),
                    physical_visits=480,errors=len(wrong),mean_confidence=float(np.mean([r['confidence'] for r in items])),
                    wrong_mean_confidence=float(np.mean([r['confidence'] for r in wrong])),
                    wrong_confident_95=sum(r['confidence']>=.95 for r in wrong),
                    wrong_confident_99=sum(r['confidence']>=.99 for r in wrong),
                    all_CE_median=float(np.median(risk)),all_CE_q90=float(np.quantile(risk,.9)),
                    wrong_CE_median=float(np.median([r['CE'] for r in wrong])),
                    wrong_CE_q90=float(np.quantile([r['CE'] for r in wrong],.9)),
                    maximum_CE=max(risk),top1_percent_rows=top1count,
                    top1_percent_risk_share=sum(risk[:top1count])/total,
                    top10_percent_risk_share=sum(risk[:top10count])/total,
                    zero_target_probability=sum(r['target_probability']==0 for r in items),
                    same_domain_URL_errors=sum(r['same_domain_error'] for r in wrong),
                    F1=official['macro_F1'],CE=official['CE'],Brier=official['Brier'])
        confidences.append(result)
        worst_examples.extend(dict(zip(('task','model','representation','arm'),key),**r)
                              for r in sorted(items,key=lambda r:r['CE'],reverse=True)[:5])
    selected = defaultdict(list)
    for choice in choices['neural']:
        scope=book['scopes'][choice['role_id']]
        mode='pooled' if scope['deployment']=='pooled' else 'single'
        selected[scope['task'],mode,choice['representation'],choice['arm']].append(choice)
    selection_rows=[]
    for key, items in sorted(selected.items()):
        r=lookup[key]
        selection_rows.append(dict(zip(('task','model','representation','arm'),key),roles=len(items),
                                  inner_selected_F1=float(np.mean([p['macro_F1'] for p in items])),
                                  inner_selected_CE=float(np.mean([p['CE'] for p in items])),
                                  outer_F1=r['macro_F1'],outer_CE=r['CE'],
                                  outer_minus_inner_F1=float(r['macro_F1']-np.mean([p['macro_F1'] for p in items])),
                                  step_counts=dict(Counter(str(p['step']) for p in items)),
                                  gamma_counts=dict(Counter(str(p['gamma']) for p in items)),
                                  recipe_counts=dict(Counter(p['recipe_id'] for p in items))))
    prior=c.read(c.ROOT/'outputs/proxytracer-stage2/run-01/full/a01/evaluation/summary.json')
    historical=[]
    for old in prior['overall']:
        if old['arm']!='Post-SUP':
            continue
        for representation in ('W6-log','STAT178'):
            current=lookup[old['task'],old['model'],representation,'Post-SUP']
            historical.append(dict(task=old['task'],model=old['model'],new_representation=representation,
                old_W6_raw_F1=old['macro_F1'],new_F1=current['macro_F1'],
                difference=current['macro_F1']-old['macro_F1'],
                caveat='Different transformation, hidden network, initialization, optimizer schedule and selection; not a single-factor input comparison.'))
    result=dict(passed=True,review_type='frozen outer probability/selection diagnostics',
                source_complete=c.desc(home/'complete.json'),source_summary=completed['evaluation']['summary'],
                source_predictions=seal['predictions'],source_selection=completed['selection'],
                metadata_inventory=p0['inventory'],confidence=confidences,selection=selection_rows,
                worst_examples=worst_examples,historical_comparisons=historical,
                interpretation='Counts concatenate fixed seed predictions:1440 logical rows per neural cell,480 for LR, never additional independent physical visits. Inner policy scores selected among18 choices; outer/inner score estimands and training support also differ. No causal explanation from this comparison alone.',
                model_tensor_loads=0,event_numeric_reads=0,new_training=0,new_inference=0,
                original_results_rewritten=False,seconds=perf_counter()-started,
                code=c.desc(Path(__file__).resolve()))
    out=c.OUT/'reviews/complete-a01/diagnostics'
    out.mkdir(parents=True,exist_ok=False)
    receipt=c.put(out/'confidence-and-selection.json',result)
    print(receipt)
    for row in confidences:
        print(row)
    for row in selection_rows:
        print('SELECTION',row)
    return receipt


if __name__=='__main__':
    review()
