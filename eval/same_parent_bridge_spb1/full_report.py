"""SPB1 detailed Chinese delivery from already sealed derived statistics.

This module has no tensor/parquet/query/model decoder and performs no scoring,
bootstrap or optimization. Missing optional report columns become an explicit
availability note; they never erase completed scientific computation.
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

ARMS = ('RR', 'P-O', 'G-O', 'S', 'BP', 'BG', 'BP-REP', 'MIX-P')
NEW = ('BP', 'BG', 'BP-REP', 'MIX-P')
BUSINESSES = (
    ('0', 'bing.com', '搜索结果浏览'),
    ('1', 'developer.mozilla.org', '文档浏览'),
    ('2', 'github.com', '仓库浏览'),
    ('3', 'wikipedia.org', '文章浏览'),
    ('4', 'youtube.com', '搜索结果浏览'),
    ('5', 'youtube.com', '视频播放'),
)
LABELS = {
    'arm': '方法', 'method': '方法', 'material': '材料',
    'query_deployment': '实际query部署', 'deployment': '实际query部署',
    'reference': '参照', 'candidate': '候选', 'name': '比较',
    'F1_U': 'U F1（%）', 'F1_C': 'C F1（%）', 'F1_all': '全六类F1（%）',
    'accuracy_U': 'U准确率（%）', 'accuracy_C': 'C准确率（%）',
    'CE_U': 'U CE', 'CE_C': 'C CE', 'CE_all': '全类CE',
    'Brier_U': 'U Brier', 'Brier_C': 'C Brier', 'Brier_all': '全类Brier',
    'estimate': '差值（百分点）', 'delta': '差值（百分点）',
    'lower': '区间下界（百分点）', 'upper': '区间上界（百分点）',
    'ci_low': '区间下界（百分点）', 'ci_high': '区间上界（百分点）',
    'delta_F1_C': 'C F1变化（百分点）', 'allowed_loss': '允许代价（百分点）',
    'passed': '通过', 'scope': '范围', 'label_id': '业务', 'class_id': '类号',
    'F1': 'F1（%）', 'accuracy': '准确率（%）', 'CE': 'CE', 'Brier': 'Brier',
    'repaired': '修复错误', 'added': '新增错误', 'added_errors': '新增错误',
    'repaired_errors': '修复错误', 'new_error': '新增错误', 'changed': '类别变化',
    'comparison': '比较', 'is_U': 'U业务', 'trueprob': '真类概率',
    'U_to_C': 'U→C', 'C_to_U': 'C→U',
    'T_T': '总trace T', 'T_B': '父间trace B', 'T_W': '父内trace W',
    'cross_covariance_trace': 'RR/P父间交叉trace',
    'cross_covariance_frobenius': '交叉矩Frobenius范数',
    'original_P_T': '原生成总trace', 'original_R_T': 'RR总trace',
    'max_error': '最大恒等式误差', 'mean_error': '类别均值误差',
    'total_trace': '混合总trace', 'count': '单元数', 'n': '单元数',
    'group': 'mask', 'correct': '正确', 'wrong': '错误',
    'confidence': '最大类概率', 'true_probability': '真类概率',
    'outcome': '预测状态', 'margin': 'margin', 'true_margin': '真类margin',
}


def _rows(value):
    if value is None:
        return []
    if hasattr(value, 'to_dict'):
        try:
            return value.to_dict('records')
        except (TypeError, ValueError):
            pass
    if isinstance(value, (list, tuple)):
        return [dict(v) for v in value if isinstance(v, dict)]
    if isinstance(value, dict):
        for key in ('records', 'rows', 'comparisons', 'point_metrics', 'overall'):
            if isinstance(value.get(key), (list, tuple)):
                return _rows(value[key])
        if value and all(isinstance(v, dict) for v in value.values()):
            return [dict(v, **({} if 'arm' in v else {'arm': str(k)})) for k, v in value.items()]
        return [dict(value)]
    return []


def _first(mapping, keys, default=None):
    if not isinstance(mapping, dict):
        return default
    for key in keys:
        if key in mapping and mapping[key] is not None:
            return mapping[key]
    return default


def _number(value):
    try:
        x = float(value)
        return x if math.isfinite(x) else None
    except (TypeError, ValueError, OverflowError):
        return None


def _yes(value):
    if value is True:
        return True
    if value is False:
        return False
    if isinstance(value, str):
        if value.lower() in ('true', 'yes', 'passed'):
            return True
        if value.lower() in ('false', 'no', 'failed'):
            return False
    return None


def _fmt(value, key=''):
    if value is None or value == '':
        return 'NA'
    yes = _yes(value)
    if isinstance(value, bool) or key in ('passed', 'positive', 'negative'):
        return '是' if yes is True else '否' if yes is False else str(value)
    x = _number(value)
    if x is not None:
        if key.startswith(('F1', 'accuracy')) or key in ('estimate', 'delta', 'lower', 'upper',
                'ci_low', 'ci_high', 'delta_F1_C', 'allowed_loss'):
            return '%.4f' % (100. * x)
        if key.endswith('error') or key in ('error', 'gradient_max', 'max_gradient'):
            return '%.3e' % x
        if key in ('count', 'n', 'class_id', 'models', 'rows', 'prediction_rows') and x.is_integer():
            return str(int(x))
        return '%.6f' % x
    if isinstance(value, (dict, list, tuple)):
        return json.dumps(c.clean(value), ensure_ascii=False, sort_keys=True).replace('|', '/')
    return str(value).replace('|', '/').replace('\r', ' ').replace('\n', ' ')


def _table(rows, wanted=None, limit=None):
    rows = _rows(rows)
    if not rows:
        return '本项未出现在本次传入或已封存的派生汇总中；不从原始预测临时重算。'
    keys = list(dict.fromkeys(k for r in rows for k in r))
    cols = [k for k in (wanted or keys) if k in keys]
    if not cols:
        cols = keys[:12]
    selected = rows if limit is None else rows[:limit]
    lines = ['| ' + ' | '.join(LABELS.get(k, k) for k in cols) + ' |',
             '| ' + ' | '.join('---' for _ in cols) + ' |']
    for row in selected:
        lines.append('| ' + ' | '.join(_fmt(row.get(k), k) for k in cols) + ' |')
    if limit is not None and len(rows) > limit:
        lines += ['', '正文展示%d/%d行，其余记录完整保存在对应封存统计文件。' % (limit, len(rows))]
    return '\n'.join(lines)


def _duration(value):
    x = _number(value)
    if x is None:
        return 'NA'
    return '%.3f秒（%d小时%02d分%05.2f秒）' % (x, int(x // 3600), int(x % 3600 // 60), x % 60)


def _link(path, label=None):
    path = Path(path)
    return '[%s](%s)' % (label or path.name, path.resolve().as_posix())


class _Derived:
    """Only receipt-bound derived JSON/CSV under this full statistics folder."""
    def __init__(self):
        self.root = c.fs(c.ROOT).resolve()
        self.folder = c.fs(c.OUT / 'full/statistics').resolve()
        self.files = {}
        self.notes = []
        self.loaded = []
        marker = self.folder / 'complete.json'
        if marker.exists():
            try:
                value = c.read(marker)
                if value.get('passed') is True:
                    self.files = dict(value.get('files', {}))
                else:
                    self.notes.append('统计回执尚未标记passed；报告未据其打开派生文件。')
            except Exception as exc:
                self.notes.append('统计回执读取失败：' + str(exc))

    def load(self, names):
        for name in names:
            if Path(name).suffix.lower() not in ('.csv', '.json'):
                continue
            path = self.folder / name
            key = path.relative_to(self.root).as_posix()
            if key not in self.files:
                continue
            try:
                # No unbound path, scored parquet, model or query package may
                # be opened as a convenient report fallback.
                if not path.resolve().is_relative_to(self.folder):
                    self.notes.append('拒绝越出统计目录的派生路径：' + name)
                    continue
                data = path.read_bytes()
                if hashlib.sha256(data).hexdigest() != self.files[key]:
                    self.notes.append('派生文件SHA不符，未消费：' + name)
                    continue
                self.loaded.append(dict(path=key, sha256=self.files[key]))
                text = data.decode('utf-8-sig')
                return json.loads(text) if path.suffix.lower() == '.json' else list(csv.DictReader(io.StringIO(text)))
            except Exception as exc:
                self.notes.append('派生表读取失败，科学封存仍保留：%s：%s' % (name, exc))
        return None


def _select(summary, keys, derived, filenames):
    value = _first(summary, keys)
    return _rows(value if value is not None else derived.load(filenames))


def _arm_order(rows):
    def key(row):
        arm = str(_first(row, ('arm', 'method', 'material'), ''))
        return ARMS.index(arm) if arm in ARMS else 99, arm
    return sorted(rows, key=key)


def _average_geometry(records):
    if isinstance(records, dict):
        geometry = _rows(records.get('geometry'))
        mixtures = _rows(records.get('mixture_geometry'))
    else:
        geometry = _rows(records)
        mixtures = []
    flat = []
    for row in geometry:
        if isinstance(row.get('geometry'), list):
            flat.extend(_rows(row['geometry']))
            mixtures.extend(_rows(row.get('mixture_geometry')))
        else:
            flat.append(row)
    groups = {}
    for row in flat:
        name = str(_first(row, ('material', 'arm'), 'unknown'))
        groups.setdefault(name, []).append(row)
    fields = ('T_T', 'T_B', 'T_W', 'original_P_T', 'original_R_T',
              'cross_covariance_trace', 'cross_covariance_frobenius')
    values = []
    for name, rows in groups.items():
        out = dict(material=name, count=len(rows))
        for field in fields:
            nums = [_number(r.get(field)) for r in rows]
            nums = [v for v in nums if v is not None]
            if nums:
                out[field] = sum(nums) / len(nums)
        for field in ('max_error', 'mean_error', 'RR_class_mean_error',
                      'between_covariance_error', 'within_covariance_error'):
            nums = [_number(r.get(field)) for r in rows]
            nums = [v for v in nums if v is not None]
            if nums:
                out[field] = max(nums)
        values.append(out)
    return values, mixtures


def _interval(row):
    return (_number(_first(row, ('estimate', 'delta', 'point'))),
            _number(_first(row, ('lower', 'ci_low', 'low'))),
            _number(_first(row, ('upper', 'ci_high', 'high'))))


def _conclusions(comparisons, stats):
    refs = {}
    for row in comparisons:
        ref = _first(row, ('reference', 'baseline', 'control'))
        if ref is not None:
            refs[str(ref).removesuffix('-L')] = row
    def outcome(ref):
        if ref not in refs:
            return None
        _, lo, hi = _interval(refs[ref])
        return 'positive' if lo is not None and lo > 0 else 'negative' if hi is not None and hi < 0 else 'uncertain'
    lines = []
    for ref, meaning in [('P-O', '相对原生成材料'), ('RR', '相对直接适配真实源post'),
                         ('MIX-P', '相对同质量普通混合'), ('BG', '相对目标C组级控制'),
                         ('BP-REP', '相对同内容跨重复身份控制'), ('S', '相对StrongPost')]:
        value = outcome(ref)
        if value == 'positive':
            lines.append('- %s：BP的预登记U-F1家族区间整体为正。' % meaning)
        elif value == 'negative':
            lines.append('- %s：BP的预登记U-F1家族区间整体为负。' % meaning)
        elif value == 'uncertain':
            lines.append('- %s：区间包含或接触零，尚未建立可靠增量。' % meaning)
        else:
            lines.append('- %s：报告输入缺少可识别区间，保留原统计文件，不据点估计补写结论。' % meaning)
    if outcome('P-O') == 'positive' and outcome('RR') != 'positive':
        lines += ['', '即使桥接优于原P，当前也只能确认它修复了较弱生成材料；不能据此替代相对RR的新增价值检验。']
    if outcome('RR') == 'positive' and outcome('MIX-P') != 'positive':
        lines += ['', '若BP超过RR但未可靠超过MIX-P，融合材料可能有用途，但同父向量插值的必要性尚未建立。']
    if outcome('BG') != 'positive':
        lines += ['', '未可靠超过BG时，目标C精确对应的新增分类贡献仍需限定。']
    if outcome('BP-REP') != 'positive':
        lines += ['', '未可靠超过BP-REP时，新增源同次身份相对于同内容对应的增量仍未建立。']
    cost = _yes(_first(stats, ('C_cost_pass_vs_RR', 'C_cost_pass_vs_RR_L')))
    if outcome('RR') == 'positive' and outcome('MIX-P') == 'positive' and outcome('S') == 'positive' and cost is True:
        lines += ['', '主要业务参照与C实践范围同时满足，可将该固定方案保留为后续实际H独立合同候选。当前结果仍为源内评价。']
    else:
        lines += ['', '下一阶段是否值得进入实际H，应依据完整比较及C代价共同决定；本报告不自动开放H，也不根据本轮结果扩大beta搜索。']
    return '\n'.join(lines)


def build(summary, cfg, statistics_summary, task_timings, geometry_records, gpu_summary, stops=None):
    """Write one detailed MD and return its Path; never score or refit."""
    summary = summary if isinstance(summary, dict) else {}
    cfg = cfg if isinstance(cfg, dict) else {}
    stats = statistics_summary if isinstance(statistics_summary, dict) else {}
    gpu = gpu_summary if isinstance(gpu_summary, dict) else {}
    derived = _Derived()
    points = _arm_order(_select(stats, ('overall', 'point_metrics', 'overall_metrics', 'points'),
        derived, ('overall-metrics.csv', 'summary.json')))
    comparisons = _select(stats, ('primary_comparisons', 'primary', 'comparisons'),
        derived, ('primary-family.csv', 'primary-family.json'))
    deployment = _select(stats, ('deployment', 'by_deployment', 'deployment_metrics'),
        derived, ('deployment-metrics.csv',))
    business = _select(stats, ('business', 'by_business', 'business_metrics'),
        derived, ('business-metrics.csv',))
    flips = _select(stats, ('error_flip_summary', 'flips', 'error_flips'),
        derived, ('error-flip-summary.csv',))
    flip_deployment = _select(stats, ('error_flip_deployment',), derived, ('error-flip-deployment.csv',))
    costs = _select(stats, ('C_cost', 'c_cost', 'C_cost_rows'), derived, ('C-cost.csv',))
    confidence = _select(stats, ('confidence_summary',), derived,
        ('confidence-and-branches-summary.csv', 'confidence-and-margins-summary.csv', 'confidence-and-margins-by-arm.csv'))
    mask = _select(stats, ('mask_metrics', 'by_mask'), derived, ('mask-metrics.csv',))
    geometry, mixtures = _average_geometry(geometry_records)
    replay = _first(stats, ('independent_replay', 'replay')) or derived.load(('independent-replay.json',)) or {}
    times = _rows(task_timings)
    stoprows = _rows(stops)
    activity = _first(summary, ('activity_seconds', 'cumulative_activity_seconds', 'recorded_activity_seconds'))
    hard = _first(summary, ('hard_seconds', 'hard_limit_seconds'), _first(cfg, ('hard_seconds', 'hard_limit_seconds'), 7200.))
    gate = _first(summary, ('gate_seconds', 'estimate_gate_seconds'), _first(cfg, ('gate_seconds', 'estimate_gate_seconds'), 5760.))
    inherited = _first(summary, ('inherited_activity_seconds', 'inherited_pilot_seconds', 'pilot_activity_seconds'),
                       _first(cfg, ('inherited_activity_seconds', 'inherited_pilot_seconds')))
    actual_new = _first(summary, ('new_fits', 'actual_new_fits'), _first(stats, ('new_fits', 'actual_new_fits'), '未提供；见模型全局回执'))
    status = _first(summary, ('status', 'stage'), '科学结果已封存；最终运行标记见completion.json')
    date = dt.datetime.now().strftime('%Y-%m-%d')
    lines = ['# SPB1：同父访问真实源post桥接——完整源内实验报告', '',
        '生成日期：%s。运行状态：**%s**。' % (date, status), '',
        '**评价对象是完整120个源内任务的真实query-post业务识别，不是60角色实际H评价。** '
        '本轮将真实源post与原生成材料的同父关系直接用于训练向量，测试仍只接收post。', '',
        '## 1. 研究问题和实验位置', '',
        'SPB1检验：固定原CC1生成器、RR适配、M8、167维表示和LR，'
        '将每个生成父访问与同次源访问的适配真实post按beta=0.5桥接，'
        '能否超过原生成材料、RR、普通混合训练及两类对应关系控制。', '',
        '它继承OSC1已封存的原始O材料及尺度，不使用OSC1的BW/TC收缩材料。'
        'RR包含原CORAL和Post-delta；P/G均已按原规则对齐RR的业务均值。'
        '因此本轮改变类内训练材料及同父交叉结构，不重新估计类别位置。', '',
        '## 2. 数据、业务标签和划分', '',
        '| 项目 | 固定口径 |', '| --- | --- |',
        '| 部署 | SS、VLESS、Trojan、VMess四个TCP部署 |',
        '| 原采集支持 | 30全局内容，每内容每部署4次重复，共480次登记访问 |',
        '| 本轮任务 | 五内容折×四父目标角色×三C/U遮蔽，每个父角色两个源内任务，共120 |',
        '| 每任务合法源库 | 两个源部署，18训练内容、144访问，六业务均可用 |',
        '| 伪目标C | 四业务、12内容、48访问 |',
        '| 合法源U | 两业务、六内容、两个源部署，共48父，384个原M8视图 |',
        '| 伪目标U训练 | 24次访问的两侧数值均禁止 |',
        '| 源内query | 六内容、24访问，其中U8、C16 |',
        '| 本轮query去重支持 | 18个全局内容、288次不同登记访问 |',
        '| 分类单位 | 一次父访问；不是单flow、capture碎片或生成视图 |', '',
        '| 类号 | domain | activity |', '| --- | --- | --- |']
    lines += ['| %s | %s | %s |' % row for row in BUSINESSES]
    lines += ['',
        '同内容的全部部署、重复、两侧和内部flow随全局内容划分。'
        '报告的测试部署使用query_deployment；role_target仅用于组织父角色。'
        '访问键、协议名、IP、端口、SNI及域名字符串不进入167维分类输入。', '',
        '## 3. 身份桥与数据权限', '',
        '旧source-pre/post使用不同盐的visit token并作为独立bag保存。'
        '本轮只增加合法源训练访问的元数据关联能力：认证NATIVE先按两个源部署和源U内容过滤，'
        '仅投影session/protocol/content/label/repetition，按原盐生成两侧token。'
        'source-post摘要也只读取身份列，保留原144行顺序；筛出U后的第j个父对应冻结RR第48+j行。', '',
        '桥表核对48↔48父双射、P/G相同父集合、每父8视图、每个源部署×内容4重复及业务标签。'
        '原session不导出到数值worker，不开放新源post数值或连接级配对。'
        '同内容／同重复号的不同代理访问不作为同次反事实配对。', '',
        '实际H、query-pre及目标U训练数值保持关闭。合法源U训练资源与被禁止的目标U训练资源是不同集合。'
        '所有模型端点封存后才读取源内query-post，全部23040预测封存后才读取标签。', '',
        '## 4. 完整8臂设计', '',
        '| 方法 | U材料／训练风险 | 总训练行 | 类型 |', '| --- | --- | ---: | --- |',
        '| RR | 原适配真实源post | 96 | 认证复用 |',
        '| P-O | 原SRC-RP0，RR业务位置 | 432 | 认证复用 |',
        '| G-O | 原SRC-RG0，RR业务位置 | 432 | 认证复用 |',
        '| S | 原StrongPost全部材料及质量 | 336 | 认证复用 |',
        '| BP | 0.5 r_i＋0.5 p_im | 432 | 新LR |',
        '| BG | 0.5 r_i＋0.5 g_im | 432 | 新LR |',
        '| BP-REP | 0.5 r_pi(i)＋0.5 p_im | 432 | 新LR |',
        '| MIX-P | 分别使用RR父和P视图的0.5/0.5混合风险 | 480 | 新LR |', '',
        r'$$x^{BP}_{im}=0.5r_i+0.5p_{im},\qquad '
        r'x^{BG}_{im}=0.5r_i+0.5g_{im}.$$','',
        'BP-REP在每个源部署×内容的四次真实重复内固定1→2→3→4→1循环，'
        '每个RR向量恰好作一次donor且无自配；原P父的八视图保持整组。'
        '它检验新增源同次身份，相对BP的控制仍使用P核。'
        'BG则控制目标C监督中的精确对应，二者不能混为同一“是否配对”问题。', '',
        'MIX-P分别保留RR父和原P视图，不需要知道哪一个RR父对应哪一个P父。'
        '它与BP使用相同材料、标签和质量预算，但不在特征空间取中点。', '',
        '### 4.1 行质量与原风险', '',
        '| 槽 | RR | P-O/G-O/BP/BG/BP-REP | MIX-P |', '| --- | ---: | ---: | ---: |',
        '| 真实C48，每行 | 1/72 | 1/72 | 1/72 |',
        '| RR U48父，每行 | 1/144 | 无独立RR槽 | 1/288 |',
        '| 生成U384视图，每行 | 无 | 1/1152 | 1/2304 |', '',
        'S保留原336行风险。每臂总质量为1、每类为1/6；损失直接按sum(mass×CE)计算，'
        '不再除行数、父数或类别数。beta固定0.5，没有beta搜索或query驱动的选参。', '',
        '### 4.2 模型、表示与数值政策', '',
        r'$$\ell(x)=Wx+b,\qquad '
        r'J=\sum_i w_i CE(\ell(x_i),y_i)+0.0025\|W\|_F^2.$$','',
        '| 项目 | 配置 |', '| --- | --- |',
        '| 输入 | Z167-POS＝H96＋T11＋Q60-POS |',
        '| 分类器 | 167维六类多项LR，权重6×167，bias不惩罚 |',
        '| 正则 | 原t=4对应有效L2＝0.0025；t不是新logit温度 |',
        '| 环境 | Pytorch312，pandas/Arrow先于Torch加载，依赖版本不变 |',
        '| 数值路径 | CUDA float64；标签long；4个有界CUDA streams |',
        '| 求解 | 1024次LBFGS阶段＋最多32次Newton；4000迭代／20000函数评价 |',
        '| 接受门 | 原坐标最大梯度≤1e−5；独立目标、梯度重放误差<1e−10 |',
        '| 测试接口 | 实际post167维→原固定mu/scale→冻结LR→六类概率 |', '',
        '本轮不加入RFF、MoE、GAN、margin补偿、分块L2或新的归一化。'
        '测试时不查询RR父、pre、M8或真实标签。', '',
        '## 5. 具体执行步骤与实际完成规模', '',
        '1. P0冻结合同、原120任务、固定f0/inner0四角色×三mask先导及认证来源。',
        '2. P1完成身份负例、beta零一端点、质量、类均值、父内1/4缩放及交叉矩验收；'
        '12任务拟合48个新LR、独立核验48个旧LR，不读取真实query。',
        '3. 完整恢复合同继承所有先导、修复和收尾活动；逐项核验兼容资产，补其余108任务、432个新LR。',
        '4. 汇总120×8＝960个端点并封存全局模型门；全矩阵使用相同任务、坐标及风险政策。',
        '5. 新旧八臂统一冻结前向，每任务24访问；全部23040预测先封存，再开放原源内标签。',
        '6. 生成完整六类统计、业务／部署／mask／错误翻转、两类身份比较、内容簇区间及报告。', '',
        '实际新拟合记录：**%s**；预登记上限480，其中48先导、432完整补齐；旧端点480个。'
        '每臂2880条任务访问事件，U960／C1920，八臂合计23040；独立query支持仍为18内容、288次访问。' % actual_new, '',
        '## 6. 全部方法主要结果', '',
        _table(points, ('arm','method','F1_U','F1_C','F1_all','accuracy_U','accuracy_C')), '',
        'F1／准确率以百分比展示；它们由完整六类混淆矩阵计算。C→U误报影响U类precision，'
        '不能把U-F1理解为只在两个U类之间做二分类。部署×mask等权汇总，不把所有行直接混算代替原口径。', '',
        '### 6.1 概率质量', '',
        _table(points, ('arm','method','CE_U','CE_C','CE_all','Brier_U','Brier_C','Brier_all')), '',
        'CE/Brier越低越好；类别决策改善不自动等价于概率质量改善，全部结果共同保留。', '',
        '## 7. 六项确认性比较', '',
        _table(comparisons, ('name','candidate','reference','estimate','delta','lower','upper','ci_low','ci_high','positive','negative')), '',
        '六项为BP−P-O、BP−RR、BP−MIX-P、BP−BG、BP−BP-REP、BP−S，'
        '构成同一家族。10000次业务分层、全局内容簇共享bootstrap，seed=2026102902，'
        '双侧Bonferroni区间覆盖率99.1666667%。表中差值和区间均为百分点。'
        '同一内容在所有部署、重复、任务上的事件一起重采样；这些区间条件于已拟合模型。', '',
        _conclusions(comparisons, stats), '',
        '## 8. 部署、业务与mask分项', '',
        '### 8.1 按实际query部署', '',
        _table(deployment, ('arm','method','query_deployment','deployment','F1_U','F1_C','F1_all','CE_U','Brier_U')), '',
        '这里SS／VLESS／Trojan／VMess是实际query部署。role_target不同，不用它替代测试部署。', '',
        '### 8.2 按业务', '',
        _table(business, ('arm','method','scope','label_id','class_id','F1','accuracy','CE','Brier','correct','errors','prediction_events')), '',
        '### 8.3 按C/U遮蔽组', '',
        _table(mask, ('arm','method','group','F1_U','F1_C','CE_U','Brier_U')), '',
        '## 9. 错误翻转、竞争与置信度', '',
        _table(flips, ('name','comparison','candidate','reference','scope','is_U','repaired','repaired_errors',
                       'new_error','added','added_errors','changed','wrong_to_wrong','wrongtowrong',
                       'net_correct','new_U_to_C','new_C_to_U','repaired_U_to_C','repaired_C_to_U','U_to_C','C_to_U')), '',
        '分母是本轮任务访问事件，不是新增独立采集。错误修复与新增必须同时阅读；'
        'U→C、C→U和组内错误也不能只由平均CE替代。', '',
        '### 9.1 错误翻转的部署分项', '',
        _table(flip_deployment, ('name','comparison','candidate','reference','query_deployment','scope','is_U',
                                'repaired','new_error','added','changed','new_U_to_C','new_C_to_U','U_to_C','C_to_U')), '',
        '### 9.2 正确／错误预测的概率与margin', '',
        _table(confidence, ('arm','method','scope','outcome','confidence','true_probability','trueprob','CE','Brier',
                           'true_margin','best_U_margin','best_C_margin','U_C_margin','margin')), '',
        '## 10. C业务代价', '',
        _table(costs, ('candidate','reference','scope','query_deployment','delta_F1_C','allowed_loss','passed')), '',
        '主要实践参照为RR：总体C F1允许代价1个百分点，各实际部署允许2个百分点；'
        '相对P-O及S同时列出。该范围用于完整结果筛查，不对个别任务偷偷回退，也不只展示受益子集。', '',
        'C代价汇总：相对RR=%s；相对P-O=%s；相对S=%s。' % (
            _fmt(_first(stats, ('C_cost_pass_vs_RR','C_cost_pass_vs_RR_L')), 'passed'),
            _fmt(_first(stats, ('C_cost_pass_vs_P-O','C_cost_pass_vs_P_O')), 'passed'),
            _fmt(_first(stats, ('C_cost_pass_vs_S','C_cost_pass_vs_S_L')), 'passed')), '',
        '## 11. 原坐标几何与实现恒等式', '',
        r'$$\Sigma_{W,BP}=0.25\Sigma_{W,P},\quad '
        r'\Sigma_{B,BP}=0.25\Sigma_R+0.25\Sigma_{B,P}+'
        r'0.25(C_{RP}+C_{RP}^{\mathsf T}).$$','',
        'BP/BG/BP-REP均保持RR业务均值，保留原M8槽但父内幅度变为原来的0.5。'
        'BP与BP-REP之差来自RR向量如何分配给P父的交叉项，不能解释成“完全保留原随机保护罩”。', '',
        _table(geometry, ('material','count','T_T','T_B','T_W','original_P_T','original_R_T',
                          'cross_covariance_trace','cross_covariance_frobenius','max_error')), '',
        '上表在提供原子记录时为任务×U业务单元的算术平均；误差列取最大值。'
        'trace属于原标准化167维坐标，不能与此前64维谱trace混用。'
        '它们是有限M8经验矩，不是独立识别出的潜在噪声比例。', '',
        'MIX-P保持RR/P的原样本集合与0.5/0.5风险质量，其协方差与向量中点不同。'
        '固定线性头下CE凸性允许BP训练CE低于混合端点CE平均，这本身不是留出业务证据。', '',
        _table(mixtures, ('material','class_id','total_trace','mean_RR_error','covariance_error',
                         'mixture_minus_blend_covariance_error')), '',
        'beta0直接走RR旧对象，beta1直接走原P/G对象；另以重复RR风险验证质量等价。'
        '没有通过浮点减加伪造精确端点，没有裁剪或重新标准化。'
        '本轮是训练摘要插值，不宣称生成了合法TCP协议会话。', '',
        '## 12. 耗时、CUDA和预算', '',
        '| 项目 | 数值 |', '| --- | --- |',
        '| 当前报告累计活动 | %s |' % _duration(activity),
        '| 继承先导／修复活动 | %s |' % _duration(inherited),
        '| 累计硬上限 | %s |' % _duration(hard),
        '| 保守预计门 | %s |' % _duration(gate),
        '| GPU平均利用率 | %s%% |' % _fmt(_first(gpu, ('utilization_mean','mean_utilization_percent'))),
        '| GPU峰值利用率 | %s%% |' % _fmt(_first(gpu, ('utilization_peak','max_utilization_percent'))),
        '| Torch峰值allocated | %s MiB |' % _fmt(_first(gpu, ('torch_peak_allocated_MiB','torch_allocated_peak_MiB'))),
        '| Torch峰值reserved | %s MiB |' % _fmt(_first(gpu, ('torch_peak_reserved_MiB','torch_reserved_peak_MiB'))),
        '| 设备显存采样峰值 | %s MiB |' % _fmt(_first(gpu, ('device_memory_peak_MiB','max_device_memory_MiB'))), '',
        '上述是含认证、身份桥、CPU/IO、CUDA求解及统计的活动时间，不能只用内核时间替代。'
        '最终精确累计和封存后尾部记账以最终completion及预算closeout为准。', '',
        '### 12.1 逐任务执行计时', '',
        _table(times, ('task_id','source_task_id','query_deployment','resumed_complete',
                       'prepare_seconds','old_audit_seconds','four_fit_wall_seconds',
                       'reuse_verification_seconds','total_seconds','new_fits','old_reused')), '',
        '## 13. 数值重放、停止与封存记录', '',
        _table(_rows(replay)), '',
        '先导中曾出现CUDA确定性索引赋值的广播接口错误：'
        '原同一个167维锚向量需写入八个视图，修订为显式同值expand/contiguous后赋值。'
        '修订没有改变桥接值、模型、损失、数据权限或数值门，原停止记录保留。', '',
        '已接受先导的追加结项回执曾因封存后单条完成通知追加日志而出现尾部SHA差异。'
        '原日志与回执没有截断或改写，独立认证证明原前缀SHA完全一致、仅追加通知；'
        '后续完成通知改为stdout。该工程记录不改变已接受端点或产生新的业务评分。', '',
        _table(stoprows, ('stage','phase','status','type','message','activity_seconds')), '',
        '## 14. 证据层级与本轮结论', '',
        _conclusions(comparisons, stats), '',
        '矩恒等式、身份资格与数值门负责证明程序实现的是登记方法；'
        '整体业务效力由BP对RR、MIX-P、S的完整比较判断；'
        '目标C精确对应和新增源同父身份分别由BG、BP-REP判断。'
        '不能把其中一种控制的结果替代另一种。', '',
        '全部结果来自反复研究过的同批数据和原120源内任务。'
        '它们不是实际H新结果、外部盲测、跨日期或未见代理配置验证，'
        '也未覆盖Hy2共享载体与AnyTLS。当前模型始终只以真实post作推理输入。', '',
        '## 15. 完整产物入口', '',
        '- ' + _link(c.OUT/'full/contract.json', '完整恢复合同与固定配置'),
        '- ' + _link(c.OUT/'full/models-complete.json', '全960模型端点封存'),
        '- ' + _link(c.OUT/'full/predictions-complete.json', '全部无标签预测封存'),
        '- ' + _link(c.OUT/'full/statistics/complete.json', '统计直接成员与来源SHA'),
        '- ' + _link(c.OUT/'full/statistics/primary-family.json', '六项预登记家族区间'),
        '- ' + _link(c.OUT/'full/statistics/confusion-matrices.csv', '完整六类混淆矩阵'),
        '- ' + _link(c.OUT/'full/statistics/error-flip-summary.csv', '错误修复与新增'),
        '- ' + _link(c.OUT/'full/statistics/C-cost.csv', 'C业务实践代价'),
        '- ' + _link(c.OUT/'accepted-pilot-closeout/complete-R1.json', '原先导与完成通知尾部认证'),
        '- ' + _link(c.PLAN, 'SPB1预登记实施计划'), '',
        '本Markdown只消费传入汇总与已封存派生表；未重新推理、评分、bootstrap或训练。', '']
    if derived.notes:
        lines += ['### 报告接口可用性记录', '',
                  *['- ' + note for note in derived.notes], '',
                  '缺失或读取失败只影响本次报告展示；原科学产物不被覆盖，也不补造结果。', '']
    if derived.loaded:
        lines += ['### 本报告读取的封存派生来源', '',
                  _table(derived.loaded, ('path','sha256')), '']
    path = c.DOC / 'full-source-complete-report.md'
    c.atomic(path, '\n'.join(lines).encode('utf-8'))
    return path
