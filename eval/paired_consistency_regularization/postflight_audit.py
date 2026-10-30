"""Supplementary final-endpoint original-objective replay, never a model fit.

This additive auditor is not part of the already sealed driver source.  Its
separate manifest authenticates both its own snapshot and the frozen contract.
"""
from common import *
import argparse
import shutil

AUDIT_STAGE='P5_original_objective_replay'
AUDIT_DIR=OUT/'postflight-original-objective'


def wait_for_completion(max_wait=None):
    """Wait without starting an activity stage or touching the active ledger."""
    cfg=read(OUT/'budget-policy.json')
    already=read(OUT/'cost-ledger.json')['activity_seconds']
    allowed=max(0.,min(14400.,float(cfg['hard_seconds'])-float(already)))
    if max_wait is not None:
        allowed=min(allowed,float(max_wait))
    require(allowed>0,'No bounded waiting window remains')
    start=time.perf_counter()
    last_message=-60.
    producer_pid=None
    def failure_records():
        return {str(p) for directory in ['stops','failures']
                for p in (OUT/directory).glob('*.json')}
    old_failures=failure_records()
    while True:
        progress_path=OUT/'progress.json'
        state=read(progress_path) if progress_path.exists() else {}
        if state.get('pid') and state.get('stage')!=AUDIT_STAGE+'_running':
            producer_pid=int(state['pid'])
        complete=(OUT/'completion.json').exists()
        if complete:
            require(read(OUT/'completion.json')['passed'] is True,'Original completion did not pass')
            return dict(wait_seconds=time.perf_counter()-start,waiting_activity_seconds=0.,
                        original_producer_pid=producer_pid,
                        completion_observed=True,process_visibility_not_used=True)
        stopped=('stopped' in str(state.get('stage','')).lower() or
                 bool(failure_records()-old_failures))
        require(not stopped,'Original driver has an explicit stop/failure; postflight replay not started')
        elapsed=time.perf_counter()-start
        require(elapsed<allowed,'Bounded postflight waiting window expired')
        if elapsed-last_message>=60:
            print('postflight_wait',dict(seconds=elapsed,producer_pid=producer_pid,
                  completion_present=complete,process_visibility_not_used=True),flush=True)
            last_message=elapsed
        time.sleep(min(5.,max(.05,allowed-elapsed)))


def _immutable_json(path,value):
    if path.exists():
        require(read(path)==value,'Existing supplementary receipt changed: '+rel(path))
    else:
        write(path,value)


def _manifest(original_completion):
    own=Path(__file__).absolute()
    own_hash=sha(own)
    frozen=OUT/'manifests/contract.json'
    seal=OUT/'manifests/seal.json'
    require(sha(frozen)==read(seal)['sha256'],'Frozen original contract seal')
    # Independently reread hashes; do not rely on common.checked's stat cache.
    for path,digest in contract()['source_sha256'].items():
        require(sha(ROOT/path)==digest,'Core source changed before postflight replay: '+path)
    for name in ['models/complete.json','verification.json','reports/complete.json']:
        require((OUT/name).exists(),'Original completed artifact missing: '+name)
    verification=read(OUT/'verification.json')
    reports=read(OUT/'reports/complete.json')
    require(verification['passed'] is True and reports['passed'] is True,
            'Original independent verification/report did not pass')
    report_path=ROOT/reports['report']
    require(sha(report_path)==reports['report_sha256'],'Original report seal')
    snapshot=AUDIT_DIR/'source/postflight_audit.py'
    if snapshot.exists():
        require(sha(snapshot)==own_hash,'Supplementary source snapshot changed')
    else:
        shutil.copyfile(own,writable(snapshot))
    require(sha(snapshot)==own_hash,'Supplementary source snapshot replay')
    result=dict(version='PCGR1-supplementary-original-objective-replay-v1',
                script_path=rel(own),script_sha256=own_hash,
                script_snapshot=rel(snapshot),script_snapshot_sha256=sha(snapshot),
                original_contract_sha256=sha(frozen),original_contract_seal_sha256=sha(seal),
                original_completion_sha256=sha(OUT/'completion.json'),
                original_verification_sha256=sha(OUT/'verification.json'),
                original_model_seal_sha256=sha(OUT/'models/complete.json'),
                original_reports_seal_sha256=sha(OUT/'reports/complete.json'),
                original_report_path=rel(report_path),original_report_sha256=sha(report_path),
                expected_roles=60,expected_arms=7,expected_endpoints=420,
                original_activity_seconds=float(original_completion['activity_seconds']),
                independent_original_coordinate_replay=True,no_new_training=True,
                H_numeric_reads_allowed=False,H_pre_reads_allowed=False,
                target_U_training_numeric_reads_allowed=False,
                dependency_model_loss_data_permission_and_gate_changes=False)
    _immutable_json(AUDIT_DIR/'audit-manifest.json',result)
    return result


def _report(rows,summary,manifest):
    lines=['# PCGR1：最终420端点原坐标目标独立补充核验','',
           '本审计在原完整实验完成后单独执行，仅重建允许的source-post与目标C-post训练材料，读取既有C几何和冻结模型。'
           '没有重新拟合分类器、修改参数、读取H数值或目标U训练数值；原报告、原verification及completion均保持不变。','',
           '## 1. 核验范围与方法','',
           '- 60角色×7方法，共420个最终逻辑端点；不是420个新训练模型。',
           '- 各角色重建外层640行原三槽训练材料、风险质量、尺度与CORAL，并核对模型mu/scale。',
           '- 非零方法使用本方法对应的已封存矩阵及已选择lambda2，完整重放加权CE、原W上的L2和几何二次项。',
           '- 同时独立核对矩阵迹式、因子范数式和自动微分梯度；bias不添加正则。',
           '- S、选零及零矩阵别名按其同一目标核验，不为别名制造新拟合。',
           '- 原坐标最大梯度仍为≤1e−5；目标及梯度独立重放误差仍为<1e−10；与来源optimizer目标差<1e−10。','',
           '## 2. 全部核验结果','',
           '| 方法 | 端点数 | 历史S别名 | 非零模型 | 最大原梯度 | 最大目标重放误差 | 最大来源目标差 | 最大来源梯度值差 |',
           '| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |']
    frame=pd.DataFrame(rows)
    for arm in ARMS:
        part=frame[frame.arm==arm]
        lines.append('| '+arm+' | '+str(len(part))+' | '+str(int(part.alias.sum()))+' | '+
                     str(int((~part.alias).sum()))+' | '+
                     ' | '.join(f'{float(part[k].max()):.6g}' for k in
                                ['max_gradient','objective_replay_error','source_objective_error','source_gradient_value_error'])+' |')
    lines+=['','完整逐端点值保存在`endpoints.parquet`，包含角色、部署、遮蔽、所选系数、源模型哈希、材料指纹、几何指纹、'
            '完整目标、几何惩罚、原梯度、来源日志和两条独立重放误差。','',
            '## 3. 总体数值与来源封存','',
            '```json',json.dumps(summary,ensure_ascii=False,indent=2),'```','',
            '补充脚本及其独立源码快照、现合同、原模型封存、原verification、原报告与原completion的哈希绑定在`audit-manifest.json`。',
            '本补充核验只确认最终端点确实满足其登记的完整训练目标及原数值门，不重新评分业务结果，也不修改统计家族或既有结论。','',
            '## 4. 活动预算与读取边界','',
            '等待原驱动完成的时间不计作计算活动；本核验以独立`P5_original_objective_replay`阶段计入原累计活动台账。'
            '读取日志在本阶段退出时独立封存，最终累计时间与日志引用见`completion-with-original-replay.json`。','',
            '- 仅允许source-post/C-post、冻结C矩阵、模型、元数据及既有报告文件哈希。',
            '- 不读取任何H特征、H标签或H-pre；不读取目标U训练数值。',
            '- 没有进行优化器更新、选参、warm-start或模型权重写回。','']
    return '\n'.join(lines)


def run(wait=False,max_wait=None):
    wait_receipt=wait_for_completion(max_wait) if wait else dict(wait_seconds=0.,waiting_activity_seconds=0.)
    original=read(OUT/'completion.json')
    require(original['passed'] is True,'Original full experiment must complete first')
    original_completion_hash=sha(OUT/'completion.json')
    receipt_path=AUDIT_DIR/'complete.json'
    stage_path=OUT/'stages'/(AUDIT_STAGE+'.json')
    require(not receipt_path.exists() and not stage_path.exists(),
            'Completed supplementary audit is immutable; read its sealed receipt')
    import materials
    import geometry
    import numeric
    from reuse import load_endpoint,role_t,geom_fingerprint
    rows=[]
    with stage(AUDIT_STAGE):
        manifest=_manifest(original)
        model_seal=read(OUT/'models/complete.json')
        require(model_seal['passed'] is True and model_seal['endpoints']==420,'420 original endpoint seal')
        roles=contract()['roles']
        require(len(roles)==60 and len(ARMS)==7,'Frozen complete audit scope')
        for index,r in enumerate(roles):
            guard()
            s=materials.load(r,'outer')
            gs=geometry.load(r,'outer',s)
            for arm in ARMS:
                guard()
                endpoint_path=OUT/'models/endpoints'/r['id']/(arm+'.json')
                require(rel(endpoint_path) in model_seal['files'],'Endpoint absent from original global seal')
                require(sha(endpoint_path)==model_seal['files'][rel(endpoint_path)],'Endpoint metadata global hash')
                endpoint=read(endpoint_path)
                source=ROOT/endpoint['source_model_path']
                source_metadata=source.with_suffix('.json')
                require(rel(source) in model_seal['files'] and rel(source_metadata) in model_seal['files'],
                        'Source optimizer/model absent from original global seal')
                require(sha(source)==model_seal['files'][rel(source)] and
                        sha(source_metadata)==model_seal['files'][rel(source_metadata)],
                        'Source model/optimizer hash mismatch')
                optimizer=read(source_metadata)['optimizer']
                require(optimizer['accepted'] is True,'Unaccepted original optimizer endpoint')
                m=load_endpoint(r,arm)
                require(torch.equal(m['mu'],s['mu']) and torch.equal(m['scale'],s['scale']),
                        'Final model does not use its original material coordinates')
                require(endpoint['materials_fingerprint']==s['fingerprint'],'Final model material fingerprint')
                selected=float(endpoint['lambda2'])
                geo=None if arm=='S' else gs[arm]
                matrix=None if geo is None else {'matrix':geo['matrix'],'factor':geo['factor']}
                theta=torch.cat([m['weight'],m['bias'][:,None]],1)
                _,_,audit=numeric.audit(theta,s['x'],s['y'],s['mass'],role_t(r),matrix=matrix,lambda2=selected)
                source_error=abs(float(audit['objective'])-float(optimizer['objective']))
                gradient_value_error=abs(float(audit['max_gradient'])-float(optimizer['max_gradient']))
                require(audit['max_gradient']<=1e-5 and float(optimizer['max_gradient'])<=1e-5,
                        'Final original-coordinate stationary gate')
                require(source_error<1e-10,'Final same-material/source-objective replay')
                require(audit['objective_replay_error']<1e-10 and audit['gradient_replay_error']<1e-10,
                        'Final independent objective/gradient replay')
                alias=endpoint['kind']=='historical-S-alias'
                zero_geometry=geo is not None and bool((geo['matrix']==0).all())
                require(not alias or arm=='S' or selected==0. or zero_geometry,
                        'Historical alias lacks same-objective justification')
                rows.append(dict(role_id=r['id'],target=r['target'],outer=int(r['outer']),group=r['group'],
                    arm=arm,selected_lambda2=selected,effective_lambda2=0. if zero_geometry else selected,
                    t=role_t(r),alias=alias,alias_reason=endpoint['reason'],zero_geometry=zero_geometry,
                    source_model_path=rel(source),source_model_sha256=sha(source),
                    source_metadata_sha256=sha(source_metadata),materials_fingerprint=s['fingerprint'],
                    geometry_fingerprint=None if geo is None else geom_fingerprint(geo),
                    source_objective=float(optimizer['objective']),source_max_gradient=float(optimizer['max_gradient']),
                    source_objective_error=source_error,source_gradient_value_error=gradient_value_error,
                    training_rows=len(s['x']),passed=True,**audit))
            materials.clear()
            if (index+1)%4==0:
                progress(AUDIT_STAGE+'_roles',roles=index+1,total=60,endpoints=len(rows))
        require(len(rows)==420 and len({(x['role_id'],x['arm']) for x in rows})==420,
                'Complete 420-endpoint original objective audit')
        frame=pd.DataFrame(rows)
        require(frame.groupby('arm').size().eq(60).all(),'Seven-arm full coverage')
        save(frame,AUDIT_DIR/'endpoints.parquet')
        summary=dict(passed=True,roles=60,arms=7,endpoints=420,
                     historical_aliases=int(frame.alias.sum()),positive_fits_replayed=int((~frame.alias).sum()),
                     maximum_original_gradient=float(frame.max_gradient.max()),
                     maximum_objective_replay_error=float(frame.objective_replay_error.max()),
                     maximum_gradient_replay_error=float(frame.gradient_replay_error.max()),
                     maximum_source_objective_error=float(frame.source_objective_error.max()),
                     maximum_source_gradient_value_error=float(frame.source_gradient_value_error.max()),
                     new_optimizer_fits=0,H_numeric_reads=0,H_pre_reads=0,target_U_training_numeric_reads=0,
                     original_results_unchanged=True,wait=wait_receipt)
        report_path=DOC/'original-objective-postflight-report.md'
        textfile(report_path,_report(rows,summary,manifest))
        files={rel(p):sha(p) for p in [AUDIT_DIR/'endpoints.parquet',AUDIT_DIR/'audit-manifest.json',report_path]}
        write(receipt_path,dict(**summary,files=files,script_sha256=manifest['script_sha256'],
                               original_contract_sha256=manifest['original_contract_sha256']))
        require(sha(OUT/'completion.json')==original_completion_hash,'Original completion changed during additive audit')
    ledger=read(OUT/'cost-ledger.json')
    phase=ledger['stages'][-1]
    require(phase['stage']==AUDIT_STAGE and phase['status']=='complete','Independent audit stage closeout')
    augmented=dict(passed=True,original_completion_path=rel(OUT/'completion.json'),
                   original_completion_sha256=original_completion_hash,
                   original_results_unchanged=True,original_objective_replay=rel(receipt_path),
                   original_objective_replay_sha256=sha(receipt_path),
                   supplementary_report=rel(DOC/'original-objective-postflight-report.md'),
                   supplementary_report_sha256=sha(DOC/'original-objective-postflight-report.md'),
                   audit_stage_path=rel(stage_path),audit_stage_sha256=sha(stage_path),
                   audit_activity_seconds=phase['seconds'],audit_access_log=phase['access_log'],
                   audit_access_log_sha256=phase['access_sha256'],
                   cumulative_activity_seconds=ledger['activity_seconds'],
                   hard_budget_seconds=read(OUT/'budget-policy.json')['hard_seconds'],
                   no_new_training=True,H_numeric_reads=0,H_pre_reads=0,target_U_training_numeric_reads=0)
    write(OUT/'completion-with-original-replay.json',augmented)
    print('postflight_original_objective_complete',json.dumps(augmented,ensure_ascii=False),flush=True)
    return augmented


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--wait',action='store_true')
    parser.add_argument('--wait-seconds',type=float)
    args=parser.parse_args()
    try:
        run(args.wait,args.wait_seconds)
    except BaseException as exc:
        # Additive failure record only; never replace the original stop/result.
        write(AUDIT_DIR/'stops'/f'process-{time.time_ns()}.json',
              dict(error=str(exc),type=type(exc).__name__,no_new_training=True,
                   original_outputs_preserved=True,activity_seconds=activity()))
        raise
