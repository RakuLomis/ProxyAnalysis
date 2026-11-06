# GCA1：冻结生成竞争诊断——P0/P1工程先导报告

日期：2026-11-04。固定12角色先导已完成。完整120角色及真实query对齐尚未启动，等待完整轮预算确认。

## 1. 研究问题与当前结论

本轮检验NLS1低温政策在生成槽中加强的具体类别竞争，是否对应真实post任务。当前只完成训练侧工程、原材料认证及冻结前向；没有读取query预测数值，不能在本报告给出竞争对齐或业务有效性结论。

同一冻结模型下正温度缩放不改变最高类别或最高错类；新账本区分条件错类份额、实际错类logit梯度质量、正负变化与父级汇总。训练源父和内容外query不作逐访问配对。

## 2. 固定设计与实际完成

|项目|完成情况|
|---|---|
|元数据范围|120角色、七管线840个端点引用；A1仅元数据认证|
|真实数值范围|原outer=0、inner_index=1固定12角色|
|每角色组合|三核自身A0＋K00接收K11/PERM，共5组合|
|冻结N前向|60次，每次1152行；每个logits同时计算τ=1/0.25|
|紧凑行记录|69,120行|
|父级记录|8,640行|
|类对分层记录|5,400行：每角色5组合×30有向类对×all/correct/wrong|
|训练材料|原1488行：X144/A144/N1152/T48；原N质量1/30|
|表示/分类器|167维H96/T11/Q60；原六类线性A0冻结|
|模型/损失/质量|不修改；0训练、0生成、0query前向|

## 3. 来源、权限与验收

NLS1最终封存→完整完成链→模型注册表及原材料生产者认证通过。K00原风险逐位指纹、K11/PERM保存M8、mu/scale、父/view成员与原质量均闭合。原材料全局封存的历史审计缺口继续保留，不补写旧记录。

使用诊断专用窄reader，只打开固定12角色的原source/C训练包、P_N及三A0参数。未调用旧完整训练入口。各角色输出经完成封存后独立读回，行/父/类对计数与固定身份核验通过。

|读取/执行计数|实际值|
|---|---|
|training_tensor_reads|12|
|training_identity_reads|36|
|native_M8_reads|12|
|material_tensor_reads|12|
|model_tensor_reads|36|
|training_role_reads|12|
|A1_model_tensor_reads|0|
|source_query_post_reads|0|
|source_query_label_reads|0|
|existing_prediction_reads|0|
|H_reads|0|
|query_pre_reads|0|
|target_U_training_numeric_reads|0|
|new_generation|0|
|new_fits|0|

数值与合成验收详情见engineering.json及每角色summary.json。固定点梯度使用原外乘温度损失定义；逐父加和、逐类错类压力、总参数梯度、loss和CPU/CUDA对照按1e−10门核验。

## 4. 分阶段计时与CUDA

|阶段|墙钟秒|
|---|---|
|P0-completed-source-metadata|8.758|
|P1-synthetic-CUDA-engineering|6.086|
|P1-fixed12-frozen-N-only|17.521|
|程序主体|32.463|
|本文生成前累计活动|856.332|

CUDA float64、四持久streams；数值批次窗口GPU平均32.778%、峰值70.000%，显存采样峰值1323.000 MiB。设备采样不等于进程独占；窗口较短时样本数有限。

累计活动包含开发、认证、合成验收、真实冻结计算和结项；子进程墙钟不等于全部活动。阶段内任务可能并行，不将任务时长之和再次加入墙钟。

## 5. 完整轮预算建议

剩余108角色保守加载约71.3秒，数值约140.3秒，写盘/独立读回约47.3秒。另对完整控制器、封存query解码、对齐与内容敏感性、图表及收尾保留明确的未实测额度。

保守预计剩余约31.3分钟，累计约45.6分钟。建议累计2小时硬上限、1.6小时预计门，包含全部已发生先导活动；是否继续须用户确认。预算不保证完成，未来按最新关闭累计继承，不计等待确认时间。

## 6. 下一阶段与边界

确认后核验复用12份角色结果，只补108角色；全部训练竞争账本封存后，才解码已有source-query评分表。随后展开具体类对、独立内容支持、分布重叠/JS、共同有效集合与实际端点margin，不读取query特征或重新推理。

本阶段没有实际H、H-pre、query-pre和目标U训练数值，没有新F1或显著性区间。未来仍只有18个不同query内容、288次访问；角色事件和M8不是独立样本。

## 7. 产物

- [实施计划](F:/Program/VSCode/MyGit/ProxyAnalysis/plan/GCA1-generated-real-competition-alignment-diagnostic-plan-20261104.md)。
- [先导汇总](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/generated-competition-alignment-gca1/run-01/pilot-summary.json)、[工程验收](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/generated-competition-alignment-gca1/run-01/engineering.json)。
- [先导封存](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/generated-competition-alignment-gca1/run-01/pilot-complete.json)、[预算建议](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/generated-competition-alignment-gca1/run-01/full-budget-recommendation.json)。
