"""Read-only BN1-P3 result expansion. No Torch, raw inputs, fitting or inference.

The original run and its report stay immutable. This program only authenticates
saved JSON/checkpoint bytes and renders descriptive tables/figures from them.
"""
from pathlib import Path
from collections import Counter
from datetime import datetime, timezone, timedelta
import hashlib
import json
import statistics

ROOT = Path(__file__).resolve().parents[1]
RUN = ROOT / 'outputs/proxytracer-ptt-full/bn1/p3/run-01'
OUT = ROOT / 'outputs/proxytracer-ptt-full/bn1/p3/analysis-20261116'
DOC = ROOT / 'docs/proxytracer-ptt-full/BN1-P3-detailed-results-analysis-20261116.md'
FIG = DOC.parent / 'BN1-P3-assets-20261116'
NAMES = {'ES': '原EMA纯post', 'EP': '原EMA配对', 'FS': '固定统计纯post', 'FP': '固定统计配对'}
SHORT = ['Bing', 'MDN', 'GitHub', 'Wikipedia', 'YouTube']
verified = {}


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def ref(path):
    path = Path(path)
    return {'path': path.relative_to(ROOT).as_posix(), 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}


def checked(reference):
    assert set(reference) == {'path', 'sha256'}
    path = ROOT / reference['path']
    assert path.resolve().is_relative_to(ROOT.resolve())
    key = (reference['path'], reference['sha256'])
    if key not in verified:
        assert ref(path) == reference, reference['path']
        verified[key] = True
    return read(path) if path.suffix == '.json' else None


def put(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False) + '\n').encode()
    if path.exists():
        assert path.read_bytes() == raw, 'do not overwrite different analysis artifacts'
    else:
        path.write_bytes(raw)
    return ref(path)


def table(headers, rows):
    return '\n'.join(['| ' + ' | '.join(headers) + ' |', '| ' + ' | '.join(['---'] * len(headers)) + ' |'] +
                     ['| ' + ' | '.join(map(str, row)) + ' |' for row in rows])


def pct(x):
    return f'{100*x:.4f}%'


def pp(x):
    return f'{100*x:+.4f}'


def main():
    final = read(RUN / 'closeout/results-complete.json')
    original_report = checked(final['report'])
    assert original_report is None
    complete = checked(final['coordinator'])
    audit = checked(final['audit'])
    execution = read(RUN / 'closeout/execution-complete.json')
    report_process = read(RUN / 'closeout/report-process.json')
    assert final['passed'] and complete['passed'] and audit['passed']
    assert complete['status'] == execution['status'] == 'complete'
    assert execution['returncode'] == report_process['returncode'] == 0
    assert not list((RUN / 'stops').glob('*.json'))
    scores = checked(complete['score'])
    model_seal = checked(complete['model_seal'])
    pred_seal = checked(complete['predictions_seal'])
    assert scores['passed'] and scores['actual_outer_test_evaluated'] is False
    assert complete['outer_test_reads'] == scores['outer_test_numeric_reads'] == 0
    assert scores['physical_validation_visits'] == 90 and scores['distinct_contents'] == 30
    assert scores['logical_predictions'] == 360 and len(model_seal['models']) == len(pred_seal['predictions']) == 6
    methods = scores['methods']
    classes = scores['classes']
    p0 = read(RUN / 'p0/complete.json')
    inventory = checked(p0['files']['inventory'])
    byid = {r['session_id']: r for r in inventory['visits']}
    assets = {key: checked(value) for key, value in complete['A_assets'].items()}
    models = {key: checked(value) for key, value in model_seal['models'].items()}
    endpoints = {**assets, **models}
    assert sum(v['physical_A_updates'] for v in assets.values()) == 300
    assert sum(v['physical_B_updates'] for v in models.values()) == 1200
    source_sha = set()
    for value in endpoints.values():
        assert value['production_complete'] and value['fixed_buffer_proof']['passed']
        assert value['fixed_buffer_proof']['counters_exact'] and value['affine_change']['changed_fields'] == 17
        assert value['validation_reads'] == value['outer_test_reads'] == 0
        source = checked(value['source_manifest'])
        source_sha.add(source['source_sha256'])
        for row in source['files']:
            checked(row['live']); checked(row['archived'])
        for snap in value['snapshots'].values():
            checked(snap)
        if 'asset' in value:
            checked(value['asset'])
    assert len(source_sha) == 1
    predictions = {key: checked(value) for key, value in pred_seal['predictions'].items()}
    for reference in scores['baseline_refs'].values():
        checked(reference)
    split_audit = {}
    for key, value in models.items():
        train = set(value['identity_context']['train_ids'])
        val = {row['session_id'] for row in predictions[key]['rows']}
        tc = {byid[sid]['content_id'] for sid in train}
        vc = {byid[sid]['content_id'] for sid in val}
        assert len(train) == 60 and len(val) == 30 and not train & val
        assert len(tc) == len(vc) == len(tc & vc) == 30
        split_audit[key] = {'train_visits': 60, 'validation_visits': 30, 'shared_visits': 0,
                            'shared_URL_contents': 30}
    for inner in (2, 3, 4):
        assert models[f'FP-i{inner}']['statistics'] == models[f'FS-i{inner}']['statistics']
        assert models[f'FP-i{inner}']['statistics'] == assets[f'A-i{inner}']['statistics']

    # Reconcile saved matrices/counts, not a new prediction/scoring pass.
    for m in methods.values():
        cm = m['confusion']
        assert [sum(row) for row in cm] == [15, 15, 15, 15, 30]
        assert abs(sum(cm[k][k] for k in range(5))/90 - m['accuracy']) < 1e-12
    overall_rows = [[key + ' ' + NAMES[key], pct(methods[key]['macro_F1']),
                     f"{sum(methods[key]['confusion'][k][k] for k in range(5))}/90",
                     pct(methods[key]['accuracy']), f"{methods[key]['CE']:.6f}", f"{methods[key]['Brier']:.6f}"]
                    for key in ('ES', 'EP', 'FS', 'FP')]
    comparisons = [[key, pp(value['delta']['macro_F1']), value['repaired'], value['new_errors'],
                    f"{value['delta']['CE']:+.6f}", f"{value['delta']['Brier']:+.6f}"]
                   for key, value in scores['comparisons'].items()]
    fold_rows, pair_fold = [], []
    for inner in (2, 3, 4):
        ss, ps = scores['per_fold'][f'FS-i{inner}'], scores['per_fold'][f'FP-i{inner}']
        es, fs = ss['metrics']['old_eval'], ss['metrics']['fixed_eval']
        ep, fp = ps['metrics']['old_eval'], ps['metrics']['fixed_eval']
        fold_rows.append([f'i{inner}', *[pct(m['macro_F1']) for m in (es, fs, ep, fp)],
                          pp(fs['macro_F1']-es['macro_F1']), pp(fp['macro_F1']-ep['macro_F1'])])
        pair_fold.append([f'i{inner}', pp(ep['macro_F1']-es['macro_F1']),
                          pp(fp['macro_F1']-fs['macro_F1'])])
    class_rows = []
    for j, label in enumerate(classes):
        class_rows.append([label, sum(methods['ES']['confusion'][j]),
                           *[f"{pct(methods[key]['per_class'][j]['F1'])}；{methods[key]['confusion'][j][j]}正确"
                             for key in ('ES', 'EP', 'FS', 'FP')]])
    mdn_rows = []
    for key in ('ES', 'EP', 'FS', 'FP'):
        cm = methods[key]['confusion']; tp = cm[1][1]; predicted = sum(row[1] for row in cm)
        mdn_rows.append([key, f'{tp}/15', pct(tp/15), predicted, pct(tp/predicted),
                         pct(methods[key]['per_class'][1]['F1']), cm[3][1]])
    flip_class_rows, flip_rows, flip_content_counts = [], [], {}
    for key, value in scores['comparisons'].items():
        changed = [r for r in value['flips'] if r['repaired'] or r['new_error']]
        flip_content_counts[key] = len({r['content_id'] for r in changed})
        for label in classes:
            local = [r for r in value['flips'] if r['truth'] == label]
            flip_class_rows.append([key, label, sum(r['repaired'] for r in local), sum(r['new_error'] for r in local)])
        if key == 'FP-EP':
            for row in changed:
                fold = byid[row['session_id']]['repetition']
                flip_rows.append([f'i{fold}', row['content_id'], row['truth'], row['old_prediction'],
                                  row['fixed_prediction'], '修复' if row['repaired'] else '新增错误'])
    train_rows, training_curves, cost_rows = [], {}, []
    for key, value in endpoints.items():
        loss = [row['loss'] for row in value['step_audits']]
        times = value['step_seconds']
        cost_rows.append([key, len(loss), f'{value["train_seconds"]:.2f}', f'{value["seconds"]:.2f}',
                          f'{statistics.mean(times):.3f}', f'{max(times):.3f}', f'{loss[0]:.6f} → {loss[-1]:.6f}'])
        if key.startswith('A-'):
            continue
        series = []
        validation = scores['per_fold'][key]['metrics']['fixed_eval']
        for point in value['training_diagnostics']:
            metric = point['metrics']; cm = metric['confusion']
            series.append({'epoch': point['epoch'], 'macro_F1': metric['macro_F1'], 'CE': metric['CE'],
                           'MDN_TP': cm[1][1], 'Wikipedia_TP': cm[3][3]})
        training_curves[key] = series
        last = value['training_diagnostics'][-1]['metrics']
        train_rows.append([key, pct(last['macro_F1']), pct(validation['macro_F1']),
                           f"{last['confusion'][1][1]}/10", f"{validation['confusion'][1][1]}/5",
                           f"{last['confusion'][3][3]}/10", f"{validation['confusion'][3][3]}/5"])
    first_a = read(RUN / 'control/child.json')['started']
    last_prediction = max((RUN / r['path']).stat().st_mtime if False else (ROOT / r['path']).stat().st_mtime
                          for r in pred_seal['predictions'].values())
    finish = datetime.fromtimestamp((RUN / 'closeout/report-process.json').stat().st_mtime,
                                     timezone(timedelta(hours=8))).isoformat(timespec='seconds')
    activity = final['activity_seconds']
    analysis = {
        'passed': True, 'experiment_complete': True, 'sealed_sources_unchanged': True,
        'original_results': ref(RUN/'closeout/results-complete.json'), 'score': complete['score'],
        'original_report': final['report'], 'independently_checked_files': len(verified),
        'shared_executed_source_hash': next(iter(source_sha)), 'role_splits': split_audit,
        'original_activity_seconds': activity, 'new_model_loads': 0, 'new_inference': 0, 'new_training': 0,
        'new_scoring_or_model_selection': False, 'outer_test_reads': 0,
        'training_curves_from_saved_diagnostics': training_curves,
        'changed_prediction_distinct_contents': flip_content_counts,
    }
    analysis_ref = put(OUT/'analysis.json', analysis)

    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    FIG.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(7.2, 4.1), layout='constrained')
    keys = ['ES', 'EP', 'FS', 'FP']
    bars = ax.bar(keys, [100*methods[k]['macro_F1'] for k in keys], color=['#8a8a8a', '#444444', '#86b8d7', '#246a9b'])
    ax.bar_label(bars, fmt='%.2f%%', padding=3)
    ax.set(ylim=(0, 80), ylabel='Five-class macro F1 (%)', title='BN1-P3: three inner validation folds (90 visits)')
    ax.spines[['top', 'right']].set_visible(False)
    fig.savefig(FIG/'overall-macro-f1.png', dpi=180); plt.close(fig)
    fig, axs = plt.subplots(2, 2, figsize=(9, 7.5), layout='constrained')
    for ax, key in zip(axs.flat, keys):
        cm = methods[key]['confusion']; ax.imshow(cm, cmap='Blues', vmin=0, vmax=30)
        for y in range(5):
            for x in range(5):
                ax.text(x, y, str(cm[y][x]), ha='center', va='center', color='white' if cm[y][x]>15 else 'black')
        ax.set(xticks=range(5), yticks=range(5), xticklabels=SHORT, yticklabels=SHORT,
               xlabel='Predicted', ylabel='True', title=f"{key}: macro F1 {100*methods[key]['macro_F1']:.2f}%")
        ax.tick_params(axis='x', rotation=30)
    fig.savefig(FIG/'confusion-matrices.png', dpi=180); plt.close(fig)
    fig, axs = plt.subplots(1, 2, figsize=(10, 4), layout='constrained')
    for key, series in training_curves.items():
        style = '-' if key.startswith('FP') else '--'
        axs[0].plot([p['epoch'] for p in series], [100*p['macro_F1'] for p in series], style, label=key)
        axs[1].plot([p['epoch'] for p in series], [p['MDN_TP']/10 for p in series], style, label=key)
    axs[0].set(xlabel='B epoch', ylabel='Training macro F1 (%)', title='Saved training-side eval; no model selection')
    axs[1].set(xlabel='B epoch', ylabel='Training MDN recall', ylim=(0, 1.05))
    axs[1].legend(fontsize=8, ncol=2)
    fig.savefig(FIG/'training-trajectories.png', dpi=180); plt.close(fig)

    sections = []
    def add(text):
        sections.append(text.strip())
    add('''# BN1-P3：固定统计配对与纯post模型的完整结果分析

报告日期：2026-11-16。实验已于2026-11-15夜间完成。本报告展开已封存结果；不重训、不重新推理、不重新评分，不改写原2026-11-15报告或任何历史结果。

## 1. 结论与执行状态

**BN1-P3完整结束，没有停止或预算中断。固定统计配对FP优于同政策纯post FS，但固定统计没有提高相应原EMA模型的总体分类F1。**

- FP宏F1 **66.3789%**，FS为 **58.7729%**，差 **+7.6060个百分点**。
- 原EMA配对EP仍是四组中宏F1最高者：**69.0445%**。FP相对EP下降 **2.6656个百分点**。
- 固定统计纯post FS相对原EMA纯post ES下降 **3.4864个百分点**。
- FP的CE和Brier为四组最低，但它的argmax分类正确数比EP少1个。概率评分与分类F1需要分别解释。
- MDN改善是真实的局部结果；Wikipedia、GitHub等类别的损失抵消了它。归一化状态影响边界，但不是当前基础性能不足的唯一解释。

新增3份A100资产、6份B100分类器；300次A更新、1200次B更新均完成。六模型、六预测、统一评分、执行退出及报告封存依次成功，返回码均为0。''')
    add(table(['完成项', '核验结果'], [
        ['A预训练', '3/3，i2／i3／i4，每份100次更新'],
        ['B分类训练', '6/6，FS与FP各三份，每份100 epoch、200次更新'],
        ['新验证预测／旧OOF复用', '6份／6份'],
        ['统计与模型选择', '统一描述性评分，无新选参或显著性宣称'],
        ['外层测试／validation-pre', '均未读取'],
        ['原停止记录及旧结果', '保留；本P3 run-01没有实验停止记录'],
    ]))
    add('''## 2. 本轮究竟在检验什么

前序Q4诊断中，旧模型在使用训练批BN与运行EMA统计时出现明显行为差异。BN1先导已证明，可以仅从训练post拟合总体矩，令数值字段BN在train／eval使用同一统计。

P0—P2只给旧权重替换统计，没有证明新政策重训的效果。P3进一步固定模型、损失、输入、划分和训练配方，从A预训练到B分类训练都应用同一角色的固定训练post统计，完成一次四格对照。

这里的“固定统计”只冻结BN的均值、方差及counter；不是冻结整个编码器，也不是固定gamma／beta。

| 统计政策 | 纯post监督 | 配对预训练后post监督 |
|---|---|---|
| 原微批BN训练、EMA推理 | ES：复用旧Q3 Conservative B100 | EP：复用旧Q3 A100／B100 |
| 当前训练post总体统计，train／eval一致 | FS：新B100 | FP：新A100＋B100 |

两种配对模型在推理时都只读取post。pre/post用于A阶段表示预训练；本轮没有显式物理流量生成器、固定G融合分支或GAN。''')
    add('''## 3. 数据、标签、划分与样本量

任务是**VLESS、DOM5的已知URL重复访问归属域名分类**，分类单位为父访问，不是单包、flow或PCAP文件。域名标签来自台账，不作为网络输入。

- 五个标签：Bing、MDN、GitHub、Wikipedia、YouTube。
- 每个内折60次训练访问、30次验证访问；重复2／3／4轮流留出，另外两次重复训练。
- 合并90次不同验证访问、30个URL／内容。支持数依次为15、15、15、15、30；YouTube含两种原业务的内容，因此支持数较多。
- 原外层重复1的30次访问保持关闭。此次没有产生新的外层测试成绩。
- 四方法共享90次物理验证访问；360条逻辑预测不是360个独立访问。

**每折训练和验证的session_id不重叠，但30个URL内容均在训练中有其他重复。**这是本任务预定的已知内容新访问评价，不能写成未知URL、内容外泛化或64URL分类性能。

父访问的两侧、内部连接及包整体随访问划分，不将同次访问拆入训练和验证。三折训练集彼此交叠属于交叉验证结构；各折独立训练，不跨折传递权重或统计。

Pair A仅可读取本折训练60访问的pre/post；FS及所有B阶段只读post。先封存全部6模型，再开放验证post；全部新预测封存后才统一评分。''')
    add('''## 4. 模型结构及归一化修改

```mermaid
flowchart LR
    P[post包字段与自然presence] --> E[共享字段嵌入与五协议树专家]
    E --> G[自然presence门控融合\n128维包表征]
    G --> C[连接内包等权平均]
    C --> V[访问内连接等权平均]
    V --> H[LayerNorm128 → Linear256\nReLU → Dropout0.3 → Linear5]
    H --> L[五域名logits]
```

模型是Q3 **header-only PTT-Full128访问级读出**，不是Q4的STAT178融合版本。原五专家、29字段、自然presence、TCP＋UDP输入合同保持。UDP按原合同进入可用IP专家，不伪造TCP/TLS字段。包先形成128维表示，再按“连接内包均值、访问内连接均值”汇聚，最终只在访问表征上执行分类头。

编码器内的字段图结构不等于流量时间序列。本轮没有新增有符号方向、IAT、绝对总量的独立访问分支；也没有测试补足这些证据后的模型效果。

17个独立数值字段BN由102条共享别名路径引用，包含34个affine标量和51个运行buffer。总体统计仅用当前折训练post中实际活动专家的真实BN输入，包括其缺失填0；FP32值以FP64 Chan累计均值和M2，方差采用M2/N。eps保持1e-5，无新增裁剪或方差下限。N<2采用原登记的均值0、方差1回退，本批真实统计没有触发。

A／B及eval均使用本折同一总体矩；统计不随SSL视图、微批或`model.train()`更新。gamma／beta继续训练。全部9份新端点的17字段affine都发生了更新，固定buffer与counter逐步及保存／加载验收均通过。因此没有把“训练没有执行”或“全部参数冻结”误作新政策结果。''')
    add('''## 5. 完整训练、测试流程与配置

| 项目 | 固定配置 |
|---|---|
| 模型 | Full128、五专家、访问级分类头 |
| 配方／seed | Conservative-rate／20261112 |
| A | 100 epoch，每epoch一个60访问更新，共100步 |
| B | 100 epoch，每epoch两批30访问，共200步 |
| 学习率 | A 0.0003；B 0.00015 |
| 优化器 | AdamW，weight_decay=1e-4 |
| Dropout／clip | 0.3／全局范数5 |
| 包处理 | 原512基础包预算；2048包微批；原two-pass数值政策 |
| CUDA／精度 | RTX4060Ti，CUDA12.4，Torch2.5.1；训练推理FP32，未启用新AMP政策 |
| A对比目标 | 原四view、mask0.15、temperature0.2、URL等权 |
| B目标 | 原五类等质量CE；总质量为1，无额外按包／连接／行数除法 |
| checkpoint | 预登记A100／B100，不按本轮验证结果回选 |

A：同次父访问pre/post为指定跨侧正例，原四view政策保持；不同URL提供负例，同URL其他重复不作为负例。共享编码器及128→128→64投影器、64→128→64残差预测器训练；分类头冻结。URL身份仅用于构造关系与损失掩码，不作为字段输入。

B：FP继承新A的非分类头权重；FS按原seed初始化。两者均按原规则重置分类头，骨干、BN affine、访问分类头共同训练，所有BN总体矩继续冻结。A的投影器／transport不进入最终post分类推理。

调度顺序为各内折A→FS-B→FP-B，全部训练完成后六模型总封存，再生成各折30访问的验证预测，全部预测封存后统一评分。没有边看i2验证成绩边改变i3／i4配方。

指标口径：宏F1对五类等权；Accuracy、CE、Brier按90访问平均。CE为真类负对数概率的均值；Brier为五类概率误差平方和的访问均值，不除以5。YouTube支持较多使访问平均CE与类等权训练CE口径不同。不能将这里的CE数字直接替代旧类别等权OOF选参CE。

合并宏F1由三折合并混淆矩阵计算，**不是三个折宏F1的算术平均**。''')
    add('## 6. 总体性能\n\n' + table(['模型', '五类宏F1', '正确访问', 'Accuracy', 'CE↓', 'Brier↓'], overall_rows) +
        '\n\n![四组总体宏F1](BN1-P3-assets-20261116/overall-macro-f1.png)')
    add('## 7. 预定比较、配对差距与概率评分\n\n' + table(
        ['比较（前者减后者）', '宏F1差pp', '修复错误', '新增错误', 'CE差', 'Brier差'], comparisons))
    add('''固定政策内FP相对FS，正确数58→65，修复14个、新增7个；五类F1均高于FS。这支持当前配方下完整配对预训练程序的用途。

但这不能转化为“固定BN提升了配对性能”：原EMA政策配对差距为+6.7853pp，固定政策为+7.6060pp，差上差仅+0.8208pp，而且FP和FS自身都比各自EMA对照下降。差距扩大有纯post下降更多的成分。

FP相对EP，CE从0.880367降至0.843717，Brier从0.417574降至0.413783，但正确数66→65、宏F1下降。原因不矛盾：CE／Brier对每个样本的整组概率连续评分，F1只取argmax及各类精确率／召回率；某些概率移动改善平均风险，同时其他访问跨过分类边界。这里可称“概率评分改善”，不能仅据两个proper score就宣称所有校准误差已改善。

FP与FS的差异也包含额外A预训练计算；本轮没有同计算预算PostSSL或Group预训练控制，尚不能把全部7.6060pp独立归因于精确实例身份。单seed、固定小样本的点估计不作统计显著性或普遍优越性声明。''')
    add('## 8. 三内折展开\n\n' + table(['留出重复', 'ES宏F1', 'FS宏F1', 'EP宏F1', 'FP宏F1', 'FS−ES pp', 'FP−EP pp'], fold_rows) +
        '\n\n' + table(['内折', '原EMA配对−纯post pp', '固定统计配对−纯post pp'], pair_fold))
    add('''FP−FS在i2／i4为正、i3为负；配对收益并非每一折都一致。固定统计相对旧EMA也没有跨折一致改善：i2纯post下降尤其明显，i3配对下降，i4仅小幅回升。

i2配对新旧宏F1完全相同，但各有2个修复和2个新增错误。相同汇总分数不表示预测完全相同，也不表示新旧模型等效。''')
    add('## 9. 逐域名F1与正确数\n\n' + table(['域名', '验证支持', 'ES F1／正确数', 'EP F1／正确数', 'FS F1／正确数', 'FP F1／正确数'], class_rows))
    add('## 10. MDN改善为什么没有转化为总体改善\n\n' + table(
        ['模型', 'MDN正确', 'MDN召回', '预测为MDN总数', 'MDN精确率', 'MDN F1', 'Wikipedia→MDN'], mdn_rows))
    add('''对于纯post，MDN正确数12→14，但预测MDN的总数16→22，Wikipedia→MDN从2增至7。MDN召回提高的同时精确率下降，MDN F1反而77.42%→75.68%；Wikipedia正确数9→4，YouTube28→25。

对于配对，MDN正确数11→14，MDN F1升至80%；但GitHub正确数10→8、Wikipedia7→5。预测MDN总数14→20，Wikipedia→MDN由2增至5。这是类间边界重新分配，并非单一类别改善必然带动整体提升。

局部边界覆盖仍有限：FP-i3的30个验证访问中没有任何Wikipedia预测，该折Wikipedia召回0/5；旧EP-i3本来也有该现象。FS-i4没有任何GitHub预测；旧ES-i4的GitHub正确数也已为0。固定统计没有统一修复五域的判别边界。''')
    add('## 11. 全部合并混淆矩阵\n\n行是真实域名，列是预测域名；四组矩阵均支持同90访问。\n\n![四组混淆矩阵](BN1-P3-assets-20261116/confusion-matrices.png)')
    for key in ('ES', 'EP', 'FS', 'FP'):
        add(f'### {key}：{NAMES[key]}\n\n' + table(['真实\\预测', *SHORT],
              [[SHORT[j], *row] for j, row in enumerate(methods[key]['confusion'])]))
    add('## 12. 错误修复与新增错误\n\n' + table(['比较', '真实域名', '修复', '新增'], flip_class_rows))
    add('''FP相对EP的11个正确性翻转如下。相同URL在不同重复上可能一处修复、另一处新增错误；不能把这些行当成11个独立内容。完整session_id、margin和全部90访问记录在原scores.json中保留。''')
    add(table(['留出重复', '内容', '真实域名', 'EP预测', 'FP预测', '结果'], flip_rows))
    add('## 13. 训练轨迹与训练／验证差距\n\n下表均为预定B100状态。训练侧使用保存的正常eval预测，不使用当前训练批统计。\n\n' + table(
        ['端点', '训练宏F1', '验证宏F1', '训练MDN', '验证MDN', '训练Wikipedia', '验证Wikipedia'], train_rows) +
        '\n\n![保存的训练轨迹](BN1-P3-assets-20261116/training-trajectories.png)')
    add('''三个FP终态训练MDN均10/10；FS为9/10或10/10。因此此前旧最终90训练访问模型的MDN零召回，在本轮新训练的内层模型中没有重现。但这些是不同训练成员、不同训练过程的源内结果，不能说旧最终外层模型已被修复。

同时训练轨迹仍有波动，例如FS-i2从epoch90训练宏F1约75.95%降至epoch100的约63.09%。FP-i3终态训练Wikipedia仅2/10、验证0/5。说明剩余问题不仅是旧running统计在eval时失配，也包括当前表征／固定配方下的类别学习与跨重复稳定性。

这些轨迹只用于解释已完成实验，不据此回选epoch90、换seed或改写B100结果。A的对比损失整体下降说明训练有效执行，但不能单靠对比损失断言分类关系已经学好。''')
    add('## 14. 分项成本与CUDA利用率\n\n' + table(
        ['端点', '更新数', '训练区间秒', '端点总秒', '平均步秒', '最慢步秒', '首→末训练损失'], cost_rows))
    add(f'''累计封存活动约 **{activity/3600:.3f}小时（{activity/60:.2f}分钟）**，包括前序先导1563.403191秒及本轮开发、认证、训练、推理、评分和收尾；低于5小时硬限和4小时预计门。协调器的训练／评分完成活动为6660.097957秒，最后报告封存活动为{activity:.6f}秒，二者的微小差异来自收尾阶段。

本轮子进程启动UTC时间为`{first_a}`，报告收尾在本地时间`{finish}`。不将实验完成后等待用户复盘的时间继续计入旧预算。

执行期GPU采样均值 **{execution['gpu']['mean_percent']:.2f}%**，峰值 **{execution['gpu']['peak_percent']:.0f}%**，峰值显存 **{execution['gpu']['peak_memory_MiB']:.0f}MiB**。均值含准备、保存和切换阶段；它不是每个CUDA kernel的占用率。模型很小、稀疏专家及2048微批带来许多小算子，显存未用满不表示未用CUDA。本轮没有为提高利用率改变批量、精度、模型或训练目标。''')
    add('''## 15. 与P0—P2冻结校准的关系

| 方法状态 | 纯post宏F1 | 配对宏F1 |
|---|---:|---:|
| 原EMA旧权重 | 62.2593% | 69.0445% |
| P0—P2：仅替换统计、旧权重不动 | 57.6067% | 66.1221% |
| P3：按固定统计重新训练 | 58.7729% | 66.3789% |

新政策重训相对“仅换统计”略有恢复，但仍没有达到原EMA模型的分类F1。它完成了此前尚未执行的重训检验，不能把P0—P2和P3混称成同一训练结果。

BN train／eval一致性是已完成的工程性质；“这种一致性一定提高分类”则未获当前数据支持。固定统计会改变实际前向归一化与学习轨迹，本轮不能唯一识别总体F1下降来自哪个字段、缺失模式或隐式正则效应。''')
    add('''## 16. 当前判断与后续边界

1. **保留原EMA EP作为当前这组固定配方中的更强分类参照。**不将FP宣布为整体改进；若目标更关注CE／Brier，可单独保留其概率评分优势。
2. **保留配对程序的正向证据，同时限定归因。**FP优于FS、EP优于ES，说明预训练程序在本场景有用途；尚不能排除额外预训练预算、一般自监督或较粗对应关系的作用。
3. **BN状态问题已经得到受控检验，但基础性能问题未解决。**继续将MDN召回恢复等同于整体边界恢复并不合适；Wikipedia、GitHub及折间差异仍突出。
4. **不据本轮自动开启完整Q4或新的外层评价。**若继续，先明确是否检验完整方向／时间／总量证据的贡献，或同预算预训练身份控制；二者应独立设计，避免再把多个变化捆绑。

本轮是单VLESS、单seed、已知URL新重复的源内验证，没有完整外层H、未知URL、跨协议、64URL、跨日期或在线分段评价。Q3外层历史分数不能与本轮源内分数混用，也不因本轮结果自动更新。以上结论不排除其他归一化或更完整输入结构的用途，但本实验没有检验这些新方法。

## 17. 可复核产物与复现入口

- 原恢复合同：`plan/ProxyTracer-PTT-BN1-P3-recovery-contract-20261115.md`
- 原完整运行：`outputs/proxytracer-ptt-full/bn1/p3/run-01/complete.json`
- 原评分与逐访问翻转：`outputs/proxytracer-ptt-full/bn1/p3/run-01/evaluation/scores.json`
- 原执行／GPU／结果封存：`outputs/proxytracer-ptt-full/bn1/p3/run-01/closeout/`
- 原自动报告保持不变：`docs/proxytracer-ptt-full/BN1-P3-complete-results-20261115.md`
- 本报告分析与来源核验：`outputs/proxytracer-ptt-full/bn1/p3/analysis-20261116/analysis.json`
- 本报告生成代码：`eval/analyze_ptt_bn1_p3_results_20261116.py`

报告代码仅从认证后的旧JSON和checkpoint字节生成表格与图，不加载模型，不读取raw／PCAP、验证pre或外层测试，不重新计算预测或执行模型选择。

```powershell
& D:/Tools/Anaconda/envs/Pytorch312/python.exe -m eval.analyze_ptt_bn1_p3_results_20261116
```
''')
    content = '\n\n'.join(sections) + '\n'
    DOC.parent.mkdir(parents=True, exist_ok=True)
    if DOC.exists():
        assert DOC.read_text(encoding='utf-8') == content
    else:
        DOC.write_text(content, encoding='utf-8')
    result = put(OUT/'complete.json', {'passed': True, 'analysis': analysis_ref, 'report': ref(DOC),
        'figures': [ref(p) for p in sorted(FIG.glob('*.png'))], 'original_results': ref(RUN/'closeout/results-complete.json'),
        'new_training': False, 'new_inference': False, 'new_scoring': False})
    print(json.dumps({'complete': result, 'report': ref(DOC), 'checked_files': len(verified)}, ensure_ascii=False))


if __name__ == '__main__':
    main()
