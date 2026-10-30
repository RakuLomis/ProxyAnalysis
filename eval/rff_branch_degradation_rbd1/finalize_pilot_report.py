"""Append-only pilot interpretation from sealed derivatives; no Torch/H."""
from pathlib import Path
import hashlib,json,math,os,time,uuid
START=time.perf_counter()
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'outputs/rff-branch-degradation-rbd1/run-01';DOC=ROOT/'docs/rff-branch-degradation-rbd1'
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rel(p):return p.resolve().relative_to(ROOT).as_posix()
def check(p,d):
    if sha(p)!=d:raise RuntimeError('RBD1 final report input mismatch '+rel(p))
def write(p,v):
    p.parent.mkdir(parents=True,exist_ok=True);t=p.with_name(p.name+'.'+uuid.uuid4().hex[:8]+'.tmp')
    with t.open('w',encoding='utf-8') as f:json.dump(v,f,ensure_ascii=False,indent=2,sort_keys=True);f.write('\n');f.flush();os.fsync(f.fileno())
    for i in range(7):
        try:os.replace(t,p);return
        except PermissionError:
            if i==6:raise
            time.sleep(.02*2**i)
def table(rows,keys):
    def fmt(v):return f'{v:.8f}' if isinstance(v,(float,np.floating)) else str(v).replace('|','/')
    return '\n'.join(['| '+' | '.join(keys)+' |','| '+' | '.join(['---']*len(keys))+' |']+[
        '| '+' | '.join(fmt(row.get(k,'NA')) for k in keys)+' |' for row in rows])

def main():
    base=read(OUT/'pilot-completion.json');assert base['passed'] and not base['full_experiment_started']
    ledger=read(OUT/'cost-ledger.json');assert abs(ledger['activity_seconds']-base['activity_seconds'])<1e-8
    assert read(OUT/'active-session.json')['status']=='complete'
    check(ROOT/base['report_receipt'],base['report_receipt_sha256']);check(ROOT/base['budget_snapshot'],base['budget_snapshot_sha256'])
    report=read(ROOT/base['report_receipt']);check(ROOT/report['report'],report['report_sha256'])
    summary=read(ROOT/report['summary']);check(ROOT/report['summary'],report['summary_sha256'])
    cfg=read(OUT/'contract.json');check(OUT/'contract.json',read(OUT/'contract-seal.json')['sha256'])
    files=[OUT/'pilot-completion.json',ROOT/base['report_receipt'],ROOT/base['budget_snapshot'],ROOT/report['report'],ROOT/report['summary'],OUT/'contract.json']
    nested=[];paths=[];fitlogs=[];roles=[];diagsize=0
    for rid in cfg['pilot_role_ids']:
        dp=OUT/'diagnostics'/rid/'complete.json';d=read(dp);assert d['passed'] and d['nested_checks']==30
        for p,h in d['files'].items():check(ROOT/p,h)
        for name,container in [('nested-objective-audit.parquet',nested),('symmetric-CE-paths.parquet',paths)]:
            p=dp.parent/name;check(p,d['files'][rel(p)]);container.append(pd.read_parquet(p));files.append(p)
        files.append(dp)
        mp=OUT/'fits'/rid/'complete.json';m=read(mp);assert m['passed'] and m['scientific_fits']==24
        for p,h in m['files'].items():check(ROOT/p,h)
        rp=mp.parent/'registry.json';regs=read(rp)['endpoints'];fitlogs.extend(a['log'] for a in regs);files.append(mp)
        r=next(r for r in cfg['roles'] if r['id']==rid);roles.append(dict(role_id=rid,target=r['target'],group=r['group'],t=r['ptp_t']))
    nested=pd.concat(nested);paths=pd.concat(paths);assert len(nested)==180 and nested.passed.all() and len(fitlogs)==144
    pick=paths[paths.material.isin(cfg['train_materials'])&((paths.partition.eq('all')&paths.partition_value.eq('all'))|
        (paths.partition.eq('scope')&paths.partition_value.eq('U')))]
    columns=['B00_CE','B10_CE','B01_CE','B11_CE','affine_contribution','Fourier_contribution','total_CE_change']
    aggregation=pick.groupby(['cohort','partition_value','material'])[columns].mean().reset_index()
    ap=OUT/'engineering/pilot-CE-path-summary.parquet';aggregation.to_parquet(ap,index=False);files.append(ap)
    gpu=pd.read_parquet(ROOT/summary['gpu']['path']);gp=gpu.groupby('phase').agg(samples=('utilization','size'),
        mean_utilization=('utilization','mean'),max_utilization=('utilization','max')).reset_index()
    gpath=OUT/'engineering/GPU-phase-summary.parquet';gp.to_parquet(gpath,index=False);files.append(gpath)
    source=read(OUT/'source-handoff.json');check(ROOT/source['path'],source['sha256']);files.append(ROOT/source['path'])
    old_source=read(ROOT/source['path']);assert all(sha(ROOT/p)==d for p,d in old_source['snapshot_files'].items())
    hard=7200.;gate=5760.;forecast=summary['conservative_full_total_seconds']+base['activity_seconds']-summary['activity_seconds']
    bounds=dict(old_numeric_roles=6,old_RFF_numerically_replayed=180,old_LR_numerically_replayed=60,
        global_metadata_endpoints=2400,new_scientific_fits=144,engineering_NR2_replays=12,synthetic_NR2_fits=2,
        synthetic_Newton_exercises=2,full_remaining_scientific_fits=1296,
        nested_delta_min=float(nested.joint_minus_embed.min()),nested_delta_max=float(nested.joint_minus_embed.max()),
        free_gradient_max=max(m['max_gradient'] for m in fitlogs),LBFGS_updates_max=max(m['lbfgs_updates'] for m in fitlogs),
        scientific_Newton_updates=sum(m['newton_updates'] for m in fitlogs),actual_H_reads=0,target_U_training_numeric_reads=0,
        pilot_closed_activity_seconds=base['activity_seconds'],conservative_full_total_seconds=forecast,
        recommended_full_hard_seconds=hard,recommended_full_forecast_gate_seconds=gate,full_budget_authorized=False)
    out=DOC/'P0-P1-detailed-findings-and-full-budget-recommendation-20261027.md';out.parent.mkdir(parents=True,exist_ok=True)
    lines=['# RBD1先导详细结项：工程、训练内诊断与完整预算建议','',
        '日期：2026-10-27。状态：独立先导通过；完整轮未启动，未读取实际H或目标U训练数值。','',
        '## 1. 已完成规模与未执行范围','',table([dict(item=k,value=v) for k,v in bounds.items()],['item','value']),'',
        '2400是全局资产元数据认证；实际数值重放限六角色的60个LR和180个RFF，并非全1800个RFF均已数值复核。'
        '本轮144科学拟合之外，另有12次串并行工程重求解、2次合成NR2拟合及2次显式Newton练习，分别计账。'
        '后三者不增加科学候选。没有新的H-F1、H-CE或业务胜负结论。','',
        table(roles,['role_id','target','group','t']),'',
        '## 2. 科学配置与工程验收','',
        '旧材料、八视图、μ/scale、三seed的32对冻结RFF和原κ/t不变。'
        'LOCK固定同材料旧LR，仅优化384个V参数、无自由bias，保留常数线性L2。'
        'RF167保留完整联合拟合、仅将原谱L2固定乘167，原坐标从(W0,0,b0)开始。'
        '两者仍采用原1024 LBFGS＋最多32 Newton、4000/20000预算及1e-5自由原梯度、1e-10重放门。','',
        '180组E0/E1/E2及原风险／缩放检查全部通过。E0的中心logit和概率误差均为0；'
        f"Jjoint−Jembed范围[{bounds['nested_delta_min']:.8f},{bounds['nested_delta_max']:.8f}]，并未触及正余量。"
        '这证明先导终态确实在同一训练风险上优于嵌入旧LR点，不证明测试更好。','',
        '144模型全部接受，最大自由原梯度'+str(bounds['free_gradient_max'])+'。正式先导未用Newton收尾，'
        '但合成验收已分别真实覆盖两规则的Newton、FD、HVP、冻结参数和惩罚恒等式。'
        '原RR/S源内曲线2160行／60角色全部重放；600项缺失源内四格明确NA，不补造生成臂源内模型。','',
        '## 3. 冻结四格与诊断口径','',
        'B00=旧LR；B10=旧联合终态关闭谱项；B01=把旧联合谱项移接到旧LR；B11=旧联合完整模型。'
        'B10/B01没有重新训练，不是供H选赢家的部署算法。','',
        '下表先逐模型计算CE／对称路径，再等权平均六个固定角色×三seed共18点。'
        '它不是四部署等权汇总：SS/VLESS各有两角色，Trojan/VMess各一角色。'
        'all质量为1，U-CE按U质量1/3条件归一化。R-reference为训练内容内的合法RR材料，'
        '包含目标C及适配源U，既不是目标U真值，也不是新H或独立OOF。','',
        table(aggregation.to_dict('records'),['cohort','partition_value','material',*columns]),'',
        '## 4. 当前诊断提示什么','',
        '生成材料R-NONE/R-ID上，B10和B01的总体训练CE均明显差于B11，说明联合终态存在很强的分支补偿；'
        '不能用“关掉谱分支”当作重新训练LR，也不能把不利变化只归给一个独立分支。','',
        '以R-ID的U条件为例：训练中B00/B10/B01/B11的CE约为0.03486/0.01201/0.93977/0.01766；'
        '换到同训练内容RR参照后约为0.22039/0.06587/4.43281/0.56820。'
        '在这套冻结路径分摊中，U上的affine项降低CE、Fourier项增加CE，'
        '与all总体中相反的路径符号并存，不能用总体符号概括U。','',
        'RR/S自身的联合训练CE也下降，但没有出现生成材料同样大的跨材料CE恶化。'
        '这支持继续区分参数补偿与材料响应，尚不足以证明经典跨内容过拟合、某种唯一生成伪迹，'
        '或LOCK/RF167会在H上修复。phi含等效常量偏移，分摊依赖固定参数化，也不是普适因果责任比例。','',
        '## 5. CUDA、吞吐与存储','',table(gp.to_dict('records'),['phase','samples','mean_utilization','max_utilization']),'',
        '1／2／4路代表任务分别用时1.02019／0.82928／0.64750秒，4路吞吐6.1776模型/秒，'
        '相对串行提高约57.6%，全部中心logit和argmax精确重放。后续拟合选择4路，不给主臂额外数值精度。','',
        '整卡均值17.876%、峰值93%；峰值进程allocated4422.97 MiB、reserved4962 MiB。'
        'P0的57秒主要用于认证和I/O，对整轮均值有显著影响；小模型的线搜索、同步和诊断落盘也限制利用率。'
        '不能将整卡峰值等同持续算力，亦无证据说明未使用CUDA。','',
        '先导诊断文件约367.90 MB、全部输出约389.19 MB；按六角色粗线性外推诊断约3.68 GB，'
        '完整轮另加模型、H预测和统计，建议至少预留6 GB可用空间。文件量与I/O已进入角色诊断计时。','',
        '## 6. 完整轮预算建议','',
        '原先导关闭累计198.9886978秒，即3分18.99秒。保守外推采用每种材料×规则最慢单模型×剩余次数：'
        '剩余1296科学拟合约795.06秒；54角色只读诊断约1037.32秒；另加1800秒认证、H、统计和报告余量，'
        '对剩余部分乘1.25。完整累计保守预计约4739.47秒，即79.0分钟。并发收益没有作为保证折扣。','',
        '**建议完整轮累计硬上限2小时（7200秒）、保守预计门1.6小时（5760秒），包含已发生先导与本次只读报告收尾。**'
        '此为预算建议，尚未获完整轮授权；不借用PSD1剩余预算。典型单模型时间较短，也不作为压低保守门的理由。','',
        '确认后应先制定恢复合同，核验复用六角色144端点及完整诊断，补剩余1296拟合和54角色诊断；'
        '所有新模型及诊断公式封存后，再一次执行新增120960条物理H预测，统一评分及八项家族区间。'
        '已完成先导不能替代完整H评价，也不据本轮训练内CE选择新倍率、κ或删业务。','',
        '## 7. 产物与来源','',
        '[逐模型工程报告](P0-P1-engineering-budget-report.md)保留144模型、原始预算外推和GPU数据。'
        '本文件只读已有封存派生表，未读取新H、模型或核张量，未重训。原报告、原关闭快照与执行快照不改写。'
        '最终计费秒数及本文件SHA见pilot-final-completion.json；其最后写盘可能略晚于正文中的报告前快照。','']
    out.write_text('\n'.join(lines),encoding='utf-8');files.append(out)
    # Original completed activity and all original receipts remain immutable.
    elapsed=time.perf_counter()-START
    if ledger['activity_seconds']+elapsed>=3480:raise RuntimeError('RBD1 report closeout reserve')
    ledger['activity_seconds']+=elapsed;ledger['stages'].append(dict(stage='RBD1_append_only_report_closeout',seconds=elapsed,status='complete',unix=time.time()))
    write(OUT/'cost-ledger.json',ledger)
    closed=OUT/'budget-snapshots'/('report-closeout-'+str(time.time_ns())+'.json');write(closed,dict(passed=True,status='complete',**ledger))
    receipt=OUT/'reports/final-pilot-report.json';write(receipt,dict(passed=True,engineering_passed=True,report=rel(out),report_sha256=sha(out),
        files={rel(p):sha(p) for p in files},source_path=rel(Path(__file__)),source_sha256=sha(Path(__file__)),
        original_pilot_completion_sha256=sha(OUT/'pilot-completion.json'),new_training=0,new_inference=0,H_reads=0))
    final=dict(passed=True,activity_seconds=ledger['activity_seconds'],budget_snapshot=rel(closed),budget_snapshot_sha256=sha(closed),
        original_pilot_completion=rel(OUT/'pilot-completion.json'),original_pilot_completion_sha256=sha(OUT/'pilot-completion.json'),
        report=rel(out),report_receipt=rel(receipt),report_receipt_sha256=sha(receipt),
        recommended_full_hard_seconds=hard,recommended_full_forecast_gate_seconds=gate,
        full_budget_authorized=False,actual_H_reads=0,target_U_training_numeric_reads=0,full_experiment_started=False)
    write(OUT/'pilot-final-completion.json',final);write(OUT/'progress.json',dict(stage='pilot_complete_waiting_full_budget',**final))
    print(json.dumps(final,ensure_ascii=False))
if __name__=='__main__':main()
