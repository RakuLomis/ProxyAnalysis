"""Frozen JSON/byte audit, figures and full NR2 report. No Torch/model load."""
from pathlib import Path
from datetime import datetime, timezone, timedelta
from collections import Counter
import hashlib, json, math, statistics, os

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'outputs/proxytracer-ptt-full/q4-f1/run-01/nr2/full/run-01'
DOC = ROOT/'docs/proxytracer-ptt-full'
REPORT = DOC/'Q4-F1-NR2-full-results-report-20261116.md'
ANALYSIS_START = '2026-11-16T10:03:01+00:00'
METHODS = ['ES', 'EP', 'HS', 'HP', 'LR', 'JS', 'JP']
NAMES = dict(ES='原EMA字段post', EP='原EMA字段配对', HS='固定BN字段post', HP='固定BN字段配对',
    LR='历史STAT178-LR', JS='融合纯post', JP='融合配对')
SHORT = ['Bing', 'MDN', 'GitHub', 'Wikipedia', 'YouTube']


def read(p): return json.loads(p.read_text(encoding='utf-8-sig'))
def digest(v): return hashlib.sha256(json.dumps(v, sort_keys=True, ensure_ascii=True, separators=(',', ':')).encode()).hexdigest()
def ref(p): return dict(path=p.relative_to(ROOT).as_posix(), sha256=hashlib.sha256(p.read_bytes()).hexdigest())
def checked(v, decode=True):
    assert set(v) == {'path', 'sha256'}
    p = ROOT/v['path']; assert ref(p) == v, p
    return read(p) if decode else p
def put(p, value):
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open('xb') as f:
        f.write((json.dumps(value, sort_keys=True, ensure_ascii=False, indent=2, allow_nan=False)+'\n').encode())
        f.flush(); os.fsync(f.fileno())
    return ref(p)
def percent(x): return f'{100*x:.4f}%'
def pp(x): return f'{100*x:+.4f}'
def link(p): return f'[{p.name}]({p.as_posix()})'
def table(headers, rows):
    return '| '+' | '.join(headers)+' |\n| '+' | '.join(['---']*len(headers))+' |\n'+''.join('| '+' | '.join(map(str, r))+' |\n' for r in rows)
def cm_table(cm): return table(['真类／预测']+SHORT, [[name]+row for name, row in zip(SHORT, cm)])


def metrics(rows, classes, byid):
    cm = [[0]*5 for _ in range(5)]; ce = brier = 0.
    for row in rows:
        truth = classes.index(byid[row['session_id']]['domain']); z = row['logits']; maximum = max(z)
        pred = max(range(5), key=z.__getitem__); cm[truth][pred] += 1
        ce += maximum + math.log(sum(math.exp(v-maximum) for v in z))-z[truth]
        brier += sum((p-float(j == truth))**2 for j,p in enumerate(row['probabilities']))
    f1 = []
    for k in range(5):
        denom = sum(cm[k])+sum(row[k] for row in cm)
        f1.append(2*cm[k][k]/denom if denom else 0.)
    return dict(confusion=cm, macro_F1=sum(f1)/5, accuracy=sum(cm[i][i] for i in range(5))/len(rows),
        CE=ce/len(rows), Brier=brier/len(rows))


def plot(scores, endpoints):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    import numpy as np
    folder = DOC/'figures/q4-f1-nr2-full-20261116'; folder.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({'font.size': 10, 'savefig.dpi': 180})
    fig, axes = plt.subplots(1, 2, figsize=(10.8, 4.4), constrained_layout=True)
    for ax, name in zip(axes, ['JS', 'JP']):
        cm = np.asarray(scores['metrics'][name]['confusion'])
        ax.imshow(cm/cm.sum(1, keepdims=True), vmin=0, vmax=1, cmap='Blues')
        for i in range(5):
            for j in range(5): ax.text(j, i, str(cm[i,j]), ha='center', va='center', color='white' if cm[i,j]/cm[i].sum() > .55 else 'black')
        ax.set_xticks(range(5), SHORT, rotation=35, ha='right'); ax.set_yticks(range(5), SHORT)
        ax.set_xlabel('Predicted domain'); ax.set_ylabel('True domain')
        ax.set_title(f"{name}: macro-F1 {100*scores['metrics'][name]['macro_F1']:.2f}%")
    cm_path = folder/'confusion-JS-JP.png'; fig.savefig(cm_path); plt.close(fig)
    fig, axes = plt.subplots(1, 2, figsize=(11, 4), constrained_layout=True)
    vals = [100*scores['metrics'][m]['macro_F1'] for m in METHODS]
    axes[0].bar(METHODS, vals, color=['#aaaaaa']*4+['#dba04d','#5f9ed1','#28815c'])
    axes[0].set_ylabel('Macro-F1 (%)'); axes[0].set_ylim(0, 100); axes[0].set_title('Pooled 90 visits; five domains')
    for i,v in enumerate(vals): axes[0].text(i, v+1, f'{v:.2f}', ha='center', fontsize=9)
    x = np.arange(3)
    for shift, method in [(-.17,'JS'),(.17,'JP')]:
        axes[1].bar(x+shift, [100*scores['per_fold'][str(i)]['metrics'][method]['macro_F1'] for i in (2,3,4)], width=.34, label=method)
    axes[1].set_xticks(x, ['holdout repeat 2','holdout repeat 3','holdout repeat 4'])
    axes[1].set_ylim(0, 100); axes[1].set_ylabel('Macro-F1 (%)'); axes[1].legend()
    axes[1].set_title('Same URLs, different visits; one seed')
    perf_path = folder/'macro-F1-and-folds.png'; fig.savefig(perf_path); plt.close(fig)
    fig, axes = plt.subplots(1, 2, figsize=(11, 4), constrained_layout=True)
    for inner in (2,3,4):
        for method, style in [('JS','--'),('JP','-')]:
            curve = endpoints[f'{method}-i{inner}']['training_diagnostics']
            epochs = [r['epoch'] for r in curve]
            axes[0].plot(epochs, [r['metrics']['macro_F1'] for r in curve], style, label=f'{method}-i{inner}')
            axes[1].plot(epochs, [r['metrics']['confusion'][1][1]/sum(r['metrics']['confusion'][1]) for r in curve], style, label=f'{method}-i{inner}')
    axes[0].set_title('Training-post normal-eval F1'); axes[1].set_title('Training-post normal-eval MDN recall')
    for ax in axes: ax.set_xlabel('B epoch'); ax.set_ylim(0,1.05); ax.legend(fontsize=8, ncol=2)
    traj_path = folder/'training-normal-eval.png'; fig.savefig(traj_path); plt.close(fig)
    return [cm_path, perf_path, traj_path]


def main():
    execution = read(OUT/'closeout/execution-complete.json'); complete = checked(execution['complete'])
    assert execution['returncode'] == 0 and complete['passed'] and complete['status'] == 'complete'
    assert complete['physical_A_updates'] == 300 and complete['physical_B_updates'] == 1200
    p0 = checked(complete['p0']); resources = checked(p0['files']['resources'])
    book = checked(p0['files']['inventory']); roles = checked(p0['files']['roles'])
    byid = {v['session_id']:v for v in book['visits']}
    scope = next(v for v in book['scopes'] if v['id'] == 'S1-DOM-vless-1')
    source = checked(p0['files']['source_manifest'])
    source_count = 0
    for row in source['files']:
        for k in ['live','archived']: checked(row[k], False); source_count += 1
    roster = {r['live']['path'] for r in source['files'] if r['live']['path'].startswith('eval/proxytracer_ptt_q4_f1_nr2_full/')}
    assert roster == {p.relative_to(ROOT).as_posix() for p in (ROOT/'eval/proxytracer_ptt_q4_f1_nr2_full').glob('*.py')}
    original_stop = checked(p0['files']['original_stop']); assert original_stop['status'] == 'stopped'
    endpoints = {}; snapshot_hashes = 0
    for name, item in {**complete['A_assets'], **complete['models']}.items():
        v = checked(item); endpoints[name] = v; context = v['identity_context']; inner = str(context['inner_repeat'])
        assert v['production_complete'] and not context['engineering'] and context['step_limit'] is None
        assert context['pooling_policy'] == resources['numerical_policy'] and context['seed'] == 20261112
        assert context['train_ids'] == roles['roles'][inner]['expected_train_ids']
        assert v['validation_reads'] == v['outer_test_reads'] == 0 and v['fixed_buffer_proof']['passed']
        assert v['fixed_buffer_proof']['counters_exact'] and v['fixed_buffer_proof']['fixed_buffers_exact']
        assert context['source_sha256'] == source['source_sha256']
        assert context['learning_rate'] == (.0003 if context['phase']=='A' else .00015)
        assert context['weight_decay'] == .0001 and context['clip_norm'] == 5.
        assert len(v['step_audits']) == (100 if context['phase']=='A' else 200)
        for audit in v['step_audits']:
            assert audit['audit']['passed'] and audit['audit']['optimizer_steps'] == 1
            assert audit['audit']['pooling_policy'] == resources['numerical_policy']
        for member in v['snapshots'].values(): checked(member, False); snapshot_hashes += 1
        if context['phase'] == 'A': checked(v['asset'], False)
        elif context['arm'] == 'Full-P':
            assert context['initialization'] == complete['A_assets'][f'A-i{inner}']
            assert not v['initialization']['A_optimizer_inherited'] and not v['initialization']['class_heads_inherited']
        else: assert context['initialization'] is None
        receipt = read(OUT/'receipts'/f'{name}.json'); checked(receipt['request'])
        assert receipt['complete'] == item
    models = checked(complete['model_seal']); predseal = checked(complete['predictions_seal'])
    scores = checked(complete['score']); assert models['models'] == complete['models']
    events = read(OUT/'control/access-events.json'); lines = [json.loads(v) for v in (OUT/'journals/access.jsonl').read_text().splitlines()]
    assert events == [v['event'] for v in lines]
    flat = []; last = None
    def flatten(v):
        flat.append(v)
        for s in v.get('operations', []): flatten(s)
    for number, row in enumerate(lines, 1):
        assert row['previous'] == last and row['event']['sequence'] == number and row['sha256'] == digest(row['event'])
        last = row['sha256']; flatten(row['event'])
    byop = {r['operation']:r for r in flat}
    model_time = byop['all_models_sealed']['activity_seconds']
    pred_time = byop['all_predictions_sealed']['activity_seconds']
    score_time = byop['NR2_unified_validation_label_scoring_authorized']['activity_seconds']
    accesses = [r for r in flat if 'session_id' in r and 'split' in r]
    validation = []; access_counts = Counter()
    for a in accesses:
        role = roles['roles'][str(a['inner_repeat'])]; access_counts[(a['phase'],a['side'],a['split'])] += 1
        if a['split'] == 'train': assert a['session_id'] in role['expected_train_ids']
        else:
            assert a['split'] == 'validation' and a['side'] == 'post' and a['phase'] == 'B'
            assert a['session_id'] in role['validation_ids'] and a['activity_seconds'] > model_time
            validation.append(a)
        if a['side'] == 'pre': assert a['split'] == 'train' and a['phase'] == 'A' and a['arm'] == 'Full-P'
        if a['phase'] == 'B': assert a['side'] == 'post'
        assert a.get('outer_test_reads',0) == 0 and a['session_id'] not in scope['test']
    assert model_time < min(a['activity_seconds'] for a in validation) < pred_time < score_time
    assert len({a['session_id'] for a in validation}) == 90 and not list((OUT/'stops').glob('*.json'))
    grouped = {method:[] for method in METHODS}
    for inner in (2,3,4):
        for method in ('JS','JP'):
            block = checked(complete['predictions'][f'{method}-i{inner}'])
            assert len(block['rows']) == 30 and block['labels_read'] is False
            grouped[method] += block['rows']
        for tag, old, kind in [('ES','FS','ema'),('EP','FP','ema'),('HS','FS','fixed'),('HP','FP','fixed')]:
            grouped[tag] += checked(roles['reference_OOF'][f'{old}-i{inner}'][kind])['rows']
        grouped['LR'] += checked(roles['roles'][str(inner)]['linear_reference'])['validation_rows']
    replay_error = 0.
    for method, rows in grouped.items():
        m = metrics(rows, scores['classes'], byid); expected = scores['metrics'][method]
        assert m['confusion'] == expected['confusion']
        for key in ['macro_F1','accuracy','CE','Brier']:
            error = abs(m[key]-expected[key]); assert error < 1e-10; replay_error = max(replay_error, error)
    audit = put(OUT/'closeout/results-audit.json', dict(passed=True, completed_production_endpoints=9,
        physical_A_updates=300, physical_B_updates=1200, source_files=len(source['files']),
        live_archive_hashes_checked=source_count, snapshots_hashed_without_loading=snapshot_hashes,
        source_roster_exact=True, original_stop_preserved=True, original_stop=p0['files']['original_stop'],
        journal_roots=len(events), expanded_events=len(flat), access_rows=len(accesses),
        model_seal_activity=model_time, first_validation_activity=min(a['activity_seconds'] for a in validation),
        prediction_seal_activity=pred_time, label_scoring_activity=score_time,
        validation_physical_visits=90, validation_unique_contents=30,
        original_score_replay_max_abs=replay_error, model_loads=0, tensor_loads=0,
        training_or_inference_calls=0, outer_test_reads=0, validation_pre_reads=0,
        execution_activity_seconds=execution['activity_seconds'],
        access_counts=[dict(phase=k[0], side=k[1], split=k[2], count=n) for k,n in sorted(access_counts.items())],
        complete=execution['complete'], score=complete['score']))
    worst = {}; train_curves = {}; training_rows = []
    for method in ('JS','JP'):
        values = []
        for row in grouped[method]:
            meta = byid[row['session_id']]; true = scores['classes'].index(meta['domain']); z = row['logits']; maximum = max(z)
            ce = maximum + math.log(sum(math.exp(v-maximum) for v in z))-z[true]
            values.append(dict(session_id=row['session_id'], content=meta['content_id'], domain=meta['domain'],
                repetition=meta['repetition'], CE=ce, target_probability=row['probabilities'][true],
                prediction=scores['classes'][max(range(5), key=z.__getitem__)], confidence=max(row['probabilities'])))
        values.sort(key=lambda r:-r['CE']); total = sum(r['CE'] for r in values)
        worst[method] = dict(top=values[:5], all=values, top2_share=sum(v['CE'] for v in values[:2])/total,
            descriptive_CE_other88=sum(v['CE'] for v in values[2:])/88)
    for name, ep in endpoints.items():
        if name.startswith('A-'): continue
        curves = []
        for row in ep['training_diagnostics']:
            m = row['metrics']; cm = m['confusion']
            curves.append(dict(epoch=row['epoch'], F1=m['macro_F1'], CE=m['CE'], accuracy=m['accuracy'],
                MDN_recall=cm[1][1]/sum(cm[1]), MDN_predictions=sum(r[1] for r in cm)))
        train_curves[name] = curves; last = curves[-1]
        training_rows.append([name, percent(last['F1']), f"{last['CE']:.6f}", f"{last['MDN_recall']*10:.0f}/10",
            f"{ep['seconds']/60:.2f}"])
    derived = put(OUT/'analysis/frozen-prediction-diagnostics.json', dict(passed=True,
        exploration_only=True, model_selection=False, training_or_inference_calls=0,
        high_CE=worst, training_normal_eval=train_curves,
        note='Top2 exclusion is descriptive only; official all-90 metrics are unchanged'))
    figures = plot(scores, endpoints)
    aggregate = table(['方法','宏F1','Accuracy','正确数／90','CE↓','Brier↓'], [[f'{m}：{NAMES[m]}',
        percent(scores['metrics'][m]['macro_F1']), percent(scores['metrics'][m]['accuracy']),
        round(scores['metrics'][m]['accuracy']*90), f"{scores['metrics'][m]['CE']:.6f}",
        f"{scores['metrics'][m]['Brier']:.6f}"] for m in METHODS])
    comparisons = table(['比较','Δ宏F1（pp）','修复','新增错误','ΔCE','ΔBrier'], [[key,
        pp(v['delta']['macro_F1']),v['repaired'],v['new_errors'],f"{v['delta']['CE']:+.6f}",
        f"{v['delta']['Brier']:+.6f}"] for key,v in scores['comparisons'].items()])
    folds = table(['留出重复','J-S宏F1','J-P宏F1','差（pp）','J-S CE','J-P CE','修复／新增'], [[i,
        percent(scores['per_fold'][str(i)]['metrics']['JS']['macro_F1']),percent(scores['per_fold'][str(i)]['metrics']['JP']['macro_F1']),
        pp(scores['per_fold'][str(i)]['comparisons']['JP-JS']['delta']['macro_F1']),
        f"{scores['per_fold'][str(i)]['metrics']['JS']['CE']:.6f}",f"{scores['per_fold'][str(i)]['metrics']['JP']['CE']:.6f}",
        f"{scores['per_fold'][str(i)]['comparisons']['JP-JS']['repaired']}／{scores['per_fold'][str(i)]['comparisons']['JP-JS']['new_errors']}"] for i in (2,3,4)])
    pc = table(['类别','支持','J-S precision','J-S recall','J-S F1','J-P precision','J-P recall','J-P F1'], [[SHORT[i],a['support'],
        percent(a['precision']),percent(a['recall']),percent(a['F1']),percent(b['precision']),percent(b['recall']),percent(b['F1'])]
        for i,(a,b) in enumerate(zip(scores['metrics']['JS']['per_class'],scores['metrics']['JP']['per_class']))])
    flip_rows=[]
    for v in scores['comparisons']['JP-JS']['flips']:
        if v['changed']: flip_rows.append([v['repetition'],v['content_id'],v['truth'],v['reference_prediction'],v['candidate_prediction'],'修复' if v['repaired'] else '其他'])
    flips = table(['重复','URL／内容','真类','J-S','J-P','类型'], flip_rows)
    timing = table(['端点','训练总分钟','平均更新秒','首loss','终loss'], [[name,f"{v['train_seconds']/60:.3f}",
        f"{statistics.mean(v['step_seconds']):.3f}",f"{v['step_audits'][0]['loss']:.6f}",f"{v['step_audits'][-1]['loss']:.6f}"]
        for name,v in endpoints.items()])
    end = datetime.fromisoformat(resources['start'])+timedelta(seconds=execution['activity_seconds']-resources['inherited_activity_seconds'])
    a_minutes=sum(v['seconds'] for n,v in endpoints.items() if n.startswith('A-'))/60
    b_minutes=sum(v['seconds'] for n,v in endpoints.items() if not n.startswith('A-'))/60
    report=f'''# Q4-F1-NR2：PTT＋行为统计融合的完整源内实验报告

日期：2026-11-16。正式执行已完成，独立来源／权限／评分核验通过。本文只分析封存结果，未重训、未重新推理、未改动旧成绩。

## 1. 主要结果

**融合配对模型J-P的五域名宏F1为85.6323%，融合纯post模型J-S为81.3300%，相差+4.3023个百分点。**J-P在90次验证访问中判对79次，J-S判对76次；新增正确来自3个不同URL，没有新增错误。

J-P同时超过固定BN字段配对H-P（66.3789%）、原EMA字段配对E-P（69.0445%）及历史STAT178-LR（79.8103%）。纯post融合本身也显著改变了能力水平：J-S相对固定BN字段post H-S提高22.5571个百分点。这里“提高”是已观测点差，本轮未登记显著性检验。

这组结果说明此前的基础性能偏弱并非仅靠配对预训练就能解决；让模型完整获得访问级行为证据后，纯post与配对两条路线都明显改善。在同一新融合架构上，当前配对A100程序进一步提供了源内分类增量。

![七方法与逐折宏F1]({figures[1].as_posix()})

## 2. 实验问题与队列

本轮检验两个层次：①固定BN条件下，在PTT字段表示之外加入方向、时间、总量等访问行为统计，能否提升基础分类能力；②在同一融合架构上增加真实pre/post配对A100，能否进一步超过仅post监督B100。

| 项目 | 实际范围 |
|---|---|
| 数据 | Extend既有队列，固定`S1-DOM-vless-1` |
| 协议部署 | VLESS，单部署 |
| 分类单位 | 完整父访问；连接及选中的包在访问内汇聚 |
| 标签 | Bing、MDN、GitHub、Wikipedia、YouTube五个domain |
| 内容 | 30个URL；前四域各5个，YouTube 10个 |
| 本轮源内访问 | 30 URL×重复2／3／4＝90次物理访问 |
| 每个内折 | 两个重复共60次训练，一个重复共30次验证 |
| 完整三折 | i2、i3、i4分别留出；每次访问恰好作为验证一次 |
| 合并验证支持 | Bing／MDN／GitHub／Wikipedia各15，YouTube 30 |
| 未读取部分 | 外层重复1的30次访问、验证pre、实际H及目标U训练数值 |

**这是已见URL的独立重复访问留出，标签是domain。**每折训练中包含同一URL的其他重复，所以85.63%不属于“未知URL归属domain”、未见内容或未见协议成绩。三折模型共享该30 URL队列，不能把六模型、逻辑预测行或重复访问视为独立新增内容。

访问ID在各折训练／验证间无交集，所有输入按父访问授权。完整物理连接跨不同捕获窗口的全局排他性不由此次访问ID检查替代；本轮没有新增这一层独立审计。

## 3. 方法与公平比较

| 缩写 | 输入／架构 | 训练 | 来源身份 |
|---|---|---|---|
| E-S | 原EMA BN、字段PTT128 | 仅post B100 | 原已封存参考 |
| E-P | 同上 | pre/post A100＋post B100 | 原已封存参考 |
| H-S | 固定BN、字段PTT128 | 仅post B100 | BN1-P3封存参考 |
| H-P | 同上 | pre/post A100＋post B100 | BN1-P3封存参考 |
| LR | 完整STAT178 | 训练post线性分类器 | 历史L3／lambda=0.01选定OOF，含既有选择预算 |
| J-S | 固定BN、PTT128＋STAT178融合192、直接统计路径 | 仅post B100 | 本轮3份新正式模型 |
| J-P | 与J-S相同 | 融合pre/post A100＋post B100 | 本轮3A＋3B新正式模型 |

J-P与J-S使用相同B阶段配方、标签、类质量、输入定义及模型容量，J-P额外使用A100双侧关联训练。它们并不具有相同总训练算力／观测权限；本轮没有同算力post-only SSL、BothSSL或Group控制。因此J-P−J-S衡量当前配对预训练程序的整体增量，不能单独证明精确实例身份相对粗对应的独立贡献。

旧header与新融合的差异还包括统计分支、直接路径、融合头及配套执行方式，不能把十几个百分点的增益唯一归因于FP64汇聚、BN修复或配对。

## 4. 当前模型结构

```mermaid
flowchart LR
  P[同侧选中TCP与UDP包] --> E[29字段／五专家PTT编码]
  E --> H[连接内包均值、访问内连接等权：128维]
  T[同侧完整W事件] --> S[训练post拟合尺度：STAT178]
  S --> C[Linear 178→64＋LeakyReLU]
  H --> F[拼接192维]
  C --> F
  F --> M[LayerNorm192→Linear256→LeakyReLU→Dropout0.3→Linear5]
  S --> D[Linear178→5，无bias]
  M --> Z[相加为五类logits]
  D --> Z
```

用公式表示：

\\[
h=\\operatorname{{Pool}}(E_{{PTT}}(P)),\\quad
u=\\operatorname{{LeakyReLU}}(W_s s+b_s),\\quad
z=\\operatorname{{MLP}}([h;u])+W_d s.
\\]

`s`是178维同侧访问统计；其行为证据来自完整访问W事件，不受字段支路512基础包预算的相同截断。方向、时间与总量由统计支路进入访问表示与分类，不复制到逐包专家，也不为UDP伪造TCP/TLS字段。UDP自然进入原IP专家。

模型输入不包含IP地址、端口、SNI、URL文本、domain字符串或父访问ID。domain只用于B标签，URL身份用于A负例资格判断及离线统计。原IP/TCP/TLS数值字段和自然presence仍是输入的一部分。

## 5. 上下游训练、冻结与推理流程

### 5.1 同折预处理

字段codec、词表和数值尺度仅来自该折训练post；统计支路也只使用原训练post拟合的178维尺度。108维采用log1p、70维恒等，原常数维及0.001尺度floor政策保持。pre使用相同post坐标，不另拟pre尺度。固定BN人口矩来自该折训练post，A、B及推理均使用相同统计。

### 5.2 J-P的A100

每epoch包含全部60个训练访问，生成`pre/post/pre/post`四view，仅按原规则mask已观测包字段，概率0.15；同侧STAT178不做新mask。正例为同次访问的pre/post融合表示，负例来自其他URL，同URL不同重复不作负例。

融合192经过训练期`192→128→64` projector及`64→128→64`残差query模块，使用温度0.2、原双向单正例对比损失；两组view损失平均，URL质量保持，不额外按包／连接数除法。A不使用domain分类CE，但会使用URL元数据排除同内容负例。

**A更新PTT编码器、统计编码器、BN affine和训练期transport；冻结两个分类输出路径。**固定BN运行矩及counter不更新。每折100次优化器更新，新A资产只初始化本折J-P。

### 5.3 J-S／J-P的B100

J-S从随机初始化融合编码器开始；J-P载入本折完整A训练的PTT＋统计编码器，重新初始化融合分类头与直接统计权重，不继承A优化器。两者仅用post及五类标签，100epoch、每epoch两批30访问，合计200更新。

**B不冻结已预训练的编码器或统计支路。**PTT、stat encoder、融合头、direct-stat权重共同适配；只有BN运行人口统计保持固定，affine仍可训练。此处不是冻结G／冻结主路读出，也不包含旧GAN、MoE漂移核或傅里叶生成材料。

### 5.4 测试接口

全部九训练端点合格并封存后，对六个B100模型分别读取其30个验证post；恢复保存的codec／统计尺度、FixedBN实现和模型权重，正常`eval()`、无梯度。最终只需post字段＋同侧统计，训练期transport不进入推理。

所有六份无标签预测封存后再统一计算domain指标。B100是唯一正式终态，每10epoch的训练post正常eval轨迹不参与模型／epoch回选。

## 6. 数值、工程与执行配置

| 项目 | 固定值 |
|---|---|
| seed与配方 | 20261112、Conservative-rate |
| 优化器 | AdamW，weight decay1e-4，clip5 |
| 学习率 | A 0.0003；B 0.00015 |
| dropout／基础包预算／包微批 | 0.3／512／2048 |
| 主数值路径 | CUDA FP32参数、输入、损失、优化器状态 |
| NR2局部政策 | 原FP32包权重与乘积；parent分段及跨微批FP64求和；最后一次cast FP32；VJP仍FP32 |
| 环境 | Pytorch312；Torch2.5.1／CUDA12.4；RTX4060Ti；依赖未更换 |
| 原验收门 | loss1e-5，参数／梯度／logits等atol=rtol=1e-4，RNG和固定buffer按原精确要求 |
| 完整生产工作 | 3A100＝300更新；6B100＝1200更新 |

原Q4-F1停止及NR1证据保留。NR2先导25次工程更新全部独立于正式矩阵，不把三步工程资产当作正式A／B复用。所有新模型绑定`typed_q4_f1_nr2`及新pooling policy。局部汇聚修订保证登记工程范围可验收，不被解释成整个网络已逐位确定。

## 7. 最终合并结果

合并90次访问的完整混淆矩阵后计算宏F1，**不是三折宏F1简单平均**。

{aggregate}

其中J-P的三折宏F1简单平均为84.8514%，与合并口径85.6323%不同；主表统一使用后者。

{comparisons}

J-P比同架构J-S的F1、Accuracy、CE、Brier均改善。对比旧header参考时则是F1／Brier改善而CE较高，不能把所有概率指标都描述为同步提升。历史LR经既有选参，和当前固定配方神经模型不是相同搜索预算的参照。

## 8. 逐折、逐类与混淆

{folds}

J-P在i2提高10.1074pp，在i3提高4pp，在i4宏F1相同，不能说每折都有F1提升。逐折CE与Brier均较J-S改善。三个留出重复的差异很大，说明重复访问条件的泛化仍有变异。

{pc}

J-P相对J-S，MDN的F1提高3.9216pp，Wikipedia提高12.2507pp，GitHub提高5.3393pp。GitHub召回仍为12/15，F1提高来自少接收Wikipedia的误投；Bing和YouTube保持相同结果。

J-S混淆矩阵（行是真类，列为预测）：

{cm_table(scores['metrics']['JS']['confusion'])}

J-P混淆矩阵：

{cm_table(scores['metrics']['JP']['confusion'])}

![融合纯post与融合配对混淆矩阵]({figures[0].as_posix()})

J-P剩余11个错误中，7个错投MDN：Bing1、GitHub3、Wikipedia3；MDN自身另有3个错分，Wikipedia另1个错投GitHub。YouTube在当前30次验证上全部正确，但这不是未知视频／未知域的泛化证据。

## 9. 配对额外修复发生在哪里

{flips}

只有这3个访问改变argmax，全部由错变对，没有原本正确变错；对应3个不同URL。i4两者所有访问的argmax相同，仅概率不同。这是有实际分类结果的源内增量，但不是大样本、跨seed、跨部署稳定性证明。

## 10. 训练轨迹：MDN边界是否还会消失

{table(['模型','训练post终态宏F1','训练CE','训练MDN召回','端点总分钟'],training_rows)}

所有六个模型B100时MDN正常eval召回均10/10。i2的J-S在epoch60、J-P在epoch50达到MDN10/10，此后保持；i3两者从epoch60起保持10/10；i4的J-S从epoch50、J-P从epoch60起保持10/10。训练MDN边界没有在终态消失。

![正常eval的训练轨迹]({figures[2].as_posix()})

A目标也正常下降：i2从3.949659降至0.858720，i3从3.919594降至0.807867，i4从4.004820降至0.838346。目标下降本身不替代下游评价；本轮下游增量来自实际封存的B100验证预测。

训练接近100%而留出F1仍为68%—96%的跨度，表明剩余问题已从训练／推理时MDN整类消失，转向访问泛化、类别竞争及极端置信。现有轨迹不能唯一判定是哪个输入坐标或分支造成，不能据此直接删direct-stat或重新挑epoch。

## 11. 为什么F1较高而CE仍偏高

第4次访问中的同两条错误主导两模型的CE：

{table(['J-P内容','真类→预测','单访问CE','真类概率','预测置信度'],[[v['content'],f"{v['domain']}→{v['prediction']}",f"{v['CE']:.6f}",f"{v['target_probability']:.3e}",percent(v['confidence'])] for v in worst['JP']['top'][:2]])}

这两条占J-P全部90访问CE总和的{100*worst['JP']['top2_share']:.2f}%，占i4 CE的约88.03%；J-S同两条占{100*worst['JS']['top2_share']:.2f}%。对错计数只把每条算作一个错误，Brier的惩罚有界，而CE会强烈惩罚把真类概率压得极低的错误，因此它们出现不同变化。

仅作冻结敏感性描述，其余88条J-P平均CE={worst['JP']['descriptive_CE_other88']:.6f}，J-S={worst['JS']['descriptive_CE_other88']:.6f}。**主结果保留全部90条，不删点、不裁概率、不重新校准。**尚不能由这两条结果定位为统计支路、特征异常或温度单独造成；本轮没有进行新的分支归因实验。

## 12. 完整性、权限与时间

- 3份完整A及6份完整B生产资格通过，固定BN的17个独立对象／102个alias路径buffer和counter保持。
- 全部{len(source['files'])}份live／archive源码逐份核验；99份轨迹／B快照及3份A资产仅hash，没有加载模型张量。原停止SHA保持。
- {len(events)}条根事件hash链与{len(flat)}条展开记录通过；pre仅A训练，B全post，验证全post，无外层读取。
- 所有模型封存活动时间{model_time:.3f}秒，首次验证读取{min(a['activity_seconds'] for a in validation):.3f}秒；全部预测封存{pred_time:.3f}秒，统一标签评分{score_time:.3f}秒，顺序正确。
- 九端点→模型封存→六预测→预测封存→评分共18个调度检查点。独立保存预测重算七方法CM／F1／CE／Brier与正式分数最大差{replay_error:.3g}，原score文件不修改。

{timing}

三A端点合计约{a_minutes:.2f}分钟，六B端点合计约{b_minutes:.2f}分钟。正式阶段新增活动{(execution['activity_seconds']-resources['inherited_activity_seconds'])/60:.2f}分钟（含恢复准备、认证、调度、训练、推理和评分），加先导后累计{execution['activity_seconds']/3600:.3f}小时，即约2小时50分46秒；低于4小时预计门和5小时硬限。完成时刻约北京时间{(end+timedelta(hours=8)).strftime('%Y-%m-%d %H:%M:%S')}。

整卡2秒采样平均利用率{execution['gpu']['mean_percent']:.2f}%，峰值{execution['gpu']['peak_percent']:.0f}%，峰值显存{execution['gpu']['peak_memory_MiB']:.0f} MiB。平均值覆盖CPU准备、封存与串行间隙，不等于纯kernel利用率。固定算法完整完成，无预算停止，不因未占满显存判定训练未执行。

## 13. 对当前研究方向的判断

**基础模型能力已有实质改善。**H-S→J-S的22.56pp、H-P→J-P的19.25pp说明，仅依靠受限字段包摘要的旧PTT不够；当前融合表示和配套训练程序更合适。该证据不是对某一统计量或直接路径的唯一归因，因为本轮未拆开这些结构变化。

**配对程序在相同新基座上有正向点增量。**J-P−J-S=4.30pp且无新增错误，CE/Brier也更好，不能再把本轮归类为“配对没有业务用途”。但多A100训练、双侧数据和精确配对没有被本轮单独拆开，没有Group或同算力post-SSL控制，尚不能把增量全部写成精确身份贡献，更不能推广为代理场景配对必然更好。

**这不是旧漂移生成核的成功验证。**本轮直接对PTT／统计融合表示做双侧对比预训练，再用post分类微调，没有用CC1生成器、MoE、傅里叶核或动态q制造训练视图。它支持关联表征路线当前的源内结果，不补写生成式漂移模型的未完成结论。

**下一步适合冻结当前基座，转向独立范围确认。**按照原计划另立外层重复1合同，固定端点、模型与比较；若要检验未知URL属于哪个domain，则另做全局URL留出，不能复用本轮“同URL其他重复训练”的划分充当新任务。若要强化“精确配对必要”，再在相同融合结构上安排同算力post-only SSL和Group控制，不以新一轮宽度／步数搜索替代。

概率校准可作为后续独立项，必须从合法训练内划分拟合，不能用当前验证错误调温度再把重评分称为独立提升。本报告不自动启动上述任何新训练、外层读取或校准。

## 14. 产物与复核入口

- 完整根封存：`{execution['complete']['path']}`，SHA256 `{execution['complete']['sha256']}`。
- 正式统一结果：`{complete['score']['path']}`，SHA256 `{complete['score']['sha256']}`。
- 独立核验：`{audit['path']}`；冻结诊断：`{derived['path']}`。
- 运行源码：`eval/proxytracer_ptt_q4_f1_nr2_full/`；本报告与图生成代码：`eval/report_ptt_q4_f1_nr2_full_20261116.py`。
- 恢复合同：`plan/ProxyTracer-PTT-Q4-F1-NR2-full-recovery-contract-20261116.md`。
- 模型、预测、请求／收据、18份调度检查点、完整逐访问翻转、99份轨迹／B快照、CUDA采样均已保留在本轮目录。

## 附录A：全部七方法混淆矩阵

'''
    for method in METHODS:
        report += f"### {method}：{NAMES[method]}\n\n{cm_table(scores['metrics'][method]['confusion'])}\n"
    report += '## 附录B：全部方法逐折指标\n\n'
    report += table(['留出重复','方法','宏F1','Accuracy','CE','Brier'], [[i,m,percent(v['macro_F1']),percent(v['accuracy']),f"{v['CE']:.6f}",f"{v['Brier']:.6f}"] for i in (2,3,4) for m in METHODS for v in [scores['per_fold'][str(i)]['metrics'][m]]])
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    with REPORT.open('x', encoding='utf-8', newline='\n') as f: f.write(report)
    analysis_seconds = (datetime.now(timezone.utc)-datetime.fromisoformat(ANALYSIS_START)).total_seconds()
    final = put(OUT/'closeout/results-complete.json', dict(passed=True, status='complete', coordinator=execution['complete'],
        execution=ref(OUT/'closeout/execution-complete.json'), audit=audit, report=ref(REPORT), diagnostics=derived,
        figures=[ref(p) for p in figures], report_builder=ref(Path(__file__).resolve()),
        activity_seconds=execution['activity_seconds']+analysis_seconds,
        execution_activity_seconds=execution['activity_seconds'], analysis_activity_seconds=analysis_seconds,
        physical_A_updates=300, physical_B_updates=1200, source_only=True, outer_test_reads=0,
        training_or_inference_rerun=False, original_results_and_stops_preserved=True))
    print(json.dumps(dict(passed=True, report=ref(REPORT), closeout=final, metrics=scores['metrics']['JP']['macro_F1']), ensure_ascii=False))


if __name__ == '__main__': main()
