"""Human-readable NLS1 pilot report from sealed JSON only, no model decoding."""
from __future__ import annotations
import csv
from io import StringIO
import json
from pathlib import Path
import time
import common as c

REPORT='pilot-report-20261104.md'

def _n(value):
    if isinstance(value,float):return f'{value:.8g}'
    if isinstance(value,dict):return json.dumps(c.clean(value),ensure_ascii=False,sort_keys=True)
    return value

def _table(headers,rows):
    def cell(v):return str(_n(v)).replace('|','\\|').replace('\n',' ')
    return '\n'.join(['|'+'|'.join(headers)+'|','|'+'|'.join(['---']*len(headers))+'|',
        *['|'+'|'.join(cell(v) for v in row)+'|' for row in rows]])

def _flatten(value,prefix=''):
    out={}
    for key,item in value.items():
        name=prefix+str(key)
        if isinstance(item,dict):out.update(_flatten(item,name+'.'))
        elif isinstance(item,(list,tuple)):out[name]=json.dumps(c.clean(item),ensure_ascii=False)
        else:out[name]=item
    return out

def _csv(path,rows):
    flat=[_flatten(r) for r in rows];fields=list(dict.fromkeys(k for r in flat for k in r))
    stream=StringIO(newline='');w=csv.DictWriter(stream,fieldnames=fields);w.writeheader();w.writerows(flat)
    c.require(not c.fs(path).exists(),'new pilot report attachment; no overwrite')
    c.atomic(path,stream.getvalue().encode('utf-8-sig'));return c.descriptor(path)

def render(summarypath,verification=None):
    started=time.perf_counter();source=Path(summarypath)
    if not source.is_absolute():source=c.ROOT/source
    c.require(source.absolute().is_relative_to(c.OUT.absolute()) and source.suffix=='.json','own summary JSON only')
    s=c.read(source);proof=verification or s.get('verification',{})
    c.require(proof.get('passed') is True,'report requires independent accepted metadata/hash verification')
    rows=proof.get('endpoint_rows',[]);roles=proof.get('role_rows',[])
    c.require(len(rows)==36 and len(roles)==12,'fixed12 pilot report; not complete120 claim')
    forecast=s.get('forecast',s.get('budget_forecast',{}))
    files=[_csv(c.OUT/'report-tables/pilot-endpoints.csv',rows),_csv(c.OUT/'report-tables/pilot-role-times.csv',roles)]
    fields=['scope_id','kernel','accepted','objective','max_gradient','objective_replay_error','gradient_replay_error',
        'lbfgs_updates','newton_updates','function_evaluations','seconds']
    lines=['# NLS1：仅生成槽低温损失——P0—P1工程及预算先导报告','',
        '日期：2026-11-04。本轮仅实施固定12个源内任务的工程和数值先导，尚未完成120任务业务实验；未读取source-query，不存在本轮F1、CE或Brier业务结果。','',
        '## 1. 研究设计与唯一改动','',
        '生成器、实际M8、167维H96/T11/Q60坐标、原训练行与质量、t=4和六类线性分类器全部固定。仅N槽采用τ=0.25的缩放CE，X/A/T仍为普通CE。','',
        r'$$J=\sum_{i\notin N}w_i CE(z_i,y_i)+\sum_{i\in N}w_i\,[0.25\,CE(z_i/0.25,y_i)]+0.0025\|W\|_F^2.$$','',
        'bias不惩罚；外乘τ保留，因此logits梯度为softmax(z/τ)−onehot(y)，没有额外统一乘4。Hessian的N协方差权重为w/τ，目标保持凸，但竞争梯度方向和范数都可能变化。推理仍使用原z及softmax(z)，不除以0.25。','',
        '零logits处，仅因目标定义改变，N总质量1/30对应的损失就减少约0.044794。新旧目标绝对值不可用于判定方法胜负；驻点验收针对各自目标，共同原CE风险仅另作重放诊断。','',
        '## 2. 固定矩阵、权限和实际完成范围','',
        _table(['项目','先导','完整轮计划'],[
            ['源内角色',12,120],['三核','K00P / K11P / K11Pperm','相同'],['新A1 LR',proof.get('accepted_new_models'),360],
            ['已核验A0精确别名',proof.get('A0_aliases'),360],['已核验S精确别名',proof.get('S_aliases'),120],
            ['剩余新拟合','未启动',324],['新生成',0,0],['source-query读取',0,'全部模型封存后'],
            ['实际H／query-pre／目标U训练数值',0,0]]),'',
        '每角色使用原1488行：X144、A144、N1152、T48。N由144父访问×M8组成，认证区间[288,1440)，总质量1/30；全部六类总质量各1/6。只对认证N成员降温，不按C/U、错误状态或query信息选行。','',
        '完整轮七管线为三核×A0/A1加S，计划360新拟合＋480旧端点复用；完整20,160条角色访问预测中8,640条为新A1。先导36个新模型不是36个独立数据任务。','',
        '## 3. 工程及独立验收','',
        _table(['门','记录'],[['执行状态',s.get('status')],['独立metadata/hash核验',proof.get('passed')],
            ['原数值门保持',proof.get('unchanged_numerical_thresholds')],['新目标接受模型',len(rows)],
            ['模型载荷核验','仅封存SHA；报告/核验器不解码张量'],['形状/驻点来源','数值生产者审计元数据，经独立JSON及封存链核对'],
            ['模型形状',[6,167]],['bias形状',[6]],['推理温度',1],['source-query、旧评分预测解码',0]]),'',
        '新目标的值、解析梯度与AD/HVP、τ=1旧风险等价、N成员mask和无N的S别名由工程产物单独保存。metadata-only核验不冒称重新计算模型参数梯度；它核对接受日志、配置、来源和每端点文件封存。','',
        '## 4. 36个新模型的数值验收','',
        '固定政策：max_iter=4000、max_eval=20000、LBFGS最多1024更新及Newton最多32更新；新目标原坐标最大梯度≤1e−5，独立目标和梯度重放误差均<1e−10。所有三核同政策、零参数初始化。','',
        _table(fields,[[r.get(k,'NA') for k in fields] for r in rows]),'',
        '各端点完整来源、目标/材料/mask指纹、原CE读回与求解成本见CSV附件。原CE梯度不再驻点并不构成新目标数值失败；同样，新目标驻点合格不构成业务有效证据。','',
        '## 5. CUDA与阶段计时','']
    for key in ('gpu','timings','resources'):
        lines.extend(['### '+key,'','```json',json.dumps(c.clean(s.get(key,{})),ensure_ascii=False,sort_keys=True,indent=2),'```',''])
    lines.extend(['### 角色加载与求解墙钟','',_table(['角色','加载秒','训练墙钟秒'],
        [[r.get('role_id'),r.get('load_seconds'),r.get('training_wall_seconds')] for r in roles]),'',
        '四持久工作线程/四CUDA streams按模型并发；显存低不等于计算错误。小凸模型、线搜索同步、来源认证和I/O会限制平均占用；不通过扩大模型或科学矩阵填满显存。CUDA数值窗口与全活动平均应分别阅读。','',
        '## 6. 活动预算、剩余矩阵与建议','',
        _table(['项目','记录'],[['本轮累计活动秒',s.get('activity_seconds')],['先导硬限秒',3600],['收尾预留秒',300],
            ['剩余新LR',324],['预计剩余秒',forecast.get('predicted_remaining_seconds')],
            ['保守剩余秒',forecast.get('conservative_remaining_seconds')],
            ['保守累计秒',forecast.get('conservative_cumulative_seconds')],
            ['建议完整硬限秒',forecast.get('proposed_full_hard_seconds',forecast.get('proposed_hard_seconds'))],
            ['建议保守门秒',forecast.get('proposed_full_conservative_seconds',forecast.get('proposed_conservative_gate_seconds'))]]),'',
        '完整轮预算须包含本轮已经发生的先导活动，并另计剩余324模型、作用域认证/初始化、旧端点复用、新推理、标签释放、共享内容bootstrap和报告。并行工作耗时不重复相加；预算建议不是完成时长保证。完整轮仍等待用户确认。','',
        '## 7. 数据权限与封存','',
        '```json',json.dumps(c.clean(s.get('permissions',{})),ensure_ascii=False,sort_keys=True,indent=2),'```','',
        '先导不读取真实source-query输入/标签，不解码旧已评分预测，不读取实际H、H-pre、query-pre和目标U训练数值。所有旧模型、生成器、停止记录和科学分数保持不变。','',
        '## 8. 下一阶段与结论边界','',
        '本轮只裁决实现、来源、数值与预算能否支持完整矩阵，不以先导F1/MSE正向作为放行门。先导通过后，核验复用36个新端点，补324个；全部360新模型和480旧引用封存后，才执行post-only推理及统一评分。','',
        '完整轮五项主比较为K11-A1相对旧K00-A0、自身A0、同温度K00-A1、同温度PERM-A1，以及核×损失交互项。使用同内容簇重采样，并报告相对K00-A0与S的C代价、CE/Brier及错误翻转。仅某个损失主效应正向，不足以证明特别利用新增关联；这仍是同批历史数据的源内内部评价。','',
        '## 9. 完整附件',''])
    for desc in files:lines.append('- ['+Path(desc['path']).name+']('+str(c.ROOT/desc['path']).replace('\\','/')+')')
    lines.extend(['','输入摘要：`'+c.rel(source)+'`；SHA：`'+c.sha(source)+'`。',''])
    if s.get('error'):lines.extend(['## 本轮停止记录','',json.dumps(s['error'],ensure_ascii=False,indent=2),''])
    target=c.DOC/REPORT;c.require(not c.fs(target).exists(),'new pilot report; no historical overwrite')
    c.atomic(target,'\n'.join(lines).encode('utf8'))
    return dict(passed=True,report=c.descriptor(target),attachments=files,metadata_only=True,
        tensor_decodes=0,new_training=0,query_reads=0,seconds=time.perf_counter()-started)

def engineering():
    c.require(_table(['a'],[['x|y']]).count('\\|')==1,'Markdown escaping')
    c.require(_flatten(dict(a=dict(b=1)))=={'a.b':1},'complete nested audit CSV')
    return dict(passed=True,synthetic_only=True,metadata_only=True,tensor_decodes=0,new_training=0,query_reads=0)
