"""Render a bounded fine-solution stability review from own JSON metadata only.

No Torch, NumPy, Arrow, model, feature or reference tensor is imported/read.
The report distinguishes execution, verified fine solutions and qualification
of the original frozen-model response; it never rewrites the old144 gates.
"""
from __future__ import annotations
from pathlib import Path
import importlib.util
import json
import time
import uuid
import common as c

SUBDIR='stability-sr1'
REPORT='stability-sr1-report-20261104.md'
FORBIDDEN=('H_reads','actual_H_reads','actual_H_pre_reads','H_pre_reads','query_pre_reads',
           'target_U_training_numeric_reads','target_U_train_reads')


def _table(headers,rows):
    def cell(value):return str(value).replace('|','\\|').replace('\n',' ')
    return '\n'.join(['|'+'|'.join(headers)+'|','|'+'|'.join(['---']*len(headers))+'|',
        *['|'+'|'.join(cell(v) for v in row)+'|' for row in rows]])


def _json(value):return json.dumps(c.clean(value),ensure_ascii=False,sort_keys=True,indent=2)


def _number(value):return f'{value:.6g}' if isinstance(value,(int,float)) and not isinstance(value,bool) else value


def _zero(value):
    if isinstance(value,dict):
        for key,item in value.items():
            if key in FORBIDDEN:c.require(item==0,'stability report refuses forbidden-read evidence '+key)
            _zero(item)
    elif isinstance(value,(list,tuple)):
        for item in value:_zero(item)


def _metadata(path,sha=None):
    p=Path(path)
    if not p.is_absolute():p=c.ROOT/p
    c.require(p.absolute().is_relative_to((c.OUT/SUBDIR).absolute()),'report reads only own stability JSON metadata')
    c.require(p.suffix=='.json','stability report does not load tensor/data payloads')
    return c.auth_json(p,sha,'own sealed stability review metadata') if sha is not None else c.read(p)


def _roles(summary):
    result=[]
    for item in summary.get('role_results',summary.get('role_summaries',[])):
        c.require(isinstance(item,dict),'explicit stability role metadata')
        descriptor=next((item[k] for k in ('result_descriptor','diagnostic','query_diagnostic','result')
            if isinstance(item.get(k),dict) and {'path','sha256'}<=set(item[k])),None)
        if descriptor is not None:value=_metadata(descriptor['path'],descriptor['sha256'])
        else:value=item.get('result',item)
        c.require(isinstance(value,dict),'stability role result object')
        _zero(value);result.append((item,value,descriptor))
    return result


def _brief(value):
    """Keep scalar/short metadata, not point-by-point arrays or large traces."""
    result={}
    for key,item in value.items():
        if isinstance(item,(str,int,float,bool)) or item is None:result[key]=item
        elif isinstance(item,dict) and len(item)<=24:
            if all(isinstance(v,(str,int,float,bool)) or v is None for v in item.values()):result[key]=item
    return result


def render(summarypath):
    started=time.perf_counter();source=Path(summarypath)
    if not source.is_absolute():source=c.ROOT/source
    summary=_metadata(source);_zero(summary.get('permissions',{}));records=_roles(summary)
    aggregate=summary.get('aggregate',summary.get('counts',summary.get('scope_counts',{})))
    c.require(isinstance(aggregate,dict),'stability aggregate object')
    old=summary.get('old_qualification',summary.get('original_qualification',{}))
    activity=summary.get('activity_seconds');status=summary.get('status','see execution and qualification records')
    rows=[]
    for wrapper,value,descriptor in records:
        sid=wrapper.get('role_id',value.get('role_id','NA'))
        brief=_brief(value)
        rows.append([sid,brief.get('passed','见记录'),brief.get('points',brief.get('point_count',brief.get('fine_points','见记录'))),
            brief.get('fine_stable',brief.get('stability_qualified','见记录')),
            brief.get('derivative_qualified',brief.get('qualified_checks','见记录')),
            descriptor['path'] if descriptor else '直接汇入本摘要'])
    lines=['# KSI1-SR1：已有细档解的有限后验稳定性复核','',
        '日期：2026-11-04。本报告仅汇总新复核已保存的JSON元数据，不覆盖原先导、旧模型、原144项资格或任何分类分数。','',
        '## 1. 执行状态与范围','',
        _table(['项目','记录'],[['执行完成标志',summary.get('passed')],['状态',status],['角色记录数',len(records)],
            ['本轮累计活动秒',_number(activity)],['输入摘要',c.rel(source)],['摘要SHA',c.sha(source)],
            ['模型／损失／权重变化','0'],['实际H／query-pre／目标U训练数值','保持关闭']]),'',
        '本轮复用12个固定角色的84个已有细档点，每点独立重算原目标、残余梯度与Hessian，并至多执行一次已登记Newton验算。没有重新运行LBFGS或搜索新的混合比例；验算参数不成为新业务模型。','',
        '## 2. 原资格保持','',
        '原144项检查的未获资格记录保持；原粗→细风险变化指标仍为旧诊断量。新fine→verify稳定性只检验最终细档解经独立核验和有限校正后的变化，不能据此回写旧门已经通过。','',
        f'```json\n{_json(old)}\n```','',
        '## 3. 新后验复核结果','',
        f'```json\n{_json(aggregate)}\n```','',
        '必须分别阅读：执行完成、细档风险/导数稳定、细档中心的局部导数资格，以及原冻结theta0响应的可解释性。原/细中心差较大时，即使细档自身稳定，也不能自动把原theta0响应判为合格。','',
        _table(['角色','执行','细档点数','细档稳定','导数资格','来源'],rows),'']
    for item,value,descriptor in records:
        brief=_brief(value)
        if brief:lines.extend(['### '+str(item.get('role_id',value.get('role_id','role'))),'',f'```json\n{_json(brief)}\n```',''])
    lines.extend(['## 4. 验收口径与边界','',
        '新U_fv使用同一原步长h=.01/.02及同一右侧二阶差分，按中心、h及2h风险变化的3/4/1系数形成经验包络。导数误差门继续为1e−5+1e−3×max(|FD|,|implicit|)，包络需≤门的1/4。该包络是后验经验核验，不是严格误差上界。',
        '一次Newton验算只提供有限精度证据。若trial在浮点平台与原参数相同，应结合独立残差、Hessian和线性方程核验报告；不能把同一快照复制为另一精度层而制造零差。若trial未满足登记条件，明确标为该点未获资格，不搜索更好候选或追加求解。',
        '原始两步长的FD误差失败仍保留。两步长误差比及Richardson量若出现，只是截断误差的描述性诊断，不替代本轮原始FD主门，也不作为新的模型或通过标准。',
        '细档稳定不代表F1提高，也不证明前训练—后训练衔接是唯一原因。实际H、完整108角色扩展及A1干预均不在本轮自动放行范围内。','',
        '## 5. 计时、CUDA与权限','',f'```json\n{_json(summary.get("timings",{}))}\n```','',
        f'```json\n{_json(summary.get("gpu",{}))}\n```','',
        f'```json\n{_json(summary.get("permissions",{}))}\n```','',
        '继承原1小时先导累计预算及5分钟收尾，等待用户确认的空档不计活动；新增开发、验算和报告计入。预算到限安全收尾，不重置计时。','',
        '## 6. 后续节点','',
        '以已登记门逐项报告通过、失败、弱信号和无法判定。保留旧冻结预测/M8分解证据；是否扩展完整诊断，需要依据本轮质量结果与剩余预算另行决定。不得因为计时成本低或个别方向有利而直接启动全轮或A1。',''])
    if summary.get('error') is not None:lines.extend(['## 7. 本轮停止记录','',f'```json\n{_json(summary["error"])}\n```',''])
    target=c.DOC/REPORT;c.require(not c.fs(target).exists(),'new stability report; no historical report overwrite')
    c.atomic(target,'\n'.join(lines).encode('utf8'))
    return dict(passed=True,report=c.descriptor(target),input_summary=c.descriptor(source),metadata_only=True,
        new_tensor_decodes=0,new_training=0,new_inference=0,new_statistics=0,seconds=time.perf_counter()-started)


def engineering():
    _zero(dict(H_reads=0,nested=[dict(query_pre_reads=0,target_U_training_numeric_reads=0)]))
    rejected=False
    try:_zero(dict(nested=[dict(H_reads=1)]))
    except RuntimeError:rejected=True
    c.require(rejected,'stability report preserves forbidden-read rejection')
    c.require('rows' not in _brief(dict(passed=True,rows=[{'a':1}],count=84)),'report does not dump large point arrays')
    c.require(_table(['a'],[['x|y']]).count('\\|')==1,'metadata report table quoting')
    return dict(passed=True,synthetic_only=True,no_real_payload_reads=True,forbidden_read_rejected=True,
        execution_and_qualification_separate=True,old_gate_not_rewritten=True,new_training=0)


def synthetic_closeout():
    """Use a private common module and artificial JSON only; live state untouched."""
    root=c.ROOT/'outputs/kernel-signal-interface-ksi1/stability-report-synthetic'/uuid.uuid4().hex
    spec=importlib.util.spec_from_file_location('ksi1_stability_report_private_common_'+uuid.uuid4().hex,c.CODE/'common.py')
    private=importlib.util.module_from_spec(spec);spec.loader.exec_module(private)
    private.OUT=root;private.DOC=root/'documents';sub=root/SUBDIR
    role=sub/'role.json';private.immutable(role,dict(passed=True,role_id='source/synthetic',point_count=7,
        fine_stable=True,derivative_qualified=False,old_center_stable=False,new_business_models=0,
        H_reads=0,query_pre_reads=0,target_U_training_numeric_reads=0))
    summary=sub/'summary.json';private.immutable(summary,dict(passed=True,status='synthetic-review-complete',
        activity_seconds=1500.,aggregate=dict(verified_fine_points=7,qualified_original_model_directions=0),
        original_qualification=dict(final_qualified=0,finite_checks=144),
        role_results=[dict(role_id='source/synthetic',result_descriptor=private.descriptor(role))],
        permissions=dict(H_reads=0,query_pre_reads=0,target_U_training_numeric_reads=0)))
    namespace={};tree=__import__('ast').parse(Path(__file__).read_text(encoding='utf8'))
    # Execute definitions with an explicitly private common; no global c patch.
    for node in tree.body:
        if isinstance(node,(__import__('ast').Import,__import__('ast').ImportFrom)):
            if isinstance(node,__import__('ast').Import) and any(v.name=='common' for v in node.names):continue
            exec(compile(__import__('ast').Module(body=[node],type_ignores=[]),str(__file__),'exec'),namespace)
        elif isinstance(node,(__import__('ast').Assign,__import__('ast').FunctionDef)):
            exec(compile(__import__('ast').Module(body=[node],type_ignores=[]),str(__file__),'exec'),namespace)
    namespace['c']=private
    result=namespace['render'](summary)
    private.seal(sub/'complete.json',[summary,role,private.ROOT/result['report']['path']],synthetic_only=True)
    private.verify_receipt(sub/'complete.json')
    return dict(passed=True,synthetic_only=True,fixture=c.rel(sub/'complete.json'),
        private_common=True,report_written_and_readback=True,live_output_unchanged=True,new_tensor_decodes=0,new_fits=0)


if __name__=='__main__':print(engineering())
