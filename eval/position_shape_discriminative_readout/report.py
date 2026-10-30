"""PSD1 pilot report; no H interface, no claim of full business results."""
from common import *

def table(rows,columns=None):
    frame=pd.DataFrame(rows)
    if columns: frame=frame[[c for c in columns if c in frame]]
    def cell(value):
        if isinstance(value,(float,np.floating)): return f'{value:.6f}' if math.isfinite(float(value)) else 'NA'
        return str(value).replace('|','\\|').replace('\n',' ')
    if not len(frame.columns): return '尚无完整数值表。\n'
    lines=['| '+' | '.join(map(str,frame.columns))+' |','| '+' | '.join(['---']*len(frame.columns))+' |']
    lines.extend('| '+' | '.join(cell(v) for v in row)+' |' for row in frame.itertuples(index=False,name=None))
    return '\n'.join(lines)+'\n'

def generate(accepted=None,error=None):
    accepted=accepted or (read(OUT/'engineering/summary.json') if (OUT/'engineering/summary.json').exists() else {})
    cfg=contract() if (OUT/'manifests/seal.json').exists() else {}
    ledger=read(OUT/'cost-ledger.json') if (OUT/'cost-ledger.json').exists() else dict(activity_seconds=0.,stages=[])
    snapshot=activity()
    stages=[read(p) for p in sorted((OUT/'stages').glob('*.json'))] if (OUT/'stages').exists() else []
    gpu=read(OUT/'engineering/GPU-latest.json') if (OUT/'engineering/GPU-latest.json').exists() else {}
    throughput=read(OUT/'engineering/throughput.json') if (OUT/'engineering/throughput.json').exists() else {}
    source_logs=[]; formal_logs=[]
    for kind,destination in [('source',source_logs),('formal',formal_logs)]:
        path=OUT/'engineering'/(kind+'-fit-timing.parquet')
        if path.exists(): destination.extend(pd.read_parquet(path).to_dict('records'))
    permission_rows=[]
    for p in sorted((OUT/'access-logs').glob('*.json')) if (OUT/'access-logs').exists() else []:
        value=read(p)
        permission_rows.append(dict(stage=value['stage'],status=value['status'],reads=len(value.get('reads',[])),
            source_query_post=sum(v.get('package')=='source-query-post' for v in value.get('reads',[])),
            source_query_label=sum(v.get('package')=='source-query-label' for v in value.get('reads',[])),actual_H_reads=0))
    source_summary=[]
    for r in cfg.get('roles',[]):
        path=OUT/'selection'/r['id']/'choices.json'
        if path.exists():
            value=read(path)
            source_summary.append(dict(role_id=r['id'],role_target=r['target'],**value.get('choices',{})))
    timing=[]
    for kind,rows in [('source-selection',source_logs),('formal-new',formal_logs)]:
        for dimensions in sorted({int(row['dimensions']) for row in rows}):
            for marginal in (False,True):
                take=[v for v in rows if int(v['dimensions'])==dimensions and (int(v.get('row_count',0))>10000)==marginal]
                if not take: continue
                timing.append(dict(kind=kind,dimensions=dimensions,MARG=marginal,fits=len(take),
                    seconds_sum=sum(v['seconds'] for v in take),seconds_mean=float(np.mean([v['seconds'] for v in take])),
                    seconds_max=max(v['seconds'] for v in take),Newton_used=sum(v.get('newton_updates',0)>0 for v in take),
                    maximum_original_gradient=max(v['max_gradient'] for v in take),
                    maximum_objective_replay_error=max(v['objective_replay_error'] for v in take),
                    maximum_gradient_replay_error=max(v['gradient_replay_error'] for v in take)))
    overhead=[dict(kind='source',**v) for v in accepted.get('source_role_overheads',[])]+[
              dict(kind='formal',**v) for v in accepted.get('formal_role_overheads',[])]
    predicted=accepted.get('full_conservative_seconds')
    budget_recommendation=None
    if predicted is not None:
        budget_recommendation=max(28800.,math.ceil((float(predicted)/.8)/900.)*900.)
    status='通过P0/P1工程验收，等待完整预算确认' if accepted.get('passed') and error is None else '先导停止，未获得完整验收'
    lines=['# PSD1 P0/P1工程、CUDA与预算报告','',
        '日期：2026-10-27。状态：**'+status+'**。','',
        '本轮只有工程先导与合法源内选参。没有实际H分类结果，没有读取实际H或目标U训练数值；完整实验未启动。',
        '', '## 1. 设计与固定设置','',
        '冻结CC1生成器、旧PP/RP材料、八视图及LIN／LOCAL4／GroupTarget头。正式规划为P/R位置×NONE/ID/MARG×LR/RFF十二核心，加LIN、GT、RR、S与旧L-P，共21规则。',
        '',table([dict(item=k,value=v) for k,v in dict(先导活动上限秒=3600,收尾预留秒=120,
            频率seed=list(SEEDS),频率对=32,原输入维数=167,RFF扩展输入=231,kappa=list(KAPPAS),
            lambda_x='0.0005*(1+t_r)',lambda_F='lambda_x*kappa/167',bias正则=False,
            LBFGS阶段=1024,Newton最多=32,总迭代=4000,函数评价=20000,
            原梯度门=1e-5,目标梯度重放门=1e-10).items()]),
        '', '## 2. 实际完成范围','',table([dict(item=k,value=v) for k,v in accepted.items() if not isinstance(v,(dict,list))]),
        '', '六个先导角色固定覆盖四部署与三个遮蔽，每个正式角色两个源内任务。先导选择216拟合、正式204新拟合、42旧LR复用，共246正式物理端点。三seed均保留，未挑最好seed。',
        '', '## 3. 工程与权限核验','',
        '检查原PP/RP指纹、同业务48父中心化、C64行不变、MARG12352行全局质量、逐供体固定参数风险、231维RFF及两块L2的解析／autograd／差分／Hessian。Newton路径用单独合成工程求解覆盖；不通过局部F1或MSE选臂。',
        '',table(permission_rows),
        '', '实际目标H与target-U没有读取接口。源内query-post只在候选模型屏障后读取，标签仅在全部候选预测屏障后读取；query不参与尺度、CORAL、带宽、Post校准或训练风险。',
        '', '## 4. 数值求解与详细拟合计时','',table(timing),
        '', '时间为单拟合墙钟与原坐标验收。CUDA event区间另保存在逐拟合日志；它包含该流的事件间隔，不能与整卡忙碌时间等同。',
        '', '## 5. 准备、认证与非拟合成本','',table(overhead),
        '', 'non_fit包括各作用域读取、认证、Post-only校准、频率及特征构造、原风险重放、源内推理评分与写盘。不能把本轮仅记为420个小LR。',
        '', '## 6. CUDA利用率与吞吐','',table([dict(item=k,value=v) for k,v in gpu.items() if not isinstance(v,(dict,list))]),
        '',table(throughput.get('modes',[])),
        '', '整卡利用率与memory.used来自nvidia-smi采样，包含其它进程；Torch allocated/reserved是本进程计数。低占用可能发生于认证、I/O、CPU元数据和小矩阵／线搜索阶段，不能仅用整轮平均值评价数值阶段吞吐。',
        '',f"数值重放合格后选择的调度并发数：{throughput.get('selected_concurrency','NA')}。实际工程重放尝试{throughput.get('engineering_replay_fits','NA')}次，接受{throughput.get('accepted_replay_fits','NA')}次，失败{throughput.get('failed_replay_fits','NA')}次；另有一次合成Newton工程求解。未改损失或数值门，未使用CUDA Graph。",
        '', '## 7. 源内参数选择记录','',table(source_summary),
        '', '主八材料共用由RR/S等权U-CE选择的κ，RR和S各自有相同候选机会。三个seed先平均指标后选择。内部CE条件于历史t与本次有限选择，不作为实际H的泛化结果。',
        '', '## 8. 诊断可用范围','',
        '已有合法C诊断为unshifted_M8，缺少scope-safe PP/RP位置资产的绝对量登记NA；本次未补核、生成M8或用full-C平移拼接。正式材料的类均值与质量核验不受该缺口阻断。',
        '', '## 9. 累计活动与完整预算建议','',
        f'报告时活动快照：{snapshot:.6f}秒（{snapshot/60:.3f}分钟）。最终累计以退出后不可变budget snapshot和pilot-completion为准；本报告receipt不绑定可变ledger，避免报告后的正常收尾造成旧哈希过期。',
        '',table(stages,['stage','status','seconds']),
        '',table([dict(item=k,value=v) for k,v in accepted.get('remaining',{}).items()]),
        '',table([dict(item=k,value=v) for k,v in accepted.get('per_class_worst_seconds',{}).items()]),
        '',f"完整轮串行保守预计（含已经发生的先导）：{('NA' if predicted is None else str(round(predicted/3600,3))+'小时')}；另计了实测非拟合初始化成本、1800秒H/统计/报告预留，并在剩余计算和非拟合成本上加25%余量。",
        '',f"预算建议：{('待补齐计时' if budget_recommendation is None else '累计硬上限'+str(budget_recommendation/3600)+'小时，预计门'+str(.8*budget_recommendation/3600)+'小时')}。这是建议，完整预算仍需用户确认；当前入口拒绝自动启动完整实验。",
        '', '## 10. 来源、旧记录与停止边界','',
        '新命名空间独立输出；旧生成器、数据、模型、结果、停止和审计缺口保留。源码修订与执行快照有明确handoff。身份冲突、越权或数值门失败不自动回退成成功；预算只用于有限工程先导，不授权读取实际H。',
        '',f'本次错误：{error if error else "无"}。','']
    path=DOC/'P0-P1-engineering-CUDA-timing-budget-report.md'; textfile(path,'\n'.join(lines))
    inputs=[]
    for p in [OUT/'engineering/complete.json',OUT/'manifests/contract.json',OUT/'manifests/seal.json',
              OUT/'engineering/summary.json']:
        if p.exists(): inputs.append(p)
    # The monitor can refresh GPU-latest during shutdown. Bind its immutable
    # sample payload instead of treating that mutable pointer as a stable seal.
    if gpu.get('path'):
        sample=ROOT/gpu['path']; checked(sample,gpu['sha256'],'PSD1 immutable GPU sample at report')
        inputs.append(sample)
    receipt=OUT/'reports/pilot-report.json'
    write(receipt,dict(passed=error is None and accepted.get('passed') is True,
        engineering_passed=error is None and accepted.get('passed') is True,
        report=rel(path),report_sha256=sha(path),aggregate_inputs={rel(p):sha(p) for p in inputs},
        activity_seconds_at_report=snapshot,actual_H_reads=0,target_U_training_numeric_reads=0,
        full_experiment_started=False,full_authorization_required=True,error=error,
        recommended_budget_seconds=budget_recommendation,full_conservative_seconds=predicted))
    return read(receipt)

def final_note(snapshot,completion):
    value=read(snapshot)
    textfile(DOC/'final-cost-note.md', '\n'.join(['# PSD1先导最终计账', '',
        f"关闭后累计活动：{value['activity_seconds']:.6f}秒，约{value['activity_seconds']/60:.3f}分钟。",
        '',f"状态：{value['status']}。实际H读取0、目标U训练数值读取0，完整实验仍待确认。",
        '',f'不可变预算快照：`{rel(snapshot)}`，SHA256 `{sha(snapshot)}`。',
        '',f'完成记录：`{rel(completion)}`。报告中的活动值是生成报告时快照；旧结果及停止记录未改写。','']))
