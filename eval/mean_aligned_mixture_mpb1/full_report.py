"""MPB1 detailed report from supplied and SHA-bound derived summaries only.

No model, tensor, parquet, raw data or query decoder is provided. This module
does not infer, score, fit, bootstrap or change a scientific result. Optional
display fields may be absent without destroying an otherwise completed run.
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

ARMS = ('T-RR', 'T-P', 'T-G', 'F-RR', 'F-P', 'F-G', 'S')
NEW = ('T-G', 'F-RR', 'F-P', 'F-G')
BUSINESSES = (
    (0, 'bing.com', '搜索结果浏览'), (1, 'developer.mozilla.org', '文档浏览'),
    (2, 'github.com', '仓库浏览'), (3, 'wikipedia.org', '文章浏览'),
    (4, 'youtube.com', '搜索结果浏览'), (5, 'youtube.com', '视频播放'))
HEADERS = {
    'arm':'方法', 'method':'方法', 'name':'比较', 'candidate':'候选', 'reference':'参照',
    'query_deployment':'实际query部署', 'group':'mask', 'scope':'范围',
    'label_id':'业务', 'class_id':'类号', 'F1_U':'U F1（%）', 'F1_C':'C F1（%）',
    'F1_all':'全六类F1（%）', 'accuracy_U':'U准确率（%）', 'accuracy_C':'C准确率（%）',
    'F1':'F1（%）', 'accuracy':'准确率（%）', 'CE_U':'U CE', 'CE_C':'C CE', 'CE_all':'全类CE',
    'Brier_U':'U Brier', 'Brier_C':'C Brier', 'Brier_all':'全类Brier',
    'estimate':'差值（百分点）', 'lower':'区间下界（百分点）', 'upper':'区间上界（百分点）',
    'coverage':'覆盖率', 'positive':'严格为正', 'negative':'严格为负', 'terms':'组合项',
    'is_interaction':'交互对照', 'comparison':'比较', 'is_U':'U业务', 'repaired':'修复错误',
    'new_error':'新增错误', 'changed':'类别改变', 'wrong_to_wrong':'错类→错类',
    'delta_F1_C':'C F1变化（百分点）', 'allowed_loss':'允许代价（百分点）', 'passed':'通过',
    'primary_screen':'主要实践筛查', 'outcome':'预测状态', 'confidence':'最大类概率',
    'trueprob':'真类概率', 'true_probability':'真类概率', 'true_margin':'真类margin',
    'true_minus_best_U':'真类减最佳U分数', 'true_minus_best_C':'真类减最佳C分数',
    'best_U_minus_best_C':'最佳U减最佳C分数', 'count':'单元数', 'source':'C来源',
    'slot':'训练槽', 'mass':'质量', 'rows':'行数', 'weighted_CE':'带质量CE',
    'conditional_CE':'槽内条件CE', 'data_CE':'总数据CE', 'regularization':'总L2项',
    'block':'特征块', 'squared_norm':'权重平方范数', 'mean':'均值', 'minimum':'最小', 'maximum':'最大',
    'full_minus_thin_RMS':'Full−Thin中心RMS', 'full_minus_thin_norm':'Full−Thin中心范数',
    'minus_target_RMS':'相对目标C中心RMS', 'minus_target_norm':'相对目标C中心范数',
    'class_normalized_share':'类内归一化质量', 'mixture_identity_error':'中心恒等式误差',
    'generated_RR_mean_error':'生成与RR中心误差', 'mixture_RR_mean_error':'混合与RR中心误差',
}


def _first(value, keys, default=None):
    if isinstance(value, dict):
        for key in keys:
            if key in value and value[key] is not None:
                return value[key]
    return default


def _records(value):
    if value is None:
        return []
    if hasattr(value, 'to_dict'):
        try:
            return value.to_dict('records')
        except (ValueError, TypeError):
            pass
    if isinstance(value, (list, tuple)):
        return [dict(v) for v in value if isinstance(v, dict)]
    if isinstance(value, dict):
        for key in ('records', 'rows', 'comparisons', 'overall', 'point_metrics'):
            if isinstance(value.get(key), (list, tuple)):
                return _records(value[key])
        if value and all(isinstance(v, dict) for v in value.values()):
            return [dict(v, **({} if 'arm' in v else {'arm': str(k)})) for k, v in value.items()]
        return [dict(value)]
    return []


def _num(value):
    try:
        x = float(value)
        return x if math.isfinite(x) else None
    except (TypeError, ValueError, OverflowError):
        return None


def _bool(value):
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        if value.lower() in ('true', 'yes'):
            return True
        if value.lower() in ('false', 'no'):
            return False
    return None


def _value(value, key=''):
    if value is None or isinstance(value, str) and not value:
        return 'NA'
    flag = _bool(value)
    if isinstance(value, bool) or key in ('passed','positive','negative','primary_screen','is_interaction'):
        return '是' if flag is True else '否' if flag is False else str(value)
    if isinstance(value, (dict, list, tuple)):
        return json.dumps(c.clean(value), ensure_ascii=False, sort_keys=True).replace('|','/')
    x = _num(value)
    if x is not None:
        if key.startswith(('F1','accuracy')) or key in ('estimate','lower','upper','delta_F1_C','allowed_loss'):
            return '%.4f' % (100. * x)
        if key.endswith('error'):
            return '%.3e' % x
        if key in ('class_id','count','rows','prediction_events') and x.is_integer():
            return str(int(x))
        return '%.6f' % x
    return str(value).replace('|','/').replace('\n',' ').replace('\r',' ')


def _table(value, wanted=None):
    rows = _records(value)
    if not rows:
        return '本项未出现在传入汇总或已封存派生表中；报告不据原始预测临时重算。'
    keys = list(dict.fromkeys(k for row in rows for k in row))
    cols = [key for key in (wanted or keys) if key in keys]
    if not cols:
        cols = keys[:12]
    result = ['| ' + ' | '.join(HEADERS.get(key,key) for key in cols) + ' |',
              '| ' + ' | '.join('---' for _ in cols) + ' |']
    result += ['| ' + ' | '.join(_value(row.get(key),key) for key in cols) + ' |' for row in rows]
    return '\n'.join(result)


def _duration(value):
    seconds = _num(value)
    if seconds is None:
        return 'NA'
    return '%.3f秒（%d小时%02d分%05.2f秒）' % (
        seconds, int(seconds//3600), int(seconds%3600//60), seconds%60)


def _link(path, label):
    return '[%s](%s)' % (label, Path(path).resolve().as_posix())


class _Derived:
    def __init__(self):
        self.root = c.fs(c.ROOT).resolve()
        self.folder = c.fs(c.OUT/'full/statistics').resolve()
        self.files = {}; self.notes = []; self.loaded = []
        marker = self.folder/'complete.json'
        if marker.exists():
            try:
                value = c.read(marker)
                if value.get('passed') is True:
                    self.files = dict(value.get('files',{}))
                else:
                    self.notes.append('统计回执未标记passed，报告未打开其派生文件。')
            except Exception as exc:
                self.notes.append('统计回执读取失败：' + str(exc))

    def load(self, names):
        for name in names:
            path = self.folder/name
            if path.suffix.lower() not in ('.csv','.json'):
                continue
            key = path.relative_to(self.root).as_posix()
            if key not in self.files:
                continue
            try:
                if not path.resolve().is_relative_to(self.folder):
                    self.notes.append('拒绝越出统计目录的路径：'+name); continue
                raw = path.read_bytes()
                if hashlib.sha256(raw).hexdigest() != self.files[key]:
                    self.notes.append('SHA不符，未消费派生表：'+name); continue
                text = raw.decode('utf-8-sig')
                self.loaded.append(dict(path=key,sha256=self.files[key]))
                return json.loads(text) if path.suffix.lower()=='.json' else list(csv.DictReader(io.StringIO(text)))
            except Exception as exc:
                self.notes.append('派生表展示失败，原科学封存保留：%s：%s' % (name,exc))
        return None


def _select(summary, keys, derived, names):
    value = _first(summary,keys)
    return _records(value if value is not None else derived.load(names))


def _macro(rows, grouping, fields, max_fields=()):
    groups = {}
    for row in rows:
        key = tuple(str(row.get(name,'unknown')) for name in grouping)
        groups.setdefault(key,[]).append(row)
    result=[]
    for key, values in sorted(groups.items()):
        out=dict(zip(grouping,key));out['count']=len(values)
        for field in fields:
            numbers=[_num(v.get(field)) for v in values]
            numbers=[v for v in numbers if v is not None]
            if numbers:
                out[field]=max(numbers) if field in max_fields else sum(numbers)/len(numbers)
        result.append(out)
    return result


def _material_summaries(value):
    """Arithmetic summaries of already computed diagnostic scalars only."""
    if isinstance(value,dict):
        audits=_records(_first(value,('material_audits','materials','audits','records'),[]))
        slot_sets=_records(_first(value,('slot_diagnostics','slot_risks','slot_CE','slot_ce'),[]))
        extra_norms=_records(_first(value,('weight_norms','classifier_norms'),[]))
    else:
        audits=_records(value);slot_sets=[];extra_norms=[]
    means=[];components=[];umeans=[];qualities=[];slots=[];norms=[]
    for row in audits:
        record=_first(row,('audit','material_audit'),row)
        if not isinstance(record,dict):
            continue
        for item in _records(record.get('C_class_means')):
            means.append(item)
            components.extend(dict(v,class_id=item['class_id']) for v in _records(item.get('components')))
        umeans.extend(_records(record.get('U_class_means')))
        for arm, quality in record.get('quality',{}).items():
            qualities.append(dict(quality,arm=arm))
        if 'slots' in row:
            slot_sets.append(row)
        slot_sets.extend(_records(row.get('slot_diagnostics')))
    for record in slot_sets:
        arm=record.get('arm','unknown')
        if 'slot' in record:
            slots.append(dict(record))
        for row in _records(record.get('slots')):
            slots.append(dict(row,arm=arm))
        for block, norm in record.get('weight_squared_norms',{}).items():
            norms.append(dict(arm=arm,block=block,squared_norm=norm))
        if 'regularization' in record:
            norms.append(dict(arm=arm,block='total_L2',regularization=record['regularization']))
    for record in extra_norms:
        if 'block' in record:
            norms.append(dict(record))
        else:
            for block in ('H96','T11','Q60-POS'):
                if block in record:
                    norms.append(dict(arm=record.get('arm','unknown'),block=block,squared_norm=record[block]))
            if 'regularization' in record:
                norms.append(dict(arm=record.get('arm','unknown'),block='total_L2',regularization=record['regularization']))
    return dict(
        C_centers=_macro(means,('class_id',),('full_minus_thin_RMS','full_minus_thin_norm','mixture_identity_error'),('mixture_identity_error',)),
        C_components=_macro(components,('class_id','source'),('rows','class_mass','class_normalized_share','minus_target_RMS','minus_target_norm')),
        U_centers=_macro(umeans,('kind','class_id'),('generated_RR_mean_error','mixture_RR_mean_error'),('generated_RR_mean_error','mixture_RR_mean_error')),
        quality=_macro(qualities,('arm',),('rows','total_mass_error','class_mass_error'),('total_mass_error','class_mass_error')),
        slots=_macro(slots,('arm','slot'),('rows','mass','weighted_CE','conditional_CE')),
        norms=_macro(norms,('arm','block'),('squared_norm','regularization')))


def _outcomes(comparisons):
    result={}
    for row in comparisons:
        lo,hi=_num(row.get('lower')),_num(row.get('upper'))
        flag='positive' if lo is not None and lo>0 else 'negative' if hi is not None and hi<0 else 'uncertain'
        if row.get('is_interaction') is True or _bool(row.get('is_interaction')) is True:
            result['interaction']=flag
        else:
            reference=row.get('reference')
            if reference is not None:
                result[str(reference)]=flag
    return result


def _interpret(comparisons,stats):
    flags=_outcomes(comparisons);lines=[]
    for key,description in [('F-RR','Full-C下P增广相对RR'),('S','相对StrongPost'),
                            ('F-G','Full-C下P相对G'),('T-P','相同P混合下Full-C相对Thin-C'),
                            ('interaction','P相对RR的增量是否随C风险政策增强')]:
        flag=flags.get(key)
        ending='家族区间整体为正。' if flag=='positive' else '家族区间整体为负。' if flag=='negative' else \
               '区间包含或接触零，尚未建立可靠正增量。' if flag else '当前报告输入未给出可识别的预登记区间。'
        lines.append('- '+description+'：'+ending)
    if flags.get('F-RR')=='positive' and flags.get('S')!='positive':
        lines += ['', 'P混合相对匹配C风险的RR若成立，只说明这一训练背景下有增广用途；仍不能替代相对S的整体效力问题。']
    if flags.get('T-P')=='positive' and flags.get('interaction')!='positive':
        lines += ['', 'Full-C改善P混合，但交互未可靠为正时，不能把改善全部归因于它特别释放了P生成材料的价值。']
    if flags.get('F-G')!='positive':
        lines += ['', '未可靠超过F-G时，精确目标C对应相对组级生成控制的新增贡献仍未建立。']
    if flags.get('F-RR')=='positive' and flags.get('S')=='positive' and _bool(stats.get('C_cost_pass_vs_S')) is True:
        lines += ['', '若同时满足上述整体效力与C实践范围，可保留固定F-P作为后续实际H独立合同候选；这仍不是已完成H验证。']
    else:
        lines += ['', '本轮完成七臂统一评价即可结项，不以必须获得新正结果为条件，也不据结果追加beta／模型搜索。']
    return '\n'.join(lines)


def build(summary,cfg,stats_summary,task_timings,material_audits,gpu_summary,stops=None):
    summary=summary if isinstance(summary,dict) else {}
    cfg=cfg if isinstance(cfg,dict) else {}
    stats=stats_summary if isinstance(stats_summary,dict) else {}
    gpu=gpu_summary if isinstance(gpu_summary,dict) else {}
    derived=_Derived()
    overall=_select(stats,('overall','point_metrics'),derived,('overall-metrics.csv','summary.json'))
    order={name:i for i,name in enumerate(ARMS)}
    overall=sorted(overall,key=lambda row:order.get(str(row.get('arm')),99))
    primary=_select(stats,('primary_comparisons','comparisons'),derived,('primary-family.csv','primary-family.json'))
    dep=_select(stats,('deployment','deployment_metrics'),derived,('deployment-metrics.csv',))
    business=_select(stats,('business','business_metrics'),derived,('business-metrics.csv',))
    masks=_select(stats,('mask_metrics',),derived,('mask-metrics.csv',))
    matrices=_select(stats,('confusion_matrices',),derived,('confusion-matrices.csv',))
    flips=_select(stats,('error_flip_summary',),derived,('error-flip-summary.csv',))
    flip_dep=_select(stats,('error_flip_deployment',),derived,('error-flip-deployment.csv',))
    confidence=_select(stats,('confidence_summary',),derived,('confidence-and-branches-summary.csv','confidence-and-margins-summary.csv'))
    cost=_select(stats,('C_cost','C_cost_rows'),derived,('C-cost.csv',))
    counts=_select(stats,('global_event_counts',),derived,('global-event-counts.csv',))
    historic=_select(stats,('historical_reference_replay',),derived,('historical-reference-replay.csv',))
    replay=_first(stats,('independent_replay',),None) or derived.load(('independent-replay.json',)) or {}
    material=_material_summaries(material_audits)
    current_new=_first(summary,('full_stage_actual_new_fits','new_fits','actual_session_fits'),'未提供')
    total_new=_first(summary,('scoped_new_models','owned_models','expected_scoped_new_models'),480)
    activity=_first(summary,('activity_seconds','cumulative_activity_seconds'))
    inherited=_first(summary,('inherited_activity_seconds',),cfg.get('inherited_activity_seconds',1029.731))
    hard=_first(summary,('hard_seconds',),cfg.get('hard_seconds',7200.))
    gate=_first(summary,('gate_seconds',),cfg.get('gate_seconds',5760.))
    status=_first(summary,('status',),'科学统计已封存；最终运行状态见completion.json')
    terms=[dict(name=row.get('name'),terms=row.get('terms'),is_interaction=row.get('is_interaction',False)) for row in primary]
    lines=['# MPB1：C风险背景与均值对齐混合材料——完整源内实验报告','',
        '生成日期：%s。运行状态：**%s**。' % (dt.datetime.now().strftime('%Y-%m-%d'),status),'',
        '**本轮是原120个源内任务的完整真实query-post评价，不是实际H实验。** '
        '主候选为F-P；名称中的F表示Full-C风险政策，**不表示傅里叶读出**。七臂都使用同一种167维六类LR。','',
        '## 1. 研究问题与固定改变','',
        '本轮检验：在不改变原生成器、U材料位置、比例及分类器的条件下，'
        '将C业务的分类风险从真实目标C扩充为原StrongPost的完整C风险，'
        '能否改变P/G生成材料相对真实源post的下游用途。','',
        '这是Thin／Full两种C风险与RR／MIX-P／MIX-G三种U风险的2×3设计，另保留原S。'
        '同一U列在两种C政策下的x/y/mass逐字节相同，同一C政策在三种U列下的C行也逐字节相同。'
        'Full-C改变了C风险的来源、类中心和类内覆盖，不能称为固定C中心的纯样本数干预。','',
        '## 2. 数据集、标签和权限','',
        '| 项目 | 固定口径 |','| --- | --- |',
        '| 部署 | SS、VLESS、Trojan、VMess四TCP部署 |',
        '| 原采集支持 | 30全局内容×4部署×4重复，共480次登记访问 |',
        '| 源内任务 | 60个父角色各两个原源内任务，共120 |',
        '| 每任务源训练 | 两源部署，18训练内容、144真实访问，六业务均合法 |',
        '| 伪目标C | 四业务、12内容、48真实访问 |',
        '| 合法源U材料 | 两业务、六内容、48源父；原P/G各384个M8视图 |',
        '| 禁止目标U训练 | 24次访问的两侧数值均禁用 |',
        '| 源内query | 每任务六内容24访问，U8／C16 |',
        '| 去重query支持 | 18个全局内容、288次不同登记访问 |',
        '| 分类单位 | 一次父访问，不是单flow、PCAP碎片或生成视图 |','',
        '| 类号 | domain | activity |','| --- | --- | --- |']
    lines += ['| %s | %s | %s |' % row for row in BUSINESSES]
    lines += ['',
        '同内容的协议副本、全部重复、两侧及内部连接整体划分；报告实际测试部署使用query_deployment，'
        'role_target仅组织父角色。协议身份、IP、端口、SNI、URL字符串和访问键均不是数值分类输入。','',
        '本轮只消费已经认证的RR/S/P/G训练包与旧模型，不新增NATIVE、源同父身份或source-post-flow能力，'
        '不重新生成M8。源C本来就是合法资源，且此前参与过尺度和CORAL；'
        'MPB1改变的是显式分类风险，不是首次获得源C观测。','',
        'U三列不新增source-raw U。RR-U仍为原CORAL＋Post-delta，不能替换成S的plain CORAL。'
        '只有独立S参照保留其既有source-raw U与CORAL U风险。'
        '实际H、query-pre和目标U训练数值保持关闭。','',
        '## 3. 七臂完整矩阵','',
        '| 方法 | C政策 | U政策 | C行 | U行 | 总行 | 来源 |',
        '| --- | --- | --- | ---: | ---: | ---: | --- |',
        '| T-RR | Thin | 原RR | 48 | 48 | 96 | 复用原RR |',
        '| T-P | Thin | 0.5 RR＋0.5 P混合风险 | 48 | 432 | 480 | 复用原SPB1 MIX-P |',
        '| T-G | Thin | 0.5 RR＋0.5 G混合风险 | 48 | 432 | 480 | 新LR |',
        '| F-RR | Full S-C | 原RR | 240 | 48 | 288 | 新LR |',
        '| F-P | Full S-C | 0.5 RR＋0.5 P混合风险 | 240 | 432 | 672 | 主候选、新LR |',
        '| F-G | Full S-C | 0.5 RR＋0.5 G混合风险 | 240 | 432 | 672 | 新LR |',
        '| S | 原Full S-C | 原source-raw＋CORAL U | 240 | 96 | 336 | 原StrongPost |','',
        '这里的0.5/0.5是两个样本集在风险中的质量分配，**不是两个向量取中点**。'
        '因此MIX-P／MIX-G无需知道哪一个RR父对应哪一个生成父；没有新源同父监督。','',
        '### 3.1 精确质量','',
        '| 风险槽 | 行数 | 每行质量 | 总质量 |','| --- | ---: | ---: | ---: |',
        '| Thin目标C | 48 | 1/72 | 2/3 |',
        '| Full源原post C | 96 | 1/576 | 1/6 |',
        '| Full源CORAL C | 96 | 1/576 | 1/6 |',
        '| Full目标C | 48 | 1/144 | 1/3 |',
        '| RR列的RR-U | 48 | 1/144 | 1/3 |',
        '| P/G混合列的RR-U | 48 | 1/288 | 1/6 |',
        '| P/G混合列的原M8 U | 384 | 1/2304 | 1/6 |','',
        '每臂总质量1、每类1/6。Full-C用原S子集直接替换Thin-C，'
        '没有保留Thin的目标C每行1/72后再追加源C；CORAL96行是同96次源C访问的变换视图，'
        '240个C计算行来自144次真实访问，不是240次独立采集。损失不再除行数或父数。','',
        '### 3.2 类别位置与风险一致性','',
        r'$$\mu^{Full}_{C,y}=0.25\mu^{source}_{C,y}+0.25\mu^{CORAL}_{C,y}+'
        r'0.5\mu^{target}_{C,y}.$$','',
        'U侧P/G原类中心已与RR对齐，0.5/0.5风险混合继续保持该U中心。'
        'C侧Full相对Thin的中心移动会实际进入分类风险，相关向量和来源账本随材料封存。','',
        '## 4. 模型、配置和数值政策','',
        r'$$\ell(x)=Wx+b,\qquad J=\sum_iw_iCE(\ell(x_i),y_i)+0.0025\|W\|_F^2.$$','',
        '| 项目 | 固定设置 |','| --- | --- |',
        '| 表示 | Z167-POS＝H96＋T11＋Q60-POS |',
        '| 分类器 | 六类多项LR，6×167权重及6维bias |',
        '| 正则 | 原t=4对应有效L2为0.0025；bias不惩罚；t不是新温度 |',
        '| 混合强度 | beta＝0.5，无网格或query选参 |',
        '| 环境 | Pytorch312，先pandas/Arrow再Torch，依赖版本不变 |',
        '| 计算 | 确定性CUDA float64，标签long，4个有界CUDA streams |',
        '| 求解 | 原零初始化／可逆预条件化，1024 LBFGS＋最多32 Newton |',
        '| 预算 | 4000迭代／20000函数评价，原坐标梯度≤1e−5 |',
        '| 独立验收 | 目标及梯度重放误差<1e−10 |',
        '| 推理 | 真实post167维→原mu/scale→冻结LR→六类概率 |','',
        '288/672行只是在独立MPB1风险验收中登记的新尺寸，不改变CE、L2或数值门。'
        '不新增RFF、MoE、GAN、margin保护、分块正则、测试归一化或新的特征。','',
        '## 5. 实施步骤与实际规模','',
        '1. P0从已完成SPB1回执认证原训练包、参数及sidecar；冻结120任务和f0/inner0四角色×三mask先导。',
        '2. P1完成三mask材料合成、Full-C来源/质量、S重组、相同C/U槽位、672行风险及封存门验收；'
        '12任务48个新LR、36个旧参照原风险重放，真实query关闭。',
        '3. 完整合同继承所有已发生活动，核验复用先导；其余108任务补432个新LR、324个旧端点。',
        '4. 全120×7＝840端点统一封存后读取真实query-post，七臂统一冻结前向。',
        '5. 全20160条无标签预测封存后，读取原源内query标签，完整六类统一评分。',
        '6. 执行预登记五项家族、C代价、分项和错误分析，独立统计重放及报告封存。','',
        '总科学新模型登记：**%s**（计划480＝48先导＋432完整补齐）；'
        '本次完整执行实际新增拟合：**%s**；旧模型参照360。'
        '“480个本轮新科学端点”与“完整阶段再拟合432次”不可混写。' % (total_new,current_new),'',
        '每臂2880条角色访问事件，其中U960/C1920；七臂合计20160条预测。'
        '18内容、288不同query访问的独立支持没有因任务、模型或M8扩充。','',
        '## 6. 七臂全部主要结果','',
        _table(overall,('arm','F1_U','F1_C','F1_all','accuracy_U','accuracy_C')),'',
        'F1／准确率展示为百分比。先从完整六类混淆矩阵计算U/C指标，再按实际部署×mask等权汇总。'
        'C→U误报影响U precision，不能将U-F1当作仅两个U业务之间的二分类。','',
        '### 6.1 概率质量','',
        _table(overall,('arm','CE_U','CE_C','CE_all','Brier_U','Brier_C','Brier_all')),'',
        'CE/Brier越低越好。F1、概率质量及正确/错误预测置信度均保留；不要求它们机械同步。','',
        '## 7. 五项确认性比较与交互','',
        _table(primary,('name','candidate','reference','estimate','lower','upper','positive','negative','is_interaction')),'',
        '五项为F-P−F-RR、F-P−S、F-P−F-G、F-P−T-P，以及：','',
        r'$$\Delta_{\mathrm{interaction}}=[F1_U(\mathrm{F-P})-F1_U(\mathrm{F-RR})]'
        r'-[F1_U(\mathrm{T-P})-F1_U(\mathrm{T-RR})].$$','',
        '10000次业务分层的共享全局内容簇bootstrap，seed=2026102903，'
        '五项Bonferroni双侧99%区间。表中估计和区间以百分点展示。'
        '交互由同一重采样的四列直接组合，不相减两条独立区间。','',
        _table(terms,('name','is_interaction','terms')),'',
        _interpret(primary,stats),'',
        '## 8. 部署、业务、mask和完整混淆矩阵','',
        '### 8.1 实际query部署','',
        _table(dep,('arm','query_deployment','F1_U','F1_C','F1_all','CE_U','Brier_U')),'',
        '### 8.2 六业务分项','',
        _table(business,('arm','scope','label_id','class_id','F1','accuracy','CE','Brier','correct','errors','prediction_events')),'',
        '### 8.3 C/U遮蔽组','',
        _table(masks,('arm','group','F1_U','F1_C','CE_U','Brier_U')),'',
        '### 8.4 完整六类混淆矩阵','',
        '完整长表保存每个部署×mask×方法的六类真实／预测计数：'
        +_link(c.OUT/'full/statistics/confusion-matrices.csv','confusion-matrices.csv')+'。'
        '其角色事件计数不得称为新增独立访问；下表若提供总体矩阵摘要，按原统计口径展示。','',
        _table(matrices,('arm','query_deployment','group','true_class','predicted_class','truth','prediction','true','pred','count')),'',
        '## 9. 错误翻转、竞争与概率诊断','',
        _table(flips,('name','comparison','candidate','reference','is_U','repaired','new_error','changed',
                      'wrong_to_wrong','new_U_to_C','repaired_U_to_C','new_C_to_U','repaired_C_to_U')),'',
        '这是F-P对六个其他方法的修复／新增错误描述，包含U↔C及组内错误。'
        '其中预登记的五项统计家族不因增加描述性翻转分项而改变。','',
        '### 9.1 部署内错误翻转','',
        _table(flip_dep,('name','comparison','candidate','reference','query_deployment','is_U','repaired','new_error','changed',
                         'new_U_to_C','new_C_to_U')),'',
        '### 9.2 正确与错误预测的概率和margin','',
        _table(confidence,('arm','scope','outcome','CE','Brier','confidence','trueprob','true_probability',
                           'true_margin','true_minus_best_U','true_minus_best_C','best_U_minus_best_C','total_RMS')),'',
        '### 9.3 原始角色事件总数','',
        _table(counts,('arm','prediction_events','distinct_visits','correct_U_total','errors_U_total',
                      'correct_C_total','errors_C_total','C_to_U_total','U_to_C_total')),'',
        'overall中correct/errors等计数列沿用12个部署×mask单元的均值；'
        '本节global-event-counts与错误翻转是全部角色事件总数。两者不直接比较为同一个分母。','',
        '## 10. C业务代价与实践筛查','',
        _table(cost,('candidate','reference','scope','query_deployment','delta_F1_C','allowed_loss','passed','primary_screen')),'',
        '主实践参照为S：总体C F1代价不超过1个百分点、每实际部署不超过2个百分点。'
        '相对F-RR和T-P作为附加代价表，不把它们替代原强post参照。'
        '这是完整120任务结果筛查，不是每个角色单独回退的规则。','',
        'C代价通过情况：S=%s；F-RR=%s；T-P=%s。' % (
            _value(stats.get('C_cost_pass_vs_S'),'passed'),
            _value(_first(stats,('C_cost_pass_vs_FRR','C_cost_pass_vs_F-RR')),'passed'),
            _value(_first(stats,('C_cost_pass_vs_TP','C_cost_pass_vs_T-P')),'passed')),'',
        '## 11. 训练材料、C类位置与目标风险账本','',
        '### 11.1 材料行数与质量验收','',
        _table(material['quality'],('arm','count','rows','total_mass_error','class_mass_error')),'',
        '### 11.2 C类别均值移动','',
        _table(material['C_centers'],('class_id','count','full_minus_thin_RMS','full_minus_thin_norm','mixture_identity_error')),'',
        '以下按合法C业务／任务单元汇总已有诊断标量；RMS/范数取单元均值，恒等式误差取最大值。'
        '完整167维向量保留在每任务材料审计中，报告不把向量的范数误称为类别决策损害。','',
        _table(material['C_components'],('class_id','source','count','rows','class_mass','class_normalized_share',
                                        'minus_target_RMS','minus_target_norm')),'',
        '### 11.3 U类别位置保持','',
        _table(material['U_centers'],('kind','class_id','count','generated_RR_mean_error','mixture_RR_mean_error')),'',
        '### 11.4 分槽训练CE','',
        _table(material['slots'],('arm','slot','count','rows','mass','weighted_CE','conditional_CE')),'',
        'weighted CE是实际原目标中的质量加权贡献；conditional CE是槽内归一化平均。'
        'Full与Thin的目标C质量不同，不能只比较加权贡献就声称某类更好恢复。'
        '各槽只分解数据CE，整个分类器的L2项只计一次。','',
        '### 11.5 分类权重分块范数','',
        _table(material['norms'],('arm','block','count','squared_norm','regularization')),'',
        'H96/T11/Q60-POS权重范数和训练CE为已拟合模型的描述性账本，不是互信息或独立因果贡献。'
        '若这些诊断没有作为封存结果提供，报告标注缺失，不临时加载模型补算。','',
        '## 12. 历史端点重放、数值与恢复记录','',
        _table(historic,('arm','expected_F1_U','observed_F1_U','absolute_error','matches_at_1e12','diagnostic_only_not_model_selection')),'',
        'T-RR、T-P、S分别复用原RR、原SPB1 MIX-P及StrongPost。'
        '原风险指纹、参数／sidecar SHA及梯度先独立验收；上表旧成绩一致性只作端到端诊断，不用于选方法。','',
        _table(_records(replay)),'',
        '先导对历史SPB1 MIX-P sidecar的认证曾需适配：其内部没有参数sha256字段，'
        '但父全局模型回执直接认证参数和sidecar的SHA。仅对这一已注册格式，以完整任务、'
        '原指纹／数学上下文及原风险资格核验；内部SHA若存在却错误始终拒绝。'
        '该接口修订没有补白名单或改变模型／损失／权限／数值门，旧记录及快照保留。','',
        _table(_records(stops),('path','stage','phase','status','type','message','activity_seconds')),'',
        '## 13. 运行时间、CUDA与预算','',
        '| 项目 | 数值 |','| --- | --- |',
        '| 报告时累计活动 | %s |' % _duration(activity),
        '| 继承先导活动 | %s |' % _duration(inherited),
        '| 累计硬上限 | %s |' % _duration(hard),
        '| 保守预计门 | %s |' % _duration(gate),
        '| GPU平均利用率 | %s%% |' % _value(_first(gpu,('utilization_mean','mean_utilization_percent'))),
        '| GPU峰值利用率 | %s%% |' % _value(_first(gpu,('utilization_peak','max_utilization_percent'))),
        '| Torch峰值allocated | %s MiB |' % _value(gpu.get('torch_peak_allocated_MiB')),
        '| Torch峰值reserved | %s MiB |' % _value(gpu.get('torch_peak_reserved_MiB')),
        '| 设备显存采样峰值 | %s MiB |' % _value(_first(gpu,('device_memory_peak_MiB','max_device_memory_MiB'))),'',
        '累计上限2小时、预计门1.6小时包含已经发生的1029.731秒先导活动，'
        '本轮不额外注入300秒预估活动。真正发生的恢复、认证、求解、推理和收尾才计入活动。'
        '保守预计中的预留是预计项，不等于已经消耗的时间。最终精确累计见预算及完成回执。','',
        _table(task_timings,('task_id','source_task_id','prepare_seconds','old_audit_seconds',
                            'four_fit_wall_seconds','reuse_verification_seconds','total_seconds','new_fits','old_reused')),'',
        'GPU利用率包含认证／IO时段；原风险、求解和前向均使用CUDA64，'
        '不能以全进程平均占用低推断模型在CPU训练，也不为提高占用改变模型或数值轨迹。','',
        '## 14. 最终判断及结论边界','',
        _interpret(primary,stats),'',
        '本轮将C风险政策与U增广材料分开。F-P相对F-RR回答匹配C背景中的P增量，'
        '相对S回答整体强post用途，相对F-G回答配对生成监督差异。'
        'F-P相对T-P及四项交互分别回答C政策的总作用与它是否特别改变P相对RR的增量；不能互相替代。','',
        '完整源内评价仍基于同批、反复研究的18个query内容，区间条件于固定模型；'
        '它不是实际H新结果、外部盲测、跨日期或未见代理配置验证，也不覆盖Hy2／AnyTLS。'
        '不根据结果继续增大网络、beta搜索、改变U原始资源或增删已登记比较。','',
        '## 15. 完整产物入口','',
        '- '+_link(c.PLAN,'MPB1预登记实施计划'),
        '- '+_link(c.OUT/'full/contract.json','完整恢复合同'),
        '- '+_link(c.OUT/'full/models-complete.json','840端点全局模型封存'),
        '- '+_link(c.OUT/'full/predictions-complete.json','20160预测及标签后置屏障'),
        '- '+_link(c.OUT/'full/statistics/complete.json','派生统计及来源SHA'),
        '- '+_link(c.OUT/'full/statistics/primary-family.json','五项确认性比较'),
        '- '+_link(c.OUT/'full/statistics/error-flip-summary.csv','F-P错误修复与新增'),
        '- '+_link(c.OUT/'full/statistics/C-cost.csv','C业务代价'),'',
        '本报告只读取传入汇总与已封存派生JSON／CSV，未重新推理、评分、重采样或训练。','']
    if derived.notes:
        lines+=['### 报告接口可用性记录','',*['- '+note for note in derived.notes],'',
                '展示缺失不覆盖原科学产物，也不补造结果。','']
    if derived.loaded:
        lines+=['### 本报告消费的封存派生来源','',_table(derived.loaded,('path','sha256')),'']
    path=c.DOC/'full-source-complete-report.md'
    c.atomic(path,'\n'.join(lines).encode('utf-8'))
    return path
