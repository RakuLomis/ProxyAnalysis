"""Run the authorized frozen-model source evaluation before deferred diagnostics."""
from __future__ import annotations
import os
from pathlib import Path
os.environ.setdefault('KTA1_WORKSPACE_ROOT',str(Path(__file__).absolute().parents[2]))
os.environ['KTA1_OUTPUT_RELATIVE']='outputs/kernel-transfer-analysis-kta1/run-01/full-r3'
os.environ['KTA1_EXECUTION_STAGE']='source-full'
os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG',':4096:8')
import pandas as pd
import pyarrow
import torch
import ast,hashlib,json,subprocess,sys,time,traceback
import common as c
import staged_source as runtime

def activate():
    if c.fs(c.OUT/'budget/origin.json').exists():
        clock=runtime.Clock();c.initialize(clock);clock.guard();runtime.authorize()
    else:
        runtime.authorize();clock=runtime.Clock();c.initialize(clock);clock.guard()
    return clock

def launch():
    clock=activate();files={p.name:c.sha(p) for p in c.CODE.glob('*.py')}
    key=hashlib.sha256(c.data_bytes(files)).hexdigest();directory=c.OUT/'source-snapshots'/key
    for name,digest in files.items():
        source=c.CODE/name;ast.parse(c.fs(source).read_text(encoding='utf-8-sig'))
        target=directory/name
        if not c.fs(target).exists():c.atomic(target,c.fs(source).read_bytes())
        c.checked(target,digest,'immutable evaluation-first execution source')
    c.immutable(c.OUT/'execution.json',dict(passed=True,files=files,source_sha256=key,snapshot=c.rel(directory),
        active_scope='classification-evaluation-only',full_transfer_resume_authorized=False))
    console=c.OUT/'logs/console.log';c.ensure_directory(console.parent)
    c.require(not c.fs(console).exists(),'new evaluation continuation console')
    env=dict(os.environ,PYTHONUNBUFFERED='1',PYTHONIOENCODING='utf-8')
    with c.fs(console).open('w',encoding='utf8',buffering=1) as stream:
        child=subprocess.Popen([sys.executable,'-u',str(directory/'continue_evaluation.py'),'--child'],
            cwd=str(c.ROOT),env=env,stdout=stream,stderr=subprocess.STDOUT)
        c.immutable(c.OUT/'process.json',dict(passed=True,pid=child.pid,launcher_pid=os.getpid(),
            source_snapshot=c.descriptor(c.OUT/'execution.json'),console=c.rel(console),
            started_unix=time.time(),active_scope='classification-evaluation-only',actual_H_allowed=False))
        print(json.dumps(dict(started=True,pid=child.pid,scope='classification-evaluation-only',console=c.rel(console))),flush=True)
        return child.wait()

def report(summary):
    performance=summary['performance'];comparisons=summary['comparisons']
    lines=['# KTA1：1080个冻结模型的完整源内业务评价','',
        '本阶段完成120任务、九臂、25920条源内post预测及统一评分，未新增训练或生成。完整960头迁移诊断仍未完成，原预算停止记录保持有效；本报告不代表实际H评价。','',
        '## 设计与权限','',
        '完全复用Full-r2封存的1080个模型及原167维输入、mu/scale、类别竞争和模型权重。所有模型核验及新全局封存后才读取source-query-post；全部预测封存后才读取标签。H、H-pre、query-pre及目标U训练数值禁止。',
        '独立query为18个内容、288次访问；每臂2880个角色事件，角色、重复及视图不构成新的独立内容。','',
        '主估计为部署×mask内完整六类混淆矩阵池化后12格等权；U-F1仍保留全部六类竞争。五项预登记比较使用10000次业务分层共享内容bootstrap，单项99%区间，名义95%家族，条件于冻结模型。旧20-policy口径列为附表，不直接抄历史点估计。','',
        '## 九臂结果','',
        '|方法|U-F1|C-F1|全六类F1|U-CE|U-Brier|最差部署U-F1|',
        '|---|---:|---:|---:|---:|---:|---:|']
    for row in performance:
        lines.append('|'+row['arm']+'|'+'|'.join(f'{100*row[k]:.3f}%' if 'F1' in k else f'{row[k]:.6f}'
            for k in ('F1_U','F1_C','F1_all','CE_U','Brier_U','worst_deployment_F1_U'))+'|')
    lines.extend(['','## 五项主比较','','|K11P相对参照|U-F1差(pp)|99%内容簇区间(pp)|正向支持|','|---|---:|---:|---|'])
    for row in comparisons:
        lines.append(f"|{row['reference']}|{100*row['delta_F1_U']:+.3f}|[{100*row['lower99']:+.3f}, {100*row['upper99']:+.3f}]|{'是' if row['supported_positive'] else '未建立'}|")
    lines.extend(['','## C实践代价与分项','','```json',json.dumps(summary['C_practice_cost'],ensure_ascii=False,indent=2),'```','',
        '逐部署、业务、12格混淆矩阵、修复/新增错误、U↔C及高置信错误等完整表位于本次outputs的evaluation/tables。','',
        '## 结论边界','',
        '这些结果只回答冻结核修订是否帮助当前源内留出post分类；不直接证明概率核的C→U条件迁移，也不代表实际H或未见部署外部验证。MIX/LOBO×T/S四层迁移账本仅完成一个头，不能用局部结果替代完整诊断。',
        '分类结果不用于回选K10/K01或另调gamma、带宽、分类器及评分参数。全诊断预算尚未获资格，不因本阶段完成而自动放行。',''])
    return '\n'.join(lines)

def main():
    import evaluation,evaluation_recovery,verify_evaluation_stage,monitor
    import tests_budget_units
    clock=activate();started=time.perf_counter();passed=False;error=None;result=None;verification=None
    mon=monitor.Monitor();mon.start();windows=[]
    try:
        torch.set_num_threads(1);torch.use_deterministic_algorithms(True)
        torch.backends.cuda.matmul.allow_tf32=False;torch.backends.cudnn.allow_tf32=False
        c.require(torch.cuda.is_available(),'CUDA float64 fixed-model inference and bootstrap')
        with clock.phase('evaluation-model-metadata-handoff'):
            cfg,proof=evaluation_recovery.stage()
            cfg.update(source_evaluation_first=True,full_transfer_resume_authorized=False,no_new_fits=True,no_new_generation=True)
            c.immutable(c.OUT/'inventory.json',cfg)
            contract=dict(cfg,version='KTA1-explicit-evaluation-first-v1',source_snapshot=c.read(c.OUT/'execution.json'),
                user_authority=c.descriptor(c.OUT/'budget/source-full-authorization.json'),
                evaluation_only_new_order=True,original_models=proof['parent_models'],
                original_stop=proof['parent_stop'],hard_seconds=runtime.HARD,forecast_gate_seconds=runtime.GATE)
            c.immutable(c.OUT/'contract.json',contract)
        with clock.phase('evaluation-stage-engineering'):
            gates=dict(passed=True,staged_scope=runtime.engineering(),model_handoff=evaluation_recovery.engineering(),
                evaluation=evaluation.engineering(),independent_verifier=verify_evaluation_stage.engineering(),
                workload_units=tests_budget_units.run())
            c.immutable(c.OUT/'engineering-complete.json',gates)
        with clock.phase('new-global-frozen-model-barrier'):
            models=evaluation_recovery.seal_models(proof)
        with clock.phase('source-post-predict-seal-score'):
            begin=time.time();result=evaluation.run(cfg,models['endpoints'],models['model_barrier']);windows.append((begin,time.time()))
        with clock.phase('independent-source-evaluation-verification'):
            verification=verify_evaluation_stage.verify();c.immutable(c.OUT/'independent-verification.json',verification)
        text=report(result['summary']);c.atomic(c.DOC/'full-r3-source-evaluation-results.md',text.encode('utf8'))
        passed=True
    except BaseException as exc:
        error=dict(type=type(exc).__name__,message=str(exc),traceback=traceback.format_exc())
        clock.closing=True;c.immutable(c.OUT/'stop-record.json',dict(passed=False,error=error,old_stops_preserved=True,
            activity_seconds=clock.activity(),settings_changed=False))
    finally:
        clock.closing=True;gpu=mon.finish(windows)
        c.event(operation='evaluation_stage_terminal',passed=passed,full_transfer_complete=False,
            H_reads=0,query_pre_reads=0,target_U_training_numeric_reads=0)
        source=c.OUT/'logs'/(clock.session+'.jsonl');snap=c.OUT/'audit/sealed-access.jsonl'
        if c.fs(source).exists():c.atomic(snap,c.fs(source).read_bytes())
        terminal=dict(passed=passed,stage='classification-evaluation-only',source_evaluation_stage_complete=passed,
            full_diagnostic_experiment_complete=False,actual_H_completed=False,new_fits=0,new_generations=0,
            activity_seconds=clock.activity(),session_seconds=time.perf_counter()-started,
            access=dict(evaluation.COUNTERS),gpu=gpu,evaluation=result,independent_verification=verification,error=error,
            original_stop_preserved=True,full_transfer_resume_authorized=False)
        c.immutable(c.OUT/'terminal-summary.json',terminal)
        files=[c.OUT/'terminal-summary.json']
        for name in ('contract.json','inventory.json','execution.json','engineering-complete.json','models-complete.json',
                     'evaluation/complete.json','independent-verification.json','audit/sealed-access.jsonl','stop-record.json'):
            if c.fs(c.OUT/name).exists():files.append(c.OUT/name)
        paper=c.DOC/'full-r3-source-evaluation-results.md'
        if passed:files.append(paper)
        c.seal(c.OUT/('evaluation-stage-complete.json' if passed else 'stopped-complete.json'),files,
            execution_passed=passed,stage='classification-evaluation-only',full_diagnostic_experiment_complete=False,
            actual_H_completed=False,activity_seconds=clock.activity())
        clock.checkpoint('source-evaluation-stage-complete' if passed else 'stopped-closed')
        print(json.dumps(c.clean(dict(passed=passed,stage='classification-evaluation-only',error=error,
            activity_seconds=clock.activity(),access=dict(evaluation.COUNTERS))),ensure_ascii=False),flush=True)
    return 0 if passed else 2

if __name__=='__main__':raise SystemExit(main() if '--child' in sys.argv else launch())
