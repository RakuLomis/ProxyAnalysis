"""Stdlib-only report from accepted MUR1 pilot receipts; no observations."""
from __future__ import annotations
from pathlib import Path
import datetime as dt
import hashlib
import json
import statistics
import time
import common as c

def main():
    out=c.OUT;receipt=c.read(out/'P0-P2-complete.json');ind=c.read(out/'independent-closeout.json')
    c.require(receipt['passed'] and ind['passed'] and c.sha(out/'P0-P2-complete.json')==ind['pilot_complete_sha256'],'independently verified receipt')
    s=c.read(out/'P0-P2-summary.json');a=c.read(out/'P0-P2-acceptance.json');f=c.read(out/'P0-P2-forecast.json')
    t=c.read(out/'P0-P2-timing.json');rows=c.read(out/'P2-endpoint-registry.json')['endpoints'];session=ind['session']
    syn=c.read(out/'synthetic'/('acceptance-'+session+'.json'));soft=syn['soft'];g=s['gpu']
    runtime=c.read(out/'runtime'/('environment-'+session+'.json'))
    new=[e for e in rows if not e.get('exact_historical_alias',False)]
    data=dict(passed=True,created_utc=dt.datetime.now(dt.timezone.utc).isoformat(),pilot_receipt_sha256=c.sha(out/'P0-P2-complete.json'),independent_receipt_sha256=c.sha(out/'independent-closeout.json'),acceptance=a,runtime=runtime,forecast=f,gpu=g,phases=t['phases'],scopes=t['scopes'],synthetic= syn,full_authorized=False)
    doc=c.DOC/'P0-P2-verified-engineering-report.md'
    active=time.time()-c.read(out/'budget/start.json')['started_unix']
    typical=f['typical_remaining_seconds'];cons=f['conservative_remaining_seconds']
    lines=['# MUR1 P0—P2：经独立核验的工程、CUDA与预算报告','',
      '日期：2026-10-31。状态：**先导完成，独立核验通过；完整轮未启动。**','',
      '## 1. 结论与本轮产物','',
      f"完成12个source任务与12个outer角色，共204个逻辑端点：132个新的科学LR端点、72个历史模型/均匀分支逻辑别名。最终成功执行新拟合124个，另8个此前已通过原数值门的source端点经核验复用。",
      f"统一运行封存时累计活动{s['activity_seconds']/60:.2f}分钟，独立核验时累计{ind['active_seconds_at_independent_closeout']/60:.2f}分钟；本补充报告写入前累计{active/60:.2f}分钟。1小时上限包含编码、两次工程停止、修复、运行及收尾。最终累计值另封存在`budget/final-closeout.json`。",
      '没有读取实际H、任何source-query数值或标签、query-pre、目标U训练数值；没有拟合CC1、重采样新M8或改写旧结果。本轮不产生新的业务F1/CE/Brier结论。','',
      '## 2. 固定实验设计','',
      '| 项目 | 配置 |','|---|---|',
      '| 数据/单位 | Extend四个TCP部署SS/VLESS/Trojan/VMess；分类单位为父访问 |',
      '| 表示/模型 | Z167-POS=H96+T11+Q60-POS；167→6线性softmax |',
      '| 平台 | 原L-P-4：C1/D05/BOLD/MN，native M8、OLD风险 |',
      '| 每个C业务内部 | X 1/4，CORAL 9/40，真实目标C 1/2，生成1/40 |',
      '| 每个U业务内部 | X 1/2，CORAL 9/20，生成1/20 |',
      '| 全局硬质量 | 每业务1/6，总质量1，生成总质量1/30 |',
      '| 重加权 | ψ∈{−1,0,+1}，同父M8共同权重，最终比值[0.5,1.5] |',
      '| 保护 | 冻结同资源S4；仅X/T，每类1/6，C源:目标1:2 |',
      '| KL | τ=0或0.05，方向KL(pS||pθ)，无新增温度 |',
      '| 正则/求解 | t=4，W L2=.0025，bias不罚，原NR2政策 |','',
      '真实槽X/A/T的数值与逐行质量保持；native生成向量不变，只有生成槽内部的父质量会变化。因此重加权可改变加权均值/形状，不能称为不改变分布。','',
      '## 3. 先导矩阵与后续完整矩阵的区别','',
      '| 部分 | 作用域 | 逻辑端点 | 新LR端点 | 旧别名 |','|---|---:|---:|---:|---:|',
      '| source工程候选 | 12：f0/i0×4实际排除部署×3遮蔽 | 108 | 72 | 36 |',
      '| outer工程候选 | 12：f0×4实际目标部署×3遮蔽 | 96 | 60 | 36 |',
      '| 合计 | 24 | 204 | 132 | 72 |','',
      'source为P效用、G效用、普通source-post难度三个家族、各三点ψ、τ=0。outer为均匀P+KL、固定+1的P/G/难度/置换四个KL工程点，加P00/G00/S4三个旧参照。工程+1不是通过query挑选的获胜政策。',
      '完整轮才会运行120个META开发任务，按20组(f,实际排除目标)分别选择三个家族政策；然后完成60角色、固定九臂及八项H比较。本先导既没有选择ψ，也没有读取实际H来决定是否继续。','',
      '## 4. 执行步骤与工程修订记录','',
      '1. 从固定RFD1 complete SHA逐层认证full合同、模型registry、180作用域材料及540个参考引用，未现场补数值白名单。',
      '2. 以scope.sources×train_contents先过滤，仅投影session/部署/内容/业务/重复身份字段，建立全六类pre/post不透明令牌桥。source144父、outer288父；均验证P/G全M8和原真实源post一一对应。',
      '3. 合成核验权限、最终权重界、单元/类质量、M8、保护集和置换；单独核验新KL软目标原式/折叠、解析/AD梯度、Hessian和CUDA64。',
      '4. 源码冻结后运行固定先导。所有新端点从原零初始化充分求解，旧均匀分支直接别名复用。',
      '5. 全24作用域再次只读加载，重新核验原坐标目标/梯度；新增拟合为0，全部原封存SHA保持。',
      '6. 独立stdlib进程验证546个封存成员、204逻辑端点及原RFD1完成SHA，未加载模型张量、重新推理或评分。','',
      '| 工程事件 | 原因/处理 | 证据保留 |','|---|---|---|',
      '| 沙箱内启动合成停止 | Path.resolve(strict=True)触发WinError 5；相同监督器在沙箱作业外成功重放0/7退出码 | launcher-sandbox-synthetic停止记录和成功重放日志均保留 |',
      '| pilot-01在P0停止 | source侧表有passed字段，outer旧CC1侧表没有；按已认证生产者schema识别，原SHA/任务/采样/行数门不变，显式失败仍拒绝 | 原快照、停止、报告已归档 |',
      '| pilot-02安全停止 | 独立复核发现置换seed派生与登记公式不一致；在outer拟合前停止，改为规范JSON的SHA前16位 | 旧快照/停止保留；此前8个兼容source端点独立核验复用 |',
      '| 恢复接口收紧 | 只读恢复在任何fit前检查完整端点；科学端点数与实际本次fit数分开；原拟合时长用于外推 | 每次attempt独立归档，预算原点不重置 |','',
      '未对模型、损失权重、数据权限、CC1或数值门作科学修订。原中断中未封存求解的逐启动计数没有单独完备日志，不能伪造为全部接受或零成本；其活动时间全部已计入累计预算，后续正式调度应补逐fit开始/失败事件。','',
      '## 5. 数值验收结果','',
      '| 验收项 | 实测 | 原门/含义 |','|---|---:|---|',
      f"| 204端点最大原坐标梯度 | {a['max_original_gradient']:.12g} | ≤1e-5 |",
      f"| 最大原目标独立重放误差 | {a['max_objective_replay_error']:.6g} | <1e-10 |",
      f"| 最大梯度独立重放误差 | {a['max_gradient_replay_error']:.6g} | <1e-10 |",
      f"| 合成原式/折叠KL目标差 | {soft['original_folded_objective_error']:.6g} | 参考熵常数符号、未除1+τ |",
      f"| 合成CPU/CUDA Hessian差 | {soft['Hessian_CPU_CUDA_error']:.6g} | 独立数值一致性 |",
      f"| 合成Hessian-vector误差 | {soft['hessian_vector_error']:.6g} | 独立方向核验 |",
      f"| 合成人工Newton收尾 | {soft['synthetic_newton_updates']}步，终态梯度{soft['synthetic_newton_final_gradient']:.6g} | 二阶路径受原门控制 |",
      '| 真实先导Newton使用 | 0 | 所有真实先导均由原LBFGS达到原梯度门 |',
      '| 原点重放 | 精确旧参数/风险别名 | 不重新拟合或重标基线 |',
      '| 只读恢复 | 新增fit=0 | 24作用域全部通过 |','',
      '132为接受的新科学LR端点，不包括合成拟合。两次封存合成验收各执行1个完整人工软目标fit（合计2个），以及各自人工Newton路径；不当成真实业务模型。',
      '新软目标J仍为硬标签CE+0.05·KL+原W L2。折叠数据质量为1.05，独立目标重放包含教师熵常数；bias没有新增惩罚。','',
      '## 6. CUDA实测与利用率解释','',
      f"运行环境：Python/Pytorch312，Torch {runtime['torch']}，CUDA {runtime['cuda']}，{runtime['device']}；pandas {runtime['pandas']}、Arrow {runtime['pyarrow']}、NumPy {runtime['numpy']}。未安装或升级依赖。",
      '| 指标 | 实测 |','|---|---:|',
      f"| 最终成功worker整卡平均GPU利用率 | {g['utilization_mean']:.2f}% |",
      f"| 拟合窗口整卡平均利用率 | {g['fit_utilization_mean']:.2f}% |",
      f"| 整卡峰值利用率 | {g['utilization_peak']:.0f}% |",
      f"| 设备显存峰值 | {g['device_memory_peak_MiB']/1024:.3f}GiB |",
      f"| Torch allocated峰值 | {g['allocated_peak_MiB']/1024:.3f}GiB |",
      f"| Torch reserved峰值 | {g['reserved_peak_MiB']/1024:.3f}GiB |",
      f"| 全过程/拟合窗口采样数 | {g['samples']} / {g['fit_samples']} |",'',
      '本轮使用四个独立CUDA流并发；真实拟合、teacher前向和原目标验收均为CUDA float64。整卡指标含桌面和其他负载；没有进程级利用率分离。采样覆盖成功worker的217秒执行窗口，编码、手工合成启动及早先停止另有记录，不能把39%直接称为本进程独占利用率。',
      '全过程平均低于拟合窗口，主要因为元数据认证、父级身份/质量检查、权重构建、文件封存和只读恢复不持续执行大型GPU算子。小LR还包含线搜索和原坐标验收的CPU/GPU同步。',
      '未扩大模型或换float32来填满显存，也未未经验证改为八流/CUDA Graph。进一步工程提效优先缓存每scope分数与分组索引、减少标量同步和重复认证，必须先证明风险逐位一致；当前吞吐已足以完成登记规模。','',
      '## 7. 详细计时','', '| 最终成功worker阶段 | 秒 |','|---|---:|']
    for p in t['phases']:lines.append(f"| {p['phase']} | {p['seconds']:.3f} |")
    lines+=['','| 层级 | 作用域 | 准备秒 | 并发fit墙钟秒 | 其他构建/封存秒 | 单模型中位秒 | 最大LBFGS更新 |','|---|---:|---:|---:|---:|---:|---:|']
    for level in ['source','outer']:
        sc=[r for r in t['scopes'] if r['level']==level];er=[e for e in new if e['level']==level]
        prep=sum(r['prepare_seconds'] for r in sc);fw=sum(r['fit_wall_seconds'] for r in sc);other=sum(r['total_seconds'] for r in sc)-prep-fw
        lines.append(f"| {level} | {len(sc)} | {prep:.3f} | {fw:.3f} | {other:.3f} | {statistics.median(e['optimizer_seconds'] for e in er):.3f} | {max(e['lbfgs_updates'] for e in er)} |")
    lines+=['','逐作用域计时：','', '| 作用域 | 总秒 | 准备秒 | fit墙钟秒 | 本次新fit |','|---|---:|---:|---:|---:|']
    for r in t['scopes']:lines.append(f"| `{r['scope_id']}` | {r['total_seconds']:.3f} | {r['prepare_seconds']:.3f} | {r['fit_wall_seconds']:.3f} | {r['new_fits']} |")
    lines+=['','每个模型原始耗时取封存optimizer日志；复用端点显示原拟合时长，当前读回耗时另外计入scope墙钟，不将其当新训练成本。不同流的模型时长有重叠，不能简单相加充当整轮墙钟。','',
      '## 8. 完整轮预算建议','',
      f"剩余最多996个科学新fit：648个source-hard、60个outer-hard、288个outer-soft。已确保可复用84个先导科学端点（72个source候选+12个P01）；另48个outer固定+1工程点是否复用取决于最终政策方向，当前保守外推完全不假设它们复用。",
      f"- 常见剩余预计：**{typical/60:.1f}分钟**。",
      f"- 保守剩余预计：**{cons/60:.1f}分钟**，包含加载、META选择/推理、H预测、统计及收尾；另加20%不确定性余量已包含在此数值。",
      f"- 按统一封存时点计算，保守累计预计{f['conservative_cumulative_seconds']/60:.1f}分钟；加上后续独立核验/报告活动，最终建议以新封存`budget/final-closeout.json`的累计作为恢复原点。",
      '- 按计划建议完整轮累计硬上限8小时、保守预计门6.4小时，包含本先导；这是安全上限，**不是预计还要运行8小时**。若希望更紧的预算，可在最终累计和47分钟保守剩余基础上再定，但当前不自动获得任何完整轮预算。','',
      '## 9. 完整轮的准入条件与边界','',
      '工程与预算先导通过，不代表材料政策有效。后续须另建完整恢复合同，继承最终累计，按风险指纹/教师/质量/数值资格复用端点；补齐逐fit开始/失败审计，冻结新完整调度代码。',
      'P/G/普通难度各自三点政策只能在同(f,excluded目标)的6个META任务选择，选后source成绩只作开发反馈。完整outer全部模型封存后才允许H-post；所有H预测封存后才读取H标签。',
      '主候选P11及九臂、八比较保持。不能因某部署或某source政策分数更好临时删臂、改变τ、回选H最优模型或将历史H改称外部盲测。',
      '结论：**可以进入等待用户确认完整预算的节点。当前尚无新增下游效力结论。**','',
      '## 10. 可追溯文件','',
      '- 工程主封存：`outputs/material-utility-reference-mur1/run-01/P0-P2-complete.json`。',
      '- 独立结项：同目录`independent-closeout.json`，验证546个封存成员。',
      '- 逐模型/权重/桥：同目录`scopes/`及`P2-endpoint-registry.json`。',
      '- 所有停止：同目录`stops/`；每次summary/report：`attempts/`；启动/退出：`launcher/`。',
      '- 运行环境/数值/GPU：同目录`runtime/`；累计：`budget/`；最终报告派生依据：`verified-report-evidence.json`。','']
    c.atomic(doc,'\n'.join(lines).encode('utf-8'));c.write(out/'verified-report-evidence.json',data)
    finalactive=time.time()-c.read(out/'budget/start.json')['started_unix'];c.require(finalactive<3600,'report closeout within original hour')
    ledger=dict(passed=True,status='pilot_independently_complete_full_confirmation_required',activity_seconds=finalactive,hard_seconds=3600,remaining_pilot_seconds=3600-finalactive,full_authorized=False,original_budget_start_sha256=c.sha(out/'budget/start.json'),pilot_worker_complete_activity_seconds=s['activity_seconds'],independent_closeout_activity_seconds=ind['active_seconds_at_independent_closeout'],original_forecast_sha256=c.sha(out/'P0-P2-forecast.json'),updated_conservative_cumulative_seconds=finalactive+cons,confirmation_idle_excluded_after_this_receipt=True)
    c.write(out/'budget/final-closeout.json',ledger);c.write(out/'budget/latest.json',ledger)
    c.seal(out/'verified-closeout-complete.json',[out/'P0-P2-complete.json',out/'independent-closeout.json',out/'verified-report-evidence.json',out/'budget/final-closeout.json',doc,Path(__file__),c.ROOT/'eval/material_utility_reference_mur1/independent_closeout.py'],full_authorized=False,activity_seconds=finalactive,report=c.rel(doc))
    print(json.dumps(dict(passed=True,report=c.rel(doc),activity_seconds=finalactive,conservative_remaining_minutes=cons/60,full_started=False),ensure_ascii=False))

if __name__=='__main__':main()
