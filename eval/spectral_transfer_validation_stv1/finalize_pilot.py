"""Append-only pilot metadata QA/report; standard library, no tensors/query."""
from pathlib import Path
import collections,hashlib,json,os,time,uuid
START=time.perf_counter();ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'outputs/spectral-transfer-validation-stv1/run-01';DOC=ROOT/'docs/spectral-transfer-validation-stv1'
def fs(p):
    s=str(Path(p).absolute());prefix='\\\\?\\'
    if os.name=='nt' and not s.startswith(prefix):s=prefix+s
    return Path(s)
def read(p):return json.loads(fs(p).read_text(encoding='utf-8-sig'))
def rel(p):return fs(p).resolve().relative_to(fs(ROOT).resolve()).as_posix()
def sha(p):
    h=hashlib.sha256()
    with fs(p).open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
    return h.hexdigest()
def write(p,v):
    assert fs(p).resolve().is_relative_to(fs(OUT).resolve())
    fs(p.parent).mkdir(parents=True,exist_ok=True);q=p.with_name(p.name+'.'+uuid.uuid4().hex[:8]+'.tmp')
    with fs(q).open('w',encoding='utf-8') as f:json.dump(v,f,ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False);f.write('\n');f.flush();os.fsync(f.fileno())
    os.replace(fs(q),fs(p))
def table(rows):
    cols=list(rows[0]);return '\n'.join(['| '+' | '.join(cols)+' |','| '+' | '.join(['---']*len(cols))+' |']+
        ['| '+' | '.join(str(r.get(c,'')).replace('|','/') for c in cols)+' |' for r in rows])
def main():
    final=OUT/'pilot-final-completion.json';assert not fs(final).exists()
    done=read(OUT/'pilot-completion.json');assert done['passed'] and not done['full_experiment_started']
    assert sha(ROOT/done['report_receipt'])==done['report_receipt_sha256']
    cfg=read(OUT/'contract.json');assert sha(OUT/'contract.json')==read(OUT/'contract-seal.json')['sha256']
    summary=read(OUT/'pilot/summary.json');checked={};members=0
    def member(path,expected):
        nonlocal members
        key=rel(path)
        if key not in checked:assert sha(path)==expected,key;checked[key]=expected
        else:assert checked[key]==expected
        members+=1
    for marker in [OUT/'P0-complete.json',OUT/'reports/pilot-complete.json',OUT/'ledger/complete.json']:
        receipt=read(marker);assert receipt['passed']
        for p,h in receipt['files'].items():
            # The science run already authenticated old ledger inputs. This
            # independent check verifies new artifacts and pilot endpoints.
            if p.startswith(rel(OUT)+'/') or p.startswith(rel(DOC)+'/'):member(ROOT/p,h)
    endpoints=[];views=0
    for tid in cfg['pilot_source_ids']:
        mr=OUT/'models'/tid/'complete.json';m=read(mr);assert m['passed'] and m['endpoints']==28
        for material in cfg['materials']:
            p=mr.parent/material/'complete.json';r=read(p);assert r['passed'] and r['endpoints']==7
            for path,h in r['files'].items():member(ROOT/path,h)
        entries=read(mr.parent/'registry.json')['endpoints'];assert len(entries)==28;endpoints.extend(entries)
        for kind in ('P','G'):
            p=OUT/'materials'/tid/'training-views'/kind/'complete.json';v=read(p)
            assert v['passed'] and v['parents']==48 and v['views']==8 and v['new_kernel_fits']==0;views+=v['access_views']
            for path,h in v['files'].items():member(ROOT/path,h)
    assert len(endpoints)==336 and len({e['path'] for e in endpoints})==336 and views==9216
    audits=[e['optimizer'].get('independent_STV1_replay',e['optimizer']) for e in endpoints]
    maxgrad=max(float(a['max_gradient']) for a in audits)
    maxobj=max(float(a['objective_replay_error']) for a in audits)
    maxgerr=max(float(a['gradient_replay_error']) for a in audits)
    assert maxgrad<=1e-5 and maxobj<1e-10 and maxgerr<1e-10
    counts=collections.Counter((e['rule'],bool(e.get('reused_old'))) for e in endpoints)
    engineering={n:read(OUT/'engineering'/(n+'-synthetic.json')) for n in ['contract','ledger','runtime','material','readout']}
    assert all(v['passed'] for v in engineering.values())
    stops=[dict(path=rel(p),sha256=sha(p),error=read(p)['error']) for p in sorted((OUT/'stops').glob('*.json'))]
    ledger=read(OUT/'cost-ledger.json');assert abs(ledger['activity_seconds']-done['activity_seconds'])<1e-6
    report=DOC/'P0-P2-detailed-findings-and-full-budget-recommendation-20261028.md'
    rows=[dict(rule=k[0],reused_old=k[1],endpoints=v) for k,v in sorted(counts.items())]
    g=summary['gpu'];forecast=summary['conservative_full_total_seconds']
    lines=['# STV1 P0—P2详细结项与完整预算建议','',
        '日期：2026-10-28。状态：先导通过，完整源内实验待预算确认；没有读取真实query、query-pre、实际H或目标U训练数值。','',
        '## 1. 已执行范围','',
        'P0认证120源内任务及原18query内容／288访问的期望覆盖；P1完成60角色、10800谱偏移、27000业务对及原J分数账本；'
        'P2完成12固定源内任务，P/G核不重训，新增9216个训练访问视图和336个L/J/F端点。'
        '其中276新拟合、60精确复用旧RR/S J。不是336个新拟合，也不是9216次真实访问。','',table(rows),'',
        '## 2. 工程与数值验收','',
        table([dict(item=k,value=v) for k,v in dict(physical_endpoints=336,unique_model_files=336,generated_training_access_views=views,
            maximum_original_gradient=maxgrad,maximum_objective_replay_error=maxobj,maximum_gradient_replay_error=maxgerr,
            independently_hashed_files=len(checked),file_claims_verified=members,synthetic_NR2_fits=19,synthetic_Newton_exercises=1).items()]),'',
        '独立读回只解析元数据、流式核验参数文件字节，不解码模型／核。工程测试包含moment、数据质量、原CC1 codec／采样／聚合、FD/HVP、原L2、LR嵌入、Newton、并发一致及安全退出恢复。','',
        '## 3. 既有谱账本的主要观察','',
        'R-ID的原坐标U业务均值差RMS约1.90e-16，但有限谱均值距离平方仍约0.25611；R-NONE约0.33106，S约0.07680。'
        'R-ID旧J投影后的中心分数偏移范数约6.60，S约0.565。'
        '这支持继续检查非线性分布偏移和读出放大，但全部是同训练内容RR参照；不是新增真实query分类证据。'
        'GroupTarget距离略小等描述也不等于其业务收益更好。完整分项见[谱账本报告](existing-spectral-ledger-report.md)。','',
        '## 4. CUDA及并发','',
        '1/2/4/8路合成吞吐约5.75/6.10/7.55/7.41模型每秒，logits误差0、argmax精确一致，固定选择4路。'
        f"P2采样{g['samples']}次，GPU均值{g['mean_utilization']:.2f}%、峰值{g['max_utilization']:.0f}%；"
        f"进程allocated峰值{g['process_peak_allocated_MiB']:.2f}MiB、reserved{g['process_peak_reserved_MiB']:.2f}MiB。"
        '整卡峰值还包括其他进程。小模型线搜索、同步、充分数值重放与落盘限制平均利用率，8路没有优于4路；不据此扩大科学候选。','',
        '## 5. 实际成本与完整轮建议','',
        f"原先导关闭活动{done['activity_seconds']:.3f}秒（26分38.54秒），包含两次工程停止；本次独立核验／报告另计，最终见pilot-final-completion.json。"
        f"最慢source作用域{max(r['total_seconds'] for r in summary['task_timing']):.3f}秒；剩余108任务，"
        f"保守完整累计预计{forecast:.3f}秒，即{forecast/3600:.3f}小时。该值另留1200秒用于query、统计和报告，并对剩余乘1.25。",
        '建议采用完整轮累计8小时硬上限、6.4小时预计门，包含本轮全部活动。按当前估计完成约还需2小时7分钟；这是外推，不是时间保证。'
        '下一轮先认证复用336个先导端点与既有缓存，仅补剩余3024逻辑端点；尚未实际重放的旧候选不能提前全部宣称复用通过。','',
        '## 6. 停止记录与来源边界','',
        table(stops),'',
        '第一处是历史类别整数索引与名称字符串接口不一致，修复只作编码适配；第二处是DataFrame张量转换未沿用原CC1 np.asarray路径，修复只恢复原转换语义。'
        '同时修复了重复进度字段的潜在收尾异常并补合成检查。旧停止、执行快照和工程记录保留，模型、数据权限与数值门未变。'
        '历史CC1 source producer／pre-flow sidecar的外层摘要缺口在contract逐项记录，没有宣称事后补齐或消除。','',
        '## 7. 完整轮待验证问题','',
        '所有模型封存后才读真实source-query-post，全部预测封存后才读标签。按18内容做共享分层重采样，检验F对同材料L、同规则S、Group及谱增量交互四项比较。'
        '当前没有新的F1／CE／Brier；训练端点和谱偏移诊断不等于迁移收益。完整轮仍无实际H阶段。','',
        '[逐作用域完整计时与验收](P0-P2-engineering-and-budget-report.md)。','']
    fs(report.parent).mkdir(parents=True,exist_ok=True);fs(report).write_text('\n'.join(lines),encoding='utf-8')
    audit_path=OUT/'pilot/independent-final-readback.json'
    write(audit_path,dict(passed=True,files_verified=checked,original_stops=stops,model_count=336,maximum_gradient=maxgrad,
        max_objective_replay_error=maxobj,max_gradient_replay_error=maxgerr,no_tensor_decoding=True,no_query_read=True,seconds_before_closeout=time.perf_counter()-START))
    seconds=time.perf_counter()-START;ledger['stages'].append(dict(stage='STV1_append_only_pilot_QA_and_report',seconds=seconds,status='complete'))
    ledger['activity_seconds']+=seconds;assert ledger['activity_seconds']<3480
    write(OUT/'cost-ledger.json',ledger);budget=OUT/'budget-snapshots'/('final-report-'+str(time.time_ns())+'.json')
    write(budget,dict(passed=True,status='complete',hard_seconds=3600.,**ledger))
    files=[report,audit_path,OUT/'pilot-completion.json',ROOT/done['report_receipt'],ROOT/done['budget_snapshot'],Path(__file__)]
    marker=OUT/'reports/pilot-final-complete.json'
    write(marker,dict(passed=True,report=rel(report),report_sha256=sha(report),files={rel(p):sha(p) for p in files},
        new_training=0,new_generation=0,new_inference=0,source_query_reads=0,actual_H_reads=0,source_query_pre_reads=0,target_U_training_numeric_reads=0))
    record=dict(passed=True,status='complete_waiting_full_budget',activity_seconds=ledger['activity_seconds'],
        original_pilot_completion=rel(OUT/'pilot-completion.json'),original_pilot_completion_sha256=sha(OUT/'pilot-completion.json'),
        report=rel(report),report_receipt=rel(marker),report_receipt_sha256=sha(marker),budget_snapshot=rel(budget),budget_snapshot_sha256=sha(budget),
        conservative_full_total_seconds=forecast+seconds,proposed_full_hard_seconds=28800.,proposed_full_gate_seconds=23040.,
        full_experiment_started=False,source_query_payload_reads=0,source_query_pre_reads=0,actual_H_reads=0,target_U_training_numeric_reads=0)
    write(final,record);write(OUT/'progress.json',dict(stage='pilot_final_complete_waiting_full_budget',**record));print(json.dumps(record,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
