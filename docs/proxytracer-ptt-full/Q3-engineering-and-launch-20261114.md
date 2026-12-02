# PTT-Q3：访问级分类接口工程验收与正式启动

日期：2026-11-14。状态：冻结诊断、工程与预算验收已通过，正式B阶段训练已启动，尚无新的外层性能结论。

## 执行范围

VLESS全部120访问中的重复2／3／4训练90，重复1测试30；DOM5与URL30共用测试访问。原29字段、512包、五专家Full128、BN、质量和损失定义保持。新方法将分类头放在访问表征汇聚之后，训练与推理一致。

| 学习程序 | 旧逐包分类后汇聚 | 新访问表征汇聚后分类 |
|---|---|---|
| 纯post | S-L，Q1认证复用 | S-V，新训练 |
| 配对A100＋post微调 | P-L，Q2认证复用 | P-V，新训练 |

新增28条B管线；S保留B40／100／200候选，P保留B20／50／100候选。两配方、三内折完整选择，最终seed20261113。P-V只从已认证的A资产初始化，B阶段不读取pre。若最终U1资产缺失，仅按登记合同单独补一次A100，不制造无用途B轨迹。

## 已通过的验收

- 访问模型与梯度路径：4个tiny CUDA案例及真实五专家合成案例；新encoder与旧编码部分表征、BN和头前RNG一致；类别头每访问只执行／累计一次。
- 真实合法DOM内层B30：retain与two-pass最大梯度差1.3411e-7，最大一步参数差3.7113e-6，符合原atol／rtol=1e-4。BN、AdamW及含访问头dropout后的CPU／CUDA RNG一致。该临时retain峰值约6.19GiB，不是正式two-pass显存峰值。
- Reader16项权限合成通过；历史元数据认证确认post120＋训练pre90。访问级B和诊断Reader严格只读post；独立A初始化Reader只可读其训练成员，不能授权测试。
- A初始化／B-only身份、资产与端点验收10项合成、16个子场景通过；旧A按生产者原source身份核验，新B单独绑定源码，不删除source hash。
- 冻结诊断12项合成通过，真实执行完成Q1／Q2×DOM／URL四个旧模型×四种模式。只用训练post，原权重和BN状态精确不变，无优化更新；旧头直接读访问均值属于未适配诊断，不是新训练结果。
- 完整调度合成通过：24内层＋4最终、72 OOF块／2,160逻辑OOF行、4次六候选选择；两个最终模型均封存后才读测试post，两份预测均封存后才评分；局部退出／读回及独立收尾重放通过。

## 实测成本

四工程桶均采用Conservative配方，3次B更新，只用于合法训练数据的数值与计时，不作为生产初始化。

| 层级 | S-V第三步 | P-V第三步 |
|---|---:|---:|
| inner60训练访问 | 1.3190秒 | 1.2957秒 |
| final90训练访问 | 1.3111秒 | 1.2525秒 |

工程结束累计约23分51秒。按最大9,000次新B更新、最多补充100次A更新、1.35倍余量及收尾预留，累计保守预计约5小时31分钟。采用计划独立6小时硬限、4.8小时预警、15分钟收尾。旧21,694秒单列继承，不重开旧时钟。

正式首条任务已确认进入`DOM-SV-i2-U1-rate`，B400次更新的生产轨迹，`engineering_override=false`。新预期分数尚未产生；本轮会完整完成预登记两任务，不据冻结诊断或首个外层分数临时更换配置。

本轮仍是单外层重复的结构能力对照。完整VLESS四外折及其他部署的扩展预算在本轮结果与实测成本后单列，不把当前运行称为整个数据集完整性能。

## 产物

- [实施计划](F:/Program/VSCode/MyGit/ProxyAnalysis/plan/ProxyTracer-PTT-Q3-visit-readout-foundation-plan-20261114.md)
- [冻结诊断完成](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/proxytracer-ptt-full/q3/run-01/diagnostic/complete.json)
- [真实B30数值等价](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/proxytracer-ptt-full/q3/run-01/engineering/real-equivalence/complete.json)
- [工程与预算验收](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/proxytracer-ptt-full/q3/run-01/engineering/complete.json)
- [当前进度](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/proxytracer-ptt-full/q3/run-01/control/progress.json)
