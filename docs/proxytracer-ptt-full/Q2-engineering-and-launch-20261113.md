# PTT-Q2配对实验：工程通过与正式启动

日期：2026-11-13。状态：正式训练已启动，尚无Q2最终性能。

Q1是纯post Full-SUP。Q2执行用户要求的原Full-P：合法训练pre/post关联预训练100轮，然后仅用post标签全参数微调，三内折选择20／50／100轮。VLESS、30内容、90训练／30测试父访问、5域名与30URL两个任务、原模型及BN／采样均不变。测试pre禁止。

工程验收：

- 训练pre/post读取与历史认证19项合成通过；新增30份合法训练pre缓存，训练双侧90访问共180份raw cache。
- Stage A资产及来源复用14项合成通过；损失／评分数学验收通过。
- 两任务完整模拟调度12内层＋2最终、36 OOF块、1,080逻辑OOF行、封存与恢复屏障通过。一个合成文件名恢复问题已在正式冻结前修正，旧合成目录保留。
- 实际CUDA工程inner／final各3次A更新和2次B更新；这些短端点不用于正式初始化。
- 两个masked pair的pre／post聚合表征均收到有限非零梯度。
- 实际5／30类模型的892个非类别头状态张量初始化精确相同，符合跨任务共享A资产的前提；生产复用还逐项核对训练成员、raw、codec、source、seed、recipe和执行方式。

| 层级 | A第三固定更新 | B第二固定更新 |
|---|---:|---:|
| inner60访问 | 6.8958秒 | 0.9183秒 |
| final90访问 | 10.5972秒 | 0.9325秒 |

工程结束累计约24分47秒，已包含开发与认证。按各层级及兼容复用估计，剩余约2—3小时；统一最慢桶、最多8个A资产、最大B预算及1.5倍余量的保守累计预计约5小时22分钟。6小时硬上限、4.8小时预警、15分钟收尾。旧Q1＋旧工程12,353秒独立继承，不重开旧时钟。

正式首任务已确认：`DOM-i2-U1-rate`，`Full-P`、A阶段100完整epoch、`engineering_override=false`。后台协调器会按冻结配置完成DOM和URL，并在各自模型封存后使用post预测和评分。

比较对象为Q2 Full-P、Q1 Full-SUP、匹配STAT178-LR。单P对SUP的结果同时包含额外预训练与双侧监督影响，不能独立归因于精确身份；本轮不新增PostSSL／Group完整矩阵。

产物：

- [实施合同](F:/Program/VSCode/MyGit/ProxyAnalysis/plan/ProxyTracer-PTT-Q2-paired-short-cycle-plan-20261113.md)
- [工程完成封存](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/proxytracer-ptt-full/q2/run-01/engineering/complete.json)
- [当前进度](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/proxytracer-ptt-full/q2/run-01/control/progress.json)
- [执行宿主记录](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/proxytracer-ptt-full/q2/run-01/control/execution-host.json)

启动时未改Q1模型、预测或报告。若协调器意外停止，保留停止记录与合格端点后进行有限恢复，不直接覆盖本次launcher的独占process／closeout记录。
