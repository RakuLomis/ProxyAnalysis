"""OSC1 P0-P2 reporting only; no query scoring or model selection."""
from __future__ import annotations
import common


def _duration(value):
    return 'NA' if value is None else f'{float(value):.3f}秒（{float(value)/60:.2f}分钟）'


def write_pilot(status,cfg,p0,timings,forecast,gpu,ledger,error):
    import pandas as pd
    root=common.OUT;doc=common.DOC;doc.mkdir(parents=True,exist_ok=True)
    events=common.read(root/'access-log.json')['records']
    forbidden=[e for e in events if e.get('operation') in ('source_query_post','source_query_label')]
    rows=['# OSC1 P0—P2工程、权限与预算先导报告','',
          '日期：2026-10-29。','',f'状态：**{status}**。完整源内实验未获授权、未启动；未读取query数值或评分。','',
          '## 1. 执行范围','',
          '保持基础CC1生成器、原结果、167维定义、原任务与训练质量不变。新增合法C的严格内容外生成／矩估计；固定RR类别位置的BW与等trace TC材料；同L／F凸读出。','',
          f'- P0训练账本：{p0.get("source_tasks",0) if p0 else 0}任务，{p0.get("rows",0) if p0 else 0}行。',
          f'- 固定先导完成：{len(timings)}/12任务。',
          f'- 本会话已记录新科学拟合：{sum(e.get("operation")=="new_scientific_fit" for e in events)}。',
          f'- 累计活动：{_duration(ledger["activity_seconds"])}；上限3600秒、收尾预留120秒。','',
          '## 2. 权限与来源','',
          '只开放原120源内任务的合法训练缓存及伪目标C；真实C边际用于新增OOF矩估计时有生成封存屏障。共同分类坐标此前合法使用C-post，未伪称全流程首次读取。',
          '源同连接pre/post身份没有新增。历史C原子包不因现场hash而取得历史认证；新增C-only投影沿认证原生特征SHA、固定Arrow条件及列投影产生独立包。',
          f'query-post／标签事件：{len(forbidden)}；实际H、query-pre及目标U训练数值没有开放读取入口。',
          '底层Arrow读取仅向生产器返回满足C协议／内容条件的列；文件hash读取是字节认证，不是解码禁用样本数值。','',
          '## 3. 工程验收与停止','']
    for path in sorted(common.fs(root/'engineering').glob('*.json')):
        v=common.read(path)
        if isinstance(v,dict) and 'passed' in v:rows.append(f'- `{path.name}`：passed={v["passed"]}。')
    if error:
        rows+=['',f'停止类型：`{error["type"]}`。',f'原因：{error["message"]}',
               '原停止记录位于本轮stops目录；现有已封存资产保留，不将停止视为业务负结果。']
    else:rows+=['','固定12任务完成；先导不计算F1，不用query成绩决定方法或预算。']
    rows+=['','## 4. CUDA与显存','',
           f'- 设备：{gpu.get("device")}。',f'- 利用率均值／峰值：{gpu.get("mean_utilization_percent")}／{gpu.get("max_utilization_percent")}% 。',
           f'- Torch峰值allocated／reserved：{gpu.get("torch_peak_allocated_MiB")}／{gpu.get("torch_peak_reserved_MiB")} MiB。',
           f'- 设备总占用峰值：{gpu.get("max_device_memory_MiB")} MiB；可能包括其他进程。',
           '四CUDA streams用于独立读出；认证、Parquet、包封存和大量小型GPU算子仍可能使总体GPU占用偏低。未通过改变模型、dtype或数值门追求占用。','',
           '## 5. 逐任务详细计时','',
           '| task | 实际伪目标部署 | C-LOCO秒 | 校准秒 | 总秒 | 本会话新拟合 |','| --- | --- | ---: | ---: | ---: | ---: |']
    for v in timings:
        rows.append(f'| {v["source_task_id"]} | {v["query_deployment"]} | {v["C_loco_seconds"]:.3f} | {v["calibration_seconds"]:.3f} | {v["scope_seconds"]:.3f} | {v["new_fits_this_session"]} |')
    stages=[]
    for path in sorted(common.fs(root/'stages').glob('*.json')):
        v=common.read(path);stages.append(v)
    rows+=['','### 阶段活动','', '| 阶段 | 状态 | 秒 |','| --- | --- | ---: |']
    for v in stages:rows.append(f'| {v["phase"]} | {v["status"]} | {v["seconds"]:.3f} |')
    rows+=['','## 6. 完整源内实验预算建议','']
    if forecast:
        rows += [f'剩余108任务保守预计：{_duration(forecast["remaining_conservative_seconds"])}。',
            f'包含已发生活动的累计保守预计：{_duration(forecast["cumulative_conservative_seconds"])}。',
            f'按预计门=0.8B，建议累计硬上限至少：{_duration(forecast["proposed_minimum_hard_seconds"])}。',
            '采用固定12任务中最慢总作用域×剩余任务×1.25，再加900秒推理／统计／收尾预留；保留冷缓存和已认证子核命中的差异。最终完整预算待用户确认。']
    else:rows += ['固定先导尚未完成，不能形成通过预算验收的完整源内时间承诺。已完成作用域计时保留；修复或续跑须继承累计预算，不能当作新1小时。']
    rows+=['','完整源内固定矩阵上限为1920新读出＋1920旧参照、3840物理端点、92160条物理预测；C-LOCO最多1440 held作用域／2880种类化生成作用域另计。',
           '本轮没有实际H、query评分、业务增益或最终F1结论。先导通过只证明实施与预算具备继续依据，不能预告分类成功。','']
    corrected=bool(cfg and cfg.get('_execution_selection_corrected'))
    if corrected:
        rows += ['','## 7. 调度接口修订与已发生工程开销','',
            '第一次执行沿用了旧STV先导成员，不能作为本计划的固定12任务验收。原执行、原报告与原回执保留；新调度严格采用f0、inner_index=0、四role_target×三mask。',
            '相同风险的兼容任务、C-LOCO和模型核验后复用；其余合法源内任务产物保留为额外工程产物，不计入正确先导的12任务数量。全部活动计入同一1小时预算。',
            'new_generations计数字段最初缺事件；本次改为按本轮C生成回执清点，来源清单在access-log.generated_receipts。没有将零计数解释为未生成。',
            '报告生成后的最后回执封存成本另列budget/closeout，后续累计预算取ledger与该尾部记账的最大核验值。']
    name='P0-P2-RR1-engineering-and-budget-report.md' if corrected else 'P0-P2-engineering-and-budget-report.md'
    common.textfile(doc/name,'\n'.join(rows))
    common.write(root/('pilot-RR1-status.json' if corrected else 'pilot-status.json'),dict(status=status,pilot_tasks=len(timings),activity_seconds=ledger['activity_seconds'],
        full_authorized=False,query_numeric_reads=0,error=error,forecast=forecast))
