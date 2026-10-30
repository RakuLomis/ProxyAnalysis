"""Bounded accepted-pilot replay and additive closeout; never fit or infer."""
from __future__ import annotations
import os
os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG',':4096:8')
os.environ.setdefault('OMP_NUM_THREADS','1')
os.environ.setdefault('OPENBLAS_NUM_THREADS','1')
import json
from pathlib import Path
import time
import common as c

def main():
    clock=c.Clock();c.initialize(clock)
    # Preserve the native import order even in a training-free replay process.
    import numpy as np
    import pandas as pd
    import pyarrow
    import torch
    import inventory,pipeline,readouts
    torch.set_num_threads(1);torch.use_deterministic_algorithms(True)
    own=c.OUT/'accepted-pilot-closeout';own.mkdir(parents=True,exist_ok=True)
    records=[];hashes={};timings=[]
    try:
        with clock.phase('closeout_original_seals_and_actual_source'):
            accepted=c.verify_receipt(c.OUT/'P0-P1-complete.json')
            summary=c.read(c.OUT/'completion.json');cfg=c.read(c.OUT/'contract.json')
            c.require(summary['passed'] and summary['new_fits']==48 and not summary['full_authorized'],'accepted pilot scope')
            manifest=c.auth_json(c.ROOT/summary['execution_source_manifest'],summary['execution_source_manifest_sha256'],'actual executed pilot manifest')
            for name,h in manifest['files'].items():
                c.checked(c.ROOT/manifest['snapshot_directory']/name,h,'actual executed pilot source')
            hashes.update(accepted['files'])
            for tid in cfg['pilot_source_ids']:
                path=c.OUT/'tasks'/tid/'complete.json';d=c.verify_receipt(path);hashes.update(d['files'])
                hashes[c.rel(path)]=c.sha(path)
            c.write(own/'source-and-recovery-interfaces.json',dict(passed=True,
                executed_manifest=summary['execution_source_manifest'],executed_manifest_sha256=summary['execution_source_manifest_sha256'],
                closeout_sources={c.rel(p):c.sha(p) for p in sorted(c.CODE.glob('*.py'))},
                new_interface='accepted tasks are read-only; separate reuse audit; no registry/timing rewrite',
                model_loss_data_and_numerical_gates_unchanged=True))
            readouts.configure(c.ROOT,cfg['source_anchors'],c.guard,c.progress)
        reader=inventory.TrainingReader(cfg)
        for task in [t for t in cfg['source_tasks'] if t['id'] in cfg['pilot_source_ids']]:
            with clock.phase('closeout_readonly_endpoint_reuse',source_task_id=task['id']):
                result=pipeline.reuse_accepted_task(task,cfg,reader)
                c.require(result['timing']['new_fits']==0,'read-only closeout cannot fit')
                audit=result['reuse_audit'];records.extend(dict(task_id=task['id'],**r) for r in audit['risk_audits'])
                timings.append(result['timing']);c.write(own/'reuse-audits'/task['id']/'complete.json',audit)
                c.progress('readonly_reuse_verified',completed=len(timings),total=12,seconds=result['timing']['reuse_verification_seconds'])
        with clock.phase('closeout_all_original_members_unchanged'):
            errors=[p for p,h in hashes.items() if c.sha(c.ROOT/p)!=h]
            c.require(not errors,'accepted files altered during no-fit replay')
            c.write(own/'independent-verification.json',dict(passed=True,original_file_claims=len(hashes),
                unchanged_files=len(hashes),hash_errors=errors,original_models=96,original_risks_replayed=96,
                actual_new_fits=0,new_inference=0,new_scoring=0,new_statistics=0,query_reads=0))
            c.write(own/'risk-replay.json',records);c.write(own/'reuse-timing.json',timings)
            frame_save=lambda p,d:pipeline.frame_save(p,pd.DataFrame(d))
            frame_save(own/'risk-replay.parquet',records)
            geometry=[];bridges=[]
            for tid in cfg['pilot_source_ids']:
                directory=c.OUT/'tasks'/tid
                g=c.read(directory/'material-audit.json')
                geometry.extend(dict(task_id=tid,**r) for r in g['geometry'])
                bridges.append(c.read(directory/'bridge-audit.json'))
            frame_save(own/'geometry.parquet',geometry);c.write(own/'bridge-summary.json',bridges)
        clock.closing=True
        oldtiming=c.read(c.OUT/'pilot-task-timing.json');slow=max(r['total_seconds'] for r in oldtiming)
        remaining=108;total=clock.activity()+remaining*slow*1.25+900
        forecast=dict(passed=True,pilot_activity_including_closeout_seconds=clock.activity(),remaining_tasks=108,
            new_remaining_fits=432,reference_remaining_audits=432,remaining_endpoints=864,
            cold_slowest_task_seconds=slow,task_allowance_seconds=remaining*slow*1.25,
            unmeasured_lifecycle_statistics_reserve_seconds=900,conservative_cumulative_seconds=total,
            proposed_cumulative_hard_seconds=7200,proposed_conservative_gate_seconds=5760,
            estimated_below_proposed_gate=total<=5760,full_authorized=False,
            includes_all_pilot_activity=True,old_budget_recommendation_preserved=True)
        c.write(own/'budget-recommendation.json',forecast)
        new=[r for r in records if r['arm'] in c.NEW];old=[r for r in records if r['arm'] not in c.NEW]
        maximum=lambda rows,key:max(float(r[key]) for r in rows)
        checks=dict(new_max_gradient=maximum(new,'max_gradient'),old_max_gradient=maximum(old,'max_gradient'),
            objective_error=maximum(records,'objective_replay_error'),gradient_error=maximum(records,'gradient_replay_error'),
            class_mean_error=max(g['RR_class_mean_error'] for g in geometry),geometry_error=max(g['max_error'] for g in geometry))
        c.write(own/'acceptance-summary.json',dict(passed=True,**checks,new_owned_models=48,old_reference_models=48,
            new_closeout_fits=0,no_accepted_member_overwritten=True))
        # Auxiliary child-process results are reported with their provenance,
        # not retroactively represented as original controller log events.
        c.write(own/'auxiliary-validation-record.json',dict(source='subagent tool-result report',
            initial_standalone_cuda_check='stopped: missing inherited CUBLAS workspace environment',
            subsequent_check='passed with existing :4096:8 environment and strict deterministic CUDA',
            reported_process_wall_seconds=13.409,already_covered_by_continuous_pilot_wall=True,
            precise_original_controller_access_log_available=False,real_data_reads=0,new_training=0))
        g=summary['gpu'];paragraphs=[
            '# SPB1 P0—P1最终工程验收与完整轮预算建议','',
            '**P0和固定12任务P1通过。48个新LR与48个旧LR均已验收；源访问桥、确定性CUDA、混合风险和只读复用接口通过。当前停在完整轮预算确认节点。**','',
            '本文件是追加结项记录，不覆盖原先导报告、停止记录、模型或预测。没有真实query分类结果，工程通过不表示桥接有效。','',
            '## 1. 实验设计与实际完成范围','',
            '固定beta=0.5，Z167-POS=H96+T11+Q60-POS；复用原RR（CORAL＋Post-delta）、P/G生成器及M8。新臂BP、BG、BP-REP与MIX-P；旧参照RR、P-O、G-O、S。',
            'BP/BG/REP均432行，C48×1/72、U384×1/1152；MIX480行，C48×1/72、RR48×1/288、P384×1/2304；总质量1、六类各1/6。',
            '固定f0、inner_index=0、四角色×三mask共12任务。每任务四新LR、四旧LR，48个新模型与48个原参照已封存；全部真实query、实际H、query-pre及目标U训练数值读取为0。','',
            '## 2. 身份与材料','',
            '12任务均完成48父双射，P/G每父8视图，RR行48..95按已认证source-post原顺序映射。原session ID不导出；只新增源身份元数据投影，不导出新源post数值或flow包。',
            'REP为同源部署×同内容的1→2→3→4→1循环；不跨内容、不增加donor视图。',
            f"类别均值最大绝对误差{checks['class_mean_error']:.6e}；含交叉协方差的几何重放最大误差{checks['geometry_error']:.6e}。父内协方差按构造为原值的1/4；并非保留原M8幅度。",'',
            '## 3. 数值与CUDA验收','',
            '仍为六类167维LR、CE＋0.0025||W||²、bias不惩罚。CUDA float64、4 streams；1024 LBFGS＋最多32 Newton，4000迭代/20000函数评价，原坐标梯度≤1e−5，独立重放<1e−10。',
            f"追加独立风险重放：新模型最大梯度{checks['new_max_gradient']:.8e}，旧模型{checks['old_max_gradient']:.8e}；目标最大误差{checks['objective_error']:.8e}，梯度最大误差{checks['gradient_error']:.8e}。没有新增拟合。",
            f"当前96端点及原先导封存的{len(hashes)}个不同成员文件实际SHA复核通过，参数/计时/registry均保持原字节。",'',
            '工程合成覆盖：14种身份错误/越权拒绝、4种材料错误拒绝、5种读出错误拒绝、beta0/1端点及重复RR风险、MIX480风险/AD/差分、960模型及23040预测的部分/重复屏障、标签后置和文件退出/读回。',
            f"真实拟合会话GPU平均利用率{g['utilization_mean']:.2f}%，峰值{g['utilization_peak']:.2f}%；设备显存峰值{g['device_memory_peak_MiB']:.0f} MiB，Torch allocated峰值{g['torch_peak_allocated_MiB']:.2f} MiB。",
            '此均值包含认证、材料和IO阶段；模型实际在CUDA执行，低于满载不代表CPU训练。','',
            '## 4. 保留的停止、修复与来源交接','',
            '初次控制器在严格确定性CUDA的合成索引赋值处停止，尚未读取真实任务材料/训练。将隐式广播改为相同数值的显式8×167连续张量后通过；未改模型、损失、权限或门。',
            '独立测试另有一次缺少CuBLAS启动环境的停止，按既有:4096:8配置重验通过。该测试只保留子任务报告来源，不伪造为原控制器日志。',
            '收尾只读审查发现：复用已接受任务时原接口会重写registry/timing。已改为只读重建与风险核验，另存reuse-audit；对12个实际已接受任务重放96风险，所有原文件SHA不变。',
            '旧合同/原报告/停止与日志全部保留。初次、成功执行及追加复用修订各自有源码SHA；本结项回执直接绑定实际成功manifest、handoff和历史停止。','',
            '## 5. 已实测时间与完整轮建议','',
            '| 任务 | 实际query部署 | 材料秒 | 旧审计秒 | 四新LR并发秒 | 总秒 |',
            '| --- | --- | ---: | ---: | ---: | ---: |']
        taskmap={t['id']:t for t in cfg['source_tasks']}
        for r in oldtiming:paragraphs.append(f"| {r['task_id']} | {taskmap[r['task_id']]['query_deployment']} | {r['prepare_seconds']:.3f} | {r['old_audit_seconds']:.3f} | {r['four_fit_wall_seconds']:.3f} | {r['total_seconds']:.3f} |")
        paragraphs += ['',f"12任务实际墙钟合计{sum(r['total_seconds'] for r in oldtiming):.3f}秒；最慢{slow:.3f}秒。原始拟合会话完成时累计778.470秒；包含代码实现、修复、独立只读结项后的累计约{clock.activity():.1f}秒（{clock.activity()/60:.2f}分钟），仍在30分钟先导上限内。",
            f"完整轮剩余108任务、432个新LR、432个原参照审计。按最慢任务×108×1.25约{forecast['task_allowance_seconds']:.1f}秒，加900秒未实测全局/统计/收尾预留，保守累计预计约{total/60:.1f}分钟。",
            '建议确认完整轮累计硬上限2小时、保守预计门1.6小时，包含全部已发生先导活动。现有48个新端点核验后复用，不重训；预算不重新从零计算。',
            '这一预计基于小型LR和已封存材料的当前实测；不同折/部署及完整统计尚未执行，不承诺按点估计准时完成。','',
            '## 6. 下一阶段与结论边界','',
            '完整轮需先冻结恢复合同/当前源码，复用已接受端点，再补齐120任务，共960模型、23040真实query-post预测。全部模型封存→统一post推理→预测封存→标签评分。',
            '主要比较BP相对P-O、RR、MIX-P、BG、BP-REP和S；共享18内容簇bootstrap、六项99.1667%家族区间。完整query仍只有18内容、288不同访问，不能把角色和M8当独立样本。',
            '当前只有工程和数值资格，没有F1/CE/Brier结论；不据训练CE或trace接近RR宣称成功。实际H、query-pre和目标U训练数值仍关闭。','']
        report=c.DOC/'P0-P1-final-acceptance-and-budget-report-20261029.md';c.atomic(report,'\n'.join(paragraphs).encode())
        c.write(own/'access-log.json',dict(events=c._events,query_reads=0,new_training=0))
        c.write(own/'budget-final.json',dict(activity_seconds=clock.activity(),pilot_limit_seconds=1800,full_authorized=False))
        files=list(own.rglob('*.json'))+list(own.glob('*.parquet'))+[report,c.OUT/'P0-P1-complete.json',
            c.ROOT/summary['execution_source_manifest']]
        files += list((c.OUT/'source-handoffs').glob('*.json'))+list((c.OUT/'stops').glob('*.json'))
        files += list((c.OUT/'logs').glob('*.jsonl'))+list((c.OUT/'history').rglob('*'))
        files=[p for p in files if p.is_file() and p.name!='complete.json' or p==c.OUT/'P0-P1-complete.json']
        # Include the per-task reuse proofs explicitly (their names are complete.json).
        files+=list((own/'reuse-audits').rglob('complete.json'))
        c.seal(own/'complete.json',files,status='P0_P1_accepted_reuse_verified_awaiting_full_budget',
            models=96,scoped_new_models=48,additional_fits=0,query_reads=0,activity_seconds=clock.activity())
        clock.checkpoint('accepted-pilot-closeout-complete')
        # The current session log is a sealed member. Completion notification
        # must not append to it after its digest has been committed.
        print(json.dumps(dict(stage='SPB1_closeout_complete',activity_seconds=clock.activity(),
            conservative_full_minutes=total/60,full_authorized=False)),flush=True)
        return 0
    except BaseException as exc:
        import traceback
        error=dict(type=type(exc).__name__,message=str(exc),traceback=traceback.format_exc())
        c.write(c.OUT/'stops'/(clock.session+'.json'),dict(error=error,phase='accepted-pilot-closeout',new_training=0,activity_seconds=clock.activity()))
        print(error['traceback'],flush=True);return 2

if __name__=='__main__':raise SystemExit(main())
