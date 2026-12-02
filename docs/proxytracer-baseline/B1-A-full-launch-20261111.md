# B1-A完整统计轮启动记录

合同封存时间：2026-11-11T19:07:54.763152+08:00（Asia/Shanghai）。

用户批准累计15小时硬上限、12小时保守预计门，包含全部先导与5分钟收尾。模型、损失、权限和数值门保持已验收版本。序列B1-B未启动。

本次继承累计活动2588.766秒；用户确认等待时间已排除。接续准备的保守计费和实测计时保存在新的交接收据中。

40条神经候选和40个LR经过认证后复用；完整目标为3600个内层神经候选、1200个内层LR、600个最终神经模型、80个最终LR和32640条逻辑预测。

启动检查时阶段为inner-neural，内层神经完成150/3600，累计预计11.87小时。此为启动状态快照，后续以运行目录进度和完成/停止收据为准。

顺序：内层与选择封存→全部680模型封存→外层post预测→全部预测封存→标签评分。

- [实际运行合同](../../outputs/proxytracer-baseline/run-01/stat/full/a01/contract.json)
- [实时进度](../../outputs/proxytracer-baseline/run-01/stat/full/a01/progress.json)
- [恢复合同](../../plan/ProxyTracer-B1-A-full-recovery-contract-20261111.md)
- [工程报告](B1-A-P0-P2-engineering-and-budget-20261111.md)
