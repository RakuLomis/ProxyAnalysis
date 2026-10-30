"""Detailed RBD1 report from sealed derivatives; never fits or predicts."""
from common import *

FULL=OUT/'full';STATS=FULL/'statistics'
METRICS=['F1_U','F1_C','F1_all','CE_U','CE_C','Brier_U','Brier_C','accuracy_U','accuracy_C','C_to_U','U_to_C','U_internal_wrong']
CORE_METHODS=['B00','B11','LOCK','RF167']
MAIN_ARMS=['R-ID::'+m for m in CORE_METHODS]+['S::'+m for m in CORE_METHODS]

def _fmt(v):
    if v is None:return 'NA'
    if isinstance(v,(float,np.floating)):
        if not np.isfinite(v):return 'NA'
        return f'{float(v):.6e}' if 0<abs(float(v))<1e-4 else f'{float(v):.6f}'
    if isinstance(v,(bool,np.bool_)):return '是' if v else '否'
    if isinstance(v,(list,tuple,dict,np.ndarray)):return json.dumps(canonical(v.tolist() if isinstance(v,np.ndarray) else v),ensure_ascii=False,separators=(',',':'))
    return str(v).replace('|','\\|').replace('\n',' ')

def table(rows,columns=None):
    if isinstance(rows,pd.DataFrame):
        columns=[c for c in (columns or list(rows.columns)) if c in rows];rows=rows[columns].to_dict('records')
    else:rows=list(rows)
    if not rows:return '无该口径记录；见NA及资产资格表。'
    columns=columns or list(rows[0])
    return '\n'.join(['| '+' | '.join(columns)+' |','| '+' | '.join(['---']*len(columns))+' |']+
        ['| '+' | '.join(_fmt(r.get(c)) for c in columns)+' |' for r in rows])

def _aggregate(name,receipt):
    p=STATS/(name+'.parquet');require(rel(p) in receipt['files'],'RBD1 report needs sealed aggregate '+name)
    checked(p,receipt['files'][rel(p)],'RBD1 report aggregate');return pd.read_parquet(fs(p))

def _json(name,receipt):
    p=STATS/(name+'.json');require(rel(p) in receipt['files'],'RBD1 report needs sealed JSON '+name)
    checked(p,receipt['files'][rel(p)],'RBD1 report JSON');return read(p)

def _runtime(summary):
    files=[];records=[]
    for e in summary.get('immutable_inputs',[]):
        require(isinstance(e,dict) and {'path','sha256'}<=set(e),'RBD1 typed immutable report input')
        p=ROOT/e['path'];require(not any(t in p.name.lower() for t in ['cost-ledger','active-session','progress','gpu-latest']),
            'RBD1 report cannot bind live runtime pointer')
        require(p.suffix.lower() in {'.json','.parquet','.csv'},'RBD1 runtime inputs are derivatives only')
        checked(p,e['sha256'],'RBD1 immutable runtime receipt');files.append(p);records.append(dict(path=rel(p),sha256=e['sha256']))
    gpu=summary.get('gpu',{})
    if gpu.get('path'):
        p=ROOT/gpu['path'];require(p.suffix.lower()=='.parquet' and 'gpu-latest' not in p.name.lower(),'RBD1 immutable GPU samples')
        checked(p,gpu['sha256'],'RBD1 report GPU');files.append(p)
    return files,records,gpu

def _diagnostics():
    data={n:[] for n in ['nested-objective-audit','risk-components','symmetric-CE-paths','class-spectral-shift']};files=[]
    cfg=read(OUT/'contract.json');require(len(cfg['roles'])==60,'RBD1 report all formal roles')
    for r in cfg['roles']:
        p=OUT/'diagnostics'/r['id']/'complete.json';receipt=sealed(p)
        require(receipt['role_id']==r['id'] and receipt['nested_checks']==30 and receipt['all_nested_qualified'],
            'RBD1 all frozen scope diagnostics qualified')
        files.append(p)
        for n in data:
            q=p.parent/(n+'.parquet');require(rel(q) in receipt['files'],'RBD1 diagnostic direct scope seal')
            checked(q,receipt['files'][rel(q)],'RBD1 report frozen diagnostic');files.append(q);data[n].append(pd.read_parquet(fs(q)))
    return {n:pd.concat(v,ignore_index=True) for n,v in data.items()},files

def _h_diagnostics():
    p=FULL/'H-diagnostics-complete.json';receipt=sealed(p);data={};files=[p]
    for n in ['risk-components','symmetric-CE-paths','error-group-summary','reference-centering-audit',
            'centered-symmetric-CE-paths','spectral-logit-summary','margin-contributions','branch-activity','new-model-branch-activity']:
        q=FULL/'H-diagnostics'/(n+'.parquet');require(rel(q) in receipt['files'],'RBD1 sealed H diagnostic '+n)
        checked(q,receipt['files'][rel(q)],'RBD1 report H diagnostic');data[n]=pd.read_parquet(fs(q));files.append(q)
    return data,files

def _source():
    authority=sealed(FULL/'models-complete.json');data={};files=[]
    for n in ['source-scores','source-audits','source-NA']:
        p=OUT/'diagnostics'/(n+'.parquet');require(rel(p) in authority['files'],'RBD1 source table must precede H')
        checked(p,authority['files'][rel(p)],'RBD1 source diagnostic');data[n]=pd.read_parquet(fs(p));files.append(p)
    require(len(data['source-scores'])==2160 and len(data['source-audits'])==60 and len(data['source-NA'])==600,
        'RBD1 inherited source curve and NA inventory')
    return data,files

def means(frame,keys,values):
    cols=[c for c in values if c in frame]
    return frame.groupby(keys,sort=True,dropna=False)[cols].mean().reset_index() if cols else frame[keys].drop_duplicates()

def _figures(pooled,deployment,paths,primary):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'svg.fonttype':'none'})
    dest=DOC/'figures';fs(dest).mkdir(parents=True,exist_ok=True);files=[];ix=np.arange(4)
    fig,axes=plt.subplots(1,2,figsize=(11.5,4.5))
    for j,method in enumerate(CORE_METHODS):
        v=pooled[pooled.method.eq(method)].set_index('material').loc[TRAIN_MATERIALS]
        for ax,k in zip(axes,['F1_U','F1_C']):ax.bar(ix+(j-1.5)*.19,v[k]*100,.19,label=method)
    for ax,k in zip(axes,['F1_U','F1_C']):ax.set_xticks(ix,TRAIN_MATERIALS);ax.set_ylabel(k+' (%)');ax.grid(axis='y',alpha=.2)
    axes[1].legend(title='B00=LR; B11=old joint',fontsize=8);fig.tight_layout()
    p=dest/'learning-rules.png';fig.savefig(fs(p),dpi=180);plt.close(fig);files.append(p)
    fig,ax=plt.subplots(figsize=(9,5));yy=np.arange(len(primary))
    for y,v in zip(yy,primary):ax.hlines(y,100*v['lower'],100*v['upper'],color='#24658d');ax.scatter(100*v['estimate'],y,s=20,color='#24658d')
    ax.axvline(0,color='black',lw=.8);ax.set_yticks(yy,[v['name'] for v in primary]);ax.invert_yaxis()
    ax.set_xlabel('F1_U contrast (percentage points); 99.375% intervals');ax.grid(axis='x',alpha=.2);fig.tight_layout()
    p=dest/'primary-family.png';fig.savefig(fs(p),dpi=180);plt.close(fig);files.append(p)
    fig,axes=plt.subplots(1,2,figsize=(12,4.7))
    for arm in MAIN_ARMS:
        v=deployment[deployment.arm.eq(arm)].set_index('target').loc[PROTOCOLS]
        for ax,k in zip(axes,['F1_U','F1_C']):ax.plot(np.arange(4),v[k]*100,'o-',label=arm,lw=1)
    for ax,k in zip(axes,['F1_U','F1_C']):ax.set_xticks(np.arange(4),['SS','VLESS','Trojan','VMess']);ax.set_ylabel(k+' (%)');ax.grid(alpha=.2)
    axes[1].legend(fontsize=7,loc='center left',bbox_to_anchor=(1.02,.5));fig.tight_layout()
    p=dest/'deployment-results.png';fig.savefig(fs(p),dpi=180);plt.close(fig);files.append(p)
    fig,axes=plt.subplots(1,2,figsize=(11.5,4.5))
    for ax,scope in zip(axes,['training','H-post']):
        v=paths[paths.cohort.eq(scope)].set_index('material').reindex(TRAIN_MATERIALS)
        for j,k in enumerate(['affine_contribution','Fourier_contribution','total_CE_change']):ax.bar(ix+(j-1)*.24,v[k],.24,label=k)
        ax.axhline(0,color='black',lw=.8);ax.set_xticks(ix,TRAIN_MATERIALS);ax.set_title(scope+' U; frozen CE paths');ax.set_ylabel('CE change B11 - B00');ax.grid(axis='y',alpha=.2)
    axes[1].legend(fontsize=7);fig.tight_layout()
    p=dest/'symmetric-CE-decomposition.png';fig.savefig(fs(p),dpi=180);plt.close(fig);files.append(p)
    return files

def generate(summary,status='complete'):
    marker=FULL/'reports/complete.json'
    if fs(marker).exists():return sealed(marker)
    require(status=='complete','RBD1 complete report requires completed evaluation')
    receipt=sealed(STATS/'complete.json');pooled=_aggregate('pooled',receipt)
    require(len(pooled)==48 and pooled.arm.nunique()==48,'RBD1 complete forty-eight rules')
    deployment=_aggregate('deployment',receipt);seeds=_aggregate('seed-summary',receipt)
    business=_aggregate('business',receipt);dbusiness=_aggregate('deployment-business',receipt)
    physical=_aggregate('physical-summary',receipt);classes=_aggregate('classes',receipt)
    content=_aggregate('content-summary',receipt);flips=_aggregate('error-flip-summary',receipt);quality=_aggregate('probability-quality',receipt)
    primary=_json('primary-mechanism',receipt)['comparisons'];costs=_json('C-cost',receipt)['comparisons']
    validation=_json('validation',receipt);verification=_json('verification',receipt)
    require(len(primary)==8 and verification.get('passed') is True,'RBD1 eight contrasts independently accepted')
    runtime_files,runtime_receipts,gpu=_runtime(summary);frozen,frozen_files=_diagnostics();h,hfiles=_h_diagnostics();source,source_files=_source()
    nested=frozen['nested-objective-audit'];require(len(nested)==1800 and nested.passed.all(),'RBD1 complete old-model nesting')
    ce=pd.concat([frozen['symmetric-CE-paths'],h['symmetric-CE-paths']],ignore_index=True)
    ce_summary=means(ce[ce.partition.eq('scope')],['cohort','material','partition_value'],
        ['B00_CE','B10_CE','B01_CE','B11_CE','affine_contribution','Fourier_contribution','total_CE_change','identity_error'])
    risk=pd.concat([frozen['risk-components'],h['risk-components']],ignore_index=True)
    risk_summary=means(risk[risk.partition.eq('scope')],['cohort','material','corner','partition_value'],
        ['CE','Brier','accuracy','confidence','fixed_margin','actual_margin','U_to_C_mass','C_to_U_mass'])
    nesting=means(nested,['material'],['J_LR','J_embed','J_joint','joint_minus_embed','LR_CE','joint_CE',
        'LR_linear_L2','joint_linear_L2','joint_Fourier_L2','LR_gradient','joint_linear_gradient','joint_Fourier_gradient','joint_bias_gradient'])
    nested_max=[dict(check=k,max_error=float(nested[k].max())) for k in ['E0_centered_logit_error','E0_probability_error','E0_CE_error',
        'E1_objective_error','scaling_prediction_error','scaling_penalty_error','original_LR_objective_difference','original_joint_objective_difference']]
    source_freq=[dict(kind=k,kappa=float(v),roles=int(n)) for k in ['kappa_shared','kappa_RR','kappa_S']
        for v,n in source['source-audits'][k].value_counts().sort_index().items()]
    source_curve=means(source['source-scores'],['reference','kappa'],['U_CE','all_CE','U_accuracy'])
    primary_rows=[dict(name=p['name'],estimate_pp=100*p['estimate'],lower_pp=100*p['lower'],upper_pp=100*p['upper'],
        positive=p['positive'],negative=p['negative'],terms=p['terms']) for p in primary]
    costrows=[dict(arm=c['arm'],reference=c['reference'],C_F1_change_pp=100*c['C_F1_change'],
        worst_deployment_change_pp=100*min(c['deployment_changes'].values()),practical_screen=c['practical_screen_passed']) for c in costs]
    core=pooled[pooled.material.isin(TRAIN_MATERIALS)&pooled.method.isin(CORE_METHODS)].copy()
    core['mo']=core.material.map(dict(zip(TRAIN_MATERIALS,range(4))));core['ko']=core.method.map(dict(zip(CORE_METHODS,range(4))))
    core=core.sort_values(['mo','ko']).drop(columns=['mo','ko']);idx=pooled.set_index('arm');main=[]
    for m in ('LOCK','RF167'):
        row=idx.loc['R-ID::'+m];old=idx.loc['R-ID::B11'];linear=idx.loc['R-ID::B00'];single=idx.loc['S::'+m]
        main.append(dict(method=m,F1_U=float(row.F1_U),F1_C=float(row.F1_C),CE_U=float(row.CE_U),Brier_U=float(row.Brier_U),
            delta_vs_old_joint_pp=100*float(row.F1_U-old.F1_U),delta_vs_same_LR_pp=100*float(row.F1_U-linear.F1_U),
            delta_vs_same_rule_S_pp=100*float(row.F1_U-single.F1_U)))
    seedrange=seeds.groupby(['arm','material','method'],sort=True).agg(frequency_models=('seed','size'),F1_U_mean=('F1_U','mean'),
        F1_U_min=('F1_U','min'),F1_U_max=('F1_U','max'),CE_U_min=('CE_U','min'),CE_U_max=('CE_U','max')).reset_index()
    figures=_figures(pooled,deployment,ce_summary[ce_summary.partition_value.eq('U')],primary)
    positives=[p['name'] for p in primary if p['positive']];negatives=[p['name'] for p in primary if p['negative']]
    uncertain=[p['name'] for p in primary if not p['positive'] and not p['negative']]
    scalar_summary=[dict(item=k,value=v) for k,v in summary.items() if not isinstance(v,(dict,list,tuple))]
    stages=summary.get('stages',summary.get('full_stage_seconds',{}));stage_rows=[dict(stage=k,value=v) for k,v in stages.items()] if isinstance(stages,dict) else stages
    lines=['# RBD1完整实验报告：RFF分支与线性主路退化归因','',
        '状态：完整模型、冻结规则、H-post预测、标签评分、统计及独立重放已经封存。报告只读取封存派生表，不重训或重新选择。','',
        '## 1. 本轮问题与整体结果','',
        'RBD1解释PSD1中保留167维线性输入后，联合RFF仍在生成材料上明显弱于同材料LR的现象。'
        '先做旧模型嵌套核验和冻结四格，再完成LOCK与RF167两项固定学习规则。'
        '没有训练新生成器、LOCAL4、频率、门控或温度，也没有搜索新κ。','',table(main),'',
        f"八项家族中，区间严格为正：{', '.join(positives) if positives else '无'}；严格为负：{', '.join(negatives) if negatives else '无'}；"
        f"包含零：{', '.join(uncertain) if uncertain else '无'}。",'',
        '优于旧联合RFF只说明修复退化；是否超出同材料LR和同规则S须分别看相应比较。不从B01/B10或全表最高点选事后新算法。','',
        '## 2. 数据、划分与权限','',
        '固定SS、VLESS、Trojan、VMess四TCP部署；六业务各五全局内容，每内容每部署四重复，共30内容、480不同访问。'
        '五内容折×四目标部署×三C/U遮蔽形成60角色。每角色三源288训练访问、目标C64；目标U32训练访问两侧数值禁止。'
        '正式H24访问，其中U8/C16。单位是父访问，内部flow、两侧、重复及各部署同内容整体同折。','',
        table([dict(class_id=i,business=v) for i,v in enumerate(LABELS)]),'',
        table([dict(group=g,U=[LABELS[j] for j in ids],C=[LABELS[j] for j in range(6) if j not in ids]) for g,ids in MASKS.items()]),'',
        '输入只有post数值；IP、端口、SNI、协议身份、内容ID、C/U和真标签不进入分类器。全部新模型和公式封存后才读H-post，'
        '全部预测封存后才解锁标签与margin解释。旧PSD1屏障不是本轮提前读H的许可；历史H已被研究，不称外部首次盲测。','',
        '## 3. 训练材料和固定RFF配置','',
        '十只读材料为P/R×NONE/ID/MARG、R-LIN-ID、R-GT-ID、RR、S。新训练只在R-NONE、R-ID、RR、S。'
        'R继承原RP及Post位置校准；RR保留合法Post平移，均不是真实目标U中心。只读封存原数组、质量和行序，未重新生成或拟合坐标。','',
        table([dict(material='普通生成材料',rows=832,C='64 x 1/96',U='768 x 1/2304'),
            dict(material='MARG只读',rows=12352,C='64 x 1/96',U='12288 x 1/36864'),
            dict(material='RR',rows=160,C='64 x 1/96',U='96 x 1/288'),dict(material='S',rows=640,C='原质量',U='源288+CORAL288；原质量')]),'',
        '风险总质量1、各类1/6，使用sum(mass×CE)，不按行数再除权。视图和供体不增加真实父访问。不同材料绝对目标不可直接相减归因。'
        'x已按原μ/scale标准化，phi=[cos(xΩᵀ),sin(xΩᵀ)]/sqrt(32)，全cos后全sin，无额外phase、常量列、phi列标准化或训练中心化。'
        'Ω/h/seed/尺度全部复用，不重新拟合；参考中心化只是诊断等式。','',
        table([dict(setting=k,value=v) for k,v in dict(input_dimensions=167,Fourier_dimensions=64,total_dimensions=231,
            frequency_seeds=list(SEEDS),kappa_candidates=list(KAPPAS),lambda_x='.0005*(1+t_r)',lambda_F_old='lambda_x*kappa_old/167',
            lambda_F_RF167='lambda_x*kappa_old',bias_regularized=False,LBFGS_updates=1024,Newton_max=32,iteration_cap=4000,
            evaluation_cap=20000,free_original_gradient_gate=1e-5,objective_gradient_replay_gate=1e-10).items()]),'',
        '## 4. 嵌套核验、参数化与原风险','',
        '旧模型均存六行完整权重；Newton仅bias用6×5正交Q消除共同平移，不把所有权重变成五行。'
        'LOCK自由V为384参数；RF167原1392参数，bias约化后Newton1391维。'
        'E0检查(W0,0,b0)前向重放，E1检查LR与嵌入风险相等。E2 joint−embed≤1e-10是新增可行点支配审查，'
        '不是原1e-5驻点门保证的最优差上界。phi倍增/V减半/谱L2乘四夹具不改变正式模型。','',table(nested_max),'',
        '下面为跨角色/seed的同材料风险描述均值，不作为不同材料风险的因果比较。','',table(nesting),'',
        '## 5. 四格及两种有限学习规则','',
        table([dict(method='B00',logits='W0x+b0',meaning='独立原LR'),dict(method='B10',logits='WJx+bJ',meaning='联合终态关谱，非重训LR'),
            dict(method='B01',logits='W0x+b0+VJphi',meaning='冻结移接，非新算法'),dict(method='B11',logits='WJx+bJ+VJphi',meaning='原联合RFF'),
            dict(method='LOCK',logits='W0x+b0+Vphi',meaning='冻结W0/b0，原谱L2'),dict(method='RF167',logits='Wx+b+Vphi',meaning='联合，谱L2固定乘167')]),'',
        'LOCK保留常数lambda_x||W0||²，无新谱bias，仅验收自由V梯度。冻结原参数不保证预测不变，phi均值也可产生等效偏置。'
        'RF167从(W0,0,b0)原坐标开始，经v0=theta0@L进入可逆预条件化，不改κ。'
        '同参数点风险差为166lambda_F_old||V||²。两规则均充分求解，原坐标正则定义与验收门保持，仅预定谱系数乘167。'
        '没有LOCK+RF167组合，不能识别冻结×正则完整交互。','',
        '## 6. 实际执行步骤与规模','',
        '1. 认证原源码、1800联合RFF和600同材料LR，冻结合同与窄权限。\n'
        '2. 六固定角色先导完成144科学拟合；12工程重求解和合成NR2/Newton另计。\n'
        '3. 核验复用144，只补1296，补全60角色训练内/RR参考及嵌套诊断。\n'
        '4. 新模型和公式全局封存后预测H-post，B00/B11旧无标签预测认证复用。\n'
        '5. 全预测封存后标签评分，计算六类竞争、固定竞争margin、概率和错误四格。\n'
        '6. 五折完整混淆矩阵池化后计算指标，部署/遮蔽等权，再平均完整seed指标。\n'
        '7. 八项内容簇区间、CPU/GPU独立重放和报告。','',
        table([dict(item=k,value=v) for k,v in dict(old_RFF=1800,old_LR=600,science_fits=1440,reused_pilot=144,remaining_new_fits=1296,
            frozen_B10_B01=3600,new_frozen_predictions=86400,new_learning_predictions=34560,new_predictions=120960,
            reused_predictions=57600,total_physical_predictions=178560,frozen_logical_rows=172800,rules=48,contents=30,visits=480).items()]),'',
        'B00跨seed只作逻辑别名，172800四格逻辑行与物理预测数不混用。先导只验工程和预算，不读新H，不以局部胜出放行。以下均为完整H结果。','']
    recovery=summary.get('report_recovery')
    if recovery:
        lines[4:4]=['## 报告接口恢复记录','',
            '原完整运行停在Full_P7_report：报告helper未接收status，最终封存调用触发NameError。'
            '原停止、执行源码快照与未封存草稿均已保留。本次只修复报告接口并完成合成收尾验收；'
            '认证复用已有模型、预测、评分、统计和诊断，不重训、不重新推理、评分或统计。','',
            table([dict(item=k,value=v) for k,v in recovery.items()]),'',
            '下列业务结果均来自原已封存统计；恢复活动单独计入原累计预算。最终关闭预算及报告SHA见full/completion.json。','']
    # Remaining sections and the immutable report receipt are added below.
    return _finish_report(summary,receipt,pooled,deployment,seeds,business,dbusiness,physical,classes,content,flips,quality,
        primary,primary_rows,costrows,validation,verification,core,seedrange,ce_summary,risk_summary,nesting,h,frozen,source,
        source_freq,source_curve,figures,lines,runtime_files,runtime_receipts,gpu,frozen_files,hfiles,source_files,marker,scalar_summary,stage_rows,status=status)


def _finish_report(summary,receipt,pooled,deployment,seeds,business,dbusiness,physical,classes,content,flips,quality,
        primary,primary_rows,costrows,validation,verification,core,seedrange,ce_summary,risk_summary,nesting,h,frozen,source,
        source_freq,source_curve,figures,lines,runtime_files,runtime_receipts,gpu,frozen_files,hfiles,source_files,marker,scalar_summary,stage_rows,*,status):
    centered=h['centered-symmetric-CE-paths'];scopes=h['error-group-summary']
    new_activity=h['new-model-branch-activity']
    require(len(new_activity)==4320 and set(new_activity.method)=={'LOCK','RF167'}
        and set(new_activity.scope)=={'all','U','C'},'RBD1 own H branch activity for every new model and scope')
    activity_columns=['linear_energy','Fourier_energy','linear_Fourier_cross','total_energy',
        'linear_RMS','Fourier_RMS','total_RMS','Fourier_to_total_energy_ratio','V_frobenius_squared','lambda_F','fourier_L2']
    activity_summary=means(new_activity,['material','method','seed','scope'],activity_columns)
    zero_columns=['Fourier_parameter_exact_zero','Fourier_centered_score_exact_zero',
        'linear_centered_score_exact_zero','total_centered_score_exact_zero']
    zero_summary=means(new_activity,['material','method','seed','scope'],zero_columns).rename(
        columns={k:k+'_fraction' for k in zero_columns})
    activity_summary=activity_summary.merge(zero_summary,on=['material','method','seed','scope'],validate='one_to_one')
    fkeys=[k for k in ['candidate','reference','candidate_seed','reference_seed','is_U'] if k in flips]
    fcols=[k for k in ['visits','repaired','new_error','changed','wrong_to_wrong_changed'] if k in flips]
    flip_summary=flips.groupby(fkeys,sort=True)[fcols].sum().reset_index()
    if 'repaired' in flip_summary and 'new_error' in flip_summary:flip_summary['net_repair']=flip_summary.repaired-flip_summary.new_error
    paths_centered=means(centered,['material','partition','partition_value'],
        ['affine_contribution','Fourier_contribution','total_CE_change','identity_error'])
    branchcols=['material','seed','scope','partition','partition_value','old_error_group','error_group','visits','rows',
        'B00_CE','B11_CE','deltaW_margin','deltaBias_margin','Fourier_margin','symmetric_CE_affine','symmetric_CE_Fourier']
    lines += ['## 7. 四材料完整学习结果','',table(core,['arm','material','method',*METRICS]),'',
        '![四材料学习规则](figures/learning-rules.png)','',
        '全部48规则如下；B01/B10是终态干预，较高分也不升级为新学习候选。','',table(pooled,['arm','material','method',*METRICS]),'',
        '## 8. 八项预登记比较','',
        'seed=2026102801；10000次按业务分层的共享30内容簇bootstrap，每业务五内容有放回抽样，同时作用全部部署/角色/seed。'
        '八项Bonferroni单项覆盖率99.375%。区间条件于历史队列、冻结材料及拟合程序，不把重复和seed当独立内容。','',
        table(primary_rows,['name','estimate_pp','lower_pp','upper_pp','positive','negative','terms']),'',
        '![八项主比较](figures/primary-family.png)','',
        '材料交互继承各材料原κ，衡量完整程序，不是只改变材料数值的纯参数因果效应。R-ID−R-NONE、旧MARG/GroupTarget关系为描述，未追加家族。','',
        '## 9. 四格CE路径与参考中心化','',
        'affine=0.5[(C10−C00)+(C11−C01)]；Fourier=0.5[(C01−C00)+(C11−C10)]。两者之和精确等于C11−C00。'
        '正值表示本冻结对称路径下增加CE，不是因果责任比例，不对近0总差算百分比。F1不能照此相加。'
        'C/U条件质量各自归一，H在相同访问计算；下表跨角色/seed均值仅描述，不构造新CI。','',table(ce_summary),'',
        '![对称CE分解](figures/symmetric-CE-decomposition.png)','',
        'R-reference只含合法目标C和适配源U post，属于同训练内容，不是真实目标U或独立查询。'
        'mPhi取同角色288真实源父+64真实C父等权，排除CORAL。Vphi拆成V(phi−mPhi)+VmPhi并吸入bias时全模型不变。'
        '下表为中心化四格敏感性，不能替换主四格或将原谱项全部称作纯非线性信息。','',table(paths_centered),'',
        '## 10. 固定竞争margin、旧错误组与谱活跃度','',
        '完整B11选择最高非真竞争类k，全部四格共用k；deltaW、deltaBias、Fourier的真类−k margin严格可加。'
        '模型各自的实际最小margin另存，不把变化top2作加法归因。U→C的C竞争类只在评分阶段选择，不影响预测路由。'
        '共同正确、LR独有正确、联合独有正确和共同错误组都保留，未只选择LR对/J错或损失尾部。','',
        table(scopes,branchcols),'',
        '分支平方能量和全部交叉项保留。强正/负交叉项可能表示补偿，不把各项独立能量当相互独立贡献。'
        '下表保持role/material/seed和scope，不用高RMS单独裁定有害或有用。','',
        table(h['branch-activity'],['material','seed','scope','visits','energy_weight','energy_bias','energy_fourier',
            'energy_weight_bias','energy_weight_fourier','energy_bias_fourier','energy_total']),'',
        '原167维均值锁定不意味着phi均值锁定。class-spectral-shift附表记录生成训练材料相对RR的delta_x、delta_phi、'
        '谱分数偏移及中心化协方差；它是训练内容内描述，不直接识别协议伪迹。H谱分数/固定margin保留于对应CSV及Parquet。','',
        '## 11. 部署、业务、频率seed和翻转','',
        table(deployment[deployment.arm.isin(MAIN_ARMS)],['target','arm',*METRICS]),'',
        '![部署分项](figures/deployment-results.png)','',
        table(business[business.scope.eq('U')&business.arm.isin(MAIN_ARMS)],['arm','label_id','scope','F1','CE','Brier','accuracy','correct','errors']),'',
        '逐seed完整模型范围及原值如下，不从平均分推断每个seed同幅改善；三seed不集成概率。','',
        table(seedrange[seedrange.arm.isin(MAIN_ARMS)],['arm','frequency_models','F1_U_mean','F1_U_min','F1_U_max','CE_U_min','CE_U_max']),'',
        table(seeds[seeds.arm.isin(MAIN_ARMS)],['arm','seed',*METRICS]),'',
        '成对翻转同访问、同频率seed；B00使用真实seed0。下面在同seed内汇总部署/遮蔽已封存计数，'
        'U/C分别保留，不能把seed之和称作新增独立访问。逐部署/遮蔽全量表另存。','',
        table(flip_summary),'',
        '## 12. 概率质量与C实践代价','',
        '完整保留U/C/all概率质量、错误条件置信度与最大CE，不用温度再调本轮结果。'
        'LOCK不保证安全；RF167若接近LR，需要结合谱活跃度判断是否只是近似关闭新增作用。','',
        '下面直接使用新LOCK/RF167自己的冻结H前向分支，不能用上一节旧J四格的谱能量替代。'
        '每模型的linear、Fourier、total均先按六类共同分量投影P6，energy为访问平均平方范数，RMS为sqrt(energy/6)。'
        '完整关系为total_energy=linear_energy+Fourier_energy+linear_Fourier_cross。EF/ET在ET=0时记NA，'
        '有补偿时可大于1，不是可加贡献份额，不据此新增活动门。','',
        '表中在同material/method/seed/scope内等权描述各角色；exact_zero_fraction是参数或分数精确为零的模型比例，'
        '不是“近零”阈值或独立样本比例。原4320条角色级记录、参数范数和SHA完整导出。'
        '分支活跃只说明实际输出未被关闭，不自动证明有业务用途或必要性。','',
        table(activity_summary), '',
        table(quality[quality.arm.isin(MAIN_ARMS)],['target','group','arm','seed','metric_scope','outcome','visits','CE','Brier','confidence','true_probability','max_CE']),'',
        'C代价沿用总体F1下降≤1个百分点、各部署≤2个百分点，列同规则S和旧S::B00。它是点估计筛查，不是统计非劣性。','',
        table([v for v in costrows if v['arm'] in ['R-ID::LOCK','R-ID::RF167','R-NONE::LOCK','R-NONE::RF167']]),'',
        '## 13. 源内选择与NA','',
        '仅复核旧RR/S两任务×三κ×三seed，共2160候选评分及60角色选择。没有同作用域源内LR，也没有生成臂源内分类器，'
        '600条源内四格登记均NA_not_produced。未补造模型，未用正式模型见过的源内query冒称OOF。','',
        table(source_freq),'',table(source_curve),'',
        '原共享κ以两任务×三seed的RR/S U-query CE等权选择，1e-12内平局取大κ；本轮不重选。'
        '源内保留role_target和query_deployment，不将组织角色误称实际部署。曲线不能证明同κ对生成材料最优或最差。'
        '缺独立源内生成查询时，同训练内容跨材料账本不构成完整经典过拟合链。','',
        '## 14. CUDA、成本与来源','',
        '完整累计硬上限7200秒，保守预计门5760秒，包含先导。科学拟合1440，复用144、补1296；'
        '12工程重求解、合成求解/Newton另计。旧模型重放、MARG诊断、I/O和独立核验也计成本。','',
        table(scalar_summary,['item','value']),'',table(stage_rows),'',
        table([dict(item=k,value=v) for k,v in gpu.items() if not isinstance(v,(dict,list,tuple))]),'',
        '求解、前向与主bootstrap用CUDA64；哈希、I/O、CPU独立重放和报告降低整卡平均利用率。'
        'nvidia-smi包括其他进程，Torch allocated/reserved为本进程，不混称。报告时活动快照与最终closed预算分开，'
        '不把live ledger或GPU-latest当不可变输入。','',
        '## 15. 独立重放与产物','',table([dict(item=k,value=v) for k,v in validation.items()]),'',
        table([dict(item=k,value=v) for k,v in verification.items() if not isinstance(v,(dict,list,tuple))]),'',
        table(verification.get('primary_contrasts',[])),'',
        '独立验收覆盖原始计数、六类分母、共享重采样、10000次CPU/GPU完整统计、八项区间及符号和错误翻转。'
        '未通过则不生成本完整报告。confusion-physical保留全部6×6矩阵，content-errors及error-flips保留逐访问。','',
        table([dict(file=Path(k).name,sha256=v) for k,v in receipt['files'].items()]),'',
        '## 16. 结论边界','',
        '冻结分支替换是终态依赖/补偿诊断，不是普适因果责任，CE路径不能直接分解F1。'
        '只修复J而未超过同材料LR/同规则S，应报告退化修复；没有新Group拟合，不能因此证明新增精确身份贡献。'
        '没有LOCK+RF167组合，167是预定敏感性而非原正则错误的证明。'
        '本批历史四TCP六业务结果不外推未见配置、跨日期、Hy2、AnyTLS或无索引在线识别。'
        '三seed和角色共用30内容，重复历史评价不变成外部独立盲测。','']
    output=DOC/'complete-report.md';textfile(output,'\n'.join(lines));exports=[]
    tables={'complete-results':pooled,'core-learning-results':core,'deployment-results':deployment,'seed-results':seeds,
        'business-results':business,'deployment-business-results':dbusiness,'all-class-results':classes,'content-results':content,
        'per-seed-error-flips':flips,'error-flip-pooled-counts':flip_summary,'probability-quality':quality,
        'nested-objective-summary':nesting,'frozen-CE-paths':ce_summary,'frozen-risk-summary':risk_summary,
        'source-selection-curves':source['source-scores'],'source-selection-audits':source['source-audits'],
        'source-missing-models':source['source-NA'],'H-error-group-summary':scopes,'H-margin-contributions':h['margin-contributions'],
        'H-branch-activity':h['branch-activity'],'H-new-model-branch-activity':new_activity,
        'H-new-model-branch-activity-summary':activity_summary,'H-spectral-logit-summary':h['spectral-logit-summary'],
        'class-spectral-shift':frozen['class-spectral-shift']}
    for name,frame in tables.items():
        p=DOC/'tables'/(name+'.csv');textfile(p,frame.to_csv(index=False));exports.append(p)
    files=[output,STATS/'complete.json',*figures,*exports,*runtime_files,*frozen_files,*hfiles,*source_files]
    seal(marker,files,status=status,report=rel(output),report_sha256=sha(output),statistics_complete_sha256=sha(STATS/'complete.json'),
        aggregate_inputs=receipt['files'],immutable_runtime_inputs=runtime_receipts,activity_seconds_at_report=summary.get('activity_seconds'),
        new_training=False,new_inference=False,actual_H_pre_reads=0,target_U_training_numeric_reads=0,
        full_experiment_complete=True,final_cost_snapshot_separate=True)
    return sealed(marker)
