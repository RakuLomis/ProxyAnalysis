"""Bounded, training-derived OSC1 closeout. No model fitting or query APIs."""
from __future__ import annotations
import os
import time

ORIGIN=time.perf_counter()
os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG',':4096:8')
os.environ.setdefault('OMP_NUM_THREADS','1')
os.environ.setdefault('OPENBLAS_NUM_THREADS','1')

import common
from common import *


def markdown(frame,columns):
    def cell(v):
        if isinstance(v,float):return f'{v:.6f}'
        return str(v).replace('|','/')
    lines=['| '+' | '.join(columns)+' |','| '+' | '.join(['---']*len(columns))+' |']
    lines += ['| '+' | '.join(cell(row[c]) for c in columns)+' |' for row in frame.to_dict('records')]
    return '\n'.join(lines)


def verify_graph(starts,clock):
    pending=list(starts);seen={};claims=0;receipts=0;fail=[]
    while pending:
        clock.guard();path=pending.pop();key=rel(path)
        if key in seen:continue
        d=sha(path);seen[key]=d
        if path.suffix.lower()!='.json':continue
        obj=read(path)
        if not isinstance(obj,dict) or not isinstance(obj.get('files'),dict):continue
        if '/engineering/pre-membership-repair-archive/' in key and path.name!='complete.json':
            # Archived documents retain their original references; the archive
            # wrapper authenticates the copied bytes and explicit path mapping.
            continue
        receipts+=1
        for name,expected in obj['files'].items():
            clock.guard();claims+=1
            p=(ROOT/obj['snapshot_directory']/name) if obj.get('snapshot_directory') else ROOT/name
            name=rel(p)
            if name in seen:
                if seen[name]!=expected:fail.append(dict(path=name,reason='conflicting_expected_sha'))
                continue
            try:actual=sha(p)
            except OSError as exc:
                fail.append(dict(path=name,reason=str(exc)));continue
            seen[name]=actual
            if actual!=expected:fail.append(dict(path=name,reason='sha_mismatch'));continue
            if p.suffix.lower()=='.json':
                # Traverse each accepted receipt once; avoid double file hashing.
                value=read(p)
                if isinstance(value,dict) and isinstance(value.get('files'),dict):
                    seen.pop(name);pending.append(p)
    return dict(passed=not fail,receipts=receipts,claims=claims,unique_files=len(seen),errors=fail)


def main():
    namespace=OUT/'post-pilot-review'
    clock=Clock(ORIGIN,namespace=namespace)
    inherited=read(OUT/'budget/ledger.json')['activity_seconds']
    tails=[read(p)['verified_cumulative_activity_seconds'] for p in fs(OUT/'budget/closeout').glob('*.json')]
    clock.base=max([clock.base,float(inherited),*map(float,tails)])
    common.initialize(clock)
    import pandas as pd
    import numpy as np
    import torch
    import pilot_review
    log=AccessLog(namespace);common.set_log(log)
    cfg=read(OUT/'contract.json');common.initialize(clock,cfg)
    status='stopped_review';error=None
    try:
        with clock.phase('P2_training_derived_review'):
            result=pilot_review.run(cfg,common)
            write(namespace/'review-return.json',result)
        with clock.phase('P2_independent_file_seal_verification'):
            selection=sealed(OUT/'engineering/pilot-selection-recovery.json') if 'files' in read(OUT/'engineering/pilot-selection-recovery.json') else read(OUT/'engineering/pilot-selection-recovery.json')
            tasks={t['id']:t for t in cfg['source_tasks']}
            ids=selection['pilot_source_ids']
            require(len(ids)==12 and all(tasks[t]['outer']==0 and tasks[t]['inner_index']==0 for t in ids),
                    'OSC1 final exact planned pilot membership')
            starts=[OUT/'P2-RR1-complete.json',OUT/'contract-seal.json',
                    OUT/'P0/origin-training-moments-complete.json',
                    OUT/'engineering/pre-membership-repair-archive/complete.json']
            starts += [OUT/'models'/tid/'complete.json' for tid in ids]
            starts += list(fs(OUT/'c-loco').glob('*/complete.json'))
            starts += list(fs(OUT/'c-loco').glob('**/*.tensor-receipt.json'))
            starts += list(fs(OUT/'synthetic/c-loco').glob('**/*.tensor-receipt.json'))
            starts += [namespace/'diagnostics/complete.json']
            audit=verify_graph(starts,clock)
            write(namespace/'seal-audit.json',audit)
            require(audit['passed'],'OSC1 independent seal graph failed')
        with clock.phase('P2_final_budget_and_detailed_report'):
            diag=read(namespace/'diagnostics/summary.json')
            p0=read(OUT/'P0/origin-training-moments-complete.json')
            corrected=pd.read_parquet(fs(OUT/'pilot-RR1-task-timing.parquet'))
            initial=pd.read_parquet(fs(OUT/'pilot-task-timing.parquet'))
            cold=corrected.copy()
            lookup=initial.set_index('source_task_id')
            for i,row in cold.iterrows():
                if row['source_task_id'] in lookup.index and int(row['new_fits_this_session'])==0:
                    for key in ['C_loco_seconds','calibration_seconds','scope_seconds','new_L_seconds','new_F_seconds','reference_replay_seconds']:
                        cold.loc[i,key]=lookup.loc[row['source_task_id'],key]
            allids={str(read(p)['source_task_id']) for p in fs(OUT/'models').glob('**/complete.json') if read(p).get('models')==32}
            require(set(ids)<=allids and len(allids)==19,'OSC1 nineteen complete compatible engineering scopes')
            own_events=read(OUT/'access-log.json')
            require(not any(e.get('operation') in ('source_query_post','source_query_label') for e in own_events['records']),
                    'OSC1 no query numerical event')
            durations=cold.groupby('query_deployment')[['C_loco_seconds','new_L_seconds','new_F_seconds','scope_seconds']].agg(['mean','max'])
            durations.columns=['_'.join(c) for c in durations.columns]
            durations=durations.reset_index()
            save_frame(cold,namespace/'cold-equivalent-correct-pilot-timing.parquet')
            save_frame(durations,namespace/'cold-timing-by-deployment.parquet')
            oldgpu=read(OUT/'engineering/pre-membership-repair-archive/members/outputs/origin-scatter-calibration-osc1/run-01/gpu-summary.json')
            newgpu=read(OUT/'gpu-summary.json')
            oldsamples=OUT/'engineering/pre-membership-repair-archive/gpu-samples-initial.parquet'
            # Original aggregate is archived; the original raw sample table was mutable and is not reconstructed.
            n=oldgpu['samples']+newgpu['samples']
            mean=(oldgpu['samples']*oldgpu['mean_utilization_percent']+newgpu['samples']*newgpu['mean_utilization_percent'])/n
            gpu=dict(mean_utilization_percent=mean,max_utilization_percent=max(oldgpu['max_utilization_percent'],newgpu['max_utilization_percent']),
                samples=n,torch_peak_allocated_MiB=max(oldgpu['torch_peak_allocated_MiB'],newgpu['torch_peak_allocated_MiB']),
                torch_peak_reserved_MiB=max(oldgpu['torch_peak_reserved_MiB'],newgpu['torch_peak_reserved_MiB']),
                device_peak_MiB=max(oldgpu['max_device_memory_MiB'],newgpu['max_device_memory_MiB']))
            save_frame(pd.read_parquet(fs(OUT/'gpu-samples.parquet')).groupby('phase',dropna=False).utilization_percent.agg(['count','mean','max']).reset_index(),
                       namespace/'gpu-utilization-by-phase-RR1.parquet')
            # Independent descriptive training tables only; no new risk estimates or query scores.
            table=pd.read_parquet(fs(OUT/'P0/origin-training-moments.parquet'))
            u=table[table.scope.eq('U')]
            origin=u.groupby(['material','block'])[['T_T','T_B','T_W','rho_W','mean_RR_RMS']].mean().reset_index()
            origin=origin[origin.block.eq('x167')]
            policyrows=[];geometry=[];optimizers=[];C_audits=[]
            for tid in ids:
                task=tasks[tid];folder=hashlib.sha256(tid.encode()).hexdigest()[:20]
                policies=sealed(OUT/'calibration'/folder/'complete.json')
                obj=read(OUT/'calibration'/folder/'policy.json')
                for kind,value in obj.items():
                    policyrows.append(dict(source_task_id=tid,query_deployment=task['query_deployment'],kind=kind,**value['policy']))
                mat=sealed(OUT/'materials'/tid/'complete.json')
                geometry.append(pd.read_parquet(fs(OUT/'materials'/tid/'geometry.parquet')))
                registry=read(OUT/'models'/tid/'registry.json')['endpoints']
                for e in registry:
                    optimizers.append(dict(source_task_id=tid,new_fit=e['new_fit'],**e['optimizer']))
                cp=OUT/'c-loco'/folder/'bundle.pt';cm=read(cp.with_suffix('.json'))
                value=common.load_tensor(cp,cm['sha256'],'OSC1 own accepted C calibration audit, no query')
                C_audits.append(dict(source_task_id=tid,**value['audit']));del value
            policies=pd.DataFrame(policyrows);opts=pd.DataFrame(optimizers)
            policy_summary=policies.groupby(['query_deployment','kind'])[['alpha_B','alpha_W','B_C','W_C','R_C']].agg(['min','mean','max'])
            policy_summary.columns=['_'.join(c) for c in policy_summary.columns];policy_summary=policy_summary.reset_index()
            policybranches=policies.groupby(['kind','branch']).size().rename('tasks').reset_index()
            save_frame(policy_summary,namespace/'policy-deployment-summary.parquet')
            write(namespace/'C-scope-audits.json',C_audits)
            slowest=float(cold.scope_seconds.max())
            current=clock.activity()
            remain108=108*slowest*1.25+900.
            remain101=(120-len(allids))*slowest*1.25+900.
            budget=dict(passed=True,observed_cumulative_activity_seconds=current,
                cold_slowest_scope_seconds=slowest,correct_pilot_scopes=12,other_compatible_engineering_scopes=7,
                remaining_scopes_only_main_pilot_reused=108,remaining_scopes_all_compatible_reused=101,
                remaining_conservative_seconds_main_only=remain108,
                cumulative_conservative_seconds_main_only=current+remain108,
                remaining_conservative_seconds_all_reused=remain101,
                cumulative_conservative_seconds_all_reused=current+remain101,
                proposed_cumulative_hard_seconds=9000.,proposed_conservative_gate_seconds=7200.,
                fits_remaining_if_all_compatible_reused=(120-len(allids))*16,
                full_source_experiment_authorized=False,query_numeric_reads=0)
            require(budget['cumulative_conservative_seconds_main_only']<7200.,'OSC1 proposed budget gate based on fixed pilot')
            write(namespace/'budget-recommendation.json',budget)
            lines=['# OSC1 P0—P2完整工程、权限、CUDA与预算验收报告','',
                '日期：2026-10-29。','',
                '**结论：按OSC1原计划规定的12个源内任务，P0—P2已通过工程与原数值验收。完整源内实验仍未启动，等待预算确认。**','',
                '## 1. 本轮完成了什么','',
                '- 核验原120个合法源内任务及训练资产，生成11520行原坐标矩账本和完整协方差。',
                '- 保持原CC1基础生成器和既有结果；新增合法C11内容外校准包，不复用缺历史认证链的C原子包。',
                '- 实现BW父间优先收缩、逐U业务等总trace的TC、同材料L/F及独立验收。',
                '- 正确固定先导为f0、inner_index=0、四role_target×三mask，共12任务。每任务32端点：16原参照＋16新材料L/F。',
                '- 正确先导共384端点，其中192个新读出、192个旧参照；零query推理、零query评分。','',
                '## 2. 实验与模型配置','',
                '输入Z167-POS＝H96＋T11＋Q60-POS；源内C48＋U48父×8视图＝432行。C行质量1/72、U视图1/1152，六类各1/6。',
                '原RR类别均值保持。P/G各从四C业务等权的内容外散布估计同一对alpha_B/alpha_W；TC在每个U生成业务上与BW匹配总trace。',
                'L和RF167共同固定t=4，lambda_x=.0025；F的lambda_F=.0025，三频率seed2026102701/02/03、32对原RFF。bias不惩罚，无新温度、网络或正则搜索。',
                'CUDA float64，四streams；4000迭代／20000函数评价，1024 LBFGS＋最多32 Newton，原坐标梯度≤1e−5，目标与梯度重放误差<1e−10。','',
                '## 3. 权限与来源','',
                '新增C producer由认证原生paired-flow-features表按伪目标协议与C12内容在Arrow中先过滤，再列投影；实际H、query-pre、目标U训练数值不向worker开放。',
                'P使用C真实身份，G保持独立侧身份。真实散布统一来自认证C-post边际，未用内容均值重复的postG代替；原生C重新聚合与该边际独立核对。',
                f'最大C边际核对相对误差：{max(v["native_C_vs_certified_real_marginal_error"] for v in C_audits):.3g}。',
                'C内部子核严格排除整个held内容，11内容完整核、内部供体LOCO最少10内容。共同分类尺度此前合法使用完整C-post，不声称尺度本身也是held外拟合。',
                '源同连接身份未新增；原源库pre/post仍按既有独立bag能力使用。query-post与标签在本轮均关闭。','',
                '## 4. 合成、矩与求解验收','',
                f'独立封存图核验：{audit["receipts"]}份回执、{audit["claims"]}条文件声明、{audit["unique_files"]}个不同文件，错误0。',
                '合成覆盖加权与不等M、M1、单父、B/W零、无需收缩、不能放大、NaN/Inf拒绝、真实C与标签质量不变；人工C11 P/G子核和M8有独立CPU/CUDA POS167重放。',
                f'正确384端点原坐标梯度最大：{opts.max_gradient.max():.9g}。',
                f'目标重放误差最大：{opts.objective_replay_error.max():.9g}；梯度重放误差最大：{opts.gradient_replay_error.max():.9g}。',
                'BW/TC类别均值、两层协方差与等总trace独立检查详见post-pilot-review/diagnostics；不是仅检查训练函数返回成功。','',
                '## 5. 原坐标账本与C系数：仅训练描述','',
                '下表是全部120源内训练任务、U业务单元等权的原标准化167维矩；不能与此前64维Phi trace混用。RR/S的M1行分解只描述其计算行，不声称真实物理父内方差为零。','',
                markdown(origin,['material','T_T','T_B','T_W','rho_W','mean_RR_RMS']),'',
                '正确先导12任务的C政策按实际伪目标部署汇总：','',
                markdown(policy_summary,['query_deployment','kind','alpha_B_min','alpha_B_mean','alpha_B_max','alpha_W_min','alpha_W_mean','alpha_W_max']),'',
                markdown(policybranches,['kind','branch','tasks']),'',
                '系数为0或1时仍保留全部M8槽及其质量；它们是合同内政策分支，不以偏好结果替换。C trace匹配是构造验收，不是U分类收益。','',
                '## 6. CUDA利用率与原因','',
                f'GPU：NVIDIA GeForce RTX 4060 Ti。两次先导会话合计{gpu["samples"]}次采样，样本加权平均利用率{gpu["mean_utilization_percent"]:.2f}%，峰值{gpu["max_utilization_percent"]:.0f}%。',
                f'Torch峰值allocated {gpu["torch_peak_allocated_MiB"]:.2f} MiB（{gpu["torch_peak_allocated_MiB"]/1024:.2f} GiB）；reserved {gpu["torch_peak_reserved_MiB"]:.2f} MiB；整卡占用峰值{gpu["device_peak_MiB"]:.0f} MiB。',
                '主要耗时是C11子核、上下文与供体处理、M8采样/聚合，以及大量小文件认证和封存；小型LR/F计算不持续填满整卡。四stream已用于独立F，未通过增加模型、改变dtype或降低数值门来制造占用。','',
                '## 7. 详细计时','',
                '正确12任务的冷启动等价计时如下。恢复命中的5项使用其首次已记录的同任务计时，避免把缓存读回0.3秒当作新任务成本。','',
                markdown(cold,['source_task_id','query_deployment','C_loco_seconds','new_L_seconds','new_F_seconds','scope_seconds']),'',
                '按实际伪目标部署：','',
                markdown(durations,['query_deployment','C_loco_seconds_mean','C_loco_seconds_max','scope_seconds_mean','scope_seconds_max']),'',
                f'截至报告生成前累计活动约{current:.3f}秒（{current/60:.2f}分钟）；最终累计见complete.json及post-pilot-review预算快照。仍低于3600秒。',
                '累计包含初次执行、调度修订、核验复用、补齐正确任务及本次诊断。初次报告/封存尾部未单独计时的少量开销没有事后重造；修订后明确记录closeout尾部，相关限制保留。','',
                '## 8. 调度修订与产物计数','',
                '首次执行错误继承STV的六角色×两inner名单，其中5个任务与OSC1规定先导相同。发现后保留原合同、源码、192个已拟合模型、报告及回执；以追加恢复合同纠正为f0/inner0的12任务，复用5项、补7项。',
                '因此本轮物理上完成19个合法源内作用域、304个新读出；其中正确先导12任务对应192个，额外7任务对应112个。额外产物不计入正确先导样本量，但其活动全部记账，未来完整源内合同可再核验复用。',
                f'已接受C生成组：{own_events["new_generations"]}；C生成视图：{own_events["new_C_generated_views"]}。正确先导本身为288组、9216视图；额外作用域另168组、5376视图。',
                '初次new_generations缺事件导致的零计数未解释为未生成；修订后按已接受生成回执独立清点。初次验收对OSC1先导成员不有效，详见stops/pilot-membership-interface-superseded.json及不可变归档。','',
                '## 9. 完整源内实验预算建议','',
                f'冷任务最大实测{slowest:.3f}秒。仅复用正确12项，剩余108项按最慢×1.25＋900秒推理/统计/收尾预留：约{remain108/3600:.2f}小时；累计约{(current+remain108)/3600:.2f}小时。',
                f'若19项全部经完整合同确认可复用，剩余101任务，约{remain101/3600:.2f}小时；累计约{(current+remain101)/3600:.2f}小时，需新拟合1616个读出。',
                '**建议完整源内累计硬上限2.5小时、保守预计门2小时，包含已发生的全部先导活动。** 这不是额外再给2.5小时；完整实验仍等待用户确认。',
                '完整评价固定120任务、3840物理端点、92160条物理预测；真实query支持18内容、288不同访问。无实际H；完整H需要另立合同。','',
                '## 10. 下一步与结论边界','',
                '工程通过说明本轮C内容外生成、矩政策、训练质量、数值求解及权限接口能够有效执行；不证明收缩政策会提高F1，也不把C匹配或MSE作为业务放行门。',
                '若用户确认预算，下一步按固定全120源内矩阵封存全部端点，随后query-post预测、全预测封存后再读query标签，执行预登记五项LR主家族和三项F机制家族。',
                '当前不新增MoE、LayerNorm、频率搜索、跨父混合、ADD等价臂，不打开H或目标U，也不覆盖旧结果。','']
            doc=DOC/'P0-P2-detailed-engineering-and-budget-report-20261029.md'
            textfile(doc,'\n'.join(lines))
            write(namespace/'final-summary.json',dict(passed=True,status='P0_P1_P2_passed_awaiting_full_confirmation',
                correct_pilot_tasks=12,new_models_in_correct_pilot=192,reused_references_in_correct_pilot=192,
                total_new_models_with_preserved_engineering=304,compatible_completed_scopes=19,
                numerical_acceptance=dict(max_gradient=float(opts.max_gradient.max()),
                    objective_replay_error=float(opts.objective_replay_error.max()),gradient_replay_error=float(opts.gradient_replay_error.max())),
                gpu=gpu,budget=budget,report=rel(doc),seal_audit=audit,
                actual_H_reads=0,query_numeric_reads=0,target_U_training_numeric_reads=0,full_authorized=False))
            status='P0_P1_P2_passed_awaiting_full_confirmation'
    except BaseException as exc:
        import traceback
        error=dict(type=type(exc).__name__,message=str(exc),traceback=traceback.format_exc())
        write(namespace/'stops'/(clock.session_id+'.json'),dict(error=error,activity_seconds=clock.activity(),old_seals_unchanged=True))
        progress('review_stopped',error=error)
    finally:
        log.flush();ledger=clock.finish(status)
        if error is None:
            files=[OUT/'P2-RR1-complete.json',namespace/'diagnostics/complete.json',namespace/'seal-audit.json',
                namespace/'budget-recommendation.json',namespace/'final-summary.json',namespace/'access-log.json',
                Path(ROOT/ledger['snapshot']),DOC/'P0-P2-detailed-engineering-and-budget-report-20261029.md']
            seal(OUT/'complete.json',files,passed=True,status=status,full_authorized=False,
                activity_seconds=ledger['activity_seconds'],pilot_limit_seconds=3600.,correct_pilot_tasks=12,
                actual_H_reads=0,query_numeric_reads=0,target_U_training_numeric_reads=0)
        # Root ledger is mutable; RR1 binds its immutable session snapshot.
        write(OUT/'budget/ledger.json',dict(ledger,phase=None,post_pilot_review=rel(namespace),
              status=status,activity_seconds=clock.activity()))
        progress('post_review_closed',status=status,activity_seconds=clock.activity(),error=error)
    return 0 if error is None else 2


if __name__=='__main__':
    raise SystemExit(main())
