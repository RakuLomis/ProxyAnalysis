"""Paired single/pooled scoring from sealed predictions and visit labels."""

from collections import defaultdict

import numpy as np

from .splits import PROTOCOLS, require


def _metrics(rows, classes):
    labels = np.asarray([r[1] for r in rows], dtype=int)
    p = np.asarray([r[2] for r in rows], dtype=float)
    k = len(classes)
    require(p.shape == (len(labels), k) and np.isfinite(p).all() and (p >= 0.).all()
            and np.abs(p.sum(1)-1.).max() < 1e-12, 'sealed probability schema')
    guess = p.argmax(1)
    confusion = np.zeros((k, k), dtype=int)
    np.add.at(confusion, (labels, guess), 1)
    tp = confusion.diagonal()
    support = confusion.sum(1)
    den = support + confusion.sum(0)
    f1 = np.divide(2*tp, den, out=np.zeros(k), where=den > 0)
    correct = (guess == labels)
    target_p = p[np.arange(len(labels)), labels]
    require((target_p > 0.).all(), 'finite scoring log loss')
    totals = dict(macro_F1=float(f1.mean()), accuracy=float(correct.mean()),
                  CE=float(-np.log(target_p).mean()), Brier=float((1-2*target_p+(p*p).sum(1)).mean()))
    return dict(**totals, rows=len(rows), confusion=confusion.tolist(),
                by_class=[dict(label=label, F1=float(f1[i]), support=int(support[i]))
                          for i, label in enumerate(classes)]), dict(zip((r[0] for r in rows), correct.tolist()))


def summarize(scopes, visits, rows):
    roster = {s['id']: s for s in scopes}
    registered = {r['session_id']: r for r in visits}
    class_index = {s['task']: {label: i for i, label in enumerate(s['classes'])} for s in scopes}
    classes = {task: list(labels) for task, labels in class_index.items()}
    paired, folds, seen = defaultdict(list), defaultdict(list), set()
    expected = {(s['id'], sid) for s in scopes for sid in s['test']}
    require(len(rows) == len(expected), 'complete fixed prediction row count')
    for row in rows:
        key = row['scope'], row['session_id']
        require(set(row) == {'scope', 'session_id', 'probabilities'} and key in expected and key not in seen,
                'one sealed unlabeled prediction per registered test row')
        seen.add(key)
        scope = roster[key[0]]
        visit = registered[key[1]]
        dep, task = visit['protocol'], scope['task']
        method = 'pooled' if scope['deployment'] == 'pooled' else 'single'
        label = visit['content_id'] if scope['label'] == 'url' else visit['domain']
        item = (key[1], class_index[task][label], row['probabilities'])
        paired[task, method, dep].append(item)
        folds[task, method, dep, scope['fold']].append(item)
    require(seen == expected, 'complete registered prediction set')

    table = []
    marks = {}
    for (task, method, dep), items in sorted(paired.items()):
        require(len(items) == len({item[0] for item in items}) == 120, 'exact OOF deployment roster')
        metrics, marks[task, method, dep] = _metrics(items, classes[task])
        table.append(dict(task=task, model=method, protocol=dep, **metrics))
    overall = []
    for task in sorted(classes):
        for method in ('single', 'pooled'):
            cells = [r for r in table if r['task'] == task and r['model'] == method]
            require({row['protocol'] for row in cells} == set(PROTOCOLS), 'four deployment summaries')
            worst = min(cells, key=lambda row: row['macro_F1'])
            overall.append(dict(task=task, model=method,
                **{k: sum(r[k] for r in cells)/len(cells) for k in ('macro_F1', 'accuracy', 'CE', 'Brier')},
                worst_protocol=worst['protocol'], worst_macro_F1=worst['macro_F1']))
    flips = []
    for task in sorted(classes):
        for dep in PROTOCOLS:
            base, pooled = (marks[task, m, dep] for m in ('single', 'pooled'))
            require(set(base) == set(pooled), 'paired single and pooled comparison roster')
            flips.append(dict(task=task, protocol=dep, repaired=sum(not base[s] and pooled[s] for s in base),
                              added_errors=sum(base[s] and not pooled[s] for s in base)))
    fold_table = []
    for (task, method, dep, fold), items in sorted(folds.items()):
        metrics, _ = _metrics(items, classes[task])
        fold_table.append(dict(task=task, model=method, protocol=dep, fold=fold,
                               **{k: metrics[k] for k in ('macro_F1', 'accuracy', 'CE', 'Brier', 'rows')}))
    return dict(passed=True, physical_visits=len({r['session_id'] for r in rows}),
                prediction_rows=len(rows), classes=classes, overall=overall, deployment=table,
                per_fold=fold_table, pooled_vs_single_flips=flips)


def report(stages, table, feature_audit, endpoints):
    rows = [
        '# ProxyTracer 第一阶段 post 闭集结果', '',
        f"阶段 {'／'.join(stages)} 完成 {endpoints} 个 CUDA64 Post-LR。覆盖 {table['physical_visits']} 次物理访问，"
        f"形成 {table['prediction_rows']} 条逻辑预测。", '',
        '使用 W6 的已登记访问窗口和代理承载索引。六个数值由 post 事件独立汇总，'
        '窗口采用双侧就绪时刻和浏览器结束事件。每折只用训练 post 拟合尺度。', '',
        '| 任务 | 模型 | 宏 F1 | Accuracy | CE | Brier | 最差部署宏 F1 |',
        '| --- | --- | ---: | ---: | ---: | ---: | ---: |',
    ]
    for r in table['overall']:
        rows.append(f"| {r['task']} | {r['model']} | {r['macro_F1']:.2%} | {r['accuracy']:.2%} | "
                    f"{r['CE']:.4f} | {r['Brier']:.4f} | {r['worst_macro_F1']:.2%} |")
    rows.extend(['', '各部署先合并完整外折预测，再汇总为部署等权均值。URL 和域名标签用于评分。'
                 '业务标签不作为本轮目标。', '',
                 '- [逐部署、混淆矩阵、逐折和错误翻转](statistics.json)',
                 '- [冻结模型收据](models-complete.json)',
                 '- [冻结预测收据](predictions-complete.json)'])
    return '\n'.join(rows)+'\n'
