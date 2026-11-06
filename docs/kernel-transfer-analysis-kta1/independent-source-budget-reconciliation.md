# KTA1完整源内预算独立对账

只读取已封存计时、库存expected_rows及源码，不读取特征/模型张量或H，不训练、推理、评分或bootstrap。完整轮仍待用户授权。

## 工作量

120任务、960校准head、1,920个P/G池，最多19,200个核Ridge；600新科学LR、120必要Raw基线、1,440严格探针。
库存确认source18内容训练连接849,108、C12连接283,036。MIX/LOBO两次评价后T共566,072连接，S按全部18内容形成1,698,216连接上界。T/S为11,520/23,040个父访问云/每核输出；七输出合241,920个访问云，均非独立样本数量。

| 项 | 秒 | 小时 | 外推依据 |
|---|---:|---:|---|
|classification-fullC-M8|5604.54|1.557|max pilot source scope ×120|
|strict-probes|1805.41|0.502|max probe ×1440|
|C9-preparation-inclusive|4050.20|1.125|max C9 phase ×960; intentionally overlaps some probe/partial generation|
|M64-T-seven-outputs|5288.99|1.469|observed seconds/161 ×566072 connections|
|M64-S-seven-outputs|13754.75|3.821|observed seconds/364 ×1698216 all18-content upper-bound connections|
|encoded-paired-five-P|12210.38|3.392|five-stage sum/40 ×566072 connections|
|Z167-projection-perparent-T|1831.28|0.509|V2 seven-stage sum/4 ×11520 parents|
|Z167-projection-perparent-S|2782.87|0.773|V2 seven-stage sum/8 ×23040 parents|
|input-support|120.34|0.033|T/S respective per-connection rate|
|codec-trace|272.60|0.076|T/S respective per-connection rate|

未来已测项经验合计 **13.26小时**。C9准备项有意识保留与探针/缩减诊断重叠，非精确互斥分解。

## 推荐

- 已发生先导保守按完整获批1小时计入；physical向量账本未测预留15分钟，完整调度实施30分钟，统计/I/O/独立收尾30分钟。
- 含以上预留，经验累计 **15.51小时**；未来已测项乘1.5压力后的累计 **22.13小时**。
- 再将同类多臂按最慢臂外推、codec按最慢连接率外推的额外压力情景 **23.99小时**。
- 推荐累计硬上限 **30小时**、预计门 **24小时**，包含全部先导；不是实际H授权，也不是时间保证。

## 必须保留的限制

- V2逐父等权评分用于科学结果；V1混合袋评分只能作成本参考。
- 当前计划没有另外要求physical atomic逐连接CRPS/energy；若新增这一终点，需再加约3.4–3.6小时基础成本及压力并另登记。
- 仅测一个固定MIX/Wikipedia head；源上界、1.5倍压力和预留均不能构成严格时间上界。
- 原始complete_budget_not_yet_certified=False不能认证完整设计，保留旧值并以本对账明确范围。

## 必须采用的存储工程策略

- 当前F盘剩余约226.52GiB；按样本原始重复cloud的53.28MB×2880已约153GB，连接负载压力可能超过200GB。不能将全部核的latent/atomic重复落盘。
- 按content流式生成；保留M64访问Z167、四层账本及预测张量SHA/shape、seed、来源。在读取truth前提交预测摘要/张量身份，之后核验未改变。
- 写盘前维持至少50GiB空闲预留，空间不足则安全停止并封存，不改M、数学、风险或预测先于truth的顺序。

机器可读：`outputs/kernel-transfer-analysis-kta1/run-01/budget/independent-source-forecast.json`，SHA256 `b9ae36cb622c9a8d641dd8311fe027ef8dfc0cbd10409d60f40f1486bccaff60`。
