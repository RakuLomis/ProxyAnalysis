"""Append-only PSD1 report-index closeout, without any model or data loading.

Retains the completed worker, all accepted endpoints, its original report and
receipt, and the known post-report GPU-index change.  Only the current pilot
accounting gains this explicitly measured metadata/report stage; its prior
immutable budget snapshot remains untouched.
"""
from pathlib import Path
import datetime,hashlib,json,math,os,re,sys,time,uuid
START=time.perf_counter()
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'outputs/position-shape-discriminative-readout-20261027/run-01'
DOC=ROOT/'docs/position-shape-discriminative-readout'
INPUTS={}
def require(value,message):
    if not value: raise RuntimeError(message)
def sha(p):
    p=Path(p);require(p.suffix.lower() in {'.json','.md','.py','.parquet'},'metadata/derived-file hash only')
    require(not (p.suffix.lower()=='.parquet' and not p.resolve().is_relative_to(OUT)), 'No raw package hash reads')
    d=hashlib.sha256()
    with p.open('rb') as h:
        for part in iter(lambda:h.read(1024*1024),b''):d.update(part)
    return d.hexdigest()
def rel(p): return Path(p).resolve().relative_to(ROOT).as_posix()
def load(p):
    p=Path(p);require(p.suffix=='.json','JSON decoder only');INPUTS[rel(p)]=sha(p)
    return json.loads(p.read_text(encoding='utf-8-sig'))
def write(p,value,*,immutable=True):
    p=Path(p);require(p.resolve().is_relative_to(OUT) or p.resolve().is_relative_to(DOC),'New namespace only')
    p.parent.mkdir(parents=True,exist_ok=True)
    if immutable:require(not p.exists(),'Append-only destination already exists '+rel(p))
    tmp=p.with_name(p.name+'.'+uuid.uuid4().hex+'.tmp')
    text=value if isinstance(value,str) else json.dumps(value,ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False)+'\n'
    with tmp.open('w',encoding='utf-8',newline='\n') as h:h.write(text);h.flush();os.fsync(h.fileno())
    for k in range(7):
        try:
            if immutable:os.rename(tmp,p)
            else:os.replace(tmp,p)
            return
        except PermissionError:
            if k==6:raise
            time.sleep(.02*2**k)
def table(rows):
    cols=list(rows[0]) if rows else []
    if not cols:return '无数据。'
    def cell(x):
        if isinstance(x,float):return f'{x:.6f}'
        return str(x).replace('|','\\|').replace('\n',' ')
    return '\n'.join(['| '+' | '.join(cols)+' |','| '+' | '.join(['---']*len(cols))+' |']+
        ['| '+' | '.join(cell(r.get(c,'')) for c in cols)+' |' for r in rows])
def guard(base):
    require(base+time.perf_counter()-START<3480.,'One-hour PSD1 pilot reserve reached during closeout')
def main():
    completion_path=OUT/'pilot-completion.json';old_completion=load(completion_path)
    active=load(OUT/'active-session.json');ledger=load(OUT/'cost-ledger.json')
    base=ledger['activity_seconds'];guard(base)
    require(active['status']=='complete' and old_completion['passed'] and not old_completion['full_experiment_started'],
        'Completed P0/P1 worker only; full remains unauthorized')
    require(base==active['activity_seconds']==old_completion['activity_seconds'], 'Original closed accounting identity')
    old_receipt_path=ROOT/old_completion['report_receipt'];old_receipt=load(old_receipt_path)
    require(sha(old_receipt_path)==old_completion['report_receipt_sha256'],'Original report receipt unchanged')
    old_doc=ROOT/old_receipt['report'];require(sha(old_doc)==old_receipt['report_sha256'],'Original report unchanged')
    changes=[]
    for p,expected in old_receipt['aggregate_inputs'].items():
        actual=sha(ROOT/p)
        if actual!=expected:changes.append(dict(path=p,report_stage_sha256=expected,final_sha256=actual))
    require(len(changes)==1 and changes[0]['path']==rel(OUT/'engineering/GPU-latest.json'),
        'Only the already-identified mutable GPU index may differ')
    science=load(OUT/'engineering/complete.json')
    for p,expected in science['files'].items():require(sha(ROOT/p)==expected,'Immutable engineering member changed '+p)
    cfg=load(OUT/'manifests/contract.json');cfgseal=load(OUT/'manifests/seal.json')
    require(sha(OUT/'manifests/contract.json')==cfgseal['sha256'],'Scientific contract seal')
    require(cfg['frequency_seeds']==[2026102701,2026102702,2026102703] and cfg['kappas']==[.25,1.,4.]
        and not cfg['full_authorized'] and not cfg['H_reads_allowed'] and not cfg['target_U_training_allowed'],
        'Unchanged authorized scientific policy and permissions')
    endpoints=load(OUT/'engineering/pilot-endpoints.json')['endpoints'];models=[]
    require(len(endpoints)==246 and sum(not e['reused'] for e in endpoints)==204,'Complete 246 pilot endpoints')
    for e in endpoints:
        if e['reused']:
            certificate=load(ROOT/e['reuse_certificate']);require(certificate['passed'],'Reuse certificate')
        else:
            p=ROOT/e['metadata_path'];require(sha(p)==e['metadata_sha256'],'Formal endpoint metadata SHA')
            m=load(p);log=m['optimizer'];models.append(log)
            require(log['accepted'] and log['max_gradient']<=1e-5 and log['objective_replay_error']<1e-10
                and log['gradient_replay_error']<1e-10,'Formal numerical acceptance unchanged')
    candidate_count=0
    for role_id in cfg['pilot_role_ids']:
        marker=load(OUT/'selection'/role_id/'models-complete.json')
        for e in marker['registry']:
            m=load((ROOT/e['path']).with_suffix('.json'));log=m['optimizer'];candidate_count+=1
            require(m['sha256']==e['sha256'] and log['accepted'] and log['max_gradient']<=1e-5
                and log['objective_replay_error']<1e-10 and log['gradient_replay_error']<1e-10,'Source candidate numerical metadata')
    require(candidate_count==216,'Complete 216 source candidates')
    summary=load(OUT/'engineering/summary.json');gpu=load(OUT/'engineering/GPU-latest.json')
    sampling=ROOT/gpu['path'];require(sha(sampling)==gpu['sha256'],'Immutable final GPU sample')
    throughput=load(OUT/'engineering/throughput.json')
    runtime=load(OUT/'verification/runtime-smoke.json')
    sourceaudit=load(OUT/'verification/source-selection-metadata-audit.json')
    require(runtime.get('passed') is True and sourceaudit.get('passed') is True,'Independent runtime/source audit completion')
    source_manifest=load(ROOT/old_completion['source_manifest'])
    require(sha(ROOT/old_completion['source_manifest'])==old_completion['source_manifest_sha256'],'Frozen executing source')
    for path,digest in source_manifest['snapshot_files'].items():require(sha(ROOT/path)==digest,'Executed snapshot unchanged')
    # Preserve both actual timing and the already-frozen conservative maximum rule.
    recommended=max(28800.,math.ceil((summary['full_conservative_seconds']/.8)/900.)*900.)
    original=old_doc.read_text(encoding='utf-8')
    gpu_table=table([dict(item=k,value=v) for k,v in gpu.items()])
    new_section='## 6. CUDA利用率与吞吐\n\n'+gpu_table+'\n\n'+table(throughput['modes'])+'\n\n'+(
        '最终整轮平均利用率36.39%、峰值79%。整卡memory.used峰值5264 MiB包含其它进程；'
        '本进程Torch allocated峰值1179.618 MiB、reserved峰值3422 MiB。'
        '4路吞吐相对串行提高约13.30%，全部12次重放通过；此收益不是完整轮加速承诺，保守预算仍按串行最慢类计算。\n\n')
    revised=re.sub(r'## 6\. CUDA利用率与吞吐.*?(?=## 7\.)',new_section,original,flags=re.S)
    require(revised!=original,'Final GPU section replacement')
    revised=revised.replace('# PSD1 P0/P1工程、CUDA与预算报告','# PSD1 P0/P1最终工程、CUDA与预算报告',1)
    revised+='\n## 11. 独立读回与报告索引收尾\n\n'
    revised+=(
        '全部420个新增科学拟合、42个历史LR复用和246正式端点的元数据验收通过；未重新训练。'
        'runtime smoke覆盖启动、异常收尾、预算guard/admission、关闭读回及三项负能力；'
        '源选择元数据审阅确认216候选、5184预测、12次post及12次label query读取的屏障、字段和顺序。'
        '这些审阅不重新读取模型或Parquet数值，也不独立重算源内CE。\n\n'
        '原报告生成后，监测器正常写入最终GPU-latest索引，故原receipt这一项可变指针哈希过期。'
        '原报告、receipt、完成记录和原不可变预算快照均保留，不重建旧索引。本最终报告绑定最终不可变GPU采样文件。'
        '后续report.py只修复该索引封存接口；模型、损失、生成器、权限、κ/seed、数值门及已接受端点未改变。\n\n')
    revised+=table([dict(item='已完成科学拟合',value=420),dict(item='新增训练',value=0),
        dict(item='原worker累计秒',value=base),dict(item='完整轮保守累计预计小时',value=summary['full_conservative_seconds']/3600),
        dict(item='建议累计硬上限小时',value=recommended/3600),dict(item='配套预计门小时',value=.8*recommended/3600)])+'\n\n'
    revised+='当前先导已完成，完整实验未启动。最终累计活动与本次有限收尾开销见`pilot-final-completion.json`；本次仍在独立1小时累计先导上限内。\n'
    final_doc=DOC/'P0-P1-final-engineering-CUDA-timing-budget-report.md';write(final_doc,revised)
    audit_path=OUT/'verification/report-index-closeout.json'
    write(audit_path,dict(passed=True,known_mutable_pointer_mismatch=changes,
        old_receipt_preserved=True,old_report_preserved=True,old_completion_preserved=True,
        scientific_endpoints=246,new_scientific_fits=420,new_training=0,metadata_json_count=len(INPUTS),
        numerical_metadata_passed=True,raw_numeric_reads=0,model_tensor_reads=0,
        old_recorded_activity_seconds=base,source_file=rel(Path(__file__)),source_sha256=sha(Path(__file__)),
        source_inputs=INPUTS,final_GPU_sample=dict(path=rel(sampling),sha256=gpu['sha256']),
        limitation='Metadata and immutable derived-byte verification; not an OS-level trace or a fresh numerical/model replay.'))
    final_receipt=OUT/'reports/pilot-final-report.json'
    write(final_receipt,dict(passed=True,engineering_passed=True,report=rel(final_doc),report_sha256=sha(final_doc),
        aggregate_inputs={rel(p):sha(p) for p in [OUT/'engineering/complete.json',OUT/'engineering/summary.json',
            sampling,OUT/'verification/runtime-smoke.json',OUT/'verification/source-selection-metadata-audit.json',
            audit_path,old_receipt_path,completion_path]},
        full_authorization_required=True,full_experiment_started=False,actual_H_reads=0,target_U_training_numeric_reads=0,
        full_conservative_seconds=summary['full_conservative_seconds'],recommended_budget_seconds=recommended,
        original_mutable_GPU_reference_preserved=True))
    guard(base)
    elapsed=time.perf_counter()-START;total=base+elapsed
    ledger['stages'].append(dict(stage='PSD1_final_report_index_closeout',seconds=elapsed,status='complete',unix=time.time()))
    ledger['activity_seconds']=total
    write(OUT/'cost-ledger.json',ledger,immutable=False)
    budget=OUT/'budget-snapshots'/('final-report-'+str(time.time_ns())+'.json')
    write(budget,dict(passed=True,status='complete',activity_seconds=total,stages=ledger['stages'],
        prior_snapshot=old_completion['budget_snapshot'],prior_snapshot_sha256=old_completion['budget_snapshot_sha256']))
    active.update(activity_seconds=total,last_unix=time.time(),phase='P1_final_report_index_closeout')
    write(OUT/'active-session.json',active,immutable=False)
    final=dict(old_completion)
    final.update(activity_seconds=total,budget_snapshot=rel(budget),budget_snapshot_sha256=sha(budget),
        report=rel(final_doc),report_receipt=rel(final_receipt),report_receipt_sha256=sha(final_receipt),
        original_completion=rel(completion_path),original_completion_sha256=sha(completion_path),
        report_index_closeout_seconds=elapsed,report_index_closeout=rel(audit_path),
        recommended_budget_seconds=recommended,conservative_gate_seconds=.8*recommended,
        full_conservative_seconds=summary['full_conservative_seconds']+elapsed,
        new_training_in_report_closeout=0)
    write(OUT/'pilot-final-completion.json',final)
    write(OUT/'progress.json',dict(stage='pilot_complete_waiting_full_confirmation',passed=True,
        activity_seconds=total,full_experiment_started=False,final_completion='pilot-final-completion.json'),immutable=False)
    print(json.dumps(dict(passed=True,report=rel(final_doc),final_completion='pilot-final-completion.json',
        activity_seconds=total,closeout_seconds=elapsed,full_conservative_hours=final['full_conservative_seconds']/3600,
        recommended_hard_hours=recommended/3600,recommended_gate_hours=.8*recommended/3600,new_training=0)))

if __name__=='__main__':main()
