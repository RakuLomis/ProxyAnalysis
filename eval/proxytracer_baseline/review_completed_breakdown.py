"""Descriptive, read-only breakdown of the sealed B1-A outer predictions."""

from collections import defaultdict
from time import perf_counter
import math
import numpy as np

from . import common as c


def run():
    started = perf_counter()
    home = c.OUT/'full/a01'
    complete = c.read(home/'complete.json')
    c.require(complete['passed'] and complete['stage'] == 'full-complete', 'completed B1-A required')
    evaluation = c.read(complete['evaluation']['complete'])
    summary = c.read(evaluation['summary'])
    seal = c.read(evaluation['predictions'])
    predictions = c.read(seal['predictions'])
    book = c.read(c.read(c.HOME/'P0-complete.json')['inventory'])
    domain = {r['content_id']:r['domain'] for r in book['by_id'].values()}
    groups, transitions = defaultdict(list), defaultdict(lambda:defaultdict(int))
    for row in predictions:
        scope = book['scopes'][row['scope']]
        visit = book['by_id'][row['session_id']]
        labels = scope['classes']
        truth = visit['content_id'] if scope['label'] == 'url' else visit['domain']
        target = labels.index(truth)
        scores, p = np.asarray(row['logits'],dtype=float), np.asarray(row['probabilities'],dtype=float)
        guess = int(p.argmax())
        shifted = scores-scores.max()
        nll = float(np.log(np.exp(shifted).sum())-shifted[target])
        key = scope['task'], 'pooled' if scope['deployment']=='pooled' else 'single', row['representation'], row['arm']
        wrong = target != guess
        groups[key].append(dict(wrong=wrong,confidence=float(p.max()),NLL=nll,
            within_domain_error=wrong and scope['task']=='URL' and domain[labels[guess]]==visit['domain']))
        if wrong:
            transitions[key][truth,labels[guess]] += 1
    confidence = []
    transition_table = []
    for key, rows in sorted(groups.items()):
        wrong = [r for r in rows if r['wrong']]
        nll = np.asarray([r['NLL'] for r in rows])
        order = np.sort(nll)[::-1]
        confidence.append(dict(zip(('task','model','representation','arm'),key),rows=len(rows),errors=len(wrong),
            wrong_mean_confidence=float(np.mean([r['confidence'] for r in wrong])),
            wrong_confidence90=sum(r['confidence']>=.90 for r in wrong),
            wrong_confidence99=sum(r['confidence']>=.99 for r in wrong),
            maximum_NLL=float(nll.max()),NLL_q90=float(np.quantile(nll,.9)),
            top1pct_NLL_mass=float(order[:math.ceil(len(order)*.01)].sum()/nll.sum()),
            within_domain_URL_errors=sum(r['within_domain_error'] for r in wrong)))
        transition_table.extend(dict(zip(('task','model','representation','arm'),key),
                                     truth=a,predicted=b,count=n)
            for (a,b),n in sorted(transitions[key].items(),key=lambda v:(-v[1],v[0]))[:10])
    flips = defaultdict(lambda:defaultdict(int))
    for row in summary['flips_by_seed']:
        for field in ('repaired','added_errors','both_correct','both_wrong','changed'):
            flips[row['task'],row['model'],row['reference']][field] += row[field]
    flip_table = [dict(zip(('task','model','reference'),key),**values)
                  for key,values in sorted(flips.items())]
    values = defaultdict(list)
    for row in summary['deployment_by_seed']:
        for item in row['by_class']:
            values[row['task'],row['model'],row['representation'],row['arm'],item['label']].append(item['F1'])
    per_class = [dict(zip(('task','model','representation','arm','label'),key),macro_F1=float(np.mean(v)),cells=len(v))
                 for key,v in sorted(values.items())]
    reference = c.OUT/'reviews/progress-20261111-a01/neural-inner-review.json'
    inner = c.read(reference)
    outer = {(r['task'],r['model'],r['representation'],r['arm']):r for r in summary['overall']}
    paired_inner_outer = [dict(task=r['task'],model=r['model'],representation=r['representation'],arm=r['arm'],
        inner_selected_rolemean_F1=r['mean_selected_inner_F1'],outer_seedmean_F1=outer[
            r['task'],r['model'],r['representation'],r['arm']]['macro_F1']) for r in inner['summary']]
    result = dict(passed=True,review_type='posthoc frozen prediction analysis; original scoring unchanged',
        source_complete=c.desc(home/'complete.json'),source_summary=evaluation['summary'],
        source_predictions=seal['predictions'],earlier_inner_review=c.desc(reference),
        confidence=confidence,top_error_pairs=transition_table,flips=flip_table,by_class=per_class,
        inner_outer_descriptive=paired_inner_outer,
        count_unit='NN rows=480 visits times3 seeds per task/mode; LR rows=480 visits once',
        new_training=0,new_inference=0,model_tensor_loads=0,raw_event_reads=0,
        seconds=perf_counter()-started)
    receipt = c.put(c.OUT/'reviews/completed-breakdown-20261112-a01.json',result)
    print(receipt)
    return result


if __name__ == '__main__':
    run()
