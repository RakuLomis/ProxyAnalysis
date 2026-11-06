"""Render the KSI1 pilot's already sealed metadata; no numerical readers."""
from __future__ import annotations
import json
from pathlib import Path
import common as c

def _table(headers,rows):
    def cell(x):return str(x).replace('|','\\|').replace('\n',' ')
    return '\n'.join(['|'+'|'.join(headers)+'|','|'+'|'.join(['---']*len(headers))+'|',
        *['|'+'|'.join(cell(x) for x in row)+'|' for row in rows]])

def _f(value,places=6):
    return 'NA' if value is None else (f'{value:.{places}f}' if isinstance(value,(float,int)) else str(value))

def _json(value):return json.dumps(c.clean(value),ensure_ascii=False,sort_keys=True,indent=2)

def _query_records(roles):
    result=[]
    for row in roles:
        descriptor=row.get('query_diagnostic')
        if descriptor is None:continue
        path=c.ROOT/descriptor['path']
        c.require(path.absolute().is_relative_to(c.OUT.absolute()),'report reads own sealed query metadata only')
        value=c.auth_json(path,descriptor['sha256'],'own immutable offline query diagnostic, no tensors')
        c.require(value.get('passed') is True and value.get('new_business_fits',0)==0,'existing query diagnostic producer')
        result.append((row,value))
    return result

def _average(values):return sum(values)/len(values) if values else None

def _budget(roles,activity):
    training=[];loading=[];queries=[]
    for row in roles:
        md=row.get('metadata',{})
        seconds=md.get('training',{}).get('seconds')
        load=row.get('pack_load_seconds',md.get('pack_load_seconds'))
        query=row.get('query_seconds')
        if isinstance(seconds,(int,float)):training.append(float(seconds))
        if isinstance(load,(int,float)):loading.append(float(load))
        if isinstance(query,(int,float)):queries.append(float(query))
    means=dict(training_seconds=_average(training),single_pack_load_seconds=_average(loading),
        query_seconds_including_pilot_FD=_average(queries))
    ready=all(v is not None for v in means.values())
    value=dict(timed_training_roles=len(training),timed_loads=len(loading),timed_queries=len(queries),
        per_role_means=means,remaining_roles=108,new_finite_reference_tasks_in_remaining108=0,
        policy='one training response plus two load passes plus query; current FD query cost conservatively retained',
        reference_fit_time_not_extrapolated_to_remaining108=True,full_budget_not_authorized=True)
    if ready:
        seconds=means['training_seconds']+2*means['single_pack_load_seconds']+means['query_seconds_including_pilot_FD']
        value.update(raw_remaining_seconds=108*seconds,conservative_remaining_seconds=1.5*108*seconds+300.,
            conservative_cumulative_seconds=activity+1.5*108*seconds+300.,
            empirical_only_not_completion_guarantee=True)
    else:value['status']='incomplete per-phase timing; do not replace missing values with zero'
    return value

def render(summaryfile):
    source=c.ROOT/summaryfile if isinstance(summaryfile,str) and not __import__('pathlib').Path(summaryfile).is_absolute() else summaryfile
    data=c.read(source);p1=data.get('P1') or {};p1=p1.get('summary',p1)
    activity=float(data.get('activity_seconds',0.));roles=data.get('role_summaries',[])
    counts=data.get('scope_counts',{});perms=data.get('permissions',{});query_records=_query_records(roles)
    lines=['# KSI1：漂移核到分类训练信号的衔接——固定源内先导报告','',
        '日期：2026-11-04。本文汇总新先导已保存的结果，不覆盖KTA1的原分类、概率诊断、封存或停止记录。',
        '本轮是源内回溯诊断；实际H、H-pre、query-pre和目标U训练数值不进入执行。source-query-post及既有标签仅在训练侧方向封存后用于离线说明，不更新原模型、材料质量或新方法。','',
        '## 1. 状态与执行范围','',
        _table(['项目','记录'],[['执行通过',data.get('passed')],['状态',data.get('status')],
            ['累计活动秒',_f(activity,3)],['累计活动分钟',_f(activity/60,3)],
            ['报告输入',c.rel(source)],['来源摘要SHA',c.sha(source)],['角色结果条数',len(roles)],
            ['有限数值验证任务',data.get('reference_tasks',data.get('reference_task_count','见下表'))]]),'',
        '角色重复和视图不是独立样本。固定先导12角色的三端点输入应为864行角色访问预测；每项比较288个角色访问事件，实际不同访问与内容键以P1表为准。','',
        '作用域计数：','',f'```json\n{_json(counts)}\n```','',
        '## 2. 固定模型、材料及训练风险','',
        '继承KTA1的K00P、K11P、K11Pperm三个冻结端点。原材料为1488行：X144、A144、N1152（144父×M8）、T48。只比较原实际N数组，X/A/T、标签、质量和mu/scale保持原字节，不用R6的M64前八视图替代训练M8。',
        'N总质量为1/30，内部U/C各占一半。损失是原逐行质量加权CE之和；不再除以行数、父数、M8或类别数。保留167维输入、六类竞争、W-L2=.0025、bias不惩罚和原t=4坐标。','',
        '## 3. 冻结预测的概率、margin及错误翻转','']
    if p1:
        lines.extend([_table(['项目','记录'],[['角色数',p1.get('roles')],['原预测行',p1.get('source_prediction_rows')],
            ['比较行',p1.get('comparison_rows')],['每比较角色访问事件',p1.get('role_visit_events_per_comparison')],
            ['不同访问键',p1.get('distinct_visit_keys')],['不同内容键',p1.get('distinct_content_keys')],
            ['新增模型／bootstrap','0／0']]),''])
        rows=[]
        for row in p1.get('comparisons',[]):
            rows.append([row['candidate']+'−'+row['reference'],row['subset'],row['events'],
                row['repaired'],row['new_error'],_f(row['mean_delta_CE']),_f(row['mean_delta_margin']),
                row['margin_improved_without_repair']])
        lines.extend([_table(['比较','子集','事件','修复','新增错','ΔCE','Δmargin','margin改善未修复'],rows),'',
            'ΔCE为candidate−reference，负数表示损失下降；完整gross改善/损害和四格分母见P1/CE-change-by-transition.csv。margin为真类logit减最大其他类logit；零margin不能直接判为错误，仍沿用原first-argmax。','',
            '逐访问原概率、margin、竞争类别、U→C/C→U及内容/部署/mask表保存在P1目录。这些是同一批冻结预测的描述性拆解，没有新增F1区间或独立验证。',''])
    else:lines.extend(['P1尚未形成完整结果；参见状态和错误记录。',''])
    lines.extend(['## 4. 材料、梯度和曲率响应','',
        '固定K00接收器计算新旧N数据梯度差d。若直接使用原N质量，求解H0 v=−d；如果N先归一质量1，才另乘1/30。H0为原完整风险的1007维Hessian：1002个有L2的W参数加5个bias对比坐标。',
        '训练侧梯度/方向先封存，之后评估真实源内query的CE和logit变化。qᵀv是平滑CE的局部响应，不是F1导数；完整s=1端点仅用于核对一阶近似失配，不能拿终态正负强行验收局部导数。','',
        '各角色实际结果（包含数值资格、弱信号或未完成状态；未运行角色不按零影响计）：',''])
    for row in roles:
        role=row.get('scope_id',row.get('role_id',row.get('id','role'))) if isinstance(row,dict) else str(row)
        lines.extend(['### '+str(role),'',f'```json\n{_json(row)}\n```',''])
    if not roles:lines.extend(['本阶段尚无角色数值结果。',''])
    lines.extend(['### 已封存query响应与局部数值资格',''])
    if query_records:
        qrows=[];qual=[]
        for row,value in query_records:
            sid=row.get('role_id',row.get('scope_id','role'));fd=value.get('finite_checks',[])
            qual.append([sid,value.get('derivative_qualified',False),len(fd),
                sum(bool(x.get('derivative_passed')) for x in fd),sum(bool(x.get('weak_or_unresolved')) for x in fd),
                sum(bool(x.get('original_refined_center_stable')) for x in fd)])
            for item in value.get('summaries',[]):
                qrows.append([sid,item['arm'],item['subset'],_f(item.get('predicted_CE_derivative')),
                    _f(item.get('actual_full_CE_change')),_f(item.get('baseline_residual_CE_direction')),
                    _f(item.get('logit_relative_full_replacement_error')),_f(item.get('logit_full_replacement_cosine'))])
        lines.extend([_table(['角色','数值模块资格标志','FD记录','FD通过','弱/无法判定','原/精炼中心稳定'],qual),'',
            '表中数值模块标志原样引用；有限差分通过、弱信号、原/精炼中心一致性分列，不能把执行通过等同于可靠业务归因。完整逐步长记录见每角色query-diagnostic.json。','',
            _table(['角色','替换方向','子集','局部CE方向','完整端点ΔCE','基线残余梯度CE方向','全替换logit相对误差','全替换余弦'],qrows),'',
            '局部CE方向为qᵀv。完整端点ΔCE来自旧已封存参数；从s=0外推到s=1的误差不用于否决局部导数本身，也不能把该导数当F1导数。',''])
    else:lines.extend(['尚未形成封存后的query响应结果。未运行部分不计为零影响。',''])
    lines.extend(['## 5. 有限数值验证及解释门','',
        '固定12角色×两方向×s∈{.01,.02,.04}，最多72个混合点及12个共享中心精度核验任务，总计最多84。中间风险为2640行、正权重凸混合；不采用负s。原模型和旧结果不覆盖。',
        '右侧二阶差分使用h=.01/.02，参考风险和导数必须在同一精度中心计算。原分类1e−5驻点合格并不自动授予本次影响量精度资格；记录原残差Newton响应、方程残差、HVP、有限校正稳定性及弱信号。资格不通过时只关闭局部归因，不撤销冻结预测和材料诊断。','',
        '## 6. 权限、CUDA与实际计时','',f'```json\n{_json(perms)}\n```','',
        'CUDA采样：','',f'```json\n{_json(data.get("gpu",{}))}\n```','',
        '分项计时：','',f'```json\n{_json(data.get("timings",{}))}\n```','',
        '完整轮费用建议（仅按已记录的分项时间，不把72个先导参考拟合外推给108个剩余角色）：','',
        f'```json\n{_json(_budget(roles,activity))}\n```','',
        '上述外推仅在权限、来源及数值路径具备相应资格时用于预算建议；缺失计时不当作零成本，尚未授权完整轮。','',
        '## 7. 结论边界与下一节点','',
        '本先导用于核验真实M8重放、梯度/曲率计算和预算，不要求某项F1先赢，也不以找到“衔接是主要原因”为成功条件。诊断产生的父访问贡献和query标签不回写训练质量。',
        '完整120任务预算应根据分项实测及已接受端点复用量制定，不能把最多84个数值任务称为整轮成本。实际H及A1衔接干预未授权运行，后续须在完整诊断后另登记。',''])
    if data.get('error') is not None:lines.extend(['## 8. 停止原因','',f'```json\n{_json(data["error"])}\n```',''])
    target=c.DOC/'pilot-report-20261104.md';c.require(not c.fs(target).exists(),'new KSI1 pilot report, no old result overwrite')
    c.atomic(target,'\n'.join(lines).encode('utf8'))
    return dict(passed=True,report=c.descriptor(target),input_summary=c.descriptor(source),
        report_only=True,new_inference=0,new_training=0,new_statistics=0)
