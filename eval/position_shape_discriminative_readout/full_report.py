"""PSD1 detailed full report; consumes authenticated aggregates, never models.

Mutable progress, ledger and GPU-latest pointers are deliberately not report
dependencies.  The caller may supply immutable timing / GPU snapshots.
"""
from common import *

FULL = OUT/'full'
STATS = FULL/'statistics'


def _fmt(value):
    if value is None or (isinstance(value, float) and not np.isfinite(value)): return 'NA'
    if isinstance(value, (bool, np.bool_)): return '是' if value else '否'
    if isinstance(value, (float, np.floating)): return f'{float(value):.6f}'
    if isinstance(value, (dict, list, tuple)): return json.dumps(canonical(value), ensure_ascii=False, separators=(',', ':'))
    return str(value).replace('|', '\\|').replace('\n', ' ')


def table(rows, columns=None):
    if isinstance(rows, pd.DataFrame): rows = rows.to_dict('records')
    rows = list(rows)
    if not rows: return '无可用封存记录。'
    columns = columns or list(rows[0])
    return '\n'.join(['| '+' | '.join(columns)+' |', '| '+' | '.join(['---']*len(columns))+' |']+
        ['| '+' | '.join(_fmt(row.get(k)) for k in columns)+' |' for row in rows])


def _aggregate(name, receipt):
    path = STATS/(name+'.parquet')
    require(rel(path) in receipt['files'], 'PSD1 report needs sealed aggregate '+name)
    checked(path, receipt['files'][rel(path)], 'PSD1 sealed report aggregate')
    return pd.read_parquet(fs(path))


def _json(name, receipt):
    path = STATS/(name+'.json')
    require(rel(path) in receipt['files'], 'PSD1 report needs sealed JSON '+name)
    checked(path, receipt['files'][rel(path)], 'PSD1 sealed report JSON')
    return read(path)


def _figures(pooled, deployment, business, primary):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    directory = DOC/'figures'; fs(directory).mkdir(parents=True, exist_ok=True)
    paths = []
    plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 9, 'svg.fonttype': 'none'})
    # Estimates and family-adjusted intervals are already sealed statistics.
    fig, ax = plt.subplots(figsize=(9, 5.5))
    y = np.arange(len(primary)); x = np.array([p['estimate']*100 for p in primary])
    low = np.array([p['lower']*100 for p in primary]); high = np.array([p['upper']*100 for p in primary])
    # A percentile interval need not contain the observed point; never turn
    # it into a forced symmetric/nonnegative error-bar approximation.
    ax.hlines(y, low, high, color='#27648b'); ax.scatter(x, y, color='#27648b', s=18)
    ax.vlines(low, y-.08, y+.08, color='#27648b'); ax.vlines(high, y-.08, y+.08, color='#27648b')
    ax.axvline(0, color='black', lw=.8); ax.set_yticks(y, [p['name'] for p in primary]); ax.invert_yaxis()
    ax.set_xlabel('F1_U contrast (percentage points); 99.54545% intervals')
    ax.grid(axis='x', alpha=.2); fig.tight_layout()
    path=directory/'primary-family.png'; fig.savefig(fs(path), dpi=180); plt.close(fig); paths.append(path)
    methods=['R-ID-RFF', 'R-NONE-RFF', 'P-ID-RFF', 'R-MARG-RFF', 'R-GT-ID-RFF', 'RR-RFF', 'S-RFF', 'L-P-OLD-LR']
    fig, axes=plt.subplots(1, 2, figsize=(12, 4.7))
    for i, metric in enumerate(['F1_U','F1_C']):
        for j, method in enumerate(methods):
            series=deployment[deployment.arm.eq(method)].set_index('target').loc[PROTOCOLS, metric]
            axes[i].plot(np.arange(4), series*100, 'o-', label=method, lw=1)
        axes[i].set_xticks(np.arange(4), ['SS','VLESS','Trojan','VMess'])
        axes[i].set_ylabel(metric+' (%)'); axes[i].grid(alpha=.2)
    axes[1].legend(fontsize=7, loc='center left', bbox_to_anchor=(1.02,.5)); fig.tight_layout()
    path=directory/'deployment-results.png'; fig.savefig(fs(path), dpi=180); plt.close(fig); paths.append(path)
    take=business[business.scope.eq('U')]
    alias=['Bing search','MDN doc','GitHub repo','Wikipedia','YouTube search','YouTube video']
    fig,ax=plt.subplots(figsize=(9,4.5)); width=.16
    for j, method in enumerate(['R-ID-RFF','R-NONE-RFF','RR-RFF','S-RFF','L-P-OLD-LR']):
        value=take[take.arm.eq(method)].set_index('label_id').loc[LABELS,'F1']
        ax.bar(np.arange(6)+(j-2)*width, value*100,width,label=method)
    ax.set_xticks(np.arange(6),alias,rotation=20,ha='right');ax.set_ylabel('F1 per held-out business (%)')
    ax.legend(fontsize=7,ncol=2);ax.grid(axis='y',alpha=.2);fig.tight_layout()
    path=directory/'heldout-business-results.png';fig.savefig(fs(path),dpi=180);plt.close(fig);paths.append(path)
    return paths


def _new_sources(summary):
    """Only explicitly supplied immutable receipts/payloads may be bound."""
    files=[]; snapshots=[]
    for entry in summary.get('immutable_inputs', []):
        require(isinstance(entry, dict) and 'path' in entry and 'sha256' in entry,
                'PSD1 typed immutable report input')
        p=ROOT/entry['path']
        require(not any(token in p.name.lower() for token in ['gpu-latest','cost-ledger','active-session','progress']),
                'PSD1 report cannot bind a live pointer')
        require(p.suffix.lower() in {'.json','.parquet','.csv'}, 'PSD1 report only derivative metadata')
        checked(p,entry['sha256'],'PSD1 immutable report input');files.append(p)
        snapshots.append(dict(path=rel(p),sha256=entry['sha256']))
    gpu=summary.get('gpu',summary.get('GPU',{}))
    if gpu.get('path'):
        p=ROOT/gpu['path'];require('gpu-latest' not in p.name.lower() and p.suffix.lower()=='.parquet',
                                    'PSD1 immutable GPU sample payload required')
        checked(p,gpu['sha256'],'PSD1 immutable GPU samples');files.append(p)
    return files,snapshots,gpu


def generate(summary, status='complete'):
    receipt_path=FULL/'reports/complete.json'
    if fs(receipt_path).exists(): return sealed(receipt_path)
    require(status == 'complete', 'PSD1 detailed complete report requires completed scoring/statistics')
    receipt=sealed(STATS/'complete.json')
    pooled=_aggregate('pooled',receipt); deployment=_aggregate('deployment',receipt)
    seeds=_aggregate('seed-summary',receipt); business=_aggregate('business',receipt)
    dbusiness=_aggregate('deployment-business',receipt); classes=_aggregate('classes',receipt)
    physical=_aggregate('physical-summary',receipt); content=_aggregate('content-summary',receipt)
    flip=_aggregate('error-flip-summary',receipt)
    primary=_json('primary-mechanism',receipt)['comparisons']
    costs=_json('C-cost',receipt)['comparisons']; verification=_json('verification',receipt)
    validation=_json('validation',receipt)
    external,snapshots,gpu=_new_sources(summary)
    ordered=pooled.set_index('arm').loc[ARMS].reset_index()
    rules=[]
    for arm in ARMS:
        parts=arm.rsplit('-',1); material,readout=parts
        rules.append(dict(rule=arm,position='R' if material.startswith('R-') and material!='RR' else
            ('P' if material.startswith('P-') else 'reference'),
            shape='ID' if '-ID' in material else ('MARG' if '-MARG' in material else 'NONE/reference'),
            readout=readout,frequency_seeds=3 if readout=='RFF' else 1,
            parameters='231x6 with class contrast' if readout=='RFF' else '167x6 with class contrast'))
    seedrows=[]
    for arm, group in seeds.groupby('arm',sort=False):
        seedrows.append(dict(arm=arm,seeds=len(group),F1_U_mean=float(group.F1_U.mean()),
            F1_U_min=float(group.F1_U.min()),F1_U_max=float(group.F1_U.max()),
            CE_U_min=float(group.CE_U.min()),CE_U_max=float(group.CE_U.max())))
    primaryrows=[dict(name=v['name'],estimate_pp=100*v['estimate'],lower_pp=100*v['lower'],
        upper_pp=100*v['upper'],positive=v['positive'],negative=v['negative'],terms=v['terms']) for v in primary]
    costrows=[dict(arm=v['arm'],reference=v['reference'],C_F1_change_pp=100*v['C_F1_change'],
        worst_deployment_change_pp=100*min(v['deployment_changes'].values()),
        screen=v['practical_screen_passed']) for v in costs]
    # Seed-specific flips are reported before any descriptive average of counts.
    fskeys=['candidate','reference','candidate_seed','reference_seed']
    flipsum=flip[flip.is_U].groupby(fskeys)[['visits','repaired','new_error','changed','wrong_to_wrong_changed']].sum().reset_index()
    flipsum['net_repair']=flipsum.repaired-flipsum.new_error
    maskrows=[]
    for arm in ['R-ID-RFF','R-NONE-RFF','R-GT-ID-RFF','S-RFF','L-P-OLD-LR']:
        take=physical[physical.arm.eq(arm)]
        for g in MASKS:
            for _,row in take[take.group.eq(g)].groupby('seed')[METRIC_REPORT].mean().reset_index().iterrows():
                maskrows.append(dict(arm=arm,group=g,seed=int(row.seed),**{k:float(row[k]) for k in METRIC_REPORT}))
    source_counts={k:summary.get(k,'见封存运行汇总') for k in ['source_new_fits','formal_new_fits',
        'reused_old_endpoints','reused_compatible_endpoints','source_selection_seconds','formal_fit_seconds',
        'inference_seconds','statistics_seconds','activity_seconds','full_conservative_seconds']}
    figures=_figures(pooled,deployment,business,primary)
    positive=[v['name'] for v in primary if v['positive']]
    negative=[v['name'] for v in primary if v['negative']]
    ambiguous=[v['name'] for v in primary if not v['positive'] and not v['negative']]
    best=ordered.loc[ordered.F1_U.idxmax()]
    main=ordered.set_index('arm').loc['R-ID-RFF'];ref=ordered.set_index('arm').loc['L-P-OLD-LR']
    lines=['# PSD1完整实验报告：位置、形状与判别读出的受控交叉','',
        '日期：2026-10-27。状态：完整预测、评分、统计及独立重放已封存。', '',
        '## 1. 本轮问题与结果概览','',
        '本轮冻结旧CC1生成器、条件修正器与八视图，区分类别位置、父访问形状分配及读出非线性。'
        '主候选为R-ID-RFF；其余全部规则按预登记完成，不用最终H挑选材料、频率seed或κ。', '',
        f"主候选 F1_U={main.F1_U:.6f}，F1_C={main.F1_C:.6f}，CE_U={main.CE_U:.6f}，Brier_U={main.Brier_U:.6f}。"
        f"相对旧L-P的F1_U点差为{100*(main.F1_U-ref.F1_U):.4f}个百分点。", '',
        f"十一项家族区间中，严格为正：{', '.join(positive) if positive else '无'}；严格为负："
        f"{', '.join(negative) if negative else '无'}；跨零：{', '.join(ambiguous) if ambiguous else '无'}。", '',
        f"所有规则中最高F1_U点估计来自{best.arm}（{best.F1_U:.6f}）。这只是完整列示后的描述，未据此替换主候选。", '',
        '## 2. 数据、角色与权限','',
        '固定Extend历史队列：SS、VLESS、Trojan和VMess四个TCP部署，六类业务、每业务五个内容、每内容四次重复。'
        '共30个全局内容、每部署120次访问、总480次不同访问。五折全局内容划分、四部署、三个业务遮蔽形成60个正式角色。'
        '每角色测试24次访问（六个留出内容各四次重复），其中U为两个业务的八次访问，C为四个业务的十六次访问。', '',
        '训练每角色仅使用三源部署的合法训练库及目标C；实际目标U训练数值和实际H-pre不读取。'
        '来源相同的flow、访问、重复内容、两侧及各协议副本按全局内容折整体隔离。'
        '模型和κ先封存，之后实际H-post进入冻结模型；全部59,040条预测封存后才取得H标签评分。', '',
        table([dict(label_index=i,business=label) for i,label in enumerate(LABELS)]), '',
        table([dict(mask=g,U_classes=[LABELS[i] for i in ids],C_classes=[LABELS[i] for i in range(6) if i not in ids])
               for g,ids in MASKS.items()]), '',
        '业务类别始终是六类竞争。F1_U是完整六类混淆矩阵中两个U类F1的均值；C→U的误报进入U类精确率分母，'
        '没有裁成U二分类。Hy2共享carrier和AnyTLS不进入本轮四TCP主矩阵。', '',
        '## 3. 材料与模型配置','',
        'P保留旧PP类别位置；R继承已认证RP，其类别中心取合法源post适配与C校准得到的Post材料，'
        '包括原delta_raw[Post]，不是真实目标U中心，也不重复加入平移。NONE不新增父访问条件作用；'
        'ID将冻结LOCAL4的预测按源业务父访问质量中心化后逐父加入；同一父访问的八视图加相同修正，保留其内部视图差。'
        'MARG保留同一业务修正向量集合与质量，但匿名平均供体分配；它检验精确条件分配能否提供额外用途。'
        'LIN控制条件非线性，GroupTarget控制新增修正监督中的实例身份；基础P生成器仍相同。', '',
        '修正按同业务48个源父访问的原质量中心化；MARG随后在同业务×源部署16父块内保留全部接收者—供体组合，'
        '包括1/16自身供体。它不是先平均修正向量，再做一次分类。RFF必须作用于每一条最终干预材料。', '',
        table([dict(material='NONE/ID/LIN/GT',C_rows=64,C_row_mass='1/96',U_rows=768,U_row_mass='1/2304',total_rows=832),
            dict(material='MARG',C_rows=64,C_row_mass='1/96',U_rows=12288,U_row_mass='1/36864',total_rows=12352),
            dict(material='RR',C_rows=64,C_row_mass='1/96',U_rows=96,U_row_mass='1/288',total_rows=160),
            dict(material='S',C_rows=64,C_row_mass='original',U_rows='source288+CORAL288',U_row_mass='original',total_rows=640)]), '',
        '所有风险总质量为1、各类质量为1/6，损失为sum(mass×CE)，不再按计算行数除一次。'
        '这些表征干预不裁剪、不重新物理解码，不宣称能生成合法PCAP；原167维类别均值锁定不意味着非线性扩展后的均值不变。', '',
        'LR使用167维输入。RFF使用共同标准化的167维线性块加32对固定正余弦特征，共231维；'
        '三个频率seed全部保留为独立物理模型。频率由合法训练信息确定，不能由H重新拟合带宽或尺度。', '',
        table([dict(setting=k,value=v) for k,v in dict(
            frequency_seeds=list(SEEDS),frequency_pairs=32,kappa_candidates=list(KAPPAS),
            lambda_x='0.0005*(1+t_r)',lambda_F='lambda_x*kappa/167',bias_regularized=False,
            LR_dimensions=167,RFF_dimensions=231,LBFGS_iterations=1024,Newton_max_updates=32,
            iteration_cap=4000,function_evaluation_cap=20000,original_gradient_gate=1e-5,
            objective_and_gradient_replay_gate=1e-10,small_beta=.1,M_views=8,alpha=1.).items()]), '',
        table(rules), '',
        '## 4. 实际执行步骤与规模','',
        '1. 认证旧数据、生成材料、映射头、选择参数与全局折成员，固定源码与完整恢复合同。\n'
        '2. 工程先导核对中心化、类质量、MARG完整供体风险、231维特征、双块L2、梯度／Hessian和原坐标重放。\n'
        '3. 每个正式角色固定两个合法源内伪目标任务。以RR/S的U-query CE，在三seed完整指标上等权选择共享κ；RR和S也有各自相同预算的κ选择。\n'
        '4. 每角色完成41个物理端点：11个LR和10个RFF规则各三seed。核验兼容的七个旧LR端点，其余按同一数值政策充分训练。\n'
        '5. 全部2,460个正式模型端点封存后，统一预测实际H-post；59,040条物理预测全部封存后，读取标签并形成唯一评分派生表。\n'
        '6. 先按部署×遮蔽×规则×seed池化五折完整混淆矩阵，再计算F1等指标；RFF最后平均三个完整模型指标。\n'
        '7. 运行共享内容簇bootstrap、独立NumPy重放、逐seed错误翻转与C代价检查，再生成本报告。', '',
        table([dict(item=k,value=v) for k,v in dict(formal_roles=60,logical_rules=21,
            physical_variants_per_role=41,formal_endpoints=2460,formal_prediction_rows=59040,
            independent_visits=480,independent_contents=30,planned_source_selection_new_fits=2160,
            planned_formal_new_fits=2040,planned_old_LR_reused=420).items()]), '',
        '先导中的源内query仅承担合法κ选择和工程验收，并非完整H结果。其有限选择是本学习程序的一部分，'
        '本节以下所有业务结果来自完整60角色H评分；不能把多seed、遮蔽、折或重复预测当成新增独立内容。', '',
        '## 5. 完整21规则结果','',
        '数值均为0—1；部署与遮蔽等权。RFF为三个完整指标的平均，不是概率集成。', '',
        table(ordered,['arm','F1_U','F1_C','F1_all','CE_U','CE_C','Brier_U','Brier_C','accuracy_U','accuracy_C']), '',
        '## 6. 十一项预登记主比较','',
        '共享30内容、业务分层（各业务五内容有放回）的10,000次内容簇bootstrap，seed=20261027。'
        '每次重采样同时应用于全部部署、遮蔽、规则和频率seed。区间采用Bonferroni家族校正，'
        '单项名义覆盖率99.54545%。交互比较严格按预登记线性组合计算，不能用两个点估计的高低替代交互检验。', '',
        table(primaryrows,['name','estimate_pp','lower_pp','upper_pp','positive','negative','terms']), '',
        '![十一项主比较](figures/primary-family.png)', '',
        '## 7. 逐频率seed范围','',
        'LR仅seed0。RFF的下表和附表保留每个seed；不能将三seed均值解读为每个seed都具有同样提升。', '',
        table(seedrows), '',
        table(seeds,['arm','seed','F1_U','F1_C','CE_U','CE_C','Brier_U','Brier_C']), '',
        '## 8. 部署、遮蔽与业务分项','',
        table(deployment,['target','arm','F1_U','F1_C','F1_all','CE_U','Brier_U','C_to_U','U_to_C']), '',
        '![部署分项](figures/deployment-results.png)', '',
        '每个业务作为U时只对应其预定遮蔽组，下表先完整计算每物理模型类F1，之后再等权汇总部署和seed。', '',
        table(business[business.scope.eq('U')],['arm','label_id','F1','CE','Brier','accuracy','correct','errors']), '',
        '![留出业务分项](figures/heldout-business-results.png)', '',
        '下列遮蔽统计同样是逐seed指标，不把三个频率模型拼成额外样本。', '',table(maskrows), '',
        '## 9. 错误修复、新增与C↔U竞争','',
        '以下是真实同一访问上的配对翻转；RFF对RFF使用相同seed，RFF对LR使用LR的seed0。'
        '逐seed比较共49组，各组1,440条角色访问预测；保留原本均错但类别改变的情况。'
        '不能把不同seed的修复数相加后称作额外独立样本。', '',
        table(flipsum,['candidate','reference','candidate_seed','reference_seed','visits','repaired','new_error',
            'net_repair','changed','wrong_to_wrong_changed']), '',
        'C_to_U与U_to_C计数已列于逐部署结果和物理表。它们来自完整六类竞争，'
        '避免只观察U类内部错误而漏掉辅助业务的侵入或待测业务流出。', '',
        '## 10. 概率质量与C实践代价','',
        'CE按真实类别的负对数概率计算；Brier为六类概率与one-hot的平方差之和。'
        'F1正向不能自动推出概率校准改善；完整表同时保留CE、Brier、置信度、逐内容错误和高损失访问。', '',
        '实践代价沿用总体C-F1下降不超过1个百分点、每部署下降不超过2个百分点。'
        '同时对旧S-LR和同读出S-RFF计算，避免只选择较弱的post参照。'
        '这是预定点估计实践筛查，不是等效或非劣性的置信结论。', '',
        table(costrows), '',
        '## 11. 计算成本与CUDA','',
        '用户批准完整累计活动硬上限48,600秒（13.5小时），保守预计门38,880秒（10.8小时），'
        '包含先导已发生642.8919960999629秒。旧停止记录与工程审计边界保留。', '',
        table([dict(item=k,value=v) for k,v in source_counts.items()]), '',
        table([dict(item=k,value=v) for k,v in gpu.items() if not isinstance(v,(dict,list))]), '',
        '拟合、原风险核验与模型推理使用CUDA；元数据认证、磁盘I/O、封存、CPU独立重放和报告可能降低整轮整卡利用率。'
        'nvidia-smi为整卡采样，包含其他进程；Torchallocated/reserved为本进程指标，二者不能混称。'
        '报告只绑定不可变GPU样本与快照，后续正常收尾不回写它。', '',
        '## 12. 独立核验与产物索引','',table([dict(item=k,value=v) for k,v in validation.items()]), '',
        table([dict(item=k,value=v) for k,v in verification.items() if not isinstance(v,(dict,list))]), '',
        table(verification['primary_contrasts']), '',
        '独立重放以bincount重建原始计数，显式计算各真类分母，另行重建分层内容重采样，'
        '核对全部10,000次CPU/GPU完整池化统计及十一项区间和符号；没有重新拟合任何模型。', '',
        '详细机器可读表位于 `outputs/position-shape-discriminative-readout-20261027/run-01/full/statistics/`：', '',
        table([dict(file=k.split('/')[-1],sha256=v) for k,v in receipt['files'].items()]), '',
        '其中confusion-physical.parquet保留每部署×遮蔽×规则×seed的6×6矩阵；content-errors.parquet和error-flips.parquet'
        '保留逐访问概率质量与成对翻转。business、deployment-business、classes、physical-classes、content-summary提供全量分项。', '',
        '## 13. 结论边界','',
        '本轮对固定历史四TCP部署、六业务、未见内容的内部评价回答位置×形状×读出问题。'
        '十一项区间对应本次完整学习程序的已拟合端点，并条件于历史内容、冻结生成器及有限选参结果；'
        '它不覆盖外部部署、跨日期、新业务、Hy2共享carrier或无索引在线分段。', '',
        'R-ID与GroupTarget的差异只归因新增修正监督中的实例身份，基础P生成器在双方仍一致使用。'
        'RFF与LR之差不能单独作为配对身份贡献；位置／形状／读出交互的证据以对应C1—C5为准。'
        '类别均值或局部恢复更好也不自动构成业务收益，最终以完整post评分和公平控制为准。', '',
        '三seed不是三份独立数据；全部规则共用同一30内容，反复历史分析不能由重新封存变成外部盲测。'
        '有支持的整体效力可保留，机制归因依据已完成对照限定；跨零结果不写成等效或证明无效。', '']
    output=DOC/'complete-report.md';textfile(output,'\n'.join(lines))
    exports=[]
    for name,frame in [('complete-results',ordered),('deployment-results',deployment),('seed-results',seeds),
        ('business-U-results',business[business.scope.eq('U')]),('deployment-business-results',dbusiness),
        ('all-class-results',classes),('content-results',content),('per-seed-error-flips',flipsum)]:
        p=DOC/'tables'/(name+'.csv');textfile(p,frame.to_csv(index=False));exports.append(p)
    # No ledger/GPU-latest pointer is included in any immutable dependency.
    files=[output]+figures+exports+[STATS/'complete.json']+external
    seal(receipt_path,files,status=status,report=rel(output),report_sha256=sha(output),
        statistics_complete_sha256=sha(STATS/'complete.json'),aggregate_inputs=receipt['files'],
        immutable_runtime_inputs=snapshots,activity_seconds_at_report=summary.get('activity_seconds'),
        actual_H_pre_reads=0,target_U_training_numeric_reads=0,new_training=False,
        final_cost_snapshot_separate=True)
    return sealed(receipt_path)


METRIC_REPORT=['F1_U','F1_C','CE_U','CE_C','Brier_U','Brier_C','C_to_U','U_to_C']
