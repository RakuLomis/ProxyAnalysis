# CMA1 CR1：收尾接口修复与独立结项报告

## 结项结论

状态：`closeout_complete_scientific_outputs_preserved`。

原实验的业务计算、阶段封存和报告已完成；CR1 仅修复并验证完成通知与错误上报的记录接口，对既有封存形成独立关闭确认。**没有重训、重预测、重评分，没有改动模型、损失、数据权限、正则或数值验收门。**

原运行仍保持 `stopped`、`finalization.complete=false`，两处 TypeError、旧停止记录和审计缺口均原样保留。新状态不表示原 worker 当时正常退出，也不补造原 worker_done／worker_error 回执。

## 1. 修复内容

- 完成通知原先将调用者的 activity_seconds 与接口固定字段重复传给 dict。CR1 的 progress_record 单独构造规范字段，保留完整 reported_fields；权威计时不被调用者覆盖。
- 错误上报原先将消息已有的 cumulative_snapshot 再次显式传给 dict，掩盖了第一项异常。CR1 的 coordinator_record 单次合并，保留原消息；父计时权威，累计快照仍是累计快照，不重算为增量。
- 旧封存源码没有原位修改。新版本从已核验源码只提取两个函数 AST，仅替换两处消息记录构造器；模型、数值函数和训练入口不加载。
- 合成回归测试在独立目录完成：先重现旧错误，再验证新接口及持久回执。测试事件不是原运行的历史访问证据。

## 2. 既有产物核验

| 项目 | 本次核验结果 |
| --- | --- |
| 作用域 | 180，含 120 源内任务、60 正式角色 |
| 新方法物理 LR／校正端点 | 540／540，原验收记录全部合格 |
| 复用兼容索引 | 72 项，保持原字节、指纹与证书 |
| 正式 H 封存 | 七臂、10,080 行、480 不同访问、30 内容 |
| 原源码／历史保存证明 | SHA 核验通过 |
| 所核验文件 SHA | 4760 个路径通过，并于收尾复核不变 |
| 原输出目录清单 | 69993 个文件的路径、大小、mtime 保持不变 |
| 原 journal／回执 | 748 条连续哈希链／746 回执，逐项匹配 |
| 本次训练／预测／评分 | 0／0／0 |

六大科学封存、全部任务直接引用及模型／校正／轨迹、原报告已逐字节核验；深层 C-oof pool/cloud 继承原封存和兼容证明，未宣称重新扫描全部历史载荷。PT 只作 SHA 验证，未反序列化；没有运行 CUDA 或训练求解器。

原报告 SHA：`0dfce538239a67551e790b04f018172cfad82451b58ed914fa5a9f4720023b10`。五项正式比较、99% 区间、10,000 次内容 bootstrap 与 C 实践筛查原样保留，未重新计算。

## 3. 原结果未改变

P-Align 的正式 F1_U 为 86.1254%，L-P 为 85.8950%，S 为 84.1563%。P-Align−S 的预定区间为正；相对原 L-P、Raw 和组级对照的新增收益未建立。CR1 是工程结项，不改变这些科学结论。

注意 L-P 指 CC1 的 CC-P-V，不与旧 H96/PQ2 确定性 P-small 混称。

## 4. 停止与审计缺口继续保留

- 原完成通知的 activity_seconds 冲突、错误上报的 cumulative_snapshot 冲突及原 stopped 终态均不改写。
- 原 worker_done 和被接受的 worker_error 终态消息缺失；CR1 没有伪造或重发这些旧回执。
- 旧 IT1 的 16 项初始化访问日志缺口、此前中断／拒绝观察缺口不补造。
- 本次验证支持已有 API 日志与封存的一致性，不是 OS 级全访问证明；historical_access_audit_complete 仍为 false。
- 新 journal 只记录 CR1 当下的核验与关闭事件，与原 run_id 分开。

## 5. 活动记账

继承原终态文件及 stdout 中的最高已观察活动：23548.208176466 秒；不退回较早 completion 记录，不归零，不重计旧训练。

报告写入前本次 CR1 活动约 110.523 秒，累计观测约 23658.731 秒；最终观测以新目录 cost-ledger.json 为准，仍受原 37,800 秒（10.5 小时）上限约束。原进程退出尾差及本次最后写盘／退出尾差没有被伪造为精确计时。

## 6. 交付与复核

- 新代码：`eval/c_mean_task_alignment_closeout_cr1/`。
- 新合同：`plan/CMA1-closeout-CR1-interface-only-contract-20261021.md`。
- 新输出：`outputs/c-mean-task-alignment-20261020/closeout-cr1-01`。
- 核验文件：interface-tests.json、scientific-verification.json、original-journal-verification.json、preservation-verification.json、inherited-gaps.json。
- 新结项：completion.json、seal.json、journal.jsonl、receipts.json、cost-ledger.json。
- [原结果核查及完整业务分析](../engineering-r1/results-review-20261021.md)。

本报告和新结项是从既有封存派生的独立关闭记录，不属于原运行的报告封存，不替代或修改原失败终态。
