"""Frozen neural-inner progress review; never opens model tensors or outer inputs."""

from collections import Counter, defaultdict
from time import perf_counter

import numpy as np

from . import common as c, selection


def main():
    started = perf_counter()
    home = c.OUT/'full/a01'
    registry_path = home/'neural-progress.json'
    registry = c.read(registry_path)
    book_path = c.HOME/'inventory.json'
    book = c.read(book_path)
    c.require(registry['passed'] and len(registry['endpoints']) == 3600, 'complete fixed neural inner roster')
    expected = {(rid, inner, rep, arm, recipe['id']) for rid, scope in book['scopes'].items()
                for inner in scope['inner_repeats']
                for rep, arms in (('STAT178', c.ARMS), ('W6-log', ('Post-SUP',)))
                for arm in arms for recipe in c.RECIPES}
    by_role = defaultdict(list)
    observed = set()
    for endpoint in registry['endpoints']:
        key = endpoint['role_id'], endpoint['inner_repeat'], endpoint['representation'], endpoint['arm'], endpoint['recipe_id']
        c.require(key in expected and key not in observed, 'unique exact inner endpoint')
        observed.add(key)
        by_role[endpoint['role_id']].append(endpoint)
    c.require(observed == expected, 'all required inner neural models present')
    selected, source_refs, protocol_rows = [], [], []
    for rid, endpoints in by_role.items():
        scope = book['scopes'][rid]
        metas = {}
        for endpoint in endpoints:
            meta = c.read(endpoint['metadata'], 'completed neural inner metadata')
            context = meta['context']
            c.require(meta['passed'] and context['role_id'] == rid and meta['model'] == endpoint['model'], 'same sealed role model')
            inner = endpoint['inner_repeat']
            c.require(meta['train_ids'] == [sid for sid in scope['train'] if book['by_id'][sid]['repetition'] != inner]
                      and meta['validation_ids'] == [sid for sid in scope['train'] if book['by_id'][sid]['repetition'] == inner],
                      'legal exact inner fitting and validation members')
            source_refs.append(endpoint['metadata'])
            metas[inner,endpoint['representation'],endpoint['arm'],endpoint['recipe_id']] = meta
        for rep, arms in (('STAT178',c.ARMS),('W6-log',('Post-SUP',))):
            for arm in arms:
                points = (120,720,2400) if arm == 'Post-SUP' else (120,360,1200)
                candidates = []
                for recipe in c.RECIPES:
                    for step in points:
                        rows = [row for inner in scope['inner_repeats']
                                for row in metas[inner,rep,arm,recipe['id']]['snapshots'][str(step)]['rows']]
                        candidates.append(dict(recipe_id=recipe['id'],lr=recipe['lr'],gamma=recipe['gamma'],step=step,
                            updates=step if arm == 'Post-SUP' else 1200+step,rows=rows))
                c.require(len(candidates) == 18, 'all predeclared recipe and checkpoint choices')
                choice = selection.choose(book,rid,candidates)
                mode = 'pooled' if scope['deployment'] == 'pooled' else 'single'
                selected.append(dict(role_id=rid,representation=rep,arm=arm,task=scope['task'],model=mode,
                    protocol=scope['deployment'],outer_fold=scope['fold'],
                    **{k:v for k,v in choice.items() if k != 'rows'}))
                deps = defaultdict(list)
                for row in choice['rows']:
                    deps[book['by_id'][row['session_id']]['protocol']].append(row)
                for protocol, rows in deps.items():
                    key = 'content_id' if scope['label']=='url' else 'domain'
                    labels = [scope['classes'].index(book['by_id'][r['session_id']][key]) for r in rows]
                    counts = np.bincount(labels,minlength=len(scope['classes']))
                    mass = [1/(len(counts)*counts[y]) for y in labels]
                    metrics = selection.metrics([r['probabilities'] for r in rows],labels,len(counts),mass,[r['logits'] for r in rows])
                    protocol_rows.append(dict(role_id=rid,representation=rep,arm=arm,task=scope['task'],model=mode,
                        protocol=protocol,macro_F1=metrics['macro_F1'],CE=metrics['CE']))
    groups = defaultdict(list)
    for row in selected:
        groups[row['task'],row['model'],row['representation'],row['arm']].append(row)
    summary = []
    for key, rows in sorted(groups.items()):
        summary.append(dict(zip(('task','model','representation','arm'),key),roles=len(rows),
            mean_selected_inner_F1=float(np.mean([r['macro_F1'] for r in rows])),
            mean_selected_inner_CE=float(np.mean([r['CE'] for r in rows])),
            F1_min=min(r['macro_F1'] for r in rows),F1_max=max(r['macro_F1'] for r in rows),
            recipe_counts=dict(Counter(r['recipe_id'] for r in rows)),
            step_counts=dict(Counter(r['step'] for r in rows)),
            gamma_counts=dict(Counter(r['gamma'] for r in rows))))
    lookup = {(r['role_id'],r['representation'],r['arm']):r for r in selected}
    contrasts = []
    for task in ('DOM','URL'):
        for mode in ('single','pooled'):
            roles = [r['role_id'] for r in selected if r['task']==task and r['model']==mode and r['arm']=='ProxyTracer-P']
            for ref in ('Post-SUP','Post-PT','ProxyTracer-G'):
                diffs = [lookup[rid,'STAT178','ProxyTracer-P']['macro_F1']-lookup[rid,'STAT178',ref]['macro_F1'] for rid in roles]
                contrasts.append(dict(task=task,model=mode,reference=ref,roles=len(roles),
                    mean_F1_difference=float(np.mean(diffs)),min_difference=min(diffs),max_difference=max(diffs),
                    positive_roles=sum(v>0 for v in diffs),negative_roles=sum(v<0 for v in diffs),ties=sum(v==0 for v in diffs)))
            bridge_roles = [r['role_id'] for r in selected if r['task']==task and r['model']==mode and r['representation']=='W6-log']
            diffs = [lookup[rid,'STAT178','Post-SUP']['macro_F1']-lookup[rid,'W6-log','Post-SUP']['macro_F1'] for rid in bridge_roles]
            contrasts.append(dict(task=task,model=mode,reference='W6-log-Post-SUP',candidate='STAT178-Post-SUP',roles=len(diffs),
                mean_F1_difference=float(np.mean(diffs)),positive_roles=sum(v>0 for v in diffs),negative_roles=sum(v<0 for v in diffs)))
    protocol_groups = defaultdict(list)
    for row in protocol_rows:
        protocol_groups[row['task'],row['model'],row['representation'],row['arm'],row['protocol']].append(row)
    by_protocol = [dict(zip(('task','model','representation','arm','protocol'),key),
                       mean_selected_inner_F1=float(np.mean([r['macro_F1'] for r in rows])),
                       mean_selected_inner_CE=float(np.mean([r['CE'] for r in rows])))
                   for key,rows in sorted(protocol_groups.items())]
    result = dict(passed=True,review_type='selected inner OOF progress; not outer evaluation',
        registry=c.desc(registry_path),inventory=c.desc(book_path),source=c.desc(__file__),
        neural_inner=3600,selected_neural_policies=200,logical_candidate_points=3600,
        summary=summary,contrasts=contrasts,by_protocol=by_protocol,selected=selected,metadata_sources=source_refs,
        outer_test_numeric_reads=0,model_tensor_loads=0,new_training=0,new_inference=0,
        interpretation='These data select recipe and checkpoint among18 choices; selected scores are optimistic and not independent outer-test performance. Repeated roles and visits are not independent samples.',
        seconds=perf_counter()-started)
    out=c.OUT/'reviews/progress-20261111-a01'
    receipt=c.put(out/'neural-inner-review.json',result)
    print(dict(receipt=receipt,summary=summary,contrasts=contrasts,seconds=result['seconds']),flush=True)


if __name__=='__main__':
    main()
