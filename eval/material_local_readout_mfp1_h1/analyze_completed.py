"""Interpret existing sealed H1 tables; no training, inference or statistics rerun."""
from __future__ import annotations
import csv
from collections import Counter
import common as c

FULL=c.OUT/'full'
DOC=c.DOC/'full'
ARMS=('S-LR','S-LOCAL','P0-LR','P0-LOCAL','PW-LR','PW-LOCAL','GW-LR','GW-LOCAL')
SEEDS=(2026110101,2026110102,2026110103)
DEPLOYMENTS=('shadowsocks','vless','trojan','vmess')
NAMES=('Bing搜索','MDN文档','GitHub仓库','Wikipedia文章','YouTube搜索','YouTube播放')

def table(headers,rows):
    return '\n'.join(['| '+' | '.join(headers)+' |','| '+' | '.join(['---']*len(headers))+' |',
        *['| '+' | '.join(map(str,r))+' |' for r in rows]])

def run():
    status=c.read(FULL/'final-status.json')
    c.require(status['status']=='complete_verified' and status['passed'],'completed accepted H1 only')
    before=c.sha(FULL/'verified-complete.json');seal=c.read(FULL/'statistics/complete.json');inputs={}
    def read(name):
        path=FULL/'statistics'/(name+'.csv');digest=c.sha(path)
        c.require(seal['files'][c.rel(path)]==digest,'sealed statistics table identity '+name)
        inputs[c.rel(path)]=digest
        with c.fs(path).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
    def f(row,key):return float(row[key])
    def p(value):return f'{100*value:.4f}'
    def signed(value):return f'{100*value:+.4f}'
    overall={r['arm']:r for r in read('overall_metrics')}
    comparisons=read('primary_comparisons');seed={(r['arm'],int(r['seed'])):r for r in read('seed_metrics')}
    dep={(r['arm'],r['query_deployment']):r for r in read('deployment_metrics')}
    business={(r['arm'],int(r['class_id']),r['subset']):r for r in read('business_metrics')}
    flips=read('error_flip_summary');confidence=read('confidence_by_correctness');cost=read('C_cost')
    terms=read('logit_decomposition_summary');changed=read('error_changed_events')
    result=c.read(FULL/'results-summary.json');budget=c.read(FULL/'budget-handoff-complete.json')
    validate=c.read(FULL/'models/validation.json');local=c.read(FULL/'models/local-registry.json')['endpoints']
    off=c.read(FULL/'models/off-registry.json')['endpoints'];audits=[e['risk_audit'] for e in local+off]
    evidence=dict(passed=True,input_sealed_tables=inputs,experiment_recomputed=False,
        new_training=0,new_inference=0,new_scoring=0,new_bootstrap=0,actual_H_raw_reads=0,
        analysis_only=True,final_verified_complete_sha256=before)
    primary=table(['编号','预登记比较','ΔU-F1 / pp','99.1667%区间 / pp','判断'],[
        [r['name'],{'C1':'PW-LOCAL − PW-LR','C2':'PW-LOCAL − P0-LOCAL','C3':'PW-LOCAL − S-LOCAL',
            'C4':'PW-LOCAL − GW-LOCAL','C5':'PW-LOCAL − P0-LR','C6':'(PW-L−PW-R)−(P0-L−P0-R)'}[r['name']],
         signed(f(r,'estimate')),f"[{signed(f(r,'lower'))}, {signed(f(r,'upper'))}]",
         '正向' if r['positive']=='True' else '负向' if r['negative']=='True' else '不确定'] for r in comparisons])
    main=table(['方法','U-F1 %','C-F1 %','全六类F1 %','U-CE','U-Brier','全体CE','全体Brier'],[
        [a,p(f(overall[a],'F1_U')),p(f(overall[a],'F1_C')),p(f(overall[a],'F1_all')),
         *[f"{f(overall[a],k):.6f}" for k in ('CE_U','Brier_U','CE_all','Brier_all')]] for a in ARMS])
    seedtable=table(['seed','PW-LOCAL U-F1 %','同材料PW-LR %','差 / pp','S-LOCAL %','差 / pp'],[
        [s,p(f(seed['PW-LOCAL',s],'F1_U')),p(f(seed['PW-LR',s],'F1_U')),
         signed(f(seed['PW-LOCAL',s],'F1_U')-f(seed['PW-LR',s],'F1_U')),
         p(f(seed['S-LOCAL',s],'F1_U')),signed(f(seed['PW-LOCAL',s],'F1_U')-f(seed['S-LOCAL',s],'F1_U'))] for s in SEEDS])
    deptable=table(['目标部署','PW-LOCAL U-F1 %','PW-LR %','差 / pp','S-LOCAL %','差 / pp','GW-LOCAL %'],[
        [d,p(f(dep['PW-LOCAL',d],'F1_U')),p(f(dep['PW-LR',d],'F1_U')),
         signed(f(dep['PW-LOCAL',d],'F1_U')-f(dep['PW-LR',d],'F1_U')),
         p(f(dep['S-LOCAL',d],'F1_U')),signed(f(dep['PW-LOCAL',d],'F1_U')-f(dep['S-LOCAL',d],'F1_U')),
         p(f(dep['GW-LOCAL',d],'F1_U'))] for d in DEPLOYMENTS])
    bustable=table(['作为U的业务','PW-LOCAL F1 %','PW-LR %','差 / pp','S-LOCAL %','差 / pp'],[
        [NAMES[j],p(f(business['PW-LOCAL',j,'U'],'F1')),p(f(business['PW-LR',j,'U'],'F1')),
         signed(f(business['PW-LOCAL',j,'U'],'F1')-f(business['PW-LR',j,'U'],'F1')),
         p(f(business['S-LOCAL',j,'U'],'F1')),
         signed(f(business['PW-LOCAL',j,'U'],'F1')-f(business['S-LOCAL',j,'U'],'F1'))] for j in range(6)])
    fliptable=[]
    for subset in ('all','U','C'):
        rr=[r for r in flips if r['comparison']=='C1' and r['subset']==subset]
        fliptable.append([subset,sum(int(r['events']) for r in rr),sum(int(r['repaired']) for r in rr),
            sum(int(r['new_error']) for r in rr),sum(int(r['C_to_U_reference']) for r in rr),
            sum(int(r['C_to_U_candidate']) for r in rr)])
    c1events=[r for r in changed if r['comparison']=='C1']
    identities={name:dict(visits=len({r['visit_id'] for r in c1events if r[name]=='True'}),
        contents=len({r['content_id'] for r in c1events if r[name]=='True'})) for name in ('repaired','new_error')}
    conf=[]
    for a in ('PW-LR','PW-LOCAL'):
        for subset in ('all','U','C'):
            rr=[r for r in confidence if r['arm']==a and r['subset']==subset and r['status']=='wrong']
            conf.append([a,subset,sum(int(r['events']) for r in rr),sum(int(r['overconfident_wrong_ge09']) for r in rr)])
    ctable=table(['参照','部署','PW-LOCAL相对C-F1 / pp','允许损失 / pp','通过'],[
        [r['reference'],r['deployment'],signed(f(r,'delta_C_F1')),r['allowed_loss_pp'],r['passed']] for r in cost])
    uterms=[r for r in terms if r['risk']=='PW' and r['is_U']=='True']
    termmeans={k:sum(f(r,k) for r in uterms)/len(uterms) for k in
        ('delta_total_margin','delta_linear_margin','delta_bias_margin','delta_local_margin','delta_local_RMS')}
    source_path=c.ROOT/'outputs/material-local-readout-mfp1/run-03/full-r3/statistics/overall_metrics.csv'
    with c.fs(source_path).open(encoding='utf-8-sig',newline='') as handle:source={r['method']:r for r in csv.DictReader(handle)}
    evidence['source_development_table']=dict(path=c.rel(source_path),sha256=c.sha(source_path))
    source_rows=[]
    for risk in ('S','P0','PW','GW'):
        source_delta=f(source[risk+'-SELECTED'],'F1_U')-f(source[risk+'-OFF'],'F1_U')
        outer_delta=f(overall[risk+'-LOCAL'],'F1_U')-f(overall[risk+'-LR'],'F1_U')
        source_rows.append([risk,signed(source_delta),signed(outer_delta)])
    phases={r['phase']:r['seconds'] for r in result['timing']['phases']}
    lines=['# MFP1-H1完整实验：结果分析与结项判断','',
        '分析日期：2026-11-02。本附件只解释已封存结果，不修改原实验报告、模型、预测、评分或区间。原实验状态为`complete_verified`，冻结源码核验器的只读复核已通过。','',
        '## 1. 核心判断','',
        '**固定PW-LOCAL管线在同容量post参照上有正式正向证据；新增LOCAL读出并未在实际外层H上建立相对同材料线性模型或旧L-P的增量。**',
        '六项预登记家族比较只有C3严格为正。PW-LR的U-F1点估计为86.2747%，PW-LOCAL为86.0574%；三个seed中新增LOCAL均低于同材料LR。这个结论针对本轮固定Q4/T11局部读出及已选风险政策，不是否定所有MoE、傅里叶或关联学习方法。','',
        '## 2. 实验设计和完成规模','',
        '- 四个TCP部署：SS、VLESS、Trojan、VMess；六个domain×activity业务；30内容，每内容每部署四次重复，共480次不同目标访问。',
        '- 五折全局内容划分×四目标部署×三遮蔽组＝60外层角色。每角色三源库288次合法访问、目标C 64次访问，H包含24次访问（U8/C16）。同内容全部部署、重复、两侧及内部连接整体划分。',
        '- 输入167维：H96＋T11＋正支撑Q60。门控由实际输入行的Q4构造；局部T11特征经352行真实X/T参考白化。每角色/seed的同一basis供四个风险使用。',
        '- 模型`logits=Wx+b+Vψ(x)`；W/V/b充分联合拟合，生成器不更新。LR为空局部分支；LOCAL使用源内已封存的OFF/κ选择。W L2=0.0025，V L2=0.0025κ，bias不惩罚。四风险S/P0/PW/GW均有LR和LOCAL，共八臂。',
        '- S640行、含生成材料风险2944行；加权CE质量和为1，每业务1/6，生成总质量1/30。PW/GW改变合法源父访问内质量分配，保持类别/槽位总质量。数值拟合不再除行数。',
        '- 全部441 LOCAL＋240 OFF科学定义、153 basis、1440逻辑端点完成；实际681个物理模型、16344条物理预测展开为34560条逻辑预测。',
        '- 本次正式阶段新增402 LOCAL＋48 GW-LR；复用39 LOCAL、16 OFF先导端点及176个其他历史OFF。连同先导，全实验新科学拟合492次；另4次串行工程重放不混入科学计数。',
        '- 全模型封存后读60份H-post，全预测封存后读60份标签；H-pre、query-pre、目标U训练数值读取均为0。没有因为OFF选择或局部不利而删除角色。','',
        '## 3. 全部八臂结果','',main,'',
        'U-F1从完整六类混淆矩阵取U类别宏平均，保留C→U假阳性。先在每seed的部署×mask内池化五折，再12格等权，最后三seed指标等权；没有平均seed概率或把种子当新增独立样本。','',
        'PW-LR是本轮点估计最佳的描述性结果，不据此追加未登记显著性比较。P0-LR是复用的旧L-P；PW-LOCAL相对它只增加0.1624pp，全六类F1反而略低。相对S-LR的U-F1描述性增量为1.9011pp，不能用它替换正式C3。','',
        '## 4. 六项正式比较','',primary,'',
        '区间来自10000次六业务分层的共享内容簇bootstrap，seed2026103101，六项Bonferroni家族95%，单项覆盖99.1667%。',
        'C3支持完整PW-LOCAL关联材料管线相对同容量S-LOCAL的用途。C1未建立LOCAL读出增量；C2未建立风险重权在LOCAL下的新增收益；C4未建立P/G完整管线的可靠差异，且它也不是纯新增分支的精确身份因果检验；C5未超过旧L-P；C6未建立已选政策×读出程序的正向交互。',
        'C4下界−0.0572pp虽然接近0，仍按原家族口径判为不确定；不更换置信度、删角色或挑seed。区间跨零也不等于证明零效应或统计等效。','',
        '## 5. 三seed、部署和业务','',seedtable,'',deptable,'',bustable,'',
        '相对S-LOCAL，SS是最大的部署收益来源；YouTube播放、Wikipedia、MDN有正向业务差异，YouTube搜索仍退化。相对同材料PW-LR，LOCAL主要损失来自SS与VMess，只有Trojan的部署均值正向；MDN与YouTube搜索的业务损失抵消了GitHub和Bing的局部改善。以上分项是描述性解释，不追加独立显著性主张。','',
        '## 6. 为什么U正确次数略增，U-F1仍下降','',
        table(['子集','三seed角色事件','修复','新增错误','参照C→U','候选C→U'],fliptable),'',
        '这里比较PW-LOCAL与PW-LR，三seed合计仅作错误账本。U正确预测净增3个事件，C错误净增9个事件；C→U误报由102增至109。U-F1还受这些假阳性、不同U类别与部署×mask宏平均的影响，因此不会与只数U正确率严格同步。',
        'PW-LOCAL的U准确率82.5000%略高于PW-LR的82.2917%，不能据此否认U-F1的−0.2173pp。全体事件修复44、新错50，分别只对应15次不同访问/11内容与16次不同访问/10内容；这些不是44/50份独立验证。','',
        '## 7. 概率质量：代价主要出现在C','',
        table(['模型','子集','错误事件（含seed）','置信度≥0.9的错误事件'],conf),'',
        'PW-LOCAL相对PW-LR的U-CE由0.555346升至0.562751，U-Brier由0.272240升至0.273368；C-CE由0.290664升至0.307532，C-Brier由0.141188升至0.148777。四个风险下LOCAL的全六类CE/Brier均高于对应LR，当前没有以概率质量换得稳定LOCAL分类增量。',
        '全体高置信错误87→105，其中U均为51，增加全部来自C的36→54。错误集合本身会变化，因此错误置信度均值只是描述，不能当作相同错误逐例都被放大。','',
        '## 8. C实践范围','',ctable,'',
        '10项全部通过。PW-LOCAL相对S-LOCAL总体C-F1增加0.9659pp；相对旧P0-LR总体下降0.1981pp，最差部署VMess下降0.8029pp，均在总体1pp、各部署2pp的允许范围。通过实践筛查不等于概率质量改善，也不等于统计非劣性。','',
        '## 9. 局部分支确实工作，问题不只是CUDA或梯度断开','',
        f"681个模型均通过原驻点和独立重放门。最大原坐标梯度{max(a['max_gradient'] for a in audits):.9g}，目标重放误差最大{max(a['objective_replay_error'] for a in audits):.3g}，梯度重放误差最大{max(a['gradient_replay_error'] for a in audits):.3g}。保留秩分布为{dict(sorted(Counter(a['local_dimensions'] for a in [e['risk_audit'] for e in local]).items()))}；没有以零秩退回解释全部结果。",'',
        table(['PW的U平均冻结margin分解','数值'],[[k,f'{v:+.6f}'] for k,v in termmeans.items()]),'',
        '局部项非零，线性主路与bias也同时改变。上述分解使用同一LR最强错误竞争类；平均margin提高并不保证正确类别成为新模型argmax，也不保证CE下降。它是冻结分解，不能把Vψ单独数值当作重训消融或独立因果收益。',
        '训练门控描述也没有显示整体坍缩：153套实际基函数的门熵约0.983–1.351；同父M8与父间门变化均非零。生成N的白化局部特征范数均值约37.23–445.43，明显高于真实X约4.91–5.96和T约3.10–5.27。门控并未自动消除生成材料外推。真实参考内的Q4范围通过是构造内属性，不是泛化证据。',
        '这些证据使“未启用局部分支／数值没收敛”缺乏支持；它们尚不能唯一确定外层退化来自哪一种门控支持、白化外推、参数重新分配或源内选择偏差。','',
        '## 10. 与源内MFP1结果相比，什么没有迁移','',
        table(['风险','源内SELECTED−OFF / pp','外层LOCAL−LR / pp'],source_rows),'',
        '源内PW局部读出点增量+0.8193pp，并改善U-CE/Brier；外层变成−0.2173pp且概率质量恶化。四个风险外层LOCAL相对LR的U-F1点估计全部为负。源内局部读出红利没有在本轮外层任务中复现。',
        '源内是120个任务、18个query内容/288次不同访问，外层是60角色、30内容/480访问；训练量、参考规模、任务成员和聚合口径也不同。不能把源内82%与外层86%的绝对差直接当成同一条件下进步。源内选参结果属于开发证据，并不等价于独立确认性正结果。','',
        '## 11. 实际成本','',
        f"累计活动{budget['charged_activity_seconds']:.2f}秒，约79分56秒，其中继承先导约39分56秒；完整恢复后新增活动约40分钟。该累计包含开发、认证和收尾，不能全称GPU训练时间。",'',
        table(['阶段','秒'],[[k,f'{v:.3f}'] for k,v in phases.items() if k.startswith(('P3','P4','P5','P6'))]),'',
        '正式模型阶段约15分50秒；训练作用域GPU利用率均值34.48%、峰值73%（窗口含读取、OFF、basis与LOCAL，不是纯kernel窗口）；设备显存峰约2315MiB，Torch allocated峰约430MiB。小型float64凸头使用4并发/4持久CUDA streams，显存低不表示没有使用CUDA。硬上限8小时和6.4小时预警均未触发。','',
        '## 12. 结项与后续取舍','',
        '1. 保留完整PW-LOCAL相对同容量S-LOCAL的正式正结果，以及生成/关联材料在当前任务中的用途。',
        '2. 不将LOCAL/MoE列为已经验证超过同材料LR或旧L-P的新贡献；固定Q4/T11局部读出候选可在这里结项。',
        '3. 继续保留旧L-P作为冻结有效参照；PW-LR保留为本轮点估计和风险政策分析参照。其相对其他方法的未登记比较不能据最高分补写正式显著结论。',
        '4. 若继续定位，应优先解释源内选择为何未迁移、生成材料在局部特征中的外推及C→U误报，先用封存产物作有限诊断；本次不启动新训练、不根据H重新挑κ、专家或seed。',
        '5. 本轮不是外部盲测。所有区间条件于已选冻结模型和这30个历史内容簇，不包含历次研究选择、重训练、跨日期和未见协议不确定性。不能用本轮结果宣称所有非线性或傅里叶方法无效。','',
        '## 13. 产物','',
        '- `complete-experiment-report.md`：原封存完整设计、配置、步骤和结果。',
        '- 本文件：新增只读解释附件，不覆盖原报告。',
        '- `analysis-support-20261102.json`：本附件输入表SHA及分析来源。',
        '- `outputs/material-local-readout-mfp1-h1/run-01/full/statistics/`：原始六比较、分项、翻转、置信度、分解和bootstrap。',
        '- `.../verified-complete.json`、`.../independent-closeout.json`：原结项和独立核验。','']
    evidence.update(error_change_distinct_identities=identities,PW_U_frozen_margin_means=termmeans,
        numerical_max_gradient=max(a['max_gradient'] for a in audits),experiment_outputs_unchanged=True)
    c.require(c.sha(FULL/'verified-complete.json')==before,'sealed experiment remains unchanged')
    report=DOC/'results-interpretation-20261102.md'
    c.atomic(report,'\n'.join(lines).encode('utf8'))
    c.immutable(DOC/'analysis-support-20261102.json',evidence)
    print(c.data_bytes(dict(passed=True,report=c.rel(report),new_training=0,new_inference=0,new_scoring=0,new_bootstrap=0)).decode())

if __name__=='__main__':run()
