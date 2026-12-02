"""Full-matrix post inference, prediction sealing, and paired model scoring."""

from collections import defaultdict
from pathlib import Path
from time import perf_counter

import numpy as np

from eval.proxytracer_stage1 import score as previous
from . import common as c


ROW_COUNT = 23040
SCOPES = 40
MODELS = 480
METRICS = ('macro_F1', 'accuracy', 'CE', 'Brier')
REFERENCES = ('Post-SUP', 'Post-PT', 'ProxyTracer-G')


def _scope_map(scopes):
    result = dict(scopes) if isinstance(scopes, dict) else {s['id']: s for s in scopes}
    c.require(len(result) == SCOPES and len({s['id'] for s in result.values()}) == SCOPES
              and all(key == value['id'] and value['stage'] in ('S1', 'S2')
                      for key, value in result.items()), 'exact forty closed-set roles')
    return result


def _aggregate(rows, fields, metrics=METRICS):
    groups = defaultdict(list)
    for row in rows:
        groups[tuple(row[key] for key in fields)].append(row)
    result = []
    for key, values in sorted(groups.items()):
        c.require({r['seed'] for r in values} == set(c.FINAL_SEEDS) and len(values) == 3,
                  'all three fixed seeds in each summary cell')
        out = dict(zip(fields, key))
        for metric in metrics:
            measures = [float(row[metric]) for row in values]
            out[metric] = float(np.mean(measures))
            out[metric+'_min'] = min(measures)
            out[metric+'_max'] = max(measures)
        result.append(out)
    return result


def score(book, scopes, predictions):
    """Score supplied predictions only, without reading any source or checkpoint."""
    scopes = _scope_map(scopes)
    visits = book['by_id']
    expected_models = {(rid, arm, seed) for rid in scopes for arm in c.ARMS for seed in c.FINAL_SEEDS}
    expected_rows = {(rid, sid, arm, seed) for rid, arm, seed in expected_models for sid in scopes[rid]['test']}
    c.require(len(expected_rows) == ROW_COUNT and len(predictions) == ROW_COUNT,
              'complete 480 endpoint and 23040 prediction matrix')
    buckets, indexed = defaultdict(list), {}
    for row in predictions:
        c.require(set(row) == {'scope', 'session_id', 'arm', 'seed', 'probabilities'},
                  'label-free frozen prediction schema')
        key = row['scope'], row['session_id'], row['arm'], row['seed']
        c.require(key in expected_rows and key not in indexed, 'unique authorized outer prediction')
        scope = scopes[row['scope']]
        p = np.asarray(row['probabilities'], dtype=float)
        c.require(p.shape == (len(scope['classes']),) and np.isfinite(p).all() and (p >= 0.).all()
                  and abs(float(p.sum())-1.) < 1e-12, 'same registered class order and finite probabilities')
        indexed[key] = row
        buckets[row['arm'], row['seed']].append({key: row[key] for key in (
            'scope', 'session_id', 'probabilities')})
    c.require(set(indexed) == expected_rows, 'complete prediction membership before scoring')
    per_seed, overall, deployment, folds = [], [], [], []
    for (arm, seed), rows in sorted(buckets.items()):
        measured = previous.summarize(list(scopes.values()), list(visits.values()), rows)
        per_seed.append(dict(arm=arm, seed=seed, summary=measured))
        overall.extend(dict(arm=arm, seed=seed, **row) for row in measured['overall'])
        deployment.extend(dict(arm=arm, seed=seed,
                               **{key: value for key, value in row.items() if key not in ('confusion', 'by_class')})
                          for row in measured['deployment'])
        folds.extend(dict(arm=arm, seed=seed, **row) for row in measured['per_fold'])

    contrasts = []
    for seed in c.FINAL_SEEDS:
        lookup = {(row['task'], row['model'], row['arm']): row for row in overall if row['seed'] == seed}
        for task in ('DOM', 'URL'):
            for mode in ('single', 'pooled'):
                candidate = lookup[task, mode, 'ProxyTracer-P']
                for ref in REFERENCES:
                    baseline = lookup[task, mode, ref]
                    contrasts.append(dict(task=task, model=mode, candidate='ProxyTracer-P', reference=ref, seed=seed,
                                          **{metric: candidate[metric]-baseline[metric] for metric in METRICS}))

    flips, change_rows = defaultdict(lambda: dict(both_correct=0, repaired=0, added_errors=0,
                                                  both_wrong=0, changed=0)), []
    for rid, scope in scopes.items():
        label_field = 'content_id' if scope['label'] == 'url' else 'domain'
        classes = scope['classes']
        class_id = {value: i for i, value in enumerate(classes)}
        mode = 'pooled' if scope['deployment'] == 'pooled' else 'single'
        for sid in scope['test']:
            visit = visits[sid]
            truth = class_id[visit[label_field]]
            for seed in c.FINAL_SEEDS:
                candidate = int(np.argmax(indexed[rid, sid, 'ProxyTracer-P', seed]['probabilities']))
                for ref in REFERENCES:
                    baseline = int(np.argmax(indexed[rid, sid, ref, seed]['probabilities']))
                    correct, old_correct = candidate == truth, baseline == truth
                    key = scope['task'], mode, visit['protocol'], ref, seed
                    values = flips[key]
                    values['both_correct'] += int(correct and old_correct)
                    values['repaired'] += int(correct and not old_correct)
                    values['added_errors'] += int(not correct and old_correct)
                    values['both_wrong'] += int(not correct and not old_correct)
                    values['changed'] += int(candidate != baseline)
                    change_rows.append(dict(scope=rid, session_id=sid, task=scope['task'], model=mode,
                        protocol=visit['protocol'], repetition=visit['repetition'], content_id=visit['content_id'],
                        true_class=truth, true_label=classes[truth], reference=ref, seed=seed,
                        candidate_class=candidate, reference_class=baseline, candidate_label=classes[candidate],
                        reference_label=classes[baseline], repaired=bool(correct and not old_correct),
                        added_error=bool(not correct and old_correct), changed=bool(candidate != baseline)))
    flip_table = [dict(zip(('task', 'model', 'protocol', 'reference', 'seed'), key), **values)
                  for key, values in sorted(flips.items())]
    deployment_average = _aggregate(deployment, ('task', 'model', 'protocol', 'arm'))
    worst = []
    for task in ('DOM', 'URL'):
        for mode in ('single', 'pooled'):
            for arm in c.ARMS:
                cells = [row for row in deployment_average
                         if (row['task'], row['model'], row['arm']) == (task, mode, arm)]
                worst.append(dict(min(cells, key=lambda row: row['macro_F1'])))
    return dict(passed=True, physical_visits=480, known_URLs=30, configured_domains=5, scopes=SCOPES,
                model_endpoints=MODELS, prediction_rows=ROW_COUNT, seeds=list(c.FINAL_SEEDS), arms=list(c.ARMS),
                estimand='per seed concatenate four folds per deployment; macro fixed-class F1, equal four deployments',
                means_of_seed_metrics=True, probability_ensemble=False, confidence_intervals_computed=False,
                overall=_aggregate(overall, ('task', 'model', 'arm')),
                deployment=deployment_average, worst_deployment=worst,
                worst_deployment_definition='deployment with lowest mean of three seed macro F1; per-seed worst also retained',
                per_fold=_aggregate(folds, ('task', 'model', 'protocol', 'fold', 'arm')),
                primary_contrasts=_aggregate(contrasts, ('task', 'model', 'candidate', 'reference')),
                contrast_by_seed=contrasts, metrics_by_seed=per_seed, flips_by_seed=flip_table,
                flip_rows=change_rows)


def report(summary):
    lines = [
        '# ProxyTracer 第二阶段完整分类结果', '',
        '四个神经臂使用共同的 W6 post 推理结构。预训练包括直接 post 监督、post 双视图、'
        '真实 pre/post 和同 URL 同协议跨重复对应，后训练均使用当前训练区的真实 post 和标签。', '',
        f"完成 {summary['scopes']} 个外层角色、{summary['model_endpoints']} 个模型端点及 "
        f"{summary['prediction_rows']} 条逻辑预测。物理支持为 480 次访问、30 个 URL、5 个域名。", '',
        '各 seed 先在协议内合并四个留出轮次，再计算固定标签混淆矩阵，最后协议等权。'
        '表中为三个 seed 的指标均值，范围为对应 seed 指标的最小值至最大值。', '',
        '| 任务 | 协议组织 | 方法 | 宏 F1 | seed范围 | Accuracy | CE | Brier |',
        '| --- | --- | --- | ---: | --- | ---: | ---: | ---: |',
    ]
    for row in summary['overall']:
        lines.append(f"| {row['task']} | {row['model']} | {row['arm']} | {row['macro_F1']:.2%} | "
                     f"[{row['macro_F1_min']:.2%}, {row['macro_F1_max']:.2%}] | "
                     f"{row['accuracy']:.2%} | {row['CE']:.4f} | {row['Brier']:.4f} |")
    if 'registered_reference' in summary:
        reference = summary['registered_reference']
        for row in reference['summary']['overall']:
            lines.append(f"| {row['task']} | {row['model']} | Post-LR（原封存） | {row['macro_F1']:.2%} | "
                         f"固定端点 | {row['accuracy']:.2%} | {row['CE']:.4f} | {row['Brier']:.4f} |")
        lines.extend(['', 'Post-LR 直接引用第一阶段已认证完成统计，不重新预测或评分。'
                      '它是固定历史参照，不将其复制为三个新 seed。神经臂相对该参照的点差保存在完整统计中。'])
    lines.extend(['', '## 最差部署', '',
                  '按各部署三个 seed 的宏 F1 均值确定最差部署，括号范围为该部署的 seed 范围。'
                  '各 seed 自身最差部署另保存在逐 seed 统计中。', '',
                  '| 任务 | 协议组织 | 方法 | 最差部署 | 宏 F1 | seed范围 |',
                  '| --- | --- | --- | --- | ---: | --- |'])
    for row in summary['worst_deployment']:
        lines.append(f"| {row['task']} | {row['model']} | {row['arm']} | {row['protocol']} | "
                     f"{row['macro_F1']:.2%} | [{row['macro_F1_min']:.2%}, {row['macro_F1_max']:.2%}] |")
    if 'registered_reference' in summary:
        for row in summary['registered_reference']['summary']['overall']:
            lines.append(f"| {row['task']} | {row['model']} | Post-LR（原封存） | {row['worst_protocol']} | "
                         f"{row['worst_macro_F1']:.2%} | 固定端点 |")
    lines.extend(['', '## 预定对照', '',
                  '| 任务 | 协议组织 | 真配减参照 | 宏 F1 差 pp | seed范围 pp |',
                  '| --- | --- | --- | ---: | --- |'])
    for row in summary['primary_contrasts']:
        lines.append(f"| {row['task']} | {row['model']} | P − {row['reference']} | "
                     f"{100*row['macro_F1']:+.2f} | "
                     f"[{100*row['macro_F1_min']:+.2f}, {100*row['macro_F1_max']:+.2f}] |")
    lines.extend(['', '以上是既有同批历史数据上的已知目标新访问评价，支持单位包括四个采集轮次。'
                  '协议分项、逐轮结果和错误翻转保留在完整统计文件中。', '',
                  '- [完整指标、混淆矩阵与错误翻转](summary.json)',
                  '- [无标签预测封存](predictions-complete.json)',
                  '- [评分完成收据](complete.json)'])
    return '\n'.join(lines)+'\n'


def _registered_reference(book):
    """Import only already-completed Stage1 score metadata, without predictions."""
    complete_ref = book['certificates']['stage1_complete']
    complete = c.read(complete_ref, 'certified completed Stage1 fixed Post-LR reference')
    c.require(complete['passed'] and complete['stages'] == ['S1', 'S2']
              and complete['endpoints'] == SCOPES and complete['prediction_rows'] == 1920
              and complete['test_pre_reads'] == 0, 'same complete fixed Post-LR reference')
    measured = c.read(complete['statistics'], 'original completed Post-LR statistics metadata only')
    c.require(measured['passed'] and measured['physical_visits'] == 480
              and measured['prediction_rows'] == 1920
              and measured['classes'] == {scope['task']: scope['classes'] for scope in book['scopes'].values()}
              and {(row['task'], row['model']) for row in measured['overall']} ==
                  {(task, mode) for task in ('DOM', 'URL') for mode in ('single', 'pooled')}
              and len(measured['overall']) == 4, 'fixed reference label roster and estimands')
    return dict(arm='Post-LR', source_complete=complete_ref, statistics=complete['statistics'],
                source='original independently completed and sealed Stage1 statistics',
                new_predictions=False, new_scoring=False, seed_replication=False, summary=measured)


def _add_reference(summary, reference):
    summary['registered_reference'] = reference
    lookup = {(row['task'], row['model']): row for row in reference['summary']['overall']}
    summary['fixed_reference_comparisons'] = [dict(task=row['task'], model=row['model'],
        candidate=row['arm'], reference='Post-LR', candidate_only_seed_variation=True,
        **{metric: row[metric]-lookup[row['task'], row['model']][metric] for metric in METRICS})
        for row in summary['overall']]
    return summary


def _packages(book):
    complete = c.read(book['certificates']['stage1_complete'], 'same original baseline completion')
    models = c.read(complete['models'], 'same original model and package registry')
    packages = c.read(models['packages'], 'same separated Stage1 test post and score labels')
    c.require(set(packages) == set(book['scopes']), 'exact original forty post partitions')
    return packages


def _models(home, book, endpoints, seal):
    c.require(c.ROOT/seal['path'] == Path(home)/'models-complete.json', 'same full-run global model barrier')
    mark = c.read(seal, 'all model endpoints before outer post')
    c.require(mark['passed'] and mark['experiment'] == 'ProxyTracer-Stage2'
              and mark['stage'] == 'Stage2-all-models-complete' and mark['roles'] == SCOPES
              and mark['all_test_post_reads'] == mark['all_test_label_reads'] == 0
              and mark['endpoints'] == endpoints and len(endpoints) == MODELS,
              '480 sealed endpoints before the first outer post')
    selection = c.read(mark['selection'], 'all-role legal inner recipe selection before outer post')
    contract = c.read(mark['contract'], 'fixed full-run numerical execution contract')
    c.require(selection['passed'] and selection['actual_test_post_reads'] == 0
              and selection['actual_test_label_reads'] == 0
              and set(selection['choices']) == set(book['scopes'])
              and all(set(value) == set(c.ARMS) for value in selection['choices'].values()),
              'all final recipes selected without outer post or scoring labels')
    c.require(contract['passed'] and contract['experiment'] == 'ProxyTracer-Stage2'
              and contract['stage'] == 'full-registered'
              and contract['role_ids'] == sorted(book['scopes'])
              and contract['arms'] == list(c.ARMS) and contract['final_seeds'] == list(c.FINAL_SEEDS)
              and contract['selected_execution'] == 'graph' and contract['selected_concurrency'] == 1,
              'same accepted scalar CUDA Graph production policy')
    expected = {(rid, arm, seed) for rid in book['scopes'] for arm in c.ARMS for seed in c.FINAL_SEEDS}
    accepted = {}
    for endpoint in endpoints:
        key = endpoint['role_id'], endpoint['arm'], endpoint['seed']
        c.require(key in expected and key not in accepted, 'one endpoint per role arm and seed')
        metadata = c.read(endpoint['metadata'], 'accepted current-scoped neural endpoint')
        scope = book['scopes'][endpoint['role_id']]
        audit = metadata['audit']
        context = metadata['context']
        choice = selection['choices'][endpoint['role_id']][endpoint['arm']]
        registered = [value for value in c.RECIPES if value['id'] == choice['id']]
        c.require(len(registered) == 1 and all(choice[field] == registered[0][field]
                  for field in ('id', 'lr', 'gamma')) and np.isfinite(choice['CE']) and choice['CE'] >= 0.,
                  'selected recipe belongs to the unchanged four-candidate library')
        c.require(metadata['passed'] and metadata['model'] == endpoint['model']
                  and metadata['train_ids'] == scope['train'] and audit['passed']
                  and len(scope['train']) == len(set(scope['train']))
                  and not set(scope['train']) & set(scope['test'])
                  and audit['rows'] == len(scope['train']) and audit['classes'] == len(scope['classes'])
                  and audit['dimensions'] == 6 and audit['steps_per_phase'] == 1000
                  and audit['adam_state_reset'] and audit['arm'] == endpoint['arm']
                  and audit['seed'] == endpoint['seed']
                  and endpoint['recipe'] == choice['id']
                  and audit['lr'] == choice['lr'] and audit['gamma'] == choice['gamma']
                  and audit['execution'] == contract['selected_execution']
                  and audit['independent_models'] == contract['selected_concurrency']
                  and len(audit['phases']) == 2
                  and all(phase['steps'] == 1000 for phase in audit['phases'])
                  and metadata['warm_audit']['accepted']
                  and all(context[field] == endpoint[field] for field in ('role_id', 'arm', 'seed', 'recipe')),
                  'same final training members and unchanged fixed neural policy')
        c.checked(endpoint['model'], 'opaque neural weights before outer post')
        accepted[key] = endpoint
    c.require(set(accepted) == expected, 'full registered model Cartesian product')
    c.event('Stage2_all_model_barrier_verified', barrier=seal, endpoints=len(accepted))
    return accepted


def evaluate(home, book, final_endpoints, model_seal):
    """Release post after all models, seal all predictions, then release labels."""
    import torch

    from . import network

    started = perf_counter()
    home = Path(home)
    accepted = _models(home, book, final_endpoints, model_seal)
    packages = _packages(book)
    path = home/'evaluation'
    path.mkdir(exist_ok=False)
    predictions = []
    for rid, scope in book['scopes'].items():
        pack = c.read(packages[rid]['post'], 'scoped outer post after all-model seal')
        c.require(set(pack) == {'ids', 'post'} and pack['ids'] == scope['test'],
                  'exact label-free outer post partition')
        x = torch.as_tensor(pack['post'], device='cuda:0', dtype=torch.float64)
        c.require(x.shape == (len(scope['test']), 6) and torch.isfinite(x).all(), 'finite W6 outer post')
        c.event('Stage2_outer_post', role_id=rid, barrier=model_seal, rows=len(x),
                package=packages[rid]['post'], test_pre_reads=0)
        for arm in c.ARMS:
            for seed in c.FINAL_SEEDS:
                endpoint = accepted[rid, arm, seed]
                state = torch.load(c.checked(endpoint['model']), map_location='cuda:0', weights_only=True)
                mu, scale = state['mu'], state['scale']
                c.require(mu.shape == scale.shape == (6,) and mu.dtype == scale.dtype == torch.float64
                          and mu.is_cuda and scale.is_cuda and (scale > 0).all()
                          and torch.isfinite(mu).all() and torch.isfinite(scale).all(), 'same fitted post scale')
                with torch.inference_mode():
                    logits = network.predict(state['inference'], ((x-mu)/scale).float())
                    probabilities = logits.double().softmax(-1)
                c.require(probabilities.shape == (len(x), len(scope['classes']))
                          and torch.isfinite(probabilities).all(), 'finite frozen K-class probabilities')
                predictions.extend(dict(scope=rid, session_id=sid, arm=arm, seed=seed, probabilities=p)
                                   for sid, p in zip(scope['test'], probabilities.tolist(), strict=True))
    c.require(len(predictions) == ROW_COUNT, 'all 23040 predictions before score truth')
    prediction = c.put(path/'predictions.json', predictions)
    prediction_seal = c.put(path/'predictions-complete.json', dict(passed=True, models=model_seal,
                            predictions=prediction, rows=ROW_COUNT, labels_read=False, test_pre_reads=0))
    c.read(prediction_seal, 'all prediction seal before labels')
    c.event('Stage2_all_prediction_barrier_verified', barrier=prediction_seal, rows=ROW_COUNT)
    for rid, scope in book['scopes'].items():
        labels = c.read(packages[rid]['label'], 'score labels after complete prediction barrier')
        key = 'content_id' if scope['label'] == 'url' else 'domain'
        c.require(set(labels) == {'ids', 'label'} and labels['ids'] == scope['test']
                  and labels['label'] == [book['by_id'][sid][key] for sid in scope['test']],
                  'score labels matched exact independently sealed prediction members')
        c.event('Stage2_outer_label', role_id=rid, barrier=prediction_seal, rows=len(labels['ids']),
                package=packages[rid]['label'], test_pre_reads=0)
    measured = _add_reference(score(book, book['scopes'], c.read(prediction)), _registered_reference(book))
    measured['timing'] = dict(total_evaluation_seconds=perf_counter()-started)
    summary = c.put(path/'summary.json', measured)
    report_path = path/'report.md'
    from eval.proxytracer_stage1 import run as first
    first.atomic(report_path, report(measured).encode('utf-8'))
    mark = c.put(path/'complete.json', dict(passed=True, predictions=prediction_seal, summary=summary,
                 report=c.desc(report_path), models=model_seal, test_pre_reads=0,
                 total_evaluation_seconds=perf_counter()-started))
    return dict(complete=mark, predictions=prediction_seal, summary=summary,
                report=c.desc(report_path), prediction_rows=ROW_COUNT)
