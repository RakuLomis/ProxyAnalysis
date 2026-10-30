"""Append-only minimal PAD1 final binding: ten existing JSONs; no other payloads."""
from pathlib import Path
import datetime, hashlib, json, os, time, uuid

ROOT = Path(r'F:\Program\VSCode\MyGit\ProxyAnalysis')
OUT = ROOT/'outputs/parent-assignment-alignment-20261026/run-01'
FULL = OUT/'full'
SCRIPT = ROOT/'eval/parent_assignment_alignment_review/integrity_closeout.py'
DEST = FULL/'review/final-integrity.json'
NOTE = ROOT/'docs/parent-assignment-alignment/final-integrity-note.md'

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()

def write_new(p, text):
    if os.name != 'nt' or p.exists(): raise RuntimeError('Append-only destination: '+str(p))
    p.parent.mkdir(parents=True, exist_ok=True)
    temporary = p.with_name(p.name+'.'+uuid.uuid4().hex+'.tmp')
    with temporary.open('x', encoding='utf-8', newline='\n') as f:
        f.write(text); f.flush(); os.fsync(f.fileno())
    os.rename(temporary, p)

def main():
    tick = time.perf_counter()
    if DEST.exists() or NOTE.exists(): raise RuntimeError('Final review already exists')
    names = ['models','probes','diagnostics','predictions','scoring-input','statistics']
    paths = dict(completion=FULL/'completion.json', receipt=FULL/'reports/complete.json',
                 ledger=OUT/'cost-ledger.json', active=FULL/'active-session.json')
    paths.update({n:FULL/(n+'-complete.json') for n in names})
    hashes = {n:sha(p) for n,p in paths.items()}
    data = {n:json.loads(p.read_text(encoding='utf-8-sig')) for n,p in paths.items()}
    co, rp, ledger, active = [data[n] for n in ['completion','receipt','ledger','active']]
    checks = []
    def check(ok, label): checks.append(dict(check=label, matched=bool(ok)))
    check(hashes['receipt']==co['report_receipt_sha256'], 'completion/report receipt SHA')
    check(ROOT/co['report_receipt']==paths['receipt'], 'report receipt actual path')
    check(co['passed'] and rp['full_experiment_complete'] and rp['classification_complete']
          and rp.get('issues',[])==[], 'recorded full completion')
    counts = dict(models=dict(roles=60,arms=43,trained_classifiers=2160,reused=420,endpoints=2580),
                  probes=dict(roles=60,scopes=240,probes=240,new_fits=0),
                  diagnostics=dict(roles=60,scopes=480,content=240,business=240,
                                   parent_cost_rows=230400,task_cost_rows=46080),
                  predictions=dict(roles=60,arms=43,endpoints=2580,rows=61920,
                                   new_rows=51840,historical_rows=10080,H_labels_read=False),
                  **{'scoring-input':dict(roles=60,arms=43,endpoints=2580,rows=61920),
                     'statistics':dict(roles=60,arms=43,endpoints=2580,rows=61920)})
    for n in names:
        d = data[n]
        check(d['passed'] and all(d.get(k)==v for k,v in counts[n].items()),n+' scope/counts')
        check(rp['aggregate_inputs'][paths[n].relative_to(ROOT).as_posix()]==hashes[n],
              n+' original report aggregate SHA')
        if 'contract_sha256' in d:
            check(d['contract_sha256']==co['full_contract_sha256'],n+' recorded contract identity')
    for n,field,target in [('predictions','models_complete_sha256','models'),
                           ('scoring-input','predictions_complete_sha256','predictions'),
                           ('statistics','scoring_input_sha256','scoring-input')]:
        check(data[n][field]==hashes[target],n+' barrier SHA')
    total = sum(v['seconds'] for v in ledger['stages'])
    check(total==ledger['activity_seconds']==co['activity_seconds']==active['activity_seconds'],
          'final ledger/component sum/completion/closed session identity')
    check(active['status']=='complete' and active['hard_seconds']==17100.
          and active['gate_seconds']==13680.,'closed status and approved budget')
    check(active['source_manifest']==co['source_manifest']
          and active['source_sha256']==co['source_manifest_sha256'],'recorded source identity')
    check(any(v['status']=='stopped' and v.get('phase')=='P0_registration'
              for v in ledger['stages']),'original P0 stop retained')
    old = rp['aggregate_inputs'][paths['ledger'].relative_to(ROOT).as_posix()]
    stale = old!=hashes['ledger']
    check(stale,'known stale mutable ledger reference openly retained')
    for n,p in paths.items(): check(sha(p)==hashes[n],n+' unchanged during review')
    issues = [v['check'] for v in checks if not v['matched']]
    snapshot, final = rp['activity_seconds_at_report'],ledger['activity_seconds']
    difference = final-snapshot
    previous = dict(evidence='Preceding independent read-only audit in this chat, not rerun now.',
        report_outputs=8,report_aggregate_references=4834,matching_report_aggregate_references=4833,
        known_mismatch='mutable cost-ledger.json',direct_scientific_JSON_hash_references=4445,
        statistics_members=20,new_model_metadata=2160,reused_endpoints=420,unique_endpoints=2580,
        diagnostics=480,probes=240,MARG_derivative_receipts=180,full_phases=540,access_records=5461,
        H_post_records=60,H_label_records=60,forbidden_H_pre_target_U_records=0,
        max_saved_original_gradient=9.999633006339576e-06,
        max_recorded_statistics_error=6.661338147750939e-16,
        max_recorded_interval_error=2.498001805406602e-16,
        unchanged_full_sources=28,unchanged_full_snapshots=28,unchanged_pilot_sources=19)
    result = dict(review='PAD1-minimal-append-only-final-integrity-v1',audit_completed=True,
        integrity_status='qualified_stale_mutable_ledger_reference' if not issues else 'unexpected_issue',
        minimal_current_binding_checks_passed=not issues,all_historical_report_input_hashes_match=False,
        unexpected_issues=issues,current_recheck=dict(existing_JSON_files_read=10,checks=checks,
            files={str(paths[n]):hashes[n] for n in paths}),prior_independent_audit=previous,
        known_exception=dict(path=str(paths['ledger']),original_receipt=str(paths['receipt']),
            original_report_recorded_ledger_sha256=old,final_ledger_sha256=hashes['ledger'],
            original_receipt_preserved=True,stale_reference_preserved=stale,
            explanation='Worker checkpointing and closeout continued after report generation. '
                        'The original receipt retains an older mutable-ledger digest. '
                        'No old ledger is reconstructed, no old receipt is replaced, and this is not a full-chain pass.'),
        report_activity_snapshot_seconds=snapshot,final_activity_seconds=final,
        final_ledger_component_sum_seconds=total,activity_after_report_snapshot_seconds=difference,
        scientific_top_level_counts=counts,source_file=str(SCRIPT),source_sha256=sha(SCRIPT),
        output_file=str(DEST),note_file=str(NOTE),
        reviewed_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        review_seconds_before_new_artifact_writes=time.perf_counter()-tick,
        earlier_review_attempt='An earlier post-completion review attempt was manually interrupted to avoid '
            'redundant historical traversal. It wrote no final record and changed no old experimental artifact. '
            'It is not an experiment stop and is not inserted into the experiment ledger.',
        limitations=['Only ten existing JSON files are reread now; no endpoint, source or access-log traversal.',
            'Detailed report/statistics/numerical/permission findings are attributed to the preceding audit.',
            'No tensors, original H/pre/U or Parquet are opened. No fits, tests or fresh numerical replays.',
            'No old receipts, results, completion, ledger or frozen source are changed.',
            'Review time is separate; the closed experiment ledger is not modified or rebuilt.'],
        tensor_reads=0,raw_H_pre_U_reads=0,Parquet_reads=0,new_fits=0,tests_run=0,
        old_artifacts_modified=False,old_ledger_rebuilt=False,experiment_ledger_modified=False)
    note = ('# PAD1 最终完整性补充说明\n\n'
        '本说明和JSON为追加记录，旧receipt、模型、结果、completion、台账及冻结源码均未修改。\n\n'
        '**旧报告有一项可变输入哈希过期：cost-ledger.json；不能将这一处过期称为全链通过。**'
        '报告后worker继续检查点与收尾。追加JSON同时保留旧receipt记录的SHA与最终实际SHA，'
        '不重建旧台账、不替换旧receipt。\n\n'
        f'报告活动快照为{snapshot!r}秒；最终台账、分项和、completion和关闭状态一致为{final!r}秒，'
        f'差值{difference!r}秒是已记录的后续活动，不是本次补造的历史。\n\n'
        '**本次最小重核范围：**completion、原report receipt、最终ledger、关闭active session以及'
        f'六个科学顶层seal，共10个已有JSON；额外绑定异常{len(issues)}项。逐项SHA及检查见追加JSON。\n\n'
        '**先前独立审计已核范围：**8个报告输出、4834个aggregate引用（4833匹配，唯一台账引用过期）、'
        '4445个科学JSON哈希引用、20个统计成员、2160新LR元数据、420复用和2580唯一端点、'
        '480诊断、240probe、180份MARG重放记录。540阶段5461条访问记录中，H-post及标签各60条，'
        '权限/屏障正确，无H-pre或目标U训练读取记录；28份完整源码和快照、19份先导源码保持SHA。'
        '上述详细审计没有在本次最小脚本中重跑。\n\n'
        '首轮复盘尝试因冗余历史遍历人工中止，旧实验资产未变；它不是实验停止，不写入旧实验台账。'
        '原P0停止及先前审计限制继续保留。本次不加载张量、不读原始H/pre/U、不训练、不运行测试，'
        '不修改已关闭实验计账。\n\n'
        f'- [追加核验JSON]({DEST.as_posix()})\n'
        f'- [标准库核验脚本]({SCRIPT.as_posix()})\n')
    write_new(NOTE,note)
    result['note_sha256']=sha(NOTE)
    write_new(DEST,json.dumps(result,ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False)+'\n')
    print(json.dumps(dict(output=str(DEST),note=str(NOTE),source=str(SCRIPT),
        output_sha256=sha(DEST),note_sha256=result['note_sha256'],existing_JSON_files_read=10,
        individual_checks=len(checks),unexpected_issues=len(issues),known_stale_references=int(stale),
        final_activity_seconds=final,report_snapshot_seconds=snapshot,difference_seconds=difference),
        ensure_ascii=False))
    return 0 if not issues else 2

if __name__=='__main__': raise SystemExit(main())

