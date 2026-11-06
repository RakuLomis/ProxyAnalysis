"""Frozen KSI1 full-source report: JSON/CSV metadata only, never tensor decode."""
from __future__ import annotations
import ast
import csv
from io import StringIO
import importlib.util
import json
from pathlib import Path
import time
import uuid
import common as c

SUBDIR='frozen-full'
REPORT='frozen-full-report-20261104.md'
FORBIDDEN=('H_reads','actual_H_reads','actual_H_pre_reads','H_pre_reads','query_pre_reads',
    'target_U_training_numeric_reads','target_U_train_reads')

def _zero(value):
    if isinstance(value,dict):
        for key,item in value.items():
            if key in FORBIDDEN:c.require(item==0,'frozen report refuses forbidden reads '+key)
            _zero(item)
    elif isinstance(value,(list,tuple)):
        for item in value:_zero(item)

def _path(value):
    p=Path(value)
    if not p.is_absolute():p=c.ROOT/p
    c.require(p.absolute().is_relative_to(c.OUT.absolute()),'report reads own KSI1 output metadata only')
    return p

def _meta(value):
    if isinstance(value,dict) and {'path','sha256'}<=set(value):
        p=_path(value['path']);c.require(p.suffix=='.json','JSON-only numerical summary')
        result=c.auth_json(p,value['sha256'],'frozen report sealed metadata')
    else:result=value
    c.require(isinstance(result,dict),'explicit frozen metadata object');_zero(result)
    return result

def _n(value):
    if isinstance(value,float):return f'{value:.8g}'
    if isinstance(value,dict):return json.dumps(c.clean(value),ensure_ascii=False,sort_keys=True)
    return value

def _table(headers,rows):
    def cell(v):return str(_n(v)).replace('|','\\|').replace('\n',' ')
    return '\n'.join(['|'+'|'.join(headers)+'|','|'+'|'.join(['---']*len(headers))+'|',
        *['|'+'|'.join(cell(v) for v in row)+'|' for row in rows]])

def _flatten(value,prefix=''):
    result={}
    for key,item in value.items():
        name=prefix+str(key)
        if isinstance(item,dict):result.update(_flatten(item,name+'.'))
        elif isinstance(item,(list,tuple)):result[name]=json.dumps(c.clean(item),ensure_ascii=False)
        else:result[name]=item
    return result

def _row(sid,value):
    c.require(isinstance(value,dict),'explicit diagnostic row object')
    c.require(value.get('role_id',sid)==sid,'diagnostic row role_id agrees with sealed wrapper')
    return {'role_id':sid,**value}

def _csv(path,rows):
    rows=[_flatten(row) for row in rows];keys=list(dict.fromkeys(k for row in rows for k in row))
    stream=StringIO(newline='');writer=csv.DictWriter(stream,fieldnames=keys);writer.writeheader();writer.writerows(rows)
    c.require(not c.fs(path).exists(),'new frozen report attachment; no overwrite')
    c.atomic(path,stream.getvalue().encode('utf-8-sig'));return c.descriptor(path)

def _p1(value):
    value=_meta(value);summary=_meta(value.get('summary',value));tables={};sources={}
    complete=value.get('complete')
    if isinstance(complete,dict):
        receipt=_meta(complete)
        for name,sha in receipt.get('files',{}).items():
            p=_path(name)
            if p.suffix.lower()=='.csv':
                raw=c.checked(p,sha,'complete frozen P1 derived CSV').read_text(encoding='utf-8-sig')
                tables[p.name]=list(csv.DictReader(StringIO(raw)));sources[p.name]=dict(path=name,sha256=sha)
    return summary,tables,sources

def _mean(rows,key):
    values=[r.get(key) for r in rows if isinstance(r.get(key),(int,float)) and not isinstance(r.get(key),bool)]
    return sum(values)/len(values) if values else 'NA'

def render(summarypath):
    started=time.perf_counter();source=_path(summarypath);summary=_meta(c.read(source))
    roles=summary.get('roles',[]);c.require(isinstance(roles,list),'explicit frozen role list')
    if not summary.get('synthetic_only'):
        c.require(len(roles)==120 and len({r['role_id'] for r in roles})==120,'all120 unique frozen source roles')
    train=[];slots=[];changes=[];queries=[];comparisons=[];parameters=[];audits=[];role_rows=[]
    for wrapper in roles:
        sid=wrapper['role_id'];t=_meta(wrapper['training']);q=_meta(wrapper['query'])
        c.require(t.get('passed') is True and q.get('passed') is True,'sealed role diagnostics passed')
        for key,target in [('cross_losses',train),('slot_gradients',slots),('material_gradient_changes',changes)]:
            target.extend(_row(sid,row) for row in t.get(key,[]))
        queries.extend(_row(sid,row) for row in q.get('rows',[]))
        comparisons.extend(_row(sid,row) for row in q.get('comparisons',[]))
        parameters.extend(_row(sid,row) for row in q.get('parameter_changes',[]))
        audits.extend(_row(sid,row) for row in t.get('own_audits',[]))
        role_rows.append([sid,len(t.get('cross_losses',[])),len(q.get('rows',[])),
            t.get('new_model_fits',t.get('new_LR_fits',0)),q.get('H_reads',0)])
    p1,tables,p1_sources=_p1(summary.get('P1',{}));_zero(summary.get('permissions',{}))
    if not summary.get('synthetic_only'):
        c.require(p1.get('roles')==120 and p1.get('source_prediction_rows')==8640,'complete120 frozen predictions')
        c.require(p1.get('role_visit_events_per_comparison')==2880,'2880 dependent events per comparison')
        c.require(p1.get('distinct_visit_keys')==288 and p1.get('distinct_content_keys')==18,'distinct source support')
        c.require(len(train)==1080 and len(queries)==8640,'complete3x3 risk and72 endpoint rows perrole')
    directory=c.OUT/SUBDIR/'report-tables';attachments={}
    for name,rows in [('training-risk-cross-matrix',train),('training-slot-gradients',slots),
        ('material-gradient-changes',changes),('query-exact-endpoint-changes',queries),('query-comparison-summary',comparisons),
        ('frozen-parameter-changes',parameters),('original-risk-replay-audits',audits)]:
        attachments[name]=_csv(directory/(name+'.csv'),rows)
    matrix=[]
    for model,material in dict.fromkeys((r.get('model'),r.get('material')) for r in train):
        part=[r for r in train if r.get('model')==model and r.get('material')==material]
        matrix.append([model,material,len(part),_mean(part,'objective'),_mean(part,'weighted_data_CE'),
            _mean(part,'L2'),_mean(part,'N_CE')])
    change_rows=[]
    for arm in dict.fromkeys(r.get('arm') for r in changes):
        part=[r for r in changes if r.get('arm')==arm]
        change_rows.append([arm,len(part),_mean(part,'N_old_CE'),_mean(part,'N_new_CE'),
            _mean(part,'delta_N_CE'),_mean(part,'normalized_N_equivalence_error')])
    lines=['# KSI1：完整120任务冻结接口诊断报告','',
        '日期：2026-11-04。本报告补全冻结预测、实际M8原训练风险及精确端点变化；未继续局部隐式导数资格修补，未启动A1或新训练。','',
        '## 1. 执行范围与样本单位','',_table(['项目','值'],[
        ['执行完成',summary.get('passed')],['状态',summary.get('status')],['累计活动秒',summary.get('activity_seconds')],
        ['源内任务',len(roles)],['原固定先导任务',12],['冻结预测行',p1.get('source_prediction_rows')],
        ['每项比较的角色×访问事件',p1.get('role_visit_events_per_comparison')],
        ['不同真实query访问',p1.get('distinct_visit_keys')],['不同query内容',p1.get('distinct_content_keys')],
        ['输入摘要',c.rel(source)],['输入摘要SHA',c.sha(source)]]),'',
        '120任务结果与原12任务先导分别保留。8640条预测来自三臂，每项比较为2880个重复角色×访问事件；独立支持仍仅288次不同访问、18个内容，不能把角色、遮蔽或重复预测当作新增独立样本。','',
        '## 2. P1：冻结真实query上的完整传递账本','',
        '保留三项比较K11P−K00P、K11Pperm−K00P、K11P−K11Pperm；all/U/C均在完整六类竞争下评价。CE变化为候选−参照，负值较好；gross改善和损害分别统计，避免均值掩盖错误翻转。','',
        _table(['候选','参照','子集','事件','修复','新增错误','ΔCE','ΔBrier','Δmargin','gross改善','gross损害'],
        [[r.get(k) for k in ['candidate','reference','subset','events','repaired','new_error','mean_delta_CE',
          'mean_delta_Brier','mean_delta_margin','gross_CE_improvement_sum','gross_CE_damage_sum']] for r in p1.get('comparisons',[])]),'']
    for filename,title,fields in [
        ('CE-change-by-transition.csv','错误状态与CE变化来源',['candidate','reference','subset','transition','events','gross_CE_improvement_sum','gross_CE_damage_sum','net_CE_improvement_sum']),
        ('competition-flows.csv','完整六类中的U/C错误方向',['candidate','reference','endpoint','events','U_to_C','C_to_U','U_to_other_U','C_to_other_C']),
        ('by-query_deployment.csv','按真实query部署分项',['candidate','reference','query_deployment','is_U','events','repaired','new_error','mean_delta_CE','mean_delta_Brier','mean_delta_margin']),
        ('by-true_class.csv','按业务类别分项',['candidate','reference','true_class','is_U','events','repaired','new_error','mean_delta_CE','mean_delta_Brier','mean_delta_margin'])]:
        rows=tables.get(filename,[]);lines.extend(['### '+title,'',_table(fields,[[r.get(k,'NA') for k in fields] for r in rows]),''])
    lines.extend(['### 内容、角色与margin的完整附件','',
        '全部内容与角色分项、margin跨界和竞争类别变化已保留在下列完整CSV；没有只保留有利内容，也没有对内容行执行新的显著性选择。',''])
    for filename,desc in p1_sources.items():lines.append('- ['+filename+']('+str(c.ROOT/desc['path']).replace('\\','/')+')')
    lines.extend(['','## 3. P2：实际M8材料的3×3原风险交叉表','',
        '下表对每个“冻结模型×训练材料”组合等权汇总角色；使用原sample_mass、原槽位和原L2，不额外除以行数、视图数或类别数。模型与材料分开，不能把在自身材料上的低风险解释为真实post泛化。','',
        _table(['冻结模型','材料','角色数','原总目标均值','带权CE均值','原L2均值','N槽CE均值'],matrix),'',
        '### N槽原质量差异','',
        'N槽变化按原N槽质量进入原风险。normalized_N_equivalence_error只核对归一化表示与原质量换算的一致性，不把N槽归一化风险代替总风险。完整槽位质量、梯度及块梯度见附件。','',
        _table(['材料臂','角色数','原N槽CE','新N槽CE','N槽ΔCE','质量换算误差'],change_rows),'',
        '## 4. 精确端点变化与固定竞争margin块贡献','',
        '每个角色保留24×3条精确端点比较，分别记录真实CE、实际最高竞争类别margin、相对参照冻结竞争类别的margin，以及H96/T11/Q60/bias的精确线性贡献。块贡献之和核对固定竞争margin变化；最高竞争类别改变时，不能把固定竞争margin变化直接当作实际margin变化。','',
        '这些是冻结端点的算术分解，不是隐式影响函数、因果归因或训练干预。块贡献可以解释分数由哪些坐标产生，不能证明替换该块或压缩其散布会改善业务。','',
        _table(['附件','完整记录数'],[[name,len(rows)] for name,rows in [('training-risk-cross-matrix',train),
        ('training-slot-gradients',slots),('material-gradient-changes',changes),('query-exact-endpoint-changes',queries),
        ('query-comparison-summary',comparisons)]]),''])
    for name,desc in attachments.items():lines.append('- ['+name+'.csv]('+str(c.ROOT/desc['path']).replace('\\','/')+')')
    lines.extend(['','## 5. 与旧导数先导的关系及结论边界','',
        '原导数先导0/144、SR1细中心120/144与原冻结中心85/144分别封存，均未改写。本轮不以合格导数子集代表全矩阵，不对剩余方向重新设步长或放宽门，也不使用局部近似替代这里的精确端点差。','',
        '本轮可定位核变化是否进入实际M8训练风险、是否改变真实query边界，以及改善与损害集中在哪些部署、业务和内容；恢复更好、训练风险更低和真实query分类改善是三个不同命题。观察性对应不能唯一识别原因；后续若提出A1，只能单独登记一个受控干预并保持必要控制。','',
        '未读取实际H、query-pre或目标U训练数值；未重新训练模型、拟合新核、推理新模型或重做bootstrap。原模型与全部历史分数保持不变。','',
        '## 6. 工程、计时、CUDA与权限',''])
    for key in ['timings','gpu','permissions']:
        lines.extend(['### '+key,'','```json',json.dumps(c.clean(summary.get(key,{})),ensure_ascii=False,sort_keys=True,indent=2),'```',''])
    lines.extend(['## 7. 完整角色清单','',_table(['角色','风险格数','精确query比较行','新拟合','H读取'],role_rows),''])
    if summary.get('error'):lines.extend(['## 停止记录','',json.dumps(summary['error'],ensure_ascii=False,indent=2),''])
    target=c.DOC/REPORT;c.require(not c.fs(target).exists(),'new full frozen report; historical report immutable')
    c.atomic(target,'\n'.join(lines).encode('utf8'))
    return dict(passed=True,report=c.descriptor(target),attachments=list(attachments.values()),
        metadata_only=True,tensor_decodes=0,new_training=0,new_inference=0,seconds=time.perf_counter()-started)

def engineering():
    _zero(dict(H_reads=0,query_pre_reads=0,target_U_training_numeric_reads=0));rejected=False
    try:_zero(dict(nested=dict(H_reads=1)))
    except RuntimeError:rejected=True
    c.require(rejected,'forbidden-read evidence rejected')
    c.require(_flatten(dict(blocks=dict(H96=dict(norm=2.))))=={'blocks.H96.norm':2.},'complete nested CSV fields')
    c.require(_table(['x'],[['a|b']]).count('\\|')==1,'escaped Markdown tables')
    c.require(_mean([dict(x=1),dict(x=3)],'x')==2,'descriptive equal-role mean')
    c.require(_row('synthetic',dict(value=1))==dict(role_id='synthetic',value=1),'missing row role copied')
    c.require(_row('synthetic',dict(role_id='synthetic',value=1))==dict(role_id='synthetic',value=1),'same row role accepted')
    conflict_rejected=False
    try:_row('synthetic',dict(role_id='different'))
    except RuntimeError:conflict_rejected=True
    c.require(conflict_rejected,'conflicting row role rejected before report attachment writes')
    return dict(passed=True,synthetic_only=True,no_tensor_reads=True,no_training=True,
        complete_metadata_tables=True,forbidden_read_rejected=True,row_role_overlap=True,row_role_conflict_rejected=True)

def synthetic_closeout():
    root=c.ROOT/'outputs/kernel-signal-interface-ksi1/frozen-report-synthetic'/uuid.uuid4().hex
    spec=importlib.util.spec_from_file_location('ksi1_frozen_report_private_'+uuid.uuid4().hex,c.CODE/'common.py')
    private=importlib.util.module_from_spec(spec);spec.loader.exec_module(private)
    private.OUT=root;private.DOC=root/'documents';sub=root/SUBDIR
    train=sub/'training.json';query=sub/'query.json'
    private.immutable(train,dict(passed=True,role_id='synthetic',new_model_fits=0,cross_losses=[dict(model='K00P',material='K00P',objective=1.,weighted_data_CE=.9,L2=.1,N_CE=.2)],slot_gradients=[],material_gradient_changes=[]))
    private.immutable(query,dict(passed=True,rows=[dict(role_id='synthetic',comparison='K11P-K00P',visit_id='synthetic/visit',CE_change=.1)],comparisons=[dict(role_id='synthetic',subset='all')],H_reads=0,query_pre_reads=0,target_U_training_numeric_reads=0))
    summary=sub/'summary.json';private.immutable(summary,dict(passed=True,status='synthetic-only',synthetic_only=True,roles=[dict(role_id='synthetic',training=private.descriptor(train),query=private.descriptor(query))],P1=dict(summary=dict(roles=1,source_prediction_rows=72)),permissions=dict(H_reads=0)))
    namespace={}
    for node in ast.parse(Path(__file__).read_text(encoding='utf8')).body:
        if isinstance(node,(ast.Import,ast.ImportFrom)):
            if isinstance(node,ast.Import) and any(v.name=='common' for v in node.names):continue
            exec(compile(ast.Module(body=[node],type_ignores=[]),str(__file__),'exec'),namespace)
        elif isinstance(node,(ast.Assign,ast.FunctionDef)):exec(compile(ast.Module(body=[node],type_ignores=[]),str(__file__),'exec'),namespace)
    namespace['c']=private;result=namespace['render'](summary)
    private.seal(sub/'complete.json',[train,query,summary,private.ROOT/result['report']['path'],
        *[private.ROOT/d['path'] for d in result['attachments']]],synthetic_only=True)
    private.verify_receipt(sub/'complete.json')
    return dict(passed=True,synthetic_only=True,private_common=True,report_readback=True,live_output_unchanged=True,tensor_decodes=0,new_training=0)
