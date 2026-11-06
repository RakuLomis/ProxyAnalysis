"""RFD1 P0--P2 report, built only from supplied derived metadata summaries."""
from __future__ import annotations

import json
import math

import common as c


def _get(sources,keys,default=None):
    if isinstance(sources,dict):sources=[sources]
    for source in sources:
        if isinstance(source,dict):
            for key in keys:
                if key in source and source[key] is not None:return source[key]
    return default


def _num(value,digits=5):
    if value is None:return '未提供汇总'
    if isinstance(value,bool):return '是' if value else '否'
    if isinstance(value,(dict,list,tuple)):return json.dumps(c.clean(value),ensure_ascii=False).replace('|','／')
    try:
        number=float(value)
        if not math.isfinite(number):return 'NA'
        if number and abs(number)<1e-5:return f'{number:.6e}'
        if number.is_integer():return str(int(number))
        return f'{number:.{digits}f}'
    except (TypeError,ValueError,OverflowError):return str(value).replace('|','／').replace('\n',' ')


def _duration(value):
    if value is None:return '未提供汇总'
    return _num(value,3)+'秒（'+_num(float(value)/60,2)+'分钟）'


def _records(value):
    if isinstance(value,(list,tuple)):return [v for v in value if isinstance(v,dict)]
    if isinstance(value,dict):return [dict(name=k,value=v) for k,v in value.items()]
    return []


def _table(rows,keys=None):
    rows=_records(rows)
    if not rows:return '本项尚未提供汇总，不将缺失字段解释为已经通过。'
    fields=list(dict.fromkeys(k for row in rows for k in row))
    if keys:fields=[key for key in keys if key in fields]
    if not fields:return '未提供相应字段。'
    result=['| '+' | '.join(fields)+' |','| '+' | '.join('---' for _ in fields)+' |']
    result.extend('| '+' | '.join(_num(row.get(k)) for k in fields)+' |' for row in rows)
    return '\n'.join(result)


def _scalars(value,prefix=''):
    rows=[]
    if isinstance(value,dict):
        for key,item in value.items():
            name=prefix+'.'+str(key) if prefix else str(key)
            if item is None or isinstance(item,(str,int,float,bool)):rows.append(dict(field=name,value=item))
            elif isinstance(item,dict) and name.count('.')<2:rows+=_scalars(item,name)
    return rows


def build(summary,timing,phases,forecast,acceptance):
    """No model, training tensor, query or H package is opened by this writer."""
    summary=summary or {};acceptance=acceptance or {};forecast=forecast or {}
    timing=[] if timing is None else timing;phases=[] if phases is None else phases
    sources=[summary,acceptance]
    counts=_get(sources,('counts','endpoint_counts'),{})
    sources+=[counts]
    status=_get(sources,('status','state'),'状态以执行回执为准')
    passed=_get(sources,('passed',),False)
    activity=_get(sources,('activity_seconds','cumulative_activity_seconds'))
    limit=_get(sources,('pilot_limit_seconds','hard_seconds','pilot_hard_seconds'),3600.)
    error=_get(sources,('error','stop_reason'))
    gpu=_get(sources,('gpu','gpu_summary'),{})
    text=['# RFD1 P0—P2工程、权限与预算报告','','日期：2026-10-30。','',
          f'执行状态：**{status}**；传入总体验收：**{_num(passed)}**。',
          '本报告只消费本轮调用方已整理的汇总。P0—P2不读取任何本轮source-query或H数值、不评分业务、不以局部F1放行；完整实验仍待用户确认。','',
          '## 1. 本轮问题与固定设计','',
          'RFD1分解L-P与F-P之间四项已登记风险因素：C生成替换开关、U生成5%／50%剂量、U其余真实风险OLD／RR配方、U生成native／RR均值位置。16个P组合加S-4、RR-0、OLD-0、G-LP4、G-FP，共21规则。',
          '本轮研究对象是完整六分类训练风险的归因，不把16格中的最高点事后升级为新主算法。全部167维输入、M8、冻结生成核、原尺度、t=4、L2=.0025及bias不惩罚保持不变。',
          '源内各scope有两源144次访问＋目标C48次，合法训练192次；外层三源288次＋目标C64次，合法训练352次。分类单位是父访问，内部连接、两侧、重复和M8均随内容整体划分。','',
          '## 2. 权限及跨层屏障','',
          '实际目标U训练pre/post、query-pre与H-pre持续禁止。先导只使用合法训练能力、元数据及纯人工工程夹具；不借父外层参数或外层核补源内作用域。',
          '完整执行的顺序固定为：两层全部3780模型端点认证封存→两层post统一预测→全部90720无标签预测封存→各层分别解锁标签及评分。不能先看source成绩后删改outer矩阵。','',
          '| 能力 | 实际读取计数 |','| --- | ---: |']
    for label,keys in [('source-query-post',('source_query_post_reads','actual_source_query_post_reads')),
        ('source-query标签',('source_query_label_reads','actual_source_query_label_reads')),
        ('source/query-pre',('source_query_pre_reads','query_pre_reads')),
        ('H-post',('actual_H_post_reads','H_post_reads')),('H标签',('actual_H_label_reads','H_label_reads')),
        ('H-pre',('actual_H_pre_reads','H_pre_reads')),('目标U训练数值',('target_U_training_numeric_reads',))]:
        value=_get(sources,keys);text.append('| '+label+' | '+_num(value)+' |')
        if value is not None:c.require(int(value)==0,'RFD1 pilot report cannot certify observed held read '+label)
    text+=['','缺失计数字段只显示“未提供汇总”。不能把没有记录等同于审计为零，不能事后补写历史访问日志。','',
          '## 3. P0材料与角点认证','',
          '默认认证复用TD1源内每scope全六类P/G native M8缓存，各1152行；外层沿用原CC1全六类M8各2304行。不调用生成器、不新增C生成；如默认缓存无法认证，应按登记边界停止，不能静默改为外层核或重采样。',
          'P-R/G-R只对U加各自业务常量，使其均值匹配原RR。P/G减去自己的生成均值；RR使用原CORAL及冻结Post_delta。位置因子必须保持父内／父间中心化数组，且重放历史F-P/F-G实际U材料。',
          'source的L-P-4角点是本轮新建1488行风险，历史没有同作用域、已真实query过的L-P-4端点可引用。其验收是独立逐类配方展开、尺度和充分求解；不能伪造旧预测重放，尤其不能借父外层L-P模型。外层对应2944行L-P-4与1312行F-P，才执行已有认证端点的原材料、目标及梯度重放。',
          '每类质量固定1/6、总质量1，不再除行数；生成占比原LP为C类2.5%、U类5%、全目标1/30，FP为U类50%、全目标1/6，分母不能混用。','',
          '### 材料、来源与数值验收汇总','',_table(_scalars(acceptance),('field','value')),'',
          '## 4. 先导名单、复用与实际拟合','',
          '名单固定为原source f0×i0四角色×三mask共12任务，加outer f0全部12角色与四个历史t1角色共16，合计28scope×21＝588逻辑端点；不根据业务结果挑名单。',
          '基础兼容候选为source每scope4旧／17新、outer每scope5旧／16新：先导最多460新＋128旧，全轮最多3000新＋780旧。若额外56个原生t4的G-LP4严格认证成功，理论可降至全轮2944新＋836旧、先导448新＋140旧；该优化是否激活只能按本次实际验收，不能预先宣称。','',
          '| 实际计数项 | 传入汇总 |','| --- | ---: |']
    for label,keys in [('已完成scope',('scopes_completed','completed_scopes','pilot_scopes','roles_completed')),
        ('已完成source任务',('source_scopes_completed','source_tasks_completed','pilot_source_scopes')),
        ('已完成outer角色',('outer_scopes_completed','outer_roles_completed','pilot_outer_scopes')),
        ('逻辑端点',('logical_models','logical_endpoints','models')),
        ('新科学模型',('new_scientific_models','scoped_new_models','owned_models')),
        ('本次会话实际新拟合',('actual_session_new_fits','actual_session_fits','new_fits')),
        ('旧认证端点',('old_reused','old_models','reused_models','old_reference_models')),
        ('额外Group复用激活',('extra_G_reuse_activated','extra_group_reuse_activated'))]:
        text.append('| '+label+' | '+_num(_get(sources,keys))+' |')
    text+=['','端点个数、实际优化器调用、兼容复用、逻辑别名与重试分别记账。尚未拟合的端点不默认为回退。已有端点只能在成员、标签、质量、坐标、正则、目标及求解定义的完整指纹通过后复用；F1或臂名相同不能认证材料等价。','',
          '## 5. 工程与数值边界','',
          '全部新读出为CUDA float64的167→6多项LR，原零初始化、可逆预条件化，L2仍施于原W，bias无惩罚。NR2为最多1024次LBFGS＋32次Newton，4000次迭代／20000次函数评价；原坐标最大梯度≤1e−5，独立目标／梯度重放误差各<1e−10。',
          '21规则的有理数质量、行数、四因子不变量、七contrast单位及人工跨层屏障单独验收。E主效应每格系数±1/8；交互每格±1/4，f=c×d应得到I_CD=1。主效应之和不是LP→FP角点差，不能作唯一责任百分比分摊。',
          '没有MSE、trace、训练CE或source业务分数放行门；工程通过不代表下游分类有收益。','',
          '## 6. 详细计时、累计预算与CUDA','',
          '- 本轮累计活动：'+_duration(activity)+'。',
          '- 独立先导累计上限：'+_duration(limit)+'。',
          '- 源码接入、认证、人工工程、28scope拟合／回读、停止修复及报告收尾均计入；不能把并行线程时间相加冒充墙时。','',
          _table(_scalars(gpu),('field','value')),'',
          '来源认证、文件哈希、原风险回读与CPU线搜索控制会形成GPU空档；本轮不以增加未登记模型或改精度来制造利用率。','',
          '### 逐scope计时','',_table(timing),
          '','### 阶段计时','',_table(phases),
          '','## 7. 完整轮预算建议与确认节点','',
          '完整scope为120源内＋60外层，共3780逻辑模型；source60480、outer30240条预测，总90720。两个层级分别为18／30独立内容、288／480唯一访问，不能把角色、八视图或复用端点当新增独立样本。',
          '拟议完整累计硬上限8小时、保守预计门6.4小时，包含先导；这是待用户确认的新预算，不沿用历史轮次余额，也不是承诺耗时。','',
          _table(_scalars(forecast),('field','value')),'',
          '预计必须覆盖剩余不同形状scope、冷认证／热恢复、最慢部署、全部风险及诊断、两层封存／推理／bootstrap与收尾储备。先导计时不齐全或工程未通过时，不以粗估自动启动完整轮。若默认全缓存失败，额外物化权限及成本须单独登记。','',
          '## 8. 未来统计及本阶段结论边界','',
          '未来每层在部署×mask内先合并该层内容折的完整六类CM，再算U/C/all F1，并等权汇总。四平均主效应和三交互各层独立组成七项家族，双侧99.285714%、10000次业务分层共享内容簇bootstrap，seed2026103007；source18内容每业务3、outer30每业务5。两个家族不拼池，也不声明全14项联合0.05保证。',
          'C代价按相对S-4及L-P-4完整报告，总体允许损失1个百分点、每部署2个百分点，是实践筛查而非统计非劣或逐角色启用门。Group只在两个端点作控制，不据此覆盖全部16格的精确身份归因。',
          '本先导没有真实query/H分类结果。工程与预算资格只说明能否进入预登记的完整实验；最高点估计、局部几何改善和角点重放都不构成新算法效力证据。旧结果、原停止及审计缺口保持原状。','']
    if error:text+=['## 本次停止信息','','```json',json.dumps(c.clean(error),ensure_ascii=False,indent=2),'```','']
    path=c.DOC/'P0-P2-engineering-and-budget-report.md';c.atomic(path,'\n'.join(text).encode('utf-8'))
    return path.resolve()
