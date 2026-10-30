"""H1 report from supplied summaries and authenticated derived CSV/JSON only.

No model loader, tensor decoder, raw/H reader, inference, scorer, bootstrap or
scientific-output writer is provided. Markdown is written only after the whole
document has been constructed successfully.
"""
from __future__ import annotations

import csv
import datetime as dt
import hashlib
import io
import json
import math
from pathlib import Path

import common as c


ARMS = ('F-P', 'F-RR', 'F-G', 'S-4', 'L-P-4', 'S-legacy', 'L-P-legacy')
BUSINESSES = (
    ('bing.com::search_results_view', 'Bing搜索'),
    ('developer.mozilla.org::document_view', 'MDN文档'),
    ('github.com::repository_view', 'GitHub仓库'),
    ('wikipedia.org::article_view', 'Wikipedia文章'),
    ('youtube.com::search_results_view', 'YouTube搜索'),
    ('youtube.com::video_playback', 'YouTube播放'))
HEADERS = dict(arm='方法', method='方法', name='比较', candidate='候选', reference='参照',
    target='目标部署', query_deployment='目标部署', protocol='部署', group='mask', scope='范围',
    label_id='业务', class_id='类号', F1_U='U F1（%）', F1_C='C F1（%）', F1_all='全六类F1（%）',
    accuracy_U='U准确率（%）', accuracy_C='C准确率（%）', accuracy_all='全类准确率（%）',
    F1='F1（%）', precision='Precision（%）', recall='Recall（%）', accuracy='准确率（%）',
    CE_U='U CE', CE_C='C CE', CE_all='全类CE', Brier_U='U Brier', Brier_C='C Brier', Brier_all='全类Brier',
    CE='CE', Brier='Brier', estimate='差值（pp）', lower='区间下界（pp）', upper='区间上界（pp）',
    positive='区间严格正', negative='区间严格负', coverage='覆盖率', passed='通过',
    delta_F1_C='C F1变化（pp）', allowed_loss='允许损失（pp）', primary_screen='主要实践筛查',
    repaired='修复错误', new_error='新增错误', changed='预测改变', wrong_to_wrong='错类→错类',
    count='计数', prediction_events='角色访问事件', correct='正确', errors='错误',
    confidence='最大预测概率', true_probability='真类概率', trueprob='真类概率',
    true_margin='真类margin', outcome='预测状态', is_U='属于U',
    rows='计算行数', mass='质量', slot='训练槽', weighted_CE='带质量CE', conditional_CE='槽内条件CE',
    block='特征块', squared_norm='权重平方范数')


def _first(values, keys, default=None):
    if isinstance(values, dict): values = [values]
    for value in values:
        if isinstance(value, dict):
            for key in keys:
                if key in value and value[key] is not None: return value[key]
    return default


def _records(value):
    if value is None: return []
    if hasattr(value, 'to_dict'):
        try: return value.to_dict('records')
        except (ValueError, TypeError): pass
    if isinstance(value, (list, tuple)):
        return [dict(row) for row in value if isinstance(row, dict)]
    if isinstance(value, dict):
        for key in ('records', 'rows', 'comparisons', 'overall', 'point_metrics'):
            if isinstance(value.get(key), (list, tuple)): return _records(value[key])
        return [dict(value)]
    return []


def _number(value):
    try:
        result = float(value)
        return result if math.isfinite(result) else None
    except (TypeError, ValueError, OverflowError): return None


def _bool(value):
    if isinstance(value, bool): return value
    if isinstance(value, str):
        if value.lower() in ('true', 'yes'): return True
        if value.lower() in ('false', 'no'): return False
    return None


def _value(value, key=''):
    if value is None or value == '': return 'NA'
    if isinstance(value, bool): return '是' if value else '否'
    if key in ('passed', 'positive', 'negative', 'primary_screen', 'is_U'):
        flag = _bool(value)
        return '是' if flag is True else '否' if flag is False else str(value)
    if isinstance(value, (dict, list, tuple)):
        return json.dumps(c.clean(value), ensure_ascii=False, sort_keys=True).replace('|', '／')
    number = _number(value)
    if number is not None:
        if key.startswith(('F1', 'accuracy')) or key in ('precision', 'recall', 'estimate', 'lower', 'upper', 'delta_F1_C', 'allowed_loss'):
            return '%.4f' % (100*number)
        if key.endswith('error') or number != 0 and abs(number) < 1e-6: return '%.5e' % number
        if key in ('class_id', 'count', 'rows', 'prediction_events', 'correct', 'errors', 'repaired', 'new_error', 'changed', 'wrong_to_wrong'):
            if number.is_integer(): return str(int(number))
        return '%.6f' % number
    return str(value).replace('|', '／').replace('\n', ' ').replace('\r', ' ')


def _table(value, wanted=None):
    records = _records(value)
    if not records: return '本项尚未出现在传入汇总或已认证派生表中；报告不临时重算。'
    available = list(dict.fromkeys(key for row in records for key in row))
    fields = [key for key in (wanted or available) if key in available]
    if not fields: fields = available[:12]
    result = ['| ' + ' | '.join(HEADERS.get(key, key) for key in fields) + ' |',
              '| ' + ' | '.join('---' for _ in fields) + ' |']
    result += ['| ' + ' | '.join(_value(row.get(key), key) for key in fields) + ' |' for row in records]
    return '\n'.join(result)


def _duration(value):
    number = _number(value)
    if number is None: return '未提供汇总'
    return '%.3f秒（%d小时%02d分%05.2f秒）' % (number, int(number//3600), int(number%3600//60), number%60)


def _link(path, label):
    return '[%s](%s)' % (label, Path(path).resolve().as_posix())


def _scalar_rows(value):
    result = []
    if isinstance(value, dict):
        for key, item in value.items():
            if item is None or isinstance(item, (str, bool, int, float)):
                result.append(dict(field=key, value=item))
    return result


class _Derived:
    """Closed, direct-member-only CSV/JSON capability, never parquet/tensors."""
    def __init__(self):
        self.root = c.fs(c.ROOT).resolve()
        self.folder = c.fs(c.OUT/'full/statistics').resolve()
        self.files, self.notes, self.loaded = {}, [], []
        marker = self.folder/'complete.json'
        if marker.is_file():
            try:
                receipt = json.loads(marker.read_text(encoding='utf-8-sig'))
                if receipt.get('passed') is True and isinstance(receipt.get('files'), dict):
                    self.files = dict(receipt['files'])
                else: self.notes.append('统计回执尚未通过，不读取其派生成员。')
            except Exception as exc: self.notes.append('统计回执不可读：' + str(exc))

    def load(self, *names):
        for name in names:
            path = self.folder/name
            if path.suffix.lower() not in ('.csv', '.json'): continue
            key = path.relative_to(self.root).as_posix()
            if key not in self.files: continue
            try:
                if not path.resolve().is_relative_to(self.folder):
                    self.notes.append('拒绝越出统计目录：' + name); continue
                raw = path.read_bytes()
                if hashlib.sha256(raw).hexdigest() != self.files[key]:
                    self.notes.append('派生表SHA不符，未使用：' + name); continue
                self.loaded.append(dict(path=key, sha256=self.files[key]))
                text = raw.decode('utf-8-sig')
                return json.loads(text) if path.suffix.lower() == '.json' else list(csv.DictReader(io.StringIO(text)))
            except Exception as exc: self.notes.append('派生表展示失败：%s：%s' % (name, exc))
        return None


def _select(summary, keys, derived, names):
    supplied = _first(summary, keys)
    return _records(supplied if supplied is not None else derived.load(*names))


def _outcomes(rows):
    result = {}
    for row in rows:
        lo, hi = _number(row.get('lower')), _number(row.get('upper'))
        flag = 'positive' if lo is not None and lo > 0 else 'negative' if hi is not None and hi < 0 else 'uncertain'
        reference = row.get('reference')
        if reference is not None: result[str(reference)] = flag
    return result


def _conclusion(primary, stats):
    outcomes = _outcomes(primary)
    lines = []
    for name, description in [('F-RR', '相对相同Full-C背景的RR'), ('F-G', '相对Group监督生成控制'),
                               ('S-4', '相对同正则强post'), ('L-P-4', '相对同正则P-small'),
                               ('S-legacy', '相对历史强post完整管线'), ('L-P-legacy', '相对历史P-small完整管线')]:
        state = outcomes.get(name)
        text = '区间严格为正，支持新增U分类效力。' if state == 'positive' else \
               '区间严格为负，当前固定候选在该比较中不利。' if state == 'negative' else \
               '区间包含或接触零，尚未建立可靠增量。' if state else '本次未提供可识别的正式区间。'
        lines.append('- ' + description + '：' + text)
    cost = _bool(stats.get('C_cost_pass_vs_Slegacy'))
    lines += ['', 'C实践主筛查（相对S-legacy）：' + ('通过。' if cost is True else '未通过。' if cost is False else '尚无明确汇总。')]
    if outcomes.get('S-legacy') == 'positive' and outcomes.get('F-RR') == 'positive':
        lines += ['', '固定Full-C混合管线在完整外层具有相对上述两项参照的U任务证据；C代价与概率质量须按本报告同时解释。']
    if outcomes.get('L-P-legacy') != 'positive':
        lines += ['', '不能据此声称已可靠超过历史P-small；相对S或RR的正结果应独立保留。']
    if outcomes.get('F-G') != 'positive':
        lines += ['', '精确实例监督相对Group的新增贡献尚未建立，不能由P恢复误差或某个部署点差替代这一对照。']
    lines += ['', '本轮固定矩阵完成即结项，不依据H继续搜索β、视图数、正则或更容易的业务。']
    return '\n'.join(lines)


def _confusion_sections(rows):
    """Display sums of already sealed integer CM cells, not new predictions."""
    pooled = {}
    for row in rows:
        arm = row.get('arm')
        true = _first(row, ('true_class', 'truth', 'true', 'class_true'))
        pred = _first(row, ('predicted_class', 'predicted', 'prediction', 'pred', 'class_pred'))
        count = _number(_first(row, ('count', 'n')))
        if arm not in ARMS or count is None: continue
        try: i, j = int(true), int(pred)
        except (TypeError, ValueError): continue
        if not (0 <= i < 6 and 0 <= j < 6 and count >= 0 and count.is_integer()): continue
        pooled[(arm, i, j)] = pooled.get((arm, i, j), 0) + int(count)
    if not pooled: return '完整计数已链接至原派生长表；本次未提供可识别的6×6字段。'
    text = []
    for arm in ARMS:
        if not any(key[0] == arm for key in pooled): continue
        text += ['### ' + arm, '', '| 真实／预测 | ' + ' | '.join(name for _, name in BUSINESSES) + ' |',
                 '| --- | ' + ' | '.join('---:' for _ in BUSINESSES) + ' |']
        for i, (_, name) in enumerate(BUSINESSES):
            text.append('| ' + name + ' | ' + ' | '.join(str(pooled.get((arm, i, j), 0)) for j in range(6)) + ' |')
        total = sum(value for key, value in pooled.items() if key[0] == arm)
        text += ['', '合并角色事件数：%d；同一真实访问在三个mask重复出现，矩阵不是%d份独立样本。' % (total, total), '']
    return '\n'.join(text)


def _worst_deployments(rows):
    result = []
    for arm in ARMS:
        entries = [row for row in rows if row.get('arm') == arm and _number(row.get('F1_U')) is not None]
        if entries:
            row = min(entries, key=lambda value: _number(value['F1_U']))
            result.append(dict(arm=arm, target=_first(row, ('target', 'query_deployment', 'protocol'), '未登记'),
                F1_U=row.get('F1_U'), F1_C=row.get('F1_C'), CE_U=row.get('CE_U'), Brier_U=row.get('Brier_U')))
    return result


def build(summary, statistics_summary, timing_rows, phases, forecast=None):
    """Write the complete H1 report without touching scientific sealed files."""
    summary = summary if isinstance(summary, dict) else {}
    stats = statistics_summary if isinstance(statistics_summary, dict) else {}
    timing_rows, phases = _records(timing_rows), _records(phases)
    forecast = forecast if isinstance(forecast, dict) else {}
    derived = _Derived()
    overall = _select(stats, ('overall', 'point_metrics'), derived, ('overall-metrics.csv', 'summary.json'))
    overall.sort(key=lambda row: ARMS.index(row['arm']) if row.get('arm') in ARMS else 99)
    primary = _select(stats, ('primary_comparisons', 'comparisons'), derived, ('primary-family.csv', 'primary-family.json'))
    deployment = _select(stats, ('deployment', 'deployment_metrics'), derived, ('deployment-metrics.csv',))
    business = _select(stats, ('business', 'business_metrics'), derived, ('business-metrics.csv',))
    masks = _select(stats, ('mask_metrics',), derived, ('mask-metrics.csv',))
    confusions = _select(stats, ('confusion_matrices',), derived, ('confusion-matrices.csv',))
    flips = _select(stats, ('error_flip_summary',), derived, ('error-flip-summary.csv',))
    flip_deployment = _select(stats, ('error_flip_deployment',), derived, ('error-flip-deployment.csv',))
    flip_business = _select(stats, ('error_flip_business',), derived, ('error-flip-business.csv',))
    probability = _select(stats, ('confidence_summary',), derived, ('confidence-and-branches-summary.csv', 'confidence-and-margins-summary.csv'))
    costs = _select(stats, ('C_cost', 'C_cost_rows'), derived, ('C-cost.csv',))
    counts = _select(stats, ('global_event_counts',), derived, ('global-event-counts.csv',))
    history = _select(stats, ('historical_reference_replay',), derived, ('historical-reference-replay.csv',))
    replay = _first(stats, ('independent_replay',), None) or derived.load('independent-replay.json') or {}
    acceptance = _first([summary, stats], ('numerical_acceptance', 'optimizer_acceptance'), {})
    gpu = _first(summary, ('gpu', 'gpu_summary'), {})
    status = _first(summary, ('status', 'state'), '科学状态以complete.json为准')
    activity = _first(summary, ('activity_seconds', 'cumulative_activity_seconds'))
    inherited = _first(summary, ('inherited_activity_seconds', 'pilot_activity_seconds'), 895.615)
    hard, gate = _first(summary, ('hard_seconds',), 7200.), _first(summary, ('gate_seconds',), 5760.)
    path = c.DOC/'full-outer-H-complete-report.md'
    content = [
        '# MPB1-H1：固定Full-C与均值对齐混合材料的完整外层H实验报告', '',
        '生成日期：%s。执行状态：**%s**。' % (dt.date.today().isoformat(), status), '',
        '**本报告区分上一轮源内证据与本轮实际H结果。**主候选固定F-P，F表示Full-C，不表示傅里叶模型；七臂均为167维、六类线性LR。', '',
        '## 1. 研究问题与固定方法', '',
        '检验已在源内冻结的Full-C＋半RR／半P训练风险，能否在60个正式外层角色上提高真实留出post业务分类，并保持C业务代价范围。'
        '生成器、M8、表示、历史尺度及CORAL保持不变，不搜索β、视图数、网络或正则。', '',
        '本轮0.5/0.5是训练风险质量混合，保留96条RR-U及768条生成U行；不是逐父向量插值，也没有新增逐父桥接或LOCAL修正。', '',
        '## 2. 晋级依据：上一轮MPB1源内结果', '',
        '以下是已封存的120个源内任务结果，独立支持为18个query内容、288次不同访问，**不是本轮H结果**。源内F-P的F1_U为80.6743%、F1_C为85.8471%。', '',
        '| 源内比较 | F1_U差值（pp） | 原五比较家族99%区间（pp） |',
        '| --- | ---: | --- |',
        '| F-P − F-RR | +2.8345 | [+0.9485,+4.7861] |',
        '| F-P − S | +2.6328 | [+0.8016,+4.7570] |',
        '| F-P − F-G | +1.0570 | [−0.1710,+2.4097] |',
        '| F-P − T-P | +0.8309 | [−0.3176,+2.0881] |',
        '| C政策×P增广交互 | +1.5198 | [+0.0451,+2.9808] |', '',
        '源内支持进入外层，但没有可靠建立P优于Group。本轮没有Thin臂，不重做或迁移源内交互显著性。', '',
        '## 3. 数据、标签和外层划分', '',
        '| 项目 | 本轮定义 |', '| --- | --- |',
        '| 部署 | SS、VLESS、Trojan、VMess四个现有TCP部署 |',
        '| 任务 | 5全局内容折×4目标部署×3 C/U mask＝60角色 |',
        '| 每角色源训练 | 三源、24内容、288访问；每类48个源访问 |',
        '| 每角色目标C | 四业务、16内容、64访问；每类16访问 |',
        '| 目标U训练 | 两业务、8内容、32访问，两侧训练数值均不使用 |',
        '| 每角色H | 6内容、24访问；H-U8、H-C16 |',
        '| 每臂评价事件 | 1440角色访问事件，U480、C960 |',
        '| 实际独立观测支持 | 30全局内容、480不同访问 |', '',
        '| 类号 | 标签 |', '| ---: | --- |',
        *['| %d | %s |' % (i, label) for i, (label, _) in enumerate(BUSINESSES)], '',
        'G0的U={2,4}，G1的U={0,3}，G2的U={1,5}。每个全局内容及其全部部署、重复、两侧、capture和内部flow整体随折划分。'
        '同一访问跨三个mask重复出现，一次为U、两次为C；角色、生成视图和别名均不增加独立内容数量。', '',
        '## 4. 七臂、历史t与模型配置', '',
        '| 臂 | 风险行数 | 作用 | 正则 |', '| --- | ---: | --- | --- |',
        '| F-P | 1312 | Full-C448＋RR-U96／P-U768各半质量 | 固定t4、λ=.0025 |',
        '| F-RR | 544 | 相同Full-C448＋RR-U96 | 固定t4、λ=.0025 |',
        '| F-G | 1312 | 相同Full-C448＋RR-U96／Group-U768各半质量 | 固定t4、λ=.0025 |',
        '| S-4 | 640 | 完整强post匹配控制 | 固定t4 |',
        '| L-P-4 | 2944 | 完整small配对匹配控制 | 固定t4 |',
        '| S-legacy | 640 | 原历史强post管线 | 原生逐角色t |',
        '| L-P-legacy | 2944 | 原历史P-small管线 | 原生逐角色t |', '',
        't是正则政策参数，λ=.0005(1+t)，不是温度。历史60角色中56个t4、4个t1；后者λ=.001。'
        'S-4/L-P-4在56个原生t4角色精确别名旧参数，四个t1角色各补一个t4模型，原legacy参数及分数保留。', '',
        '| 历史t1角色 |', '| --- |',
        '| main/f1/vless/G2/outer |', '| main/f3/vless/G1/outer |',
        '| main/f3/vless/G2/outer |', '| main/f4/vless/G2/outer |', '',
        '原S完整H参照约84.156323% F1_U，原L-P约85.8950%；这些历史值不是本轮重新标记的S-4/L-P-4成绩。', '',
        '## 5. 训练材料、质量与坐标', '',
        '认证旧MGD的RP/RG/RR：RP/G以业务类常量平移到RR中心，不改变M8中心化行和父内差；不使用PSD的LOCAL修正材料。'
        'Full-C直接取原S对应行，RR-U保留原CORAL＋Post_delta。', '',
        '| 槽 | 行数 | 单行质量 | 总质量 |', '| --- | ---: | --- | --- |',
        '| 源C原post | 192 | 1/1152 | 1/6 |',
        '| 源C CORAL | 192 | 1/1152 | 1/6 |',
        '| 真实目标C | 64 | 1/192 | 1/3 |',
        '| F-RR的RR-U | 96 | 1/288 | 1/3 |',
        '| F-P/F-G的RR-U | 96 | 1/576 | 1/6 |',
        '| F-P/F-G的M8-U | 768 | 1/4608 | 1/6 |', '',
        '每臂总质量1、六类各1/6；Full-C每个C业务内部仍为.25原source＋.25 CORAL＋.5目标C。'
        '共同真实post支持为352访问；1312计算行、96个U生成父及768生成行分别记账，不当成新增独立采集。', '',
        'L-P完整风险为2944行＝原source288＋原CORAL288＋全六类P-M8 2304＋目标C64。'
        'main和C质量保留，aux质量的.9留给CORAL、.1分给对应M8；对U而言生成占完整类别质量5%。不能用832行U-only材料代替。', '',
        '表示固定Z167-POS＝H96＋T11＋Q60-POS。各角色沿用原352条真实训练post拟合的mu/scale；总体标准差、常数维处理和CORAL的n−1协方差＋单位阵政策不变。'
        '不按混合行重估尺度，不在H上重新标准化，不重新生成M8。', '',
        r'$$J(W,b)=\sum_i w_i CE(Wx_i+b,y_i)+0.0025\|W\|_F^2.$$','',
        '不再除行数、访问数或类别数；bias不正则。NR2采用最多1024次LBFGS＋32次Newton，max_iter4000、max_eval20000；原坐标最大梯度≤1e−5，独立目标及梯度重放各<1e−10。'
        '原生t1模型只读重放其.001目标。数值均为CUDA float64、标签long，沿用Pytorch312和最多四streams。', '',
        '## 6. 执行步骤及完整性', '',
        '1. P0认证60角色、MGD/GBD/PSD/CC1来源、native-t与共同坐标，冻结源码和权限。',
        '2. P1仅用f0的12角色及4个t1角色完成工程验收；最多56个新拟合、32个legacy唯一模型和24个别名，共112逻辑端点，不读取H。',
        '3. 完整预算确认后核验并复用先导；补44角色最多132个主模型，封存全部420逻辑端点。',
        '4. 全部模型屏障后读取H-post，以冻结坐标统一推理；别名可共用物理前向，仍保留逐臂预测来源。',
        '5. 全部10080逻辑预测封存后开放H标签，再进行六类混淆矩阵、概率评分及共享内容bootstrap。',
        '6. 数值统计与独立CPU重放封存后生成本报告，先封存日志再发送完成通知。', '',
        '### 本轮实际运行汇总', '', _table(_scalar_rows(summary), ('field', 'value')), '',
        '### 数值验收', '', _table(_scalar_rows(acceptance), ('field', 'value')), '',
        '完整科学规模为180个新主模型＋8个匹配模型上限、120份历史唯一参数及112精确别名：420逻辑端点、最多308份不同参数、10080逻辑预测。'
        '本会话新拟合与已验收先导复用分别见上表，不能把逻辑端点数称为新训练次数。', '',
        '## 7. 完整H结果', '',
        '**以下才是本轮正式外层H的点估计。**部署×mask等权汇总，F1使用完整六类竞争；U并未变成独立二分类。', '',
        _table(overall, ('arm', 'F1_U', 'F1_C', 'F1_all', 'accuracy_U', 'accuracy_C', 'accuracy_all',
                         'CE_U', 'CE_C', 'CE_all', 'Brier_U', 'Brier_C', 'Brier_all')), '',
        '### 7.1 六项主比较与家族区间', '',
        '六项组成同一家族；Bonferroni双侧覆盖率99.1666667%，尾概率.0041666667。固定seed2026103001、10000次按业务分层的共享30内容簇bootstrap。'
        '同一内容在全部部署、重复、mask和方法使用共同抽样倍数；先合并五折得到部署×mask完整6×6矩阵，再平均对应U类，最后四部署×三mask等权。', '',
        _table(primary, ('name', 'candidate', 'reference', 'estimate', 'lower', 'upper', 'coverage', 'positive', 'negative')), '',
        '区间条件于本轮已拟合模型，不包含模型重新拟合变异；历史H被反复研究的事实不因本轮重新封存而消失。', '',
        '### 7.2 固定方法的结论', '', _conclusion(primary, stats), '',
        '## 8. 部署、业务、mask与最差部署', '',
        '### 8.1 四个实际目标部署', '',
        _table(deployment, ('arm', 'target', 'query_deployment', 'protocol', 'F1_U', 'F1_C', 'F1_all', 'accuracy_U', 'CE_U', 'Brier_U')), '',
        '### 8.2 最差部署（从已封存部署点表选出，不重评分）', '',
        _table(_worst_deployments(deployment), ('arm', 'target', 'F1_U', 'F1_C', 'CE_U', 'Brier_U')), '',
        '### 8.3 六业务', '',
        _table(business, ('arm', 'scope', 'label_id', 'class_id', 'precision', 'recall', 'F1', 'accuracy', 'CE', 'Brier', 'correct', 'errors', 'prediction_events')), '',
        '### 8.4 三组C/U遮蔽', '',
        _table(masks, ('arm', 'group', 'F1_U', 'F1_C', 'accuracy_U', 'CE_U', 'Brier_U')), '',
        '## 9. C业务实践代价', '',
        '正式实践参照是S-legacy：总体C F1损失≤1个百分点，每部署≤2个百分点。'
        'S-4同步作同范围描述性筛查；其他参照的C变化保留，但不替换主判定。它是全60角色结果筛查，不是逐角色回退规则。', '',
        _table(costs, ('reference', 'arm', 'scope', 'target', 'query_deployment', 'delta_F1_C', 'allowed_loss', 'passed', 'primary_screen')), '',
        '正式S-legacy实践门：**%s**；S-4描述性实践门：**%s**。' %
            (_value(stats.get('C_cost_pass_vs_Slegacy'), 'passed'), _value(stats.get('C_cost_pass_vs_S4'), 'passed')), '',
        '## 10. 完整六类混淆矩阵', '',
        '下列矩阵仅对已封存CM整数计数按方法合并，行是真实业务、列是预测业务；每臂含1440角色事件。'
        '各部署×mask的全部原始计数见'+_link(c.OUT/'full/statistics/confusion-matrices.csv', '完整混淆矩阵长表')+'。', '',
        _confusion_sections(confusions), '',
        '## 11. 修复、新增错误与概率代价', '',
        _table(flips, ('name', 'comparison', 'candidate', 'reference', 'is_U', 'repaired', 'new_error', 'changed', 'wrong_to_wrong', 'wrong_to_wrong_changed',
                       'new_U_to_C', 'repaired_U_to_C', 'new_C_to_U', 'repaired_C_to_U')), '',
        '### 11.1 部署内错误翻转', '',
        _table(flip_deployment, ('name', 'comparison', 'candidate', 'reference', 'target', 'query_deployment', 'is_U',
                                'repaired', 'new_error', 'new_U_to_C', 'new_C_to_U')), '',
        '### 11.2 业务内错误翻转', '',
        _table(flip_business, ('name', 'comparison', 'candidate', 'reference', 'label_id', 'class_id', 'is_U', 'repaired', 'new_error', 'changed')), '',
        '### 11.3 正确／错误预测的置信度、真类概率和margin', '',
        _table(probability, ('arm', 'scope', 'is_U', 'outcome', 'correct', 'count', 'prediction_events', 'confidence', 'true_probability', 'trueprob',
                             'true_margin', 'CE', 'Brier', 'confidence_ge_09', 'confidence_ge_099', 'CE_gt_5', 'CE_gt_10',
                             'true_minus_best_U', 'true_minus_best_C', 'best_U_minus_best_C')), '',
        'F1、准确率、CE和Brier度量不同，可能不同向。若F1改善而错误预测更自信，应保留分类增量并明确概率代价；本轮不另选温度或放大终态logits。', '',
        '### 11.4 角色事件总量', '', _table(counts), '',
        '事件计数与独立访问数分开。总体点表的计数列若为十二个部署×mask单元均值，应与本节总事件表区分，不将其四舍五入成新的样本量。', '',
        '## 12. 历史管线重放与独立统计核验', '',
        _table(history), '', _table(_scalar_rows(replay), ('field', 'value')), '',
        'S-legacy无原producer训练fingerprint时，只能报告本轮对已认证S训练缓存的风险重放，不能倒填历史指纹。'
        'L-P必须重建完整2944行并复现含shape/dtype/t的CC1原指纹；S材料指纹不能代替LP指纹。历史停止记录、审计缺口及接口修复均保留。', '',
        '## 13. 训练侧诊断', '',
        '下列内容仅消费调用方已经整理的训练诊断汇总；不读取训练张量或H。训练CE是在各臂自己的风险上计算，材料不同，不能把较低训练CE直接解释为共同风险上的泛化提升。', '',
        _table(_records(_first(summary, ('slot_risks', 'training_slots'), [])), ('arm', 'slot', 'rows', 'mass', 'weighted_CE', 'conditional_CE')), '',
        _table(_records(_first(summary, ('weight_norms',), [])), ('arm', 'block', 'squared_norm', 'regularization')), '',
        _table(_scalar_rows(_first(summary, ('material_summary', 'material_acceptance'), {})), ('field', 'value')), '',
        '## 14. 计时、预算和CUDA', '',
        '- 全轮累计活动：'+_duration(activity)+'。',
        '- 继承全部先导活动：'+_duration(inherited)+'；不是从正式运行重新归零。',
        '- 累计硬上限：'+_duration(hard)+'；保守预计门：'+_duration(gate)+'。', '',
        _table(_scalar_rows(gpu), ('field', 'value')), '',
        'GPU平均利用率包含冷启动、来源认证、CPU线搜索控制、哈希和文件封存空档。'
        '小型凸LR未必持续占满显存；数值使用CUDA64，不能通过增加未登记模型或改变精度来制造更高利用率。', '',
        '### 14.1 逐角色计时', '',
        _table(timing_rows, ('role_id', 'target', 't_native', 'new_fits', 'exact_aliases', 'legacy_unique_models',
                             'material_seconds', 'legacy_replay_seconds', 'fit_wall_seconds', 'total_seconds', 'H_reads')), '',
        '### 14.2 阶段计时', '', _table(phases, ('phase', 'role_id', 'seconds')), '',
        '### 14.3 原预计与实测', '', _table(_scalar_rows(forecast), ('field', 'value')), '',
        '并行求解的线程耗时不能相加冒充活动墙时；源内MPB1耗时也不能替代本轮预算。', '',
        '## 15. 结果边界与结项', '',
        '本轮支持的是现有四TCP部署、六业务、30内容上的访问级post-only分类。推理只执行冻结LR，全部内部flow随父访问和内容整体划分。'
        '它没有验证未见配置、外部DIRECT、跨日期、单flow分类或无索引在线分段。', '',
        'F-P相对F-G衡量本轮共同资源下新增生成监督的实例身份价值；L-P自身也使用配对生成。'
        '本轮没有RawPre臂，不能据此完成“优于一切同资源直接pre增强”的归因。'
        '完整方法效力、精确身份归因、C代价和概率质量分别按对应结果判断。', '',
        '源内正结果不预先保证H成功；完整H结果也不追认新的外部验证。若区间允许收益和损害，应报告不确定，而非自动增加β或模型搜索。', '',
        '## 16. 产物索引', '',
        '- '+_link(c.PLAN, '固定实施计划')+'.',
        '- '+_link(c.DOC/'P0-P1-engineering-and-budget-report.md', '源于16角色的工程先导报告')+'.',
        '- '+_link(c.OUT/'full/models-complete.json', '420逻辑模型全局封存')+'.',
        '- '+_link(c.OUT/'full/predictions-complete.json', '10080逻辑预测封存')+'.',
        '- '+_link(c.OUT/'full/statistics/complete.json', '统计派生文件与SHA')+'.',
        '- '+_link(c.OUT/'full/completion.json', '运行结项状态与预算')+'.',
        '- '+_link(c.OUT/'full/complete.json', '最终封存回执')+'.', '',
        '### 报告使用的认证派生成员', '', _table(derived.loaded, ('path', 'sha256')), '']
    if derived.notes:
        content += ['### 展示限制', '', *['- '+note for note in derived.notes], '']
    if summary.get('error') is not None:
        content += ['### 本次停止信息', '', '```json', json.dumps(c.clean(summary['error']), ensure_ascii=False, indent=2), '```', '']
    payload = '\n'.join(content).encode('utf-8')
    # A completed scientific run's report is immutable; a display retry cannot
    # silently replace a member already covered by its accepted final receipt.
    final = c.OUT/'full/complete.json'
    if c.fs(final).is_file() and c.fs(path).is_file():
        receipt = json.loads(c.fs(final).read_text(encoding='utf-8-sig'))
        key = c.rel(path)
        if receipt.get('passed') is True and key in receipt.get('files', {}):
            raw = c.fs(path).read_bytes()
            c.require(hashlib.sha256(raw).hexdigest() == receipt['files'][key]
                      and raw == payload, 'cannot overwrite an already sealed completed report')
            return path.resolve()
    c.atomic(path, payload)
    return path.resolve()
