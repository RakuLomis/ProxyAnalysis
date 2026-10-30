"""MPB1-H1 engineering report from caller-supplied frozen summaries only.

No model, training dataset, H package, query values or historical result table
is read here. This writer owns only its Markdown output and its digest.
"""
from __future__ import annotations

import json
import math

import common


def _get(sources,keys,default=None):
    for source in sources:
        if isinstance(source,dict):
            for key in keys:
                if key in source and source[key] is not None:return source[key]
    return default


def _number(value,digits=3):
    if value is None:return '未提供汇总'
    if isinstance(value,bool):return '是' if value else '否'
    try:
        value=float(value)
        if not math.isfinite(value):return 'NA'
        if value!=0 and abs(value)<1e-5:return f'{value:.6e}'
        return f'{value:.{digits}f}'
    except (TypeError,ValueError):return str(value).replace('|','／').replace('\n',' ')


def _duration(value):
    if value is None:return '未提供汇总'
    return _number(value)+'秒（'+_number(float(value)/60,2)+'分钟）'


def _scalars(value,prefix=''):
    rows=[]
    if isinstance(value,dict):
        for key,item in value.items():
            name=prefix+'.'+str(key) if prefix else str(key)
            if item is None or isinstance(item,(str,int,float,bool)):
                rows.append((name,item))
            elif isinstance(item,dict) and len(name.split('.'))<3:
                rows.extend(_scalars(item,name))
    return rows


def build(summary,timings,phases,forecast,acceptance):
    """Write one detailed P0/P1 report; H and full execution remain unopened."""
    summary={} if summary is None else summary
    acceptance={} if acceptance is None else acceptance
    timings=[] if timings is None else timings
    phases=[] if phases is None else phases
    forecast={} if forecast is None else forecast
    sources=[summary,acceptance]
    status=_get(sources,('status','state'), '状态以验收记录为准')
    error=_get(sources,('error','stop_reason'))
    completed=_get(sources,('completed_roles','roles_completed','pilot_roles_completed'),len(timings))
    activity=_get(sources,('activity_seconds','cumulative_activity_seconds','elapsed_seconds'))
    hard=_get(sources,('pilot_limit_seconds','pilot_hard_seconds','hard_seconds'),3600.)
    gpu=_get(sources,('gpu','gpu_summary'),{})
    numerical=_get(sources,('numerical_acceptance','optimizer_acceptance','numeric'),{})
    counts=_get(sources,('counts','endpoint_counts'),{})
    nested=[summary,acceptance,counts]
    path=common.DOC/'P0-P1-engineering-and-budget-report.md'
    common.DOC.mkdir(parents=True,exist_ok=True)
    rows=['# MPB1-H1 P0—P1工程、权限与预算先导报告','',
        '日期：2026-10-30。','',f'执行状态：**{status}**。',
        '本报告只整理调用方提供的封存汇总。先导不读取各角色的H数值、不进行H试评分；完整实验仍待用户确认。','',
        '## 1. 固定实验与本轮权限','',
        '将源内已冻结的Full-C＋半RR／半P训练风险迁移到原60个外层角色。β固定0.5，Z167-POS＝H96＋T11＋Q60-POS；新方法及匹配控制固定t=4，六类线性LR、原尺度及NR2数值门保持不变。',
        '训练使用各角色允许的三源288次访问及目标C64次访问；该角色目标U训练两侧数值和H-pre持续禁止。H-post只能在全60角色模型端点封存后开放，H标签只能在全部逻辑预测封存后开放。',
        '角色之间采用各自内容折及作用域，不共享跨角色学习得到的参数。所谓先导“0 H读取”指未打开各角色H能力包，不声称一个全局内容从未在其他合法训练角色中出现。','',
        '### 实际读取计数','',
        '| 能力 | 实际事件数 |','| --- | ---: |']
    for label,keys in [
        ('H-post',('actual_H_post_reads','H_post_reads')),
        ('H标签',('actual_H_label_reads','H_label_reads')),
        ('H-pre',('actual_H_pre_reads','H_pre_reads')),
        ('目标U训练数值',('target_U_training_numeric_reads',))]:
        value=_get(sources,keys)
        rows.append(f'| {label} | {_number(value,0)} |')
        if value is not None:
            common.require(int(value)==0,'MPB1-H1 pilot report cannot certify prohibited read: '+label)
    rows+=['','缺失计数字段显示“未提供汇总”，不能自动将缺失记录解释为已审计的零。所有历史停止、修复及审计缺口由执行记录保留，本报告不补造历史事件。','',
        '## 2. 历史正则与七个逻辑臂','',
        '历史60角色的S／L-P原生t为56个t=4、4个t=1。新S-4／L-P-4只有在原生t=4且风险、坐标、参数及来源均相同时才建立精确别名；四个t=1角色在原训练材料上以t=4另行拟合。历史参数及原t=1目标不改写。',
        '本轮保留F-P、F-RR、F-G、S-4、L-P-4、S-legacy、L-P-legacy。既检验匹配正则，也直接对照历史完整管线，不根据H结果选择更弱的版本。',
        'L-P沿用原全六类small风险，2944行；不能改成仅U的生成材料。RR保留其原CORAL与Post_delta，不重算映射。','',
        '| 逻辑臂 | 每角色风险行数 | 先导用途 |','| --- | ---: | --- |',
        '| F-P／F-G | 1312 | 固定Full-C448＋RR-U96＋生成U768 |',
        '| F-RR | 544 | 同Full-C448＋RR-U96 |',
        '| S-4／S-legacy | 640 | 匹配正则与历史强post控制 |',
        '| L-P-4／L-P-legacy | 2944 | 匹配正则与历史small配对控制 |','',
        'Full-C中source-C raw／CORAL各192行、每行1/1152；真实C64行、每行1/192。U混合为RR96行每行1/576、生成768行每行1/4608；F-RR的RR-U每行1/288。总质量1、六类各1/6；损失不再除行数，bias不加L2。','',
        '## 3. 先导范围与实际端点','',
        '先导固定f0全部12角色，再加原生t=1的4个角色，共16个互异角色。它们按正则身份预登记，不按H表现选择。','',
        '| 计数 | 计划上限／固定数 | 本次提供的实际汇总 |','| --- | ---: | ---: |',
        f'| 已完成角色 | 16 | {_number(completed,0)} |',
        f'| 新科学模型（含已核验复用） | 56＝48主模型＋8匹配控制 | {_number(_get(nested,("new_scientific_models","new_fits","actual_new_fits","new_model_fits")),0)} |',
        f'| 本次会话实际新拟合 | 可因兼容复用而少于56 | {_number(_get(nested,("actual_session_new_fits",)),0)} |',
        f'| legacy唯一参数 | 32 | {_number(_get(nested,("legacy_models","legacy_unique_models","old_reused")),0)} |',
        f'| 匹配逻辑别名 | 24 | {_number(_get(nested,("exact_aliases","aliases","logical_aliases","matched_aliases")),0)} |',
        f'| 逻辑端点 | 112 | {_number(_get(nested,("logical_endpoints","logical_models")),0)} |',
        f'| 唯一参数端点 | 最多88 | {_number(_get(nested,("unique_models","physical_models","unique_endpoints")),0)} |','',
        '全轮计划为420逻辑端点；在全部历史兼容核验通过时，最多188新拟合＋120历史唯一模型＝308不同参数，另112个精确逻辑别名。先导通过后剩44角色最多新增132个主模型。别名不是额外训练或额外独立证据。','',
        '## 4. 工程、数值与屏障验收','',
        '验收只涉及来源、成员、材料、质量、CUDA数值、启动与收尾；没有先导F1放行门。充分训练目标仍为原带权CE＋原W上的L2，保留1024次LBFGS＋最多32次Newton、4000次迭代／20000次函数评价的统一政策。原坐标最大梯度≤1e−5，目标及梯度独立重放误差各<1e−10。',
        '历史t=1参照按其原0.001目标核验；新t=4和匹配控制按0.0025目标核验，不能用错误目标拒绝旧模型。',
        '屏障顺序固定为：全60角色逻辑模型封存→H-post统一推理→全10080逻辑预测封存→H标签评分。P0/P1只走模型侧。','',
        '| 验收字段 | 传入值 |','| --- | --- |']
    for key,value in _scalars(acceptance):rows.append(f'| {key} | {_number(value,10) if isinstance(value,float) else _number(value)} |')
    if numerical:
        rows+=['','### 数值重放汇总','', '| 字段 | 值 |','| --- | --- |']
        for key,value in _scalars(numerical):rows.append(f'| {key} | {_number(value,12)} |')
    if error:
        rows+=['','### 停止与保留状态','',
               '当前存在停止／错误信息，不能仅凭端点文件存在就将P1判为通过。已通过的封存与原停止记录保留。',
               '```json',json.dumps(error,ensure_ascii=False,indent=2,default=str),'```']
    rows+=['','## 5. 详细计时与CUDA','',
        f'- 累计活动：{_duration(activity)}。',f'- 当前累计先导硬上限：{_duration(hard)}。',
        '- 先导、接口停止、修复、源码交接及报告收尾都计入同一累计活动台账；不能把并行求解的线程时间相加冒充墙时，也不能只按GPU活跃秒计费。','',
        '| GPU指标 | 汇总 |','| --- | --- |']
    for label,keys in [
        ('设备',('device','name')),
        ('利用率均值（%）',('utilization_mean','mean_utilization_percent','mean_utilization')),
        ('利用率峰值（%）',('utilization_peak','max_utilization_percent','peak_utilization')),
        ('Torch峰值allocated（MiB）',('torch_peak_allocated_MiB','peak_allocated_MiB')),
        ('Torch峰值reserved（MiB）',('torch_peak_reserved_MiB','peak_reserved_MiB')),
        ('整卡占用峰值（MiB）',('device_memory_peak_MiB','max_device_memory_MiB'))]:
        rows.append(f'| {label} | {_number(_get([gpu],keys))} |')
    rows+=['','采用Pytorch312既有依赖及pandas／Arrow先于Torch的启动顺序，数值使用CUDA float64。来源认证、材料解包、哈希／文件封存与CPU控制会产生GPU空档；低平均利用率本身不代表训练无效。设备占用可能包含其他进程。','',
        '### 逐角色计时','', '| 角色 | 新拟合 | 别名 | legacy | 总墙时（秒） |','| --- | ---: | ---: | ---: | ---: |']
    for item in timings:
        if not isinstance(item,dict):continue
        rid=_get([item],('role_id','task_id','id'),'未提供角色ID')
        total=_get([item],('total_seconds','scope_seconds','seconds','wall_seconds'))
        rows.append(f'| {rid} | {_number(_get([item],("new_fits","actual_new_fits")),0)} | '
                    f'{_number(_get([item],("exact_aliases","aliases","logical_aliases")),0)} | '
                    f'{_number(_get([item],("legacy_models","legacy_unique_models","old_reused")),0)} | {_number(total)} |')
    rows+=['','### 阶段计时','', '| 阶段 | 状态 | 秒 |','| --- | --- | ---: |']
    for item in phases:
        if isinstance(item,dict):
            rows.append(f'| {_get([item],("phase","name","stage"),"未提供阶段名")} | '
                        f'{_get([item],("status","state"),"见验收记录")} | '
                        f'{_number(_get([item],("seconds","wall_seconds","elapsed_seconds")))} |')
    rows+=['','## 6. 完整实验预计与确认节点','',
        '完整运行仍待用户确认。本报告给出的是先导估计，不是已经完成的H评价，也不把源内约80.67%的结果当成外层结果。','',
        '| 预计字段 | 传入值 |','| --- | --- |']
    for key,value in _scalars(forecast):rows.append(f'| {key} | {_number(value)} |')
    if not forecast:rows.append('| 状态 | 尚未提供通过验收的完整预计 |')
    rows+=['','上述预计字段只描述计时估计，不替代工程验收；即使计时已齐全，工程未通过时也不能据此启动完整轮。预计应覆盖剩余44角色、最慢材料／求解形状、旧参数核验、全局模型封存、H-post推理、统计与收尾储备。2944行LP控制及冷资产认证不可按模型数简单忽略。完整预算须包含已发生的全部先导活动。',
        '后续若执行H评价，预登记六项F-P对照使用一个99.1666667%家族，共享30内容、六业务各五内容的10000次分层bootstrap；实践主参照为S-legacy，C总体F1损失不超过1个百分点、各部署不超过2个百分点。',
        'H曾在历史研究中使用。本轮是固定方案的完整内部外层验证，不是首次外部盲测。源内P/G差异不显著、U准确率与概率质量可能和F1不同步，后续必须完整报告CE、Brier、修复／新增错误及C↔U方向，不能只列最高F1。','',
        '## 7. 本阶段结论边界','',
        '工程和预算验收通过，只表明具备进入下一阶段的条件；它没有证明F-P会超过历史84.16%或85.90%，没有建立精确身份的新增业务效力，也没有执行实际H分类。',
        '源码、材料、模型、数据权限及数值门若需要改变，应单独登记；普通可逆接口修复也须保留原停止与恢复链，不覆盖旧结果。','']
    markdown='\n'.join(rows)
    common.atomic(path,markdown.encode('utf-8'))
    return path.resolve()
