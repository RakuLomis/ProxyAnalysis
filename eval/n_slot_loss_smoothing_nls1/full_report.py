"""NLS1 full report from certified JSON/CSV only; no tensor/scoring imports."""
from __future__ import annotations
import ast
import csv
from io import StringIO
import json
import importlib.util
import statistics
from pathlib import Path
import time
import uuid
import common as c

REPORT='full-results-report-20261104.md'

def _base():return c.OUT.parent if c.OUT.name=='full' else c.OUT

def _path(value):
    p=Path(value)
    if not p.is_absolute():p=c.ROOT/p
    c.require(p.absolute().is_relative_to(_base().absolute()),'own NLS1 report metadata path')
    return p

def _n(value):
    if isinstance(value,float):return f'{value:.8g}'
    if isinstance(value,dict):return json.dumps(c.clean(value),ensure_ascii=False,sort_keys=True)
    return value

def _table(headers,rows):
    def cell(v):return str(_n(v)).replace('|','\\|').replace('\n',' ')
    return '\n'.join(['|'+'|'.join(headers)+'|','|'+'|'.join(['---']*len(headers))+'|',
        *['|'+'|'.join(cell(v) for v in row)+'|' for row in rows]])

def _flat(value,prefix=''):
    result={}
    for key,item in value.items():
        name=prefix+str(key)
        if isinstance(item,dict):result.update(_flat(item,name+'.'))
        elif isinstance(item,(list,tuple)):result[name]=json.dumps(c.clean(item),ensure_ascii=False)
        else:result[name]=item
    return result

def _csv(path,rows):
    rows=[_flat(r) for r in rows];keys=list(dict.fromkeys(k for r in rows for k in r));stream=StringIO(newline='')
    writer=csv.DictWriter(stream,fieldnames=keys);writer.writeheader();writer.writerows(rows)
    c.require(not c.fs(path).exists(),'new full report attachment; no overwrite')
    c.atomic(path,stream.getvalue().encode('utf-8-sig'));return c.descriptor(path)

def _evaluation_tables(descriptor):
    marker=_path(descriptor['path']);c.require(marker.suffix=='.json','evaluation JSON marker')
    receipt=c.auth_json(marker,descriptor['sha256'],'full report evaluation closure')
    c.require(receipt.get('passed') is True,'evaluation completed before report')
    tables={};sources={}
    for name,sha in receipt.get('files',{}).items():
        p=_path(name)
        if p.suffix.lower()=='.csv':
            text=c.checked(p,sha,'complete sealed evaluation derived CSV').read_text(encoding='utf-8-sig')
            key=p.stem;tables[key]=list(csv.DictReader(StringIO(text)));sources[key]=dict(path=name,sha256=sha)
    return tables,sources

def _view(rows,preferred):
    present=set(k for r in rows for k in r);columns=[k for k in preferred if k in present]
    if not columns:columns=list(rows[0])[:12] if rows else preferred
    return _table(columns,[[r.get(k,'NA') for k in columns] for r in rows])

def _float(row,key):
    try:return float(row[key])
    except (KeyError,TypeError,ValueError):return None

def _gradient_summary(rows):
    result=[]
    for kernel in ('K00P','K11P','K11Pperm'):
        selected=[r for r in rows if r.get('kernel')==kernel];cosines=[];ratios=[];entropies=[[],[]]
        for row in selected:
            co=row.get('gradient_cosine')
            if isinstance(co,(int,float)):cosines.append(co)
            a=row.get('ordinary',{}).get('gradient',{}).get('norm');b=row.get('low_temperature',{}).get('gradient',{}).get('norm')
            if isinstance(a,(int,float)) and a>0 and isinstance(b,(int,float)):ratios.append(b/a)
            for index,name in enumerate(('ordinary','low_temperature')):
                part=next((v for v in row.get(name,{}).get('partitions',[]) if v.get('subset')=='all'),{})
                e=part.get('wrong_class_conditional_entropy')
                if isinstance(e,(int,float)):entropies[index].append(e)
        result.append([kernel,len(selected),min(cosines) if cosines else 'NA',statistics.median(cosines) if cosines else 'NA',
            max(cosines) if cosines else 'NA',statistics.median(ratios) if ratios else 'NA',
            max(ratios) if ratios else 'NA',statistics.mean(entropies[0]) if entropies[0] else 'NA',
            statistics.mean(entropies[1]) if entropies[1] else 'NA'])
    return result

def render(summarypath,verification=None):
    started=time.perf_counter();source=_path(summarypath);s=c.read(source);proof=verification or s.get('verification',{})
    c.require(proof.get('passed') is True and proof.get('accepted_new_models')==360,'independent full verification required')
    ev=s.get('evaluation_summary',{});tables,sources=_evaluation_tables(s['evaluation_complete'])
    endpoints=proof.get('endpoint_rows',[]);gradients=proof.get('training_diagnostic_rows',[])
    c.require(len(endpoints)==360 and len(gradients)==360,'complete full-source numerical and gradient ledgers')
    attachments=[_csv(source.parent/'report-tables/all-A1-endpoints.csv',endpoints),
        _csv(source.parent/'report-tables/all-training-gradient-comparisons.csv',gradients)]
    performance=ev.get('performance',[]);comparisons=ev.get('comparisons',[])
    candidate=next((r for r in performance if r.get('arm')=='K11P_A1'),{})
    primary=[]
    for row in comparisons:
        pp=lambda key:100*row[key] if isinstance(row.get(key),(int,float)) else row.get(key,'NA')
        primary.append([row.get('comparison',row.get('name')),row.get('candidate','interaction'),
            row.get('reference',row.get('terms','interaction')),pp('delta_F1_U'),pp('lower99'),pp('upper99'),
            row.get('supported_positive'),row.get('delta_CE_U',row.get('delta_CE')),row.get('delta_Brier_U',row.get('delta_Brier'))])
    numerical=[]
    for kernel in ('K00P','K11P','K11Pperm'):
        rows=[r for r in endpoints if r['kernel']==kernel]
        numerical.append([kernel,len(rows),sum(r.get('reused_pilot') is True for r in rows),
            max(r['max_gradient'] for r in rows),max(r['objective_replay_error'] for r in rows),max(r['gradient_replay_error'] for r in rows),
            min(r.get('lbfgs_updates',0) for r in rows),max(r.get('lbfgs_updates',0) for r in rows),
            sum((r.get('newton_updates') or 0)>0 for r in rows)])
    positive=[str(r.get('comparison',r.get('name'))) for r in comparisons if r.get('supported_positive') is True]
    unconfirmed=[str(r.get('comparison',r.get('name'))) for r in comparisons if r.get('supported_positive') is not True]
    lines=['# NLS1：仅生成槽低温损失——完整源内实验报告','',
        '日期：2026-11-04。本报告覆盖完整120个源内任务。先导12任务的36个模型经认证复用，再补324个模型；未执行实际H或60外层角色评价。','',
        '## 1. 研究问题与实验设计','',
        'KSI1发现连接条件核已改变实际M8训练风险和充分求解后的分类参数，但概率改善多数没有转为类别修复。NLS1检验唯一A1：在生成材料、质量和LR不变时，只降低N槽CE的训练温度，是否改善新核与真实post分类的兼容性。','',
        r'$$J_{K,\tau_N}(W,b)=\sum_{i\notin N}w_i CE(z_i,y_i)+\sum_{i\in N}w_i\,\tau_N CE(z_i/\tau_N,y_i)+0.0025\|W\|_F^2,\quad z_i=Wx_i+b.$$','',
        'A0固定τ_N=1；A1固定τ_N=0.25。外乘τ保留，bias不惩罚；没有搜索温度、正则、生成质量或checkpoint。生产数值CUDA float64、四工作线程/四streams，模型仍为167→6线性分类器。','',
        '推理使用原z和softmax(z)，不除以训练温度、不输入标签/C/U/协议身份、不重新标准化。低温同时可能改变竞争梯度方向和范数，不是纯方向干预，也不保证形成正安全margin。','',
        '## 2. 数据、材料、权限与样本单位','',
        _table(['项目','固定内容'],[['源内任务',120],['部署','SS / VLESS / Trojan / VMess'],
            ['标签','Bing搜索、MDN文档、GitHub仓库、Wikipedia文章、YouTube搜索、YouTube播放'],
            ['每任务训练真实访问','两源144＋伪目标C48'],['训练矩阵','1488×167：X144/A144/N1152/T48'],
            ['生成材料','原CC1、实际M8、144父×8视图；零新生成'],['N质量','1/30；全部六类各1/6'],
            ['每任务query','6内容24访问，U8/C16'],['不同query内容/访问','18内容／288访问'],
            ['每管线角色访问事件',2880],['实际H/H-pre/query-pre/目标U训练数值','未读取']]),'',
        '分类对象为访问。内容的全部部署、重复、两侧、flow及M8整体划分。重复角色事件不能当独立样本；成绩按真实query_deployment汇总，role_target只是组织角色。','',
        '## 3. 七管线矩阵与具体执行步骤','',
        _table(['管线','材料','N温度','端点来源'],[['K00P_A0','旧L-P实际M8',1,'120精确复用'],
            ['K00P_A1','相同',.25,'120新目标模型'],['K11P_A0','连接条件核实际M8',1,'120精确复用'],
            ['K11P_A1','相同',.25,'120新目标模型；主候选'],['K11Pperm_A0','新增绑定置换实际M8',1,'120精确复用'],
            ['K11Pperm_A1','相同',.25,'120新目标模型'],['S','原StrongPost，无N','不适用','120精确复用']]),'',
        '1. 认证旧完成链、120角色、原M8/尺度/成员和S；保留历史停止记录。','2. 核验36个先导新目标模型的完整字节身份和风险兼容性，只补324个A1。',
        '3. 全360个新目标模型和480个旧引用封存，形成840端点模型屏障。','4. 读取合法source-query-post，生成并封存8640条新A1预测。',
        '5. 新预测封存后才释放合法标签和旧评分预测；认证复用11520条旧参考。','6. 封存20160条共同评分输入，再执行统一六类统计和共享内容bootstrap。',
        '7. 独立核对封存、数值门、阶段顺序及64抽样CPU重放，形成完整报告。','',
        '这些source-query只评价固定政策，不选温度或触发逐角色回退；本轮是同批历史数据上的完整内部评价，不是外部盲测。','',
        '## 4. 完整主结果','',
        '本节F1、accuracy为0—1比例；下一表主差值和区间换算为百分点。主指标由query_deployment×mask的12格完整六类混淆矩阵计算，先取该格U两类平均F1，再12格等权。','',
        _view(performance,['arm','F1_U','F1_C','F1_all','CE_U','CE_C','CE_all','Brier_U','Brier_C','Brier_all',
            'accuracy_U','accuracy_C','accuracy_all','worst_deployment_F1_U']),'',
        '### 五项预登记主比较','',
        _table(['比较','候选','参照/组合','ΔF1_U (pp)','99%下界(pp)','99%上界(pp)','正向支持','ΔCE_U','ΔBrier_U'],primary),'',
        '按预登记区间，获得正向支持的比较：'+('、'.join(positive) if positive else '无')+'；其余比较：'+('、'.join(unconfirmed) if unconfirmed else '无')+'。主候选F1_U='+str(_n(candidate.get('F1_U')))+'，全部C实践范围通过='+str(ev.get('all_C_practice_cost_passed'))+'。区间跨零表示当前增量未获可靠支持，不能改写成等效或已证明无作用。','',
        '五项各使用99%双侧区间，对应Bonferroni家族名义95%。共享18内容簇、业务内分层、10000次重采样；同一抽样权重应用于全部管线和交互项。区间条件于固定模型。交互项由每次抽样直接计算四项组合，不由四个区间端点拼接。','',
        '### 效力与归因的阅读方式','',
        'C1回答是否超过旧L-P；C2回答当前新核是否从A1获益；C3/C4比较同损失下的新核与旧核/绑定置换控制；C5检验核×损失交互。单独A1主效应不证明特别利用新增关联；PERM也不代表整条管线完全无配对。','',
        'C1/C2即使正向，而C3/C4或交互不支持，仍应保留整体改进并收紧机制主张。CE/Brier与F1不必同向；所有概率代价均保留，未事后增加概率校准。','',
        '## 5. C实践代价及全部部署/业务结果','']
    for name,title,preferred in [
        ('C_cost','相对旧L-P和S的C代价',['reference','candidate','level','query_deployment','scope','delta_F1_C','allowed_loss','passed','overall_passed','deployment_passed']),
        ('deployment_metrics','真实query部署分项',['arm','query_deployment','F1_U','F1_C','F1_all','CE_U','CE_C','Brier_U','Brier_C','accuracy_U','accuracy_C']),
        ('overall_business_metrics','六业务完整分项',['arm','class_id','business','subset','F1','CE','Brier','margin','events','correct']),
        ('mask_metrics','全部遮蔽组',['arm','mask','F1_U','F1_C','F1_all','CE_U','CE_C','Brier_U','Brier_C'])]:
        rows=tables.get(name,[]);lines.extend(['### '+title,'',_view(rows,preferred),''])
    if not tables.get('C_cost'):lines.extend(['C实践代价元数据：','```json',json.dumps(c.clean(ev.get('C_practice_cost',{})),ensure_ascii=False,indent=2),'```',''])
    lines.extend(['C代价同时相对K00P_A0和S筛查：总体损失不超过1pp、每真实query部署不超过2pp；它是完整结果的实践评价，不用于选择回退。所有12部署×遮蔽格、部署内业务细表和完整内容分项在附件。','',
        '## 6. 错误翻转、概率与竞争方向',''])
    flipfields=['comparison','candidate','reference','subset','events','repaired','new_error','both_wrong','both_correct',
        'changed','wrong_to_wrong_changed','wrong_more_confident','reference_U_to_C','candidate_U_to_C',
        'reference_C_to_U','candidate_C_to_U','delta_CE','delta_Brier','delta_margin','gross_CE_benefit','gross_CE_damage']
    lines.extend([_view(tables.get('error_flip_summary',[]),flipfields),'',
        '修复/新增错误按真实访问事件统计，gross CE改善与gross损害分别汇总；net份额不能冒称gross份额。margin改善而仍判错不算修复；原argmax并列规则保留。部署、业务和内容的完整错误分项、置信度分区及全部20160行概率margin账本均在封存CSV。',''])
    for name,title in [('error_flip_probability_partition','按原/新错误状态的概率变化来源'),
        ('confidence_by_correctness','正确与错误预测的置信度')]:
        rows=tables.get(name,[])
        if rows and len(rows)<=160:lines.extend(['### '+title,'',_view(rows,flipfields+['arm','error_state','is_U','correct','confidence','mean_confidence','mean_CE','mean_Brier','mean_true_probability','mean_true_margin','max_CE','CE','Brier','events']),''])
    lines.extend(['## 7. 完整六类混淆矩阵',''])
    confusion=tables.get('confusion_overall',[])
    for arm in [r.get('arm') for r in performance]:
        rows=[r for r in confusion if r.get('arm')==arm]
        if not rows:continue
        matrix={(str(r.get('true_class')),str(r.get('prediction'))):r.get('count') for r in rows}
        lines.extend(['### '+str(arm),'',_table(['真实\\预测','0','1','2','3','4','5'],
            [[str(i),*[matrix.get((str(i),str(j)),'0') for j in range(6)]] for i in range(6)]), ''])
    lines.extend(['类别顺序：0 Bing搜索；1 MDN文档；2 GitHub仓库；3 Wikipedia文章；4 YouTube搜索；5 YouTube播放。总体矩阵是重复角色事件的描述；主F1仍按12格规定汇总，不能由总体CM替代。','',
        '## 8. 训练目标、梯度及数值验收','',
        _table(['核','模型数','先导复用','最大梯度','最大J重放误差','最大梯度重放误差','LBFGS最少','LBFGS最多','需Newton模型数'],numerical),'',
        '三核A1同政策：4000迭代/20000函数评价、1024 LBFGS阶段＋最多32 Newton，零参数初始化，原W L2=0.0025、bias不惩罚。新目标原坐标最大梯度≤1e−5，独立值/梯度重放<1e−10。','',
        '新旧损失目标的绝对数值不可比较：零logits时定义差已使N项减少约0.044794。各自目标验收和共同普通CE重放分开报告；A1在旧CE下不驻点不构成新目标求解失败。完整每模型审计与共同原CE值见all-A1-endpoints.csv。','',
        '### 同参数点的N竞争变化','',
        _table(['核','角色数','cos最小','cos中位','cos最大','梯度范数比中位','范数比最大','原错类条件熵均值','低温错类条件熵均值'],_gradient_summary(gradients)),'',
        '三核均在同角色冻结K00接收器处比较，不使用query反馈。总N梯度方向、范数和错类条件熵共同变化；不能把业务结果单独归因于角度。正确/错误N分层由该训练接收器判定，不由query标签决定，也不把错误生成行的损失占比升高视为已获迁移效力。','',
        '## 9. 工程、权限、计时与CUDA',''])
    for key in ('permissions','timings','gpu','resources','forecast','barriers','phase_order'):
        lines.extend(['### '+key,'','```json',json.dumps(c.clean(s.get(key,{})),ensure_ascii=False,sort_keys=True,indent=2),'```',''])
    lines.extend(['metadata-only独立核验只读取认证JSON/CSV和文件SHA，不重新加载模型或特征；形状/梯度数值来自数值生产者的封存审计，未冒称报告器重新求导。CUDA监控是设备级，未声称进程独占；模型求解时间合计与并行墙钟分开。','',
        '## 10. 结论边界与结束规则','',
        '本轮评价固定A1，没有根据query重新选温度或模型。若无可靠增量或明确退化，就关闭τ=0.25候选，不自动改温度、margin或重权。若三核均类似改善，只支持通用损失用途；相对同温度K00/PERM及交互的证据决定新增核的归因强度。满足效力与C代价后，也仅能成为实际H独立合同候选。','',
        '当前数据已用于多次研究，18内容的区间不是外部验证；源内结果不能替代未见部署、日期或实际H。所有旧KTA1、KSI1、SR1、先导和停止记录保持不变。','',
        '## 11. 完整封存附件','',
        '以下为全部评价CSV，不按结果方向筛选。较大的逐事件/内容/角色表以原始CSV交付；不是把缺失行或未运行端点记为零。',''])
    for name,desc in sources.items():lines.append('- ['+Path(desc['path']).name+']('+str(c.ROOT/desc['path']).replace('\\','/')+')：'+str(len(tables[name]))+'行')
    for desc in attachments:lines.append('- ['+Path(desc['path']).name+']('+str(c.ROOT/desc['path']).replace('\\','/')+')')
    lines.extend(['','输入摘要：`'+c.rel(source)+'`；SHA：`'+c.sha(source)+'`。',''])
    target=c.DOC/REPORT;c.require(not c.fs(target).exists(),'new full report; no overwrite')
    c.atomic(target,'\n'.join(lines).encode('utf8'))
    return dict(passed=True,report=c.descriptor(target),attachments=attachments,metadata_only=True,
        tensor_decodes=0,new_training=0,new_inference=0,new_scoring=0,new_statistics=0,seconds=time.perf_counter()-started)

def engineering():
    c.require(_table(['a'],[['x|y']]).count('\\|')==1,'table escaping')
    c.require(_flat(dict(a=dict(b=1)))=={'a.b':1},'complete nested CSV evidence')
    g=dict(kernel='K00P',gradient_cosine=.5,ordinary=dict(gradient=dict(norm=2),partitions=[dict(subset='all',wrong_class_conditional_entropy=1.)]),
        low_temperature=dict(gradient=dict(norm=3),partitions=[dict(subset='all',wrong_class_conditional_entropy=.2)]))
    c.require(_gradient_summary([g])[0][5]==1.5,'descriptive gradient ratio')
    return dict(passed=True,synthetic_only=True,no_tensors=True,no_scoring=True,no_training=True)

def synthetic_closeout():
    """Exercise real report schema with artificial metadata and CSV, no Torch."""
    root=c.ROOT/'outputs/n-slot-loss-smoothing-nls1/full-report-synthetic'/uuid.uuid4().hex
    spec=importlib.util.spec_from_file_location('nls1_full_report_private_'+uuid.uuid4().hex,c.CODE/'common.py')
    private=importlib.util.module_from_spec(spec);spec.loader.exec_module(private)
    private.OUT=root;private.DOC=root/'documents';namespace={}
    for node in ast.parse(Path(__file__).read_text(encoding='utf8')).body:
        if isinstance(node,(ast.Import,ast.ImportFrom)):
            if isinstance(node,ast.Import) and any(v.name=='common' for v in node.names):continue
            exec(compile(ast.Module(body=[node],type_ignores=[]),str(__file__),'exec'),namespace)
        elif isinstance(node,(ast.Assign,ast.FunctionDef)):
            exec(compile(ast.Module(body=[node],type_ignores=[]),str(__file__),'exec'),namespace)
    namespace['c']=private
    arms=[k+'_'+a for k in ('K00P','K11P','K11Pperm') for a in ('A0','A1')]+['S']
    performance=[dict(arm=a,F1_U=.8,F1_C=.85,F1_all=.83,CE_U=.5,Brier_U=.2,accuracy_U=.8) for a in arms]
    comps=[dict(comparison='C'+str(i),candidate='K11P_A1',reference='synthetic',delta_F1_U=.01,lower99=-.01,upper99=.02,supported_positive=False) for i in range(1,6)]
    evaluation=root/'evaluation';paths=[]
    for name,rows in [('primary_metrics',performance),('primary_comparisons',comps),
        ('C_cost',[dict(candidate='K11P_A1',reference='S',level='overall',delta_F1_C=0.,allowed_loss=.01,passed=True)]),
        ('confusion_overall',[dict(arm=a,true_class=i,prediction=j,count=int(i==j)*10) for a in arms for i in range(6) for j in range(6)])]:
        p=evaluation/(name+'.csv');namespace['_csv'](p,rows);paths.append(p)
    marker=evaluation/'complete.json';private.seal(marker,paths,synthetic_only=True)
    gradient=dict(kernel='K00P',gradient_cosine=.5,ordinary=dict(gradient=dict(norm=2),partitions=[]),low_temperature=dict(gradient=dict(norm=3),partitions=[]))
    endpoints=[dict(scope_id='synthetic/'+str(i),kernel=k,reused_pilot=i<12,max_gradient=1e-7,
        objective_replay_error=1e-13,gradient_replay_error=1e-13,lbfgs_updates=3,newton_updates=0) for i in range(120) for k in ('K00P','K11P','K11Pperm')]
    proof=dict(passed=True,accepted_new_models=360,endpoint_rows=endpoints,
        training_diagnostic_rows=[dict(gradient,kernel=k) for i in range(120) for k in ('K00P','K11P','K11Pperm')])
    summary=root/'full-summary.json';private.immutable(summary,dict(passed=True,synthetic_only=True,
        evaluation_complete=private.descriptor(marker),evaluation_summary=dict(performance=performance,comparisons=comps,all_C_practice_cost_passed=True),
        permissions=dict(H_reads=0,query_pre_reads=0)))
    rendered=namespace['render'](summary,verification=proof)
    private.seal(root/'complete.json',[summary,marker,private.ROOT/rendered['report']['path'],
        *[private.ROOT/d['path'] for d in rendered['attachments']]],synthetic_only=True)
    private.verify_receipt(root/'complete.json')
    return dict(passed=True,synthetic_only=True,report_readback=True,all_seven_confusions=True,
        private_common=True,no_tensors=True,no_real_query=True,no_training=True)
