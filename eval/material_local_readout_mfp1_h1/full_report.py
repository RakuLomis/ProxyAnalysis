"""Render sealed H1 statistics; no payload access, fitting or rescoring."""
from __future__ import annotations
import json


ARMS=('S-LR','S-LOCAL','P0-LR','P0-LOCAL','PW-LR','PW-LOCAL','GW-LR','GW-LOCAL')


def _n(value,digits=4):
    return 'NA' if value is None else f'{float(value):.{digits}f}'


def _pp(value):return _n(None if value is None else 100*float(value),2)


def _table(headers,rows):
    return '\n'.join(['| '+' | '.join(headers)+' |','| '+' | '.join(['---']*len(headers))+' |',
                      *['| '+' | '.join(str(v).replace('|','\\|') for v in row)+' |' for row in rows]])


def _hours(value):return _n(float(value)/3600,3)+' h'


def build(summary):
    """Return a complete Markdown report from the controller's sealed summary."""
    s=summary;overall={r['arm']:r for r in s['overall']};counts=s.get('model_counts',{})
    comparisons=s['primary_comparisons'];positive=[r['name'] for r in comparisons if r['positive']]
    negative=[r['name'] for r in comparisons if r['negative']]
    main=[]
    for arm in ARMS:
        r=overall[arm]
        main.append([arm,_pp(r['F1_U']),_pp(r['F1_C']),_pp(r['F1_all']),_n(r['CE_U']),_n(r['Brier_U']),
            _n(r['CE_C']),_n(r['Brier_C']),_pp(r['worst_deployment_F1_U']),
            _pp(r['F1_U_seed_min'])+'–'+_pp(r['F1_U_seed_max'])])
    primary=[]
    for r in comparisons:
        formula=' '.join(('+' if weight>0 else '−')+('' if abs(weight)==1 else str(abs(weight))+'×')+arm
                         for arm,weight in r['terms'].items()).lstrip('+')
        primary.append([r['name'],formula,_pp(r['estimate']),f"[{_pp(r['lower'])}, {_pp(r['upper'])}]",
            'positive' if r['positive'] else 'negative' if r['negative'] else 'uncertain'])
    lines=['# MFP1-H1：固定材料局部读出的完整外层实验报告','',
        '本报告记录固定源内选择程序在60个外层角色上的真实post业务评价。训练、预测、标签评分和共享内容簇统计分别封存；本轮不是新增采集或第一次接触历史H的外部盲测。','',
        '## 1. 研究问题与主要结果','',
        '研究问题是：固定材料与风险权重后，增加同结构局部非线性读出是否改善未校准业务U，以及该增量是否超过同容量post参照和组级材料控制。',
        f"六项预登记比较中，区间严格为正：{', '.join(positive) if positive else '无'}；严格为负：{', '.join(negative) if negative else '无'}。"
        f"C实践代价筛查：{'全部通过' if s['C_cost_pass'] else '至少一项未通过'}。完整点估计和区间如下，不用筛查替代效力检验。",'',
        '## 2. 数据、隔离与样本单位','',
        '- 六类业务：Bing搜索结果、MDN文档、GitHub仓库、Wikipedia文章、YouTube搜索结果和YouTube视频播放。',
        '- 四个TCP部署：SS、VLESS、Trojan、VMess；五个全局内容折，每业务每折留出一个内容。每折同一内容在全部部署及全部重复中整体留出。',
        '- 每个外层角色包含一个目标部署、一组两类U/四类C的遮蔽方案，测试24次访问；总计5折×4部署×3遮蔽=60角色。',
        '- 全部数据只有30个全局内容簇、480次不同目标访问。每方法每seed为1,440个角色访问事件，其中U480、C960；角色、重复、seed不作为新增独立内容。',
        '- 三源库使用288次合法访问的两侧训练观测；目标部署仅64次C访问提供合法配对。实际H-pre、source-query-pre以及目标U训练数值始终禁止。',
        '- 实际H-post仅在全部1,440逻辑模型封存后用于冻结前向；所有34,560条逻辑预测封存后才读取H标签。分类器输入不包含部署身份、标签或内容ID。','',
        '## 3. 固定模型与公平比较','',
        '输入是冻结原坐标的167维访问表示（H96+T11+正支撑等权Q60）。完整logits为线性项、未惩罚类别偏置与局部基函数项之和：',
        '',r'\[\ell(x)=Wx+b+V\psi(x).\]', '',
        'OFF/LR的V为空；LOCAL使用同一实际post参考集拟合的局部基函数，三个固定门控seed为2026110101、2026110102、2026110103。基函数、风险、参数与坐标都只由合法训练资料决定；本轮没有新增傅里叶频率。',
        '原W的L2系数为0.0025，LOCAL的V惩罚为0.0025κ；bias不正则。κ及P/G材料权重ψ沿用此前20个源内角色组已封存的选择，不在本轮H上选参。κ=OFF时精确别名至对应LR。',
        '',_table(['风险','LR参照','LOCAL候选','用途'],[
            ['S','S-LR','S-LOCAL','合法源库与目标C的充分post参照'],
            ['P0','P0-LR','P0-LOCAL','真配生成材料，原均匀风险'],
            ['PW','PW-LR','PW-LOCAL','相同真配材料，冻结源内已选重权风险'],
            ['GW','GW-LR','GW-LOCAL','相同生成基础、组级目标控制及其冻结重权风险']]),'',
        'P0/PW风险共享同一P生成材料；GW保持相应匿名组级控制。LOCAL与LR的差异是读出函数族，PW与P0的差异是已选训练风险。C6比较两个完整已选择学习程序的交互，不等同于固定κ下某一独立物理机制。','',
        '训练行顺序不变：S为288行X＋288行A＋64行目标C（640行）；P0/PW/GW在相同X/A/T外插入288父访问×8视图的2,304行N，总计2,944行。优化使用加权CE求和，质量总和1、每业务1/6，不能再除以行数。',
        '按每业务内部质量计，S的U为X/A各0.5，C为X/A各0.25、T0.5。含N的风险只将A质量的10%移入N：U为X0.5/A0.45/N0.05，C为X0.25/A0.225/N0.025/T0.5；因此N总CE质量固定为1/30。已选重权只改变原授权父访问分配，不改变业务和槽位总质量。','',
        _table(['计数','定义'],[
            [counts.get('LOCAL',441),'441个选中非OFF LOCAL物理科学定义'],
            [counts.get('OFF',240),'240个角色×风险的τ=0 LR科学定义'],
            [counts.get('bases',153),'153套实际352行真实参考集局部基'],
            [counts.get('logical',1440),'1,440个逻辑方法×seed端点（包含精确OFF别名）'],
            [counts.get('predictions',34560),'34,560条逻辑预测；不是34,560个独立样本']]),'',
        '兼容旧端点经过原风险、坐标、基函数及驻点验收后复用。科学定义数、物理文件数与本轮新增拟合次数分别报告，不将别名或复用当作新训练。','',
        '## 4. 执行步骤与数值验收','',
        '1. 从已认证先导与历史来源建立完整60角色训练库存，封存20组固定材料权重和局部读出选择。',
        '2. 逐角色重建合法训练材料及权重；核验原风险、训练类别质量、坐标和冻结基函数。仅拟合缺失且已授权的端点。',
        '3. 以CUDA float64充分求解凸头；维持原W/局部V正则、未惩罚bias及共同类别分量处理。原坐标最大梯度≤1e−5，原目标与独立梯度重放误差均<1e−10。',
        '4. 封存全模型及全局逻辑别名表，由独立标准库核验器检查元数据与不透明文件SHA。',
        '5. 开放每角色24次H-post给冻结模型，物理前向去重后扩展逻辑别名；全部logits封存后再读取标签评分。',
        '6. 每seed分别在部署×遮蔽中池化五折完整六类混淆矩阵，计算F1；先等权12格再平均3个seed。',
        '7. 对30个全局内容簇按六业务各5内容分层共同bootstrap 10,000次；CUDA64统计与全部NumPy重放误差≤1e−12，最后封存统计、报告与独立结项。','',
        '## 5. 完整效力与概率质量','',
        '下表F1和seed范围以百分数表示；CE/Brier保持原单位。U/C F1均从完整六类混淆矩阵取相应类别宏平均，保留C误判成U对U精度的影响。', '',
        _table(['方法','F1 U %','F1 C %','F1全六类 %','CE U','Brier U','CE C','Brier C','最差部署 U %','三seed U范围 %'],main),'',
        '## 6. 六项主比较与共同内容簇区间','',
        '估计和区间均为F1百分点。六项Bonferroni家族总体95%，每项覆盖率99.1667%；bootstrap种子2026103101，10,000次共享内容抽样。', '',
        _table(['比较','定义','ΔF1 U pp','99.1667%区间 pp','区间方向'],primary),'',
        '这些区间条件于已拟合、已选择的冻结模型，不包含重新训练、重新选参或研究者多轮使用历史数据产生的不确定性。它们不构成异批次、未见协议或在线无索引识别验证。','',
        '## 7. 部署、业务与seed分项','',
        _table(['部署','方法','F1 U %','F1 C %','F1全六类 %','CE U','Brier U'],[
            [r['query_deployment'],r['arm'],_pp(r['F1_U']),_pp(r['F1_C']),_pp(r['F1_all']),_n(r['CE_U']),_n(r['Brier_U'])]
            for r in s['deployment']]),'',
        _table(['方法','seed','F1 U %','F1 C %','CE U','Brier U'],[
            [r['arm'],r['seed'],_pp(r['F1_U']),_pp(r['F1_C']),_n(r['CE_U']),_n(r['Brier_U'])]
            for r in s['seed_metrics']]),'',
        '逐业务F1/CE/Brier、逐遮蔽、逐seed部署×遮蔽和完整混淆矩阵保存在business_metrics、mask_metrics、cell_metrics及confusion_matrices表。业务作为U与作为C分开，不将两种训练权限混合解释。','',
        _table(['业务','方法','作为U F1 %','作为C F1 %','作为U CE','作为U Brier'],[
            [business,arm,
             _pp(next((r['F1'] for r in s.get('business',[]) if r['business']==business and r['arm']==arm and r['subset']=='U'),None)),
             _pp(next((r['F1'] for r in s.get('business',[]) if r['business']==business and r['arm']==arm and r['subset']=='C'),None)),
             _n(next((r['CE'] for r in s.get('business',[]) if r['business']==business and r['arm']==arm and r['subset']=='U'),None)),
             _n(next((r['Brier'] for r in s.get('business',[]) if r['business']==business and r['arm']==arm and r['subset']=='U'),None))]
            for business in dict.fromkeys(r['business'] for r in s.get('business',[])) for arm in ARMS]),'',
        '## 8. C实践代价、错误翻转与输出解释','',
        _table(['候选','参照','部署','ΔF1 C pp','允许损失 pp','通过'],[
            [r['candidate'],r['reference'],r['deployment'],_pp(r['delta_C_F1']),r['allowed_loss_pp'],r['passed']]
            for r in s['C_practice_cost']]),'',
        'C代价是整体筛查（总体≤1pp、各部署≤2pp），不是逐折局部门，也不是统计等效性检验。',
        'error_flip_summary逐seed报告修复错误、新增错误、同时正确、同时错误及U→C/C→U/U内部错；error_flips_business/deployment分解来源，error_changed_events保存改变决策的逐访问配对记录。相同访问跨seed或遮蔽重复出现，只是诊断事件计数。',
        'confidence_by_correctness报告正确/错误预测的CE、Brier、置信度、真实类概率、margin和≥0.9置信错误；不以F1增益替代概率质量。',
        'logit_decomposition_events/summary将LOCAL相对同材料LR的原单位logit变化拆为ΔWx、Δbias与Vψ。三项使用同一LR最强错误竞争类计算margin差，并核验严格相加；删除Vψ只属于冻结输出解释，不能冒充重新训练的OFF参照。',
        '训练侧A/B诊断另见`full/scopes/<scope_id>/training-diagnostics.json`；153套实际352行基函数与9个全OFF角色的NA状态均保留，不把NA当作零效果。','',
        '## 9. 工程、预算与CUDA','']
    timing=s.get('timing',{});gpu=s.get('gpu',{});contract=s.get('contract',{})
    if timing:
        lines.append(f"截至报告生成累计活动 {_hours(timing.get('activity_seconds',0))}，其中继承先导 {_hours(timing.get('inherited_seconds',0))}；人工等待不计活动。最终收尾实耗以budget-handoff-complete.json为准。")
        train=timing.get('training',[])
        if train:
            fields=('prepare_seconds','off_seconds','basis_seconds','fit_wall_seconds','total_seconds','optimizer_seconds_sum')
            lines += ['',_table(['计时/计数','合计'],[[k,_n(sum(float(r.get(k,0)) for r in train),2)+' s'] for k in fields]+
                [[k,sum(int(r.get(k,0)) for r in train)] for k in ('new_LOCAL','new_OFF','pilot_LOCAL_reused','pilot_OFF_reused')]),'']
    if contract:
        lines.append(f"完整轮活动硬上限 {_hours(contract.get('hard_seconds',28800))}，预计门 {_hours(contract.get('forecast_gate_seconds',23040))}，执行政策 {contract.get('forecast_mode','warning_only')}。预计门仅预警，数值、权限和硬上限维持严格执行。")
    if gpu:
        lines += ['','CUDA监控原记录（训练作用域窗口包含材料准备、OFF、基函数与LOCAL拟合，不能称作纯优化器窗口；设备与Torch内存口径分开）：','',
            '```json',json.dumps(gpu,ensure_ascii=False,indent=2),'```','']
    lines += ['## 10. 结论范围与产物索引','',
        '本轮直接裁决固定候选在完整外层历史H上的业务用途。PW-LOCAL相对PW-LR衡量同材料非线性读出增量；相对S-LOCAL控制容量；相对GW-LOCAL约束精确对应的归因；相对P0-LOCAL检查重权的新增作用。',
        '若整体效力正向而个别局部分解不显著，应保留整体结果并收紧机制解释；若区间跨零，不将其改写为成功或无效。C代价和概率质量与效力分开陈述。',
        '所有预测接口仅输入实际post数值。局部特征不是新增真实观测，实验没有使用H-pre恢复验证，也没有证明跨日期、未见代理配置或真实在线分段的泛化。','',
        '- `outputs/material-local-readout-mfp1-h1/run-01/full/models-complete.json`：全模型全局屏障。',
        '- `.../predictions-complete.json`、`.../scoring-complete.json`：先预测、后标签屏障。',
        '- `.../statistics/summary.json`、`.../statistics/complete.json`：统计与全部CSV/Parquet/NumPy产物。',
        '- `.../statistics/primary_comparisons.csv`：六项主比较；`.../C_cost.csv`：10项实践检查。',
        '- `.../statistics/confusion_matrices.csv`：逐seed、部署、遮蔽、方法的完整6×6计数。',
        '- `.../statistics/independent-replay.json`：全部10,000次CUDA/NumPy重放。',
        '- `.../science-complete.json`、`.../independent-closeout.json`、`.../verified-complete.json`：科学封存及标准库独立结项。','']
    return '\n'.join(lines)
