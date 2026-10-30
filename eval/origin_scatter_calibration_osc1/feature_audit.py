"""Final registered training-summary range checks; no training/query inputs."""
from __future__ import annotations
import os
import time
ORIGIN=time.perf_counter()
os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG',':4096:8')
os.environ.setdefault('OMP_NUM_THREADS','1')
import common
from common import *


def main():
    ns=OUT/'post-pilot-feature-audit'
    clock=Clock(ORIGIN,ns);clock.base=max(clock.base,read(OUT/'budget/ledger.json')['activity_seconds'])
    common.initialize(clock)
    import torch
    import pandas as pd
    cfg=read(OUT/'contract.json');common.initialize(clock,cfg)
    log=AccessLog(ns);common.set_log(log)
    error=None;status='stopped_feature_audit'
    try:
        with clock.phase('P2_summary_feature_range_audit'):
            before=sealed(OUT/'complete.json')
            selection=read(OUT/'engineering/pilot-selection-recovery.json')
            rows=[];offsets=[0,9,18,27,36,46,56,66,76,86,96]
            tol=1e-10
            for tid in selection['pilot_source_ids']:
                clock.guard();entry=cfg['entries'][tid]['bundle']
                bundle=load_tensor(ROOT/entry['path'],entry['sha256'],'OSC1 allowed original training bundle for range contrast')
                marker=OUT/'materials'/tid/'complete.json';receipt=sealed(marker)
                path=OUT/'materials'/tid/'training-materials.pt'
                checked(path,receipt['files'][rel(path)],'OSC1 own material direct receipt')
                changed=torch.load(fs(path),map_location='cuda',weights_only=True)
                audit_read(operation='owned_training_tensor_read',numerical=True,accepted=True,path=rel(path),
                           sha256=receipt['files'][rel(path)],purpose='registered summary range checks; no model fitting')
                task=next(t for t in cfg['source_tasks'] if t['id']==tid)
                for material in ('SRC-RP0','SRC-RG0'):
                    for design in ('O','BW','TC'):
                        data=bundle['datasets'][material] if design=='O' else changed[material+'|'+design]
                        require(torch.equal(data['x'][:48],bundle['datasets'][material]['x'][:48]),'feature audit real C bytes unchanged')
                        raw=data['x'][48:]*bundle['scale']+bundle['mu']
                        h=raw[:,:96];tot=raw[:,96:107];quant=raw[:,107:].reshape(-1,10,6)
                        require(torch.isfinite(raw).all(),'finite reconstructed raw training summary')
                        sums=torch.stack([h[:,offsets[j]:offsets[j+1]].sum(1) for j in range(10)],1)
                        hneg=(h < -tol).any(1);hhigh=(h>1+tol).any(1);hsum=((sums-1).abs()>tol).any(1)
                        qneg=(quant< -tol).flatten(1).any(1)
                        qorder=(quant[:,:,1:]-quant[:,:,:-1]< -tol).flatten(1).any(1)
                        tneg=(tot< -tol).any(1)
                        # Monotone inequalities among log1p directional totals.
                        transport=torch.stack([tot[:,0]+tol<tot[:,2],tot[:,1]+tol<tot[:,3],
                            tot[:,2]+tol<tot[:,6],tot[:,3]+tol<tot[:,7],
                            tot[:,4]+tol<tot[:,6],tot[:,5]+tol<tot[:,7]],1).any(1)
                        bad=hneg|hhigh|hsum|qneg|qorder|tneg|transport
                        rows.append(dict(source_task_id=tid,query_deployment=task['query_deployment'],material=material,design=design,
                            U_rows=len(raw),hist_negative_rows=int(hneg.sum()),hist_over_one_rows=int(hhigh.sum()),
                            hist_sum_violation_rows=int(hsum.sum()),quantile_negative_rows=int(qneg.sum()),
                            quantile_order_violation_rows=int(qorder.sum()),total_log_negative_rows=int(tneg.sum()),
                            directional_total_order_violation_rows=int(transport.sum()),any_summary_range_violation_rows=int(bad.sum()),
                            min_histogram=float(h.min()),max_histogram=float(h.max()),
                            max_histogram_sum_error=float((sums-1).abs().max()),real_C_exact=True,
                            clipping_applied=False,synthetic_TCP_legality_claimed=False))
                del changed,bundle
            table=pd.DataFrame(rows);save_frame(table,ns/'feature-range-cells.parquet')
            count_columns=[c for c in table if c.endswith('_rows')]
            summary=table.groupby(['material','design'])[count_columns].sum().reset_index()
            save_frame(summary,ns/'feature-range-summary.parquet')
            write(ns/'summary.json',dict(passed=True,engineering_finite_and_C_identity=True,source_tasks=12,
                rows=len(table),clipping_applied=False,model_or_material_changed=False,
                physical_summary_range_is_diagnostic_not_protocol_legality=True,
                range_summary=summary.to_dict('records'),actual_H_reads=0,query_reads=0,target_U_training_reads=0))
            from review_pilot import markdown
            original=DOC/'P0-P2-detailed-engineering-and-budget-report-20261029.md'
            report_path=DOC/'P0-P2-final-engineering-and-budget-report-20261029.md'
            source=fs(original).read_text(encoding='utf-8')
            appendix=['','## 11. 训练摘要反标准化后的范围诊断','',
                '此项是计划登记的表示边界检查，仅读取已封存合法训练材料，未重训或重新推理。相同原始坐标下分别检查O、BW、TC；不对生成结果补零、裁剪或重投影。',
                '检查直方图非负／上界／每组和、正支撑分位数非负／顺序、log总量非负，以及方向总量W≥U≥E、P≥E。这里只是可检查的摘要关系，不代表完整TCP或协议会话合法性。','',
                markdown(summary,['material','design','U_rows','hist_negative_rows','hist_sum_violation_rows',
                    'quantile_negative_rows','quantile_order_violation_rows','directional_total_order_violation_rows',
                    'any_summary_range_violation_rows']),'',
                '原O已经经过RR类别位置平移；RR本身使用CORAL适配。因此出现范围问题时，需要同时看O，而不能全部归因于BW／TC。',
                '本轮是训练特征干预，不是必要可行域内的连接级重生成；这些范围诊断不触发静默修正，不改变已登记模型或业务比较。工程有限值、C行精确保持检查均通过。',
                f'最终报告编写前累计活动约{clock.activity():.3f}秒；以P0-P2-acceptance-complete.json的封存累计为准。',
                '完整源内预算建议维持累计硬上限2.5小时／保守预计门2小时，包含本次全部先导和诊断。完整实验等待用户确认。','']
            textfile(report_path,source+'\n'+'\n'.join(appendix))
            status='P0_P1_P2_passed_awaiting_full_confirmation'
    except BaseException as exc:
        import traceback
        error=dict(type=type(exc).__name__,message=str(exc),traceback=traceback.format_exc())
        write(ns/'stops'/(clock.session_id+'.json'),dict(error=error,activity_seconds=clock.activity()))
        progress('feature_audit_stopped',error=error)
    finally:
        log.flush();ledger=clock.finish(status)
        if error is None:
            seal(OUT/'P0-P2-acceptance-complete.json',[OUT/'complete.json',ns/'feature-range-cells.parquet',
                ns/'feature-range-summary.parquet',ns/'summary.json',ns/'access-log.json',ROOT/ledger['snapshot'],
                DOC/'P0-P2-final-engineering-and-budget-report-20261029.md'],
                passed=True,status=status,activity_seconds=ledger['activity_seconds'],full_authorized=False,
                pilot_hard_limit_seconds=3600.,actual_H_reads=0,query_numeric_reads=0,target_U_training_numeric_reads=0)
        write(OUT/'budget/ledger.json',dict(ledger,activity_seconds=clock.activity(),phase=None,
            final_feature_audit=rel(ns),status=status))
        progress('feature_audit_closed',status=status,activity_seconds=clock.activity(),error=error)
    return 0 if error is None else 2


if __name__=='__main__':raise SystemExit(main())
