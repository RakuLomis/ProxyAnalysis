# CMA1：合法C内容外任务均值校正

当前状态（2026年10月20日复核）：**24任务先导训练完成，保守预计预算门未通过，完整实验未启动。**另发现P-GroupAlign匿名目标取数路径偏离计划，尚未修订。详见[先导结项与预算停止复核](pilot-stop-review-20261020.md)。本次检查未改设置或重启。

## 当前执行范围

本轮已经按2026年10月20日授权实施，使用Pytorch312与CUDA float64。代码位于`eval/c_mean_task_alignment/`，产物位于`outputs/c-mean-task-alignment-20261020/run-01/`。原CC1、PQ2和TD1的模型、预测及结果保持只读。

研究候选是原12维连接编码中心上的受限偏置，范围为`[-0.25, 0.25]^12`。最终仍从必要可行连接共同汇聚H96、T11和Q60，交给原政策LR；不是对167维摘要任意平移，也不增加分类网络。

新增三臂为P-Align、P-GroupAlign和G-Align。P-GroupAlign仍使用P生成核，仅新增校正目标改用同内容匿名组合，不能将它描述为整条管线完全不使用精确对应。

## 阶段与权限

执行顺序为：P0登记 → 合成工程验收 → 固定24任务先导 → 预算放行 → 补全180训练作用域并全局封存 → 独立C诊断 → 源内离线评分 → 完整H-post预测封存 → H标签评分 → 完整报告。

固定先导覆盖12个源内任务及12个正式角色，四部署与三遮蔽组全部保留。先导不读取query或实际H，不以局部F1或校正量非零作为推进门。

源内query-pre仅在全部模型封存后供离线生成与评分；不会回流训练或选择。实际H-pre、目标U训练数值和PCAP始终禁止。冻结教师本身见过合法C，因此这里只声称生成核对C内容外，不声称教师和整条管线都对C内容外。

## 数值与预算

- 先导累计活动上限1小时，全轮累计活动上限8小时。
- 保守预计总成本必须不超过6.4小时，才允许先导自动推进。
- 每轨迹至多97次候选评价，固定四档步长，不根据query/H追加搜索。
- 最终LR沿用原NR2、原L2与原坐标验收；偏置精确为零且训练指纹兼容时引用旧端点，不重新拟合制造差异。
- CUDA工程验收实测8-stream LR比串行快且数值完全重放，故启用8-stream并发。变长候选汇聚采用批量CUDA路径；未将未执行的CUDA Graph计作已启用优化。

## 已有工程证据

P0登记和合成工程验收已经通过。关键证据位于运行目录：

- `manifests/contract.json`、`manifests/execution-code.json`：科学合同与执行代码封存。
- `engineering/complete.json`：工程阶段总封存。
- `engineering/alignment-tests.json`：类别对比、匿名目标、目标独立重算、固定搜索与恢复检查。
- `engineering/kernel-tests.json`：原采样器零偏置重放、嵌套排除、变长汇聚及必要可行域检查。
- `engineering/LR-throughput.json`：串行/8-stream吞吐和数值重放。
- `pilot/budget.json`、`pilot/promotion.json`：仅在固定先导完成后生成；文件尚未形成时不能称预算已通过。

## 查看状态与结果

在仓库根目录运行：

```powershell
& 'D:/Tools/Anaconda/envs/Pytorch312/python.exe' eval/c_mean_task_alignment/run.py status
```

`progress.json`表示最新执行阶段；`cost-ledger.json`在阶段检查点保存累计活动成本；`failures/`保留停止原因；`completion.json`才表示完整实验及H评分结束。进度记录不是完成证明。

自动生成的完整报告为本目录下`complete-report-20261020.md`，包含设计、配置、步骤、校正轨迹、源内诊断、完整H结果和结论边界。尚未完成全轮时不得将部分产物写成最终业务收益。

主比较为P-Align分别对L-P、S、Raw、P-GroupAlign及G-Align；五项各99%内容簇bootstrap区间。C代价筛查相对S：总体不超过1个百分点，各部署不超过2个百分点。区间条件于当前固定模型和历史数据，不构成外部盲测。

预算、权限、来源或数值验收停止时保留原记录，不自动扩大预算、删控制、改阈值或重启。
