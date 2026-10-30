"""STV1 full report from sealed aggregate/diagnostic tables only.

No training, inference, score computation, bootstrap or raw query reader is
available here. The final seal is exercised by tests_full_report.py.
"""
from common import *

FULL=OUT/'full';STATS=FULL/'statistics'
METRICS=['F1_U','F1_C','F1_all','CE_U','CE_C','CE_all','Brier_U','Brier_C','Brier_all',
         'accuracy_U','accuracy_C','accuracy_all','C_to_U','U_to_C','U_internal_wrong']
TABLE_NAMES=['pooled','deployment','seed-summary','business','deployment-business','classes',
    'physical-classes','confusion-physical','content-errors','content-summary','probability-quality',
    'error-flips','error-flip-summary','deployment-mask','physical-summary']
READOUTS=('L','J','F')


def _fmt(value):
    if value is None:return 'NA'
    if isinstance(value,(bool,np.bool_)):return '是' if bool(value) else '否'
    if isinstance(value,(float,np.floating)):
        if not np.isfinite(value):return 'NA'
        return f'{float(value):.6e}' if 0<abs(float(value))<1e-4 else f'{float(value):.6f}'
    if isinstance(value,(dict,list,tuple,np.ndarray)):
        value=json.dumps(canonical(value),ensure_ascii=False,separators=(',',':'))
    return str(value).replace('|','\\|').replace('\n',' ')


def table(rows,columns=None,max_rows=None):
    if isinstance(rows,pd.DataFrame):
        columns=[c for c in (columns or list(rows.columns)) if c in rows]
        rows=rows[columns].to_dict('records')
    else:rows=list(rows)
    if not rows:return '无该口径记录；完整清单及NA原因见封存文件。'
    columns=columns or list(rows[0]);total=len(rows)
    if max_rows is not None:rows=rows[:max_rows]
    text='\n'.join(['| '+' | '.join(columns)+' |','| '+' | '.join(['---']*len(columns))+' |']+
        ['| '+' | '.join(_fmt(row.get(c)) for c in columns)+' |' for row in rows])
    if len(rows)<total:text+=f'\n\n正文按生产者固定顺序展示{len(rows)}/{total}行；完整CSV及Parquet保留全部行，未据分数筛选。'
    return text


def _receipt(path):
    # Do not blindly traverse producer inputs: a statistics receipt may also
    # reference its scored-data barrier. Report readers only decode the exact
    # aggregate/diagnostic members selected below.
    value=read(path);require(value.get('passed') is True,'STV1 report unaccepted derivative receipt '+rel(path))
    require(isinstance(value.get('files'),dict),'STV1 report needs explicit derivative file map')
    return value


def _aggregate(name,receipt):
    require(name in TABLE_NAMES,'STV1 report aggregate name not registered')
    p=STATS/(name+'.parquet');key=rel(p)
    require(key in receipt['files'],'STV1 report missing sealed aggregate '+name)
    checked(p,receipt['files'][key],'STV1 report sealed aggregate')
    return pd.read_parquet(fs(p))


def _json(name,receipt):
    require(name in {'primary-family','C-cost','validation','verification'},'STV1 report JSON name not registered')
    p=STATS/(name+'.json');require(rel(p) in receipt['files'],'STV1 report missing sealed JSON '+name)
    checked(p,receipt['files'][rel(p)],'STV1 report sealed JSON');return read(p)


def _runtime(summary):
    files=[];records=[]
    for entry in summary.get('immutable_inputs',[]):
        require(isinstance(entry,dict) and {'path','sha256'}<=set(entry),'STV1 typed immutable report input')
        p=ROOT/entry['path'];name=p.name.lower()
        require(not any(t in name for t in ['cost-ledger','active-session','progress','gpu-latest']),
            'STV1 report must not bind a mutable runtime pointer')
        require(p.suffix.lower() in {'.json','.parquet','.csv','.md'},'STV1 report runtime derivative type')
        checked(p,entry['sha256'],'STV1 immutable report provenance');files.append(p)
        records.append(dict(path=rel(p),sha256=entry['sha256']))
    gpu=summary.get('gpu',{})
    if gpu.get('path'):
        p=ROOT/gpu['path'];require(p.suffix.lower()=='.parquet' and 'gpu-latest' not in p.name.lower(),
            'STV1 GPU sampling must be immutable')
        checked(p,gpu['sha256'],'STV1 immutable GPU samples');files.append(p)
    return files,records,gpu


def _query_diagnostics():
    marker=FULL/'query-diagnostics/complete.json';receipt=_receipt(marker);data={};files=[marker]
    root=fs(marker.parent).resolve()
    for key,digest_value in sorted(receipt['files'].items()):
        p=ROOT/key
        if p.suffix.lower()!='.parquet':continue
        require(fs(p).resolve().is_relative_to(root),'STV1 report diagnostic outside dedicated derivative root')
        require(not any(t in p.name.lower() for t in ['raw-query','query-post','query-pre','scored-visits']),
            'STV1 report cannot read raw query/scored payload as diagnostics')
        checked(p,digest_value,'STV1 sealed query spectral derivative');data[p.stem]=pd.read_parquet(fs(p));files.append(p)
    require(bool(data),'STV1 full report needs sealed source-query spectral diagnostics')
    return data,files,receipt


def _figures(pooled,deployment,primary):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'svg.fonttype':'none'})
    dest=DOC/'figures';fs(dest).mkdir(parents=True,exist_ok=True);files=[]
    x=np.arange(len(MATERIALS))
    fig,axes=plt.subplots(1,2,figsize=(11.5,4.3))
    for j,rule in enumerate(READOUTS):
        view=pooled[pooled.rule.eq(rule)].set_index('material').loc[list(MATERIALS)]
        for ax,key in zip(axes,['F1_U','F1_C']):ax.bar(x+(j-1)*.24,view[key]*100,.24,label=rule)
    for ax,key in zip(axes,['F1_U','F1_C']):
        ax.set_xticks(x,list(MATERIALS));ax.set_ylabel(key+' (%)');ax.grid(axis='y',alpha=.2)
    axes[1].legend(title='L=linear; J=old RFF; F=RF167');fig.tight_layout()
    p=dest/'source-transfer-learning-rules.png';fig.savefig(fs(p),dpi=180);plt.close(fig);files.append(p)
    fig,ax=plt.subplots(figsize=(10,4.5))
    for y,row in enumerate(primary):
        ax.hlines(y,100*row['lower'],100*row['upper'],color='#24658d')
        ax.scatter(100*row['estimate'],y,color='#24658d',s=22)
    ax.axvline(0,color='black',lw=.8);ax.set_yticks(range(len(primary)),[r['name'] for r in primary]);ax.invert_yaxis()
    ax.set_xlabel('F1_U contrast (percentage points); 98.75% family-adjusted intervals');ax.grid(axis='x',alpha=.2);fig.tight_layout()
    p=dest/'source-transfer-primary-family.png';fig.savefig(fs(p),dpi=180);plt.close(fig);files.append(p)
    depcol='query_deployment' if 'query_deployment' in deployment else 'target'
    fig,axes=plt.subplots(1,2,figsize=(11.8,4.4))
    for arm in ['SRC-RP0::L','SRC-RP0::J','SRC-RP0::F','SRC-RG0::F','RR::F','S::F']:
        part=deployment[deployment.arm.eq(arm)]
        require(part[depcol].is_unique,'STV1 report deployment table must already pool seed/mask metrics')
        part=part.set_index(depcol).loc[PROTOCOLS]
        for ax,key in zip(axes,['F1_U','F1_C']):ax.plot(x,part[key]*100,'o-',lw=1,label=arm)
    for ax,key in zip(axes,['F1_U','F1_C']):
        ax.set_xticks(x,['SS','VLESS','Trojan','VMess']);ax.set_ylabel(key+' (%)');ax.grid(alpha=.2)
    axes[1].legend(fontsize=7,loc='center left',bbox_to_anchor=(1.02,.5));fig.tight_layout()
    p=dest/'source-transfer-deployments.png';fig.savefig(fs(p),dpi=180);plt.close(fig);files.append(p)
    fig,axes=plt.subplots(1,2,figsize=(11,4.3))
    for j,rule in enumerate(READOUTS):
        part=pooled[pooled.rule.eq(rule)].set_index('material').loc[list(MATERIALS)]
        for ax,key in zip(axes,['CE_U','Brier_U']):ax.bar(x+(j-1)*.24,part[key],.24,label=rule)
    for ax,key in zip(axes,['CE_U','Brier_U']):ax.set_xticks(x,list(MATERIALS));ax.set_ylabel(key);ax.grid(axis='y',alpha=.2)
    axes[1].legend();fig.tight_layout()
    p=dest/'source-transfer-probability-quality.png';fig.savefig(fs(p),dpi=180);plt.close(fig);files.append(p)
    return files


def _scalar_csv(frame):
    columns=[]
    for key in frame:
        # Rich feature/moment arrays remain in their sealed Parquet producer;
        # scalar CSVs are portable and do not lose the authoritative vectors.
        if not any(isinstance(v,(np.ndarray,list,tuple,dict)) for v in frame[key].head(20)):columns.append(key)
    return frame[columns].to_csv(index=False)


def generate(summary,status='complete'):
    require(status=='complete','STV1 complete report requires completed evaluation')
    marker=FULL/'reports/complete.json'
    if fs(marker).exists():return sealed(marker)
    receipt=_receipt(STATS/'complete.json')
    tables={name:_aggregate(name,receipt) for name in TABLE_NAMES}
    pooled=tables['pooled']
    require(len(pooled)==12 and pooled.arm.nunique()==12
        and set(pooled.arm)=={m+'::'+r for m in MATERIALS for r in READOUTS},'STV1 all twelve logical rules')
    if 'rule' not in pooled:pooled=pooled.assign(rule=pooled.method)
    require(set(pooled.rule)==set(READOUTS),'STV1 L/J/F complete')
    primary_doc=_json('primary-family',receipt);primary=primary_doc['comparisons']
    require(primary_doc.get('family')==4 and len(primary)==4
        and abs(float(primary_doc.get('coverage',0))-.9875)<1e-12,'STV1 four-comparison 98.75% family')
    costs=_json('C-cost',receipt);validation=_json('validation',receipt);verification=_json('verification',receipt)
    require(validation.get('passed') is True and verification.get('passed') is True,'STV1 independent statistics/readback accepted')
    qdiag,qfiles,qreceipt=_query_diagnostics();runtime_files,runtime_records,gpu=_runtime(summary)
    figures=_figures(pooled,tables['deployment'],primary)
    rows=[dict(name=p['name'],estimate_pp=100*p['estimate'],lower_pp=100*p['lower'],upper_pp=100*p['upper'],
               positive=p['positive'],negative=p['negative'],terms=p['terms']) for p in primary]
    primary_counts=[dict(state=state,comparisons=[p['name'] for p in primary if cond(p)]) for state,cond in [
        ('严格为正',lambda p:p['positive']),('严格为负',lambda p:p['negative']),
        ('包含零',lambda p:not p['positive'] and not p['negative'])]]
    scalar_summary=[dict(item=k,value=v) for k,v in summary.items() if not isinstance(v,(dict,list,tuple))]
    stages=summary.get('stages',summary.get('stage_seconds',{}))
    stage_rows=[dict(stage=k,value=v) for k,v in stages.items()] if isinstance(stages,dict) else stages
    main_columns=['arm','material','rule',*METRICS]
    lines=['# STV1完整实验报告：新增谱关系的源内真实post迁移验证','',
        '状态：固定全矩阵、真实源内query-post预测、标签评分、共享内容统计及独立重放已经封存。'
        '本报告只读取封存聚合／诊断派生表，不训练、不重新推理、不评分或重做bootstrap。','',
        '## 1. 研究问题与主要结果','',
        '本轮检验生成训练材料中学到的谱判别关系，是否能迁移到合法、内容外、真实post查询。'
        'RBD1先前证明LOCK／RF167可以修复原联合RFF退化，却未超过同材料LR。STV1补充缺失的源内生成训练→真实查询证据，'
        '没有扩频率、专家、网络或正则网格。','',table(pooled,main_columns),'',table(primary_counts),'',
        '是否优于同材料LR、同规则S和Group必须分别由预登记比较回答。训练风险下降、谱距离缩小或F优于旧J，均不能替代这些终点。','',
        '## 2. 数据、任务与独立样本数','',
        '固定SS、VLESS、Trojan、VMess四TCP部署，业务为Bing搜索、MDN文档、GitHub仓库、Wikipedia文章、YouTube搜索及YouTube视频。'
        '原库30内容、每内容每部署四重复、480次访问。本轮沿用60父角色各两个源内任务，共120任务；真实query只有18个全局内容、'
        '每业务3内容、四部署共288次不同访问。120×24＝2880是角色查询事件，不是独立样本。','',
        table([dict(class_id=i,business=lab) for i,lab in enumerate(LABELS)]),'',
        table([dict(item=k,value=v) for k,v in dict(source_tasks=120,train_contents_per_task=18,C_contents=12,U_contents=6,
            real_training_source_visits=144,pseudo_target_C_visits=48,forbidden_pseudo_target_U_training_visits=24,
            query_visits_per_task=24,query_U=8,query_C=16,distinct_query_contents=18,distinct_query_visits=288,
            physical_prediction_events=80640).items()]),'',
        '同内容的全部部署、重复、两侧和内部连接整体隔离。每任务实际outer目标部署完全排除，伪目标为原固定循环下一部署。'
        'role_target只是组织角色，query_deployment才是实际查询部署；报告部署结果使用后者。分类单位为父访问。','',
        '## 3. 权限与执行屏障','',
        '训练只使用合法源库和伪目标C，伪目标U训练pre/post均禁用。先封存合同／材料／公式与全部3360模型，'
        '再读取source-query-post；全部80640无标签预测封存后，才读取标签并进行业务分层。'
        '推理只接收post的167维数值，不接收真实pre、标签、C/U、内容标识、IP、端口、SNI或协议身份。'
        '本轮不开query-pre或其已有M64派生物，完全没有实际H阶段。','',
        '这些source-query在历史源内研究中已被使用；固定新参数不会使其成为外部盲测。旧源码、结果及停止记录保留。','',
        '## 4. 四种训练材料与风险质量','',
        '冻结同source作用域原P/G核，为两个源部署的48个U训练父分别产生M8；全120任务共92160个新增训练访问视图，'
        '包含先导9216视图。它们不是新采集访问，flow级采样次数另计，不重训CC1核。','',
        '令RR的U业务均值为mu_RR,y，分别将P/G生成材料的业务均值平移到该中心：'
        '`x_RP0=x_P8+mu_RR,y−mu_P8,y`，`x_RG0=x_G8+mu_RR,y−mu_G8,y`。'
        '共同类别位置及每父八视图差保留；中心只来自合法训练源post和训练C，不是真实伪目标U。','',
        table([dict(material='SRC-RP0',rows=432,C='48 × 1/72',U='48父 × 8视图 × 1/1152',source='真配冻结核M8＋RR类中心'),
            dict(material='SRC-RG0',rows=432,C='48 × 1/72',U='48父 × 8视图 × 1/1152',source='Group冻结核M8＋相同RR类中心'),
            dict(material='RR',rows=96,C='48 × 1/72',U='48 × 1/144',source='原适配源U post＋真实C'),
            dict(material='S',rows=336,C='原48行质量',U='原真实源144＋CORAL副本144质量',source='充分单侧post参照')]),'',
        '总质量1、每类1/6，损失为sum(mass×CE)，不再除训练行数。S保持完整原风险。'
        'SRC-RP0／SRC-RG0是新源内简化材料，不含LOCAL4，不能称为outer R-ID／R-GT-ID的直接复现。'
        '标准化摘要平移也不声称能解码为合法TCP会话。','',
        '## 5. 固定表示、模型、正则与求解配置','',
        'x为同source训练区原mu/scale下的167维；三seed的32对冻结频率构成'
        '`phi=[cos(x Omega^T),sin(x Omega^T)]/sqrt(32)`，共64维。全cos后全sin，无随机phase、额外常量列、phi列标准化或训练中心化。'
        'Omega/h仅来自同source的192个真实训练参考父；不借outer尺度或用query重新拟合。','',
        table([dict(readout='L',logits='Wx+b',dimensions=167,lambda_x=.0025,lambda_F='无',initialization='零',endpoints_per_material=1),
            dict(readout='J',logits='Wx+Vphi+b',dimensions=231,lambda_x=.0025,lambda_F='.0025/167',initialization='零',endpoints_per_material=3),
            dict(readout='F',logits='Wx+Vphi+b',dimensions=231,lambda_x=.0025,lambda_F=.0025,initialization='同材料L嵌入(W_L,0,b_L)',endpoints_per_material=3)]),'',
        table([dict(item=k,value=v) for k,v in dict(t=4,kappa=1,frequency_seeds=list(SEEDS),bias_regularized=False,
            dtype='CUDA float64',LBFGS_phase_updates=1024,Newton_max_updates=32,total_iteration_cap=4000,
            function_evaluation_cap=20000,original_gradient_gate=1e-5,objective_gradient_replay_gate=1e-10).items()]),'',
        '本轮固定t=4、κ=1，未将旧query选出的κ返回相同query充当新独立验证。旧prepared.parent_t保留为历史字段，'
        '新风险另存t=4指纹；旧端点仅在完整风险、尺度、频率与原数值重放一致时复用。'
        '可逆预条件化不改变原W/V上的L2，不给bias新增正则。','',
        '## 6. 执行步骤与端点复用','',
        '1. P0认证旧生产者、120任务成员和权限，登记672个元数据兼容旧J候选；这不等于全部已通过风险重放。\n'
        '2. P1只读整理60角色既有谱账本，明确OOF=False和RR参考身份。\n'
        '3. P2固定12任务完成336端点：276新拟合、60旧J核验复用，合成NR2/Newton另计。\n'
        '4. 完整轮核验先导缓存，补余下108任务；四材料×(L1＋J3＋F3)×120＝3360端点。\n'
        '5. 全模型与训练moment封存后预测真实query-post；L只拟合一次，物理预测合计80640行。\n'
        '6. 全预测封存后解锁标签，统一评分、谱迁移诊断和四项共享18内容区间。\n'
        '7. 独立CPU重放、报告及最终预算关闭；不按局部新F1决定是否继续剩余任务。','',
        table(scalar_summary,['item','value']),'',
        '3360端点包括先导336及认证旧端点，不等于完整轮重新拟合3360次。实际新增／复用计数以上述执行摘要为准。','',
        '## 7. 完整真实query结果与四项主比较','',
        '先在query_deployment×mask×物理seed内池化全部任务的六类混淆矩阵，再计算指标；部署／遮蔽等权，最后平均三seed指标。'
        'L为单seed0的逻辑参照，不重复拟合、不平均概率、不把三个seed混淆矩阵集成。F1_U仍包含C→U假阳性的代价。','',
        '估计对象是固定120任务程序的预测事件加权、部署／遮蔽等权源内表现；它不是每个去重访问简单等权，也不是逐任务F1的算术平均。','',
        table(pooled,main_columns),'',
        '![固定读出与材料](figures/source-transfer-learning-rules.png)','',
        '10000次按业务分层的共享18内容簇bootstrap，每业务3内容有放回抽样；同内容所有部署、重复、任务和seed共同抽样。'
        'seed=2026102803，四项Bonferroni单项覆盖率98.75%。不沿用旧30内容数组，不将120任务或2880查询事件作为独立样本。','',
        table(rows,['name','estimate_pp','lower_pp','upper_pp','positive','negative','terms']),'',
        '![四项预登记比较](figures/source-transfer-primary-family.png)','',
        '## 8. 部署、业务、seed与内容分项','',
        table(tables['deployment'],['query_deployment','target',*main_columns],max_rows=100),'',
        '![实际query部署分项](figures/source-transfer-deployments.png)','',
        table(tables['business'],['arm','material','rule','class_id','label_id','scope','F1','CE','Brier','accuracy','correct','errors'],max_rows=240),'',
        table(tables['seed-summary'],['arm','material','rule','seed',*METRICS],max_rows=100),'',
        '内容、逐部署业务、遮蔽与完整6×6混淆矩阵全部导出，不只报告最优部署或三seed平均。'
        '同一query可能由多个训练任务预测，内容级区间将这些事件绑定，不能把分项表行数称作独立访问数。','',
        '## 9. 误差翻转、概率质量与C代价','',
        table(tables['error-flip-summary'],max_rows=240),'',
        '修复错误与新增错误都保留；按同任务、同访问、同频率seed配对，L引用唯一seed0。错误到错误的类别变化另记，不能只看净修复数。','',
        table(tables['probability-quality'],max_rows=180),'',
        '![概率质量](figures/source-transfer-probability-quality.png)','',
        table(costs.get('comparisons',[])),'',
        'C总体F1下降不超过1个百分点、各实际query部署不超过2个百分点，是相对同规则S的点估计实践筛查，'
        '不是统计非劣性区间，也不是每个内部任务必须逐项通过的科学放行门。CE/Brier与过度自信完整报告，不隐去F1与概率指标的分歧。','',
        '## 10. 新谱迁移账本','',
        '本轮新moment和分支诊断比较生成训练→同训练RR、生成训练→真实留出query、RR训练→真实留出query。'
        '训练到query的均值差同时包含内容变化，不能全部归给生成器。所有向量只在各自source／seed坐标中比较，跨作用域只汇总标量。'
        '真query标签仅在全预测封存后用于业务分层；它们不选择切点、频率、κ、t、材料或读出。','',
        table([dict(table=name,rows=len(frame)) for name,frame in qdiag.items()]),'',
        '以下为生产者已封存的标量汇总；报告不再次平均不同坐标下的向量，也不重新计算query分类指标。','',
        table(qdiag.get('spectral-transfer-summary',pd.DataFrame()),max_rows=240),'',
        table(qdiag.get('branch-summary',pd.DataFrame()),max_rows=240),'',
        table(qdiag.get('projected-transfer-summary',pd.DataFrame()),max_rows=240),'',
        '完整向量／moment以封存Parquet为准，报告CSV只导出可移植标量列。实际谱分数属于其对应新J/F模型，'
        '不借用RBD1旧J的投影解释新模型。有限64维谱均值距离仍不是精确RBF距离、互信息或因果损害比例。','',
        '## 11. 阶段A与阶段B的证据区别','',
        '[既有谱账本报告](existing-spectral-ledger-report.md)整理60角色的旧训练内描述，原坐标均值锁定不意味着phi均值锁定。'
        '其中RR的U是适配训练源post、全部OOF=False。该账本不能替代本轮真实内容外query结果。'
        '本报告第7—10节才是新增源内生成训练→真实query证据；即使正向，也不能自动验证旧outer R-ID或实际H。','',
        '## 12. CUDA、活动预算和恢复记录','',
        '主要环境Pytorch312；采样／聚合／前向／求解及主bootstrap沿原CUDA路径，分类数值为float64。'
        '先导验证1/2/4/8路后固定4路，不为吞吐增候选或降低精度。动态线搜索没有被强行套入整段CUDA Graph。','',
        table(stage_rows),'',table([dict(item=k,value=v) for k,v in gpu.items() if not isinstance(v,(dict,list,tuple))]),'',
        '累计硬上限28800秒、预计门23040秒，包含已发生先导与修复活动。历史先导保守预计不是本轮实际耗时；'
        '报告前活动与最终关闭预算分开，最终成本以full/completion.json绑定的不可变预算快照为准。'
        '整卡利用率包括其他进程，进程allocated/reserved不混称整卡占用。','',
        '原类别元数据编码与DataFrame张量接口停止、源码快照和已通过端点均保留。'
        '历史CC1 source producer及pre-flow sidecar的外层摘要缺口在合同中继续登记，不伪造事后完整审计。','',
        table(summary.get('old_stops',summary.get('preserved_stops',[]))), '',
        '## 13. 独立核验与完整产物','',
        table([dict(item=k,value=v) for k,v in validation.items()]),'',
        table([dict(item=k,value=v) for k,v in verification.items()]),'',
        '独立核验覆盖六类分母、18内容共享重采样、seed指标而非概率集成、CPU/GPU统计、主比较区间及错误翻转。'
        '统计或封存核验未通过时不得将本报告标为完整业务评价。全部CSV和图表只呈现封存派生结果。','',
        '## 14. 结论与适用边界','',
        '若F只修复旧J而未优于同材料L，应保留为退化修复；若只优于L却不优于同规则S，应限定为生成材料内部的读出改善。'
        '精确身份贡献须看SRC-RP0与SRC-RG0的同机制对照，不能从谱距离、参数能量或某个局部业务点差推出。'
        '区间跨零不等于无效或等效；但本轮也不据此自动扩大频率、专家、步数或正则网格。','',
        '本轮是同批历史四TCP六业务的固定源内程序验证。没有实际H、跨日期、未见配置、Hy2／AnyTLS或无索引在线识别评价。'
        'SRC-RP0/RG0不含LOCAL4，不是旧outer R-ID的完整复制；即使源内正向，下一层评价仍需独立定义。','']
    return _finish_report(summary,receipt,tables,pooled,qdiag,qfiles,qreceipt,runtime_files,runtime_records,
        figures,lines,marker,status=status)


def _finish_report(summary,receipt,tables,pooled,qdiag,qfiles,qreceipt,runtime_files,runtime_records,
                   figures,lines,marker,*,status):
    require(status=='complete','STV1 report helper completion status')
    output=DOC/'complete-report.md';textfile(output,'\n'.join(lines));exports=[]
    for name,frame in tables.items():
        p=DOC/'tables'/('full-'+name+'.csv');textfile(p,_scalar_csv(frame));exports.append(p)
    for name,frame in qdiag.items():
        p=DOC/'tables'/('full-query-'+name+'.csv');textfile(p,_scalar_csv(frame));exports.append(p)
    # Bind only the exact aggregate/diagnostic files actually rendered/exported.
    inputs=[STATS/'complete.json',*[STATS/(name+'.parquet') for name in TABLE_NAMES],
        *[STATS/(name+'.json') for name in ['primary-family','C-cost','validation','verification']]]
    files=[output,*exports,*figures,*inputs,*qfiles,*runtime_files]
    seal(marker,files,status=status,report=rel(output),report_sha256=sha(output),
        statistics_complete_sha256=sha(STATS/'complete.json'),aggregate_inputs=receipt['files'],
        query_diagnostics_complete_sha256=sha(FULL/'query-diagnostics/complete.json'),
        immutable_runtime_inputs=runtime_records,activity_seconds_at_report=summary.get('activity_seconds'),
        logical_rules=12,source_tasks=120,query_contents=18,distinct_query_visits=288,prediction_events=80640,
        new_training=False,new_generation=False,new_inference=False,new_scoring=False,new_statistics=False,
        actual_H_reads=0,actual_H_pre_reads=0,source_query_pre_reads=0,target_U_training_numeric_reads=0,
        full_experiment_complete=True,source_query_evaluation=True,actual_H_evaluation=False,final_cost_snapshot_separate=True)
    return sealed(marker)
