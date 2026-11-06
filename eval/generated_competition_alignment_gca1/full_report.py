"""GCA1 complete report from caller-sealed in-memory tables; no source readers."""
from __future__ import annotations
import ast
from io import BytesIO
import importlib.util
import json
from pathlib import Path
import time
import uuid
import numpy as np
import pandas as pd
import common as c

REPORT='complete-report-20261104.md'
LABELS=('Bing','MDN','GitHub','Wiki','YT search','YT video')

def _n(value):
    if value is None or isinstance(value,(float,np.floating)) and not np.isfinite(value):return 'NA'
    if isinstance(value,(float,np.floating)):return f'{value:.7g}'
    if isinstance(value,(dict,list,tuple)):return json.dumps(c.clean(value),ensure_ascii=False,sort_keys=True)
    return value

def _table(frame,fields):
    if frame is None:return '无该表；见完整封存索引。'
    present=[f for f in fields if f in frame]
    if not present:present=list(frame.columns)[:10]
    def cell(value):return str(_n(value)).replace('|','\\|').replace('\n',' ')
    return '\n'.join(['|'+'|'.join(present)+'|','|'+'|'.join(['---']*len(present))+'|',
        *['|'+'|'.join(cell(row[f]) for f in present)+'|' for _,row in frame.iterrows()]])

def _select(frame,**values):
    if frame is None:return pd.DataFrame()
    mask=np.ones(len(frame),dtype=bool)
    for name,value in values.items():
        if name not in frame:return pd.DataFrame()
        mask&=frame[name].eq(value).to_numpy()
    return frame.loc[mask].copy()

def _figure(tables):
    data=tables.get('K11_self_U_visual_matrices')
    if data is None or len(data)!=30:return [],'未提供完整30类对图表输入；原始表保留。'
    try:
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
    except ModuleNotFoundError:return [],'当前环境未提供matplotlib；未安装依赖，交付完整数值表。'
    definitions=[('P_plus_mean_common_cohort','Increased training pressure share','viridis'),
        ('Q_soft_mean_common_cohort','Real A0 soft rival share (same valid cohort)','viridis'),
        ('reference_error_events','Real A0 errors: repeated role-visit events','magma'),
        ('pair_margin_change_mean','Real A1-A0 pairwise margin change','coolwarm')]
    fig,axes=plt.subplots(2,2,figsize=(14,11),constrained_layout=True)
    for ax,(column,title,cmapname) in zip(axes.flat,definitions):
        matrix=np.full((6,6),np.nan)
        for row in data.itertuples(index=False):
            value=getattr(row,column)
            if value is not None and np.isfinite(float(value)):matrix[int(row.true_class),int(row.competitor_class)]=float(value)
        cmap=plt.get_cmap(cmapname).copy();cmap.set_bad('#e5e7eb');options={}
        if column in ('P_plus_mean_common_cohort','Q_soft_mean_common_cohort'):options.update(vmin=0,vmax=1)
        if column=='pair_margin_change_mean':
            finite=np.abs(matrix[np.isfinite(matrix)]);lim=max(float(finite.max()) if len(finite) else 0.,1e-12)
            options.update(vmin=-lim,vmax=lim)
        image=ax.imshow(np.ma.masked_invalid(matrix),cmap=cmap,**options)
        ax.set_xticks(range(6),LABELS,rotation=35,ha='right');ax.set_yticks(range(6),LABELS)
        ax.set_xlabel('Rival class');ax.set_ylabel('True class');ax.set_title(title,fontsize=11)
        for y in range(6):
            for k in range(6):
                if np.isfinite(matrix[y,k]):
                    text=str(int(matrix[y,k])) if column=='reference_error_events' else f'{matrix[y,k]:.2f}'
                    ax.text(k,y,text,ha='center',va='center',fontsize=8,
                        color='black' if column=='pair_margin_change_mean' else 'white')
        fig.colorbar(image,ax=ax,shrink=.8)
    fig.suptitle('GCA1: K11 self-receiver, U businesses; descriptive distributions and endpoints',fontsize=14)
    target=c.DOC/'figures'/'K11-U-competition-and-margin.png'
    c.require(not c.fs(target).exists(),'new GCA1 figure; no overwrite')
    buffer=BytesIO();fig.savefig(buffer,format='png',dpi=180);plt.close(fig);c.atomic(target,buffer.getvalue())
    return [target],'四图单位不同；前两图按同一P+有效角色集合平均，错误图覆盖全部登记U事件，margin是实际端点均值。灰色为对角或NA，未填零。'

def render(summary,tables,stage=None):
    """Root owns all reads/seals; only supplied new result tables are consumed."""
    started=time.perf_counter();stage=stage or {};s=summary.get('analysis',summary.get('analysis_summary',summary))
    if 'summary' in s and 'source_roles' not in s:s=s['summary']
    c.require(s.get('passed') is True and s.get('source_roles')==120,'complete120 diagnostic summary')
    c.require(s.get('scored_prediction_rows')==20160 and s.get('training_pair_rows')==54000 and
        s.get('all_subset_training_pair_rows')==18000,'complete score/training pair counts')
    c.require(s.get('frozen_count_replay_passed') is True,'old counts exactly replayed before report')
    c.require(len(tables.get('K11_self_U_all30pairs',[]))==30,'all30 class pairs retained')
    figures,note=_figure(tables) if stage.get('make_figures',True) else ([], '本次收尾不绘图，完整数值表保留。')
    primary=tables.get('primary_U_alignment',pd.DataFrame())
    common=tables.get('primary_U_common_valid_differences',pd.DataFrame())
    pair=tables['K11_self_U_all30pairs']
    lines=['# GCA1：生成—真实任务类别竞争一致性——完整冻结诊断报告','',
        '日期：2026-11-04。覆盖120个合法源内任务。本轮复用NLS1分数，不训练、不生成、不做新query前向，不新增F1或bootstrap；实际H及query-pre未读取。','',
        '## 1. 研究问题与范围','',
        '检查生成N上增加的具体错类梯度质量，是否对应同角色/业务真实query的竞争类型，以及实际A0/A1终态边界如何变化。类对重合、冻结点压力和终态变化分别描述，不合并成因果结论。','',
        _table(pd.DataFrame([dict(stage='固定工程先导',roles=12,N_forward_calls=60,N_rows=69120,pair_rows=5400,query='未读取'),
            dict(stage='完整冻结诊断',roles=120,N_forward_calls=600,N_rows=691200,pair_rows=54000,query='复用封存分数')]),
            ['stage','roles','N_forward_calls','N_rows','pair_rows','query']),'',
        '每role五个物理组合：三核自身A0接收器，以及共同K00接收器上的K11/PERM。K00自身为共同接收器参照时精确复用，未增加第六次前向。每组合1152行＝144父访问×M8，两温度从同一logits计算。','',
        '54000训练pair行含all/correct/wrong三层；仅all层18000行进入对齐，形成3600个role×组合×业务组。七管线20160评分行仅18内容、288不同访问；五项端点比较14400事件、五错类margin72000行，均不是新增独立样本。','',
        '## 2. 定义与接收器隔离','',
        r'$$p_\tau=softmax(z/\tau),\quad r_{\tau,k}=softmax(z_{-y}/\tau)_k,\quad a_{\tau,ik}=w_i p_{\tau,ik},\quad\Delta a_{ik}=w_i(p_{0.25,ik}-p_{1,ik}).$$','',
        '冻结θ时正温度不改变预测或最高错类身份；条件份额r变大不等于实际a增强。参数梯度还乘输入并跨行抵消，不能用总范数代替逐行压力。','',
        r'$$A^+_{yk}=\sum_i\max(\Delta a_{ik},0),\quad P_k=A^+_{yk}/\sum_{j\ne y}A^+_{yj},\quad Overlap(P,Q)=\sum_{k\ne y}\min(P_k,Q_k).$$','',
        '主Q为同一A0接收器的全部真实query平均错类条件份额。A−及条件错误Qerr是补充，JS用自然对数。零正增加或零真实错误保留NA，不加epsilon，不按压力大小事后删组。','',
        'N训练父和query不对应同一访问，只在role/真实业务比较分布，不按行序、URL或最近邻伪配对。各核self差异包含材料及接收器变化；共同K00表固定同一个query接收器。','',
        'self实际端点为各核A1−A0；commonK00/K11端点为K11_A0−K00_A0材料差，commonK00/PERM未登记此端点而保留NA。不得与C2混讲。冻结A0温度敏感性也不是A1从零初始化的训练轨迹。','',
        '## 3. 实施步骤与旧计数重放','',
        '1. 认证旧完成链、120角色、模型/M8/成员指纹及分数生产者。','2. 认证复用12个先导训练账本，只补108角色并封存全部训练侧。',
        '3. 复用七管线logits/标签，禁止query特征读取及新前向。','4. 展开五比较的30类对、内容、错误状态与margin。',
        '5. 依固定接收器、NA和共同有效集合政策对齐。','6. 独立核验、封存并报告，不自动启动干预。','',
        _table(tables.get('frozen_count_replay'),['comparison','subset','observed_repairs','expected_repairs','observed_new_errors',
            'expected_new_errors','observed_reference_U_to_C','expected_reference_U_to_C','observed_alternative_U_to_C','expected_alternative_U_to_C','passed']),'',
        _table(tables.get('q_endpoint_summary'),['comparison','subset','events','repaired','new_error','both_wrong','both_correct',
            'wrong_to_wrong_changed','delta_CE','delta_Brier','delta_margin','distinct_visits','distinct_contents','roles']),'',
        '这些为旧模型事件的精确重放，不重新生成主F1或区间。NLS1原五项99%区间不能移植为本轮诊断检验。','',
        '## 4. 主U对齐、覆盖与原压力大小','',
        _table(primary,['diagnostic_type','kernel','receiver','value','defined_cells','required_cells','valid_roles','registered_roles',
            'distinct_query_contents','distinct_query_visits']),'',
        '先role内U两类等权，再格内角色等权，最后mask与四部署等权。必要业务缺失使role-U为NA，任一格无有效角色使总体12格NA；不删格后冒称总体。C和全六类完整附表另列。','',
        _table(tables.get('pressure_denominator_coverage'),['diagnostic_type','kernel','receiver','is_U','business_groups','positive_groups',
            'zero_positive_groups','min_positive_total','median_positive_total','min_positive_relative_N_mass','total_positive_pressure']),'',
        '高Overlap仅表示归一分配近似；极小A+也可能获得高值。保留最小正压力、相对N质量和零分母覆盖，不增加新资格阈值。原压力质量与归一分布不能混加。','',
        '### 共同有效集合差异','',
        _table(common,['comparison','value','defined_cells','required_cells','valid_roles','registered_roles','distinct_query_contents','distinct_query_visits']),'',
        '差值使用共同有效role/业务集合，各臂自身有效均值另报。self差异含接收器变化，共同K00才固定接收器；不能将不同NA分母的均值硬相减。','',
        '## 5. 完整30类对：K11自身接收器的U业务','',
        '所有30行均保留。P与Q均值使用同一P+有效角色集合；错误计数覆盖全部登记U事件，分母不同已分别命名。压力是冻结点量，margin和错误是实际端点，未建立因果对应。','',
        _table(pair,['true_business','competitor_business','training_role_pairs','P_plus_defined_role_pairs','positive_pressure_original_mass',
            'P_plus_mean_common_cohort','Q_soft_mean_common_cohort','reference_error_events','alternative_error_events','pair_margin_change_mean']),'',
        '### 同30类对的错误转换','',
        _table(pair,['true_business','competitor_business','reference_error_events','repaired_from_competitor','new_error_to_competitor',
            'still_wrong_same_competitor','still_wrong_left_competitor','still_wrong_enter_competitor','reference_error_conditional_share']),'',
        '每role/业务仅四次query，零观察错误不等于竞争无用。无A0错误时Qerr为NA，而全部query软竞争仍定义。','']
    for path in figures:lines.extend(['!['+path.stem+']('+str(path).replace('\\','/')+')',''])
    lines.extend([note,'','## 6. 部署、业务与全部内容支持',''])
    for key,title,fields in [
        ('q_by_deployment','实际query部署',['comparison','query_deployment','is_U','events','repaired','new_error','delta_CE','delta_margin','distinct_visits','distinct_contents','roles']),
        ('q_by_business','全部业务',['comparison','true_class','is_U','events','repaired','new_error','delta_CE','delta_margin','distinct_visits','distinct_contents']),
        ('full_content_ledger','全部内容',['comparison','content_id','events','repaired','new_error','wrong_to_wrong_changed','delta_CE','delta_margin','distinct_visits','roles'])]:
        lines.extend(['### '+title+'（C2，U）','',_table(_select(tables.get(key),comparison='C2',is_U=True),fields),''])
    concentration=_select(tables.get('q_content_concentration'),comparison='C2',subset='U')
    if len(concentration):concentration=concentration[concentration.events.gt(0)]
    lines.extend(['### 非零错误类对的内容集中度','',_table(concentration,['true_class','competitor_class','kind','events','distinct_visits',
        'distinct_contents','roles','top1_events','top3_events','top1_share','top3_share']),'',
        '完整内容表与移除单内容敏感性都在附件；它固定训练和模型，不是LOCO重训、独立测试或主F1重算。top1/top3只解释，不回流材料筛选。','',
        '## 7. 增加压力与实际margin并表','',
        _table(_select(tables.get('pressure_endpoint_crosstab'),diagnostic_type='self',kernel='K11P',is_U=True),
            ['error_status','pressure_status','pair_groups','role_count','positive_pressure_original_mass','endpoint_defined',
             'endpoint_margin_up','endpoint_margin_down','endpoint_margin_equal','endpoint_margin_NA']),'',
        '类对重合但margin下降意味着重合并不充分；margin上升仍未修复也不说明继续锐化就能跨界。role/业务/竞争组不是独立样本，冻结点压力不是实际训练轨迹，不能称某项压力造成query变化。','',
        '## 8. 数值与解释限制','',
        '训练竞争及父汇总由冻结CUDA float64计算，query仅重放封存分数。训练near-tie阈值1e−10，query为1e−12，不直接比较两者近并列数量。',
        'all_views_same_wrong_parents不是按当前错类k筛选的父数，本报告没有称其为y→k统一主导父数。每错类分配使用highest_wrong_mass或父级dominant_wrong_class。',
        '实际支持仅18个query内容、每业务3个内容、288访问；角色、M8和类别对均不增加独立支持。全部是历史同批材料的探索性冻结诊断，不新增确认性显著性或外部泛化结论。','',
        '## 9. 计时、CUDA、权限与验收',''])
    for key in ('activity_seconds','timings','gpu','GPU','access','permissions','verified_counts','reuse','forecast','budget'):
        if key in stage:
            text=json.dumps(c.clean(stage[key]),ensure_ascii=False,sort_keys=True,indent=2)
            lines.extend(['### '+key,'','\n'.join('    '+line for line in text.splitlines()),''])
    lines.extend(['训练、生成、新query前向、新F1及新bootstrap均0；600次冻结N前向单列。报告和图只消费本轮派生表，不读取旧模型、特征或PCAP。','',
        '## 10. 结项边界','',
        '高对齐不证明有可迁移梯度，低对齐不否定所有配对或漂移。保留部署/业务异质性及内容依赖；没有稳定模式时限定解释，不用同批query调温度、删父、改损失或自动打开实际H。',
        'NLS1固定0.25候选的结项及旧F1保持不变。本轮清楚失配至多为下一份独立干预合同提供依据，不能把同一诊断再命名为独立验证。','',
        '## 11. 全部数值表索引',''])
    descriptors=stage.get('table_descriptors',{})
    if isinstance(descriptors,dict):descriptors=list(descriptors.items())
    else:descriptors=[(Path(d['path']).stem,d) for d in descriptors]
    for name,d in descriptors:
        path=Path(d['path']);path=path if path.is_absolute() else c.ROOT/path
        lines.append('- ['+str(name)+']('+str(path).replace('\\','/')+')；SHA '+str(d.get('sha256','见封存')))
    if not descriptors:lines.append('完整数值表由调用方analysis-complete封存；本次未传表路径。')
    lines.extend(['','附件保留全部五项端点比较、接收器政策、类对、NA组、共同有效集合及不利结果。',''])
    target=c.DOC/REPORT;c.require(not c.fs(target).exists(),'new GCA1 full report; no overwrite')
    c.atomic(target,'\n'.join(lines).encode('utf8'))
    return dict(passed=True,report=target,figures=figures,report_descriptor=c.descriptor(target),
        figure_descriptors=[c.descriptor(p) for p in figures],new_training=0,new_query_inference=0,new_F1=0,
        new_bootstrap=0,seconds=time.perf_counter()-started)

def engineering():
    text=_table(pd.DataFrame([dict(x='a|b',value=np.nan)]),['x','value'])
    c.require('a\\|b' in text and 'NA' in text,'Markdown escaping/NA')
    c.require(len(_select(pd.DataFrame([dict(a=1),dict(a=2)]),a=1))==1,'explicit filtering')
    return dict(passed=True,synthetic_only=True,no_readers=True,no_training=True,no_real_query=True)

def synthetic_closeout():
    """Private artificial report/figure and readback; live outputs unchanged."""
    root=c.ROOT/'outputs/generated-competition-alignment-gca1/report-synthetic'/uuid.uuid4().hex
    spec=importlib.util.spec_from_file_location('gca1_report_private_'+uuid.uuid4().hex,c.CODE/'common.py')
    private=importlib.util.module_from_spec(spec);spec.loader.exec_module(private)
    private.OUT=root;private.DOC=root/'documents';namespace={}
    for node in ast.parse(Path(__file__).read_text(encoding='utf8')).body:
        if isinstance(node,(ast.Import,ast.ImportFrom)):
            if isinstance(node,ast.Import) and any(v.name=='common' for v in node.names):continue
            exec(compile(ast.Module(body=[node],type_ignores=[]),str(__file__),'exec'),namespace)
        elif isinstance(node,(ast.Assign,ast.FunctionDef)):
            exec(compile(ast.Module(body=[node],type_ignores=[]),str(__file__),'exec'),namespace)
    namespace['c']=private
    pairs=pd.DataFrame([dict(true_class=y,competitor_class=k,true_business=LABELS[y],competitor_business=LABELS[k],
        training_role_pairs=40,P_plus_defined_role_pairs=40,positive_pressure_original_mass=.01,
        P_plus_mean_common_cohort=.2,Q_soft_mean_common_cohort=.2,reference_error_events=int(k==(y+1)%6),
        alternative_error_events=0,pair_margin_change_mean=.1,new_error_to_competitor=0) for y in range(6) for k in range(6) if k!=y])
    s=dict(passed=True,source_roles=120,scored_prediction_rows=20160,training_pair_rows=54000,
        all_subset_training_pair_rows=18000,frozen_count_replay_passed=True,synthetic_only=True)
    result=namespace['render'](dict(analysis=s),dict(K11_self_U_all30pairs=pairs,K11_self_U_visual_matrices=pairs),
        dict(make_figures=True,verified_counts=dict(synthetic_only=True)))
    files=[result['report'],*result['figures']]
    private.seal(root/'complete.json',files,synthetic_only=True);private.verify_receipt(root/'complete.json')
    return dict(passed=True,synthetic_only=True,private_common=True,report_written_and_readback=True,
        figure_count=len(result['figures']),Path_return=True,no_real_query=True,no_training=True)
