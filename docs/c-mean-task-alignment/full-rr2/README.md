# CMA1完整恢复运行索引

本轮科学合同不变，用户已批准完整累计10.5小时上限与8.4小时保守预计门。

## 当前运行

当前续跑为`outputs/c-mean-task-alignment-20261020/full-rr2-r1-01/`，入口为`eval/c_mean_task_alignment_full_rr2_r1/`。启动工程及预计门已经通过，按原登记顺序补全剩余作用域。

- [完整恢复合同](../../../plan/CMA1-IT1-RR1-full-recovery-contract-20261021.md)
- [工程R1附录](../../../plan/CMA1-full-RR2-engineering-R1-authorization-index-recovery-20261021.md)
- [实时协调器状态](../../../outputs/c-mean-task-alignment-20261020/full-rr2-r1-01/coordinator-state.json)
- [累计活动账本](../../../outputs/c-mean-task-alignment-20261020/full-rr2-r1-01/cost-ledger.json)
- [新恢复准入预计](../../../outputs/c-mean-task-alignment-20261020/full-rr2-r1-01/budget/recovery-estimate.json)
- [最新滚动预计（完成波次后更新）](../../../outputs/c-mean-task-alignment-20261020/full-rr2-r1-01/budget/rolling-estimate.json)
- [72端点复用证明](../../../outputs/c-mean-task-alignment-20261020/full-rr2-r1-01/compatibility/reuse-complete.json)

权威终态为当前运行的`cost-ledger.json`、`finalization.json`及模型/预测/评分封存链，不以本索引或启动shell的退出码代替验收。运行仍在进行时，不能把已完成子集当作完整业务结果。

## 保留的初次停止

`full-rr2-01`停止在原科学计划SHA未并入协调器白名单的工程索引漏项，未开始新增科学作用域。其代码、停止、账本及未提交工程观察限制保留，不改判成功。

[初次启动停止分析](startup-stop-analysis-20261021.md)说明了18.51秒活动继承和原有审计缺口。工程R1只补齐已认证计划条目并持久保存此后的拒绝观察，没有扩展数据权限或改变模型/数值门。

## 固定后续顺序

全部180作用域/540逻辑模型端点封存 → C M64诊断 → 全源内预测封存 → 源内标签评分 → 全H-post预测封存 → H标签评分 → 详细报告。72项为继承，不是本轮新拟合；最多468项新增物理LR，合法零校正别名另计。

出现合同、SHA、权限、数值验收或预算问题时调度器停止、保存前缀，不自动放宽设置。旧IT1的16项日志缺口及初次启动未提交工程观察不会由新日志追溯填补。
