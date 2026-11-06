# KTA1：固定12任务工程先导结项与完整源内预算建议

**结论：P0元数据认证、条件核与CUDA工程、固定12任务、数值重放及独立封存核验均已完成。完整120任务源内运行及实际H均未启动；下一节点为完整源内预算确认。**

## 1. 本轮检验什么

本轮将旧CC1核中“选定donor访问后均匀选连接”改为由入口Q10决定的连接概率，保持q3八内容、四次donor访问、原Ridge中心及整12维残差。研究问题是连接条件化是否改善C→U、目标入口→源入口的概率迁移，并最终改善真实post分类。当前只完成工程先导，尚不回答完整任务效力。

Q10为W/U/P/E上下行八个量，加packet方向段总数和unique-new-byte方向段总数，经log1p及当前训练full-center的前十维尺度变换。额外三个访问条件继续用于旧13输入中心与q3上下文，不额外用于连接带宽搜索。

raw12原子量仍为W/P/U/E/R_unique/R_packet六组上下行计数；167维仍为H96固定直方图、T11总量和Q60正支撑等权分位数。身份、URL、协议名和配对键用于范围认证及行清单，不作为167维数值模型输入。

## 2. 方法与公平对照

令旧中心m0、旧局部残差均值b0，新条件均值b1，delta=b1−b0；epsilon0/epsilon1分别为旧均匀和新条件整向量残差。
| 臂 | raw12编码生成式／用途 |
| --- | --- |
| S | 原强post风险与冻结参照 |
| Raw | 原small质量的直接pre补充，缺兼容历史模型而新增拟合 |
| K00P／K00G | 旧P/G核及原风险 |
| K10P | m0+delta+epsilon0−b0，仅均值 |
| K01P | m0+epsilon1−b1，仅中心化形状 |
| K11P | m0+delta+epsilon1−b1，固定主候选 |
| K11G | 相同条件结构的匿名组控制，post独立抽样 |
| K11Pperm | donor访问内Q10与整12维残差绑定置换，重算条件均值 |

K11Pperm只控制新增连接绑定，不代表整条管线完全不使用真实配对。均值恒等式只在编码空间成立，解码后的物理均值不事后锁回。

带宽采用固定种子2026110201抽2048对训练pre端点，端点按内容、访问、连接三级等权；h²为严格正平方距离的线性中位数。恒定训练Q10精确回到旧均匀核；非恒定而抽不到正距离则停止，不重抽。gamma固定1，无搜索。

## 3. 数据、权限与训练资源

本次为f0/i1四角色组×三个遮蔽组，共12个合法META任务。每任务两源144次真实训练访问、伪目标C四业务12内容48次访问；原query及实际H均未读取。任务重复、视图和端点不增加独立内容数。
| 风险 | 行数 | 构成 |
| --- | --- | --- |
| S | 336 | X144+A144+T48 |
| Raw | 480 | X144+A144+原pre144+T48 |
| P/G及五新臂 | 1488 | X144+A144+N(144父×8视图)+T48 |

每类质量1/6，总质量1。所有新核只替换N数值，N总质量1/30；保留原X/A/T、标签、t=4、small比例、尺度和L2=.0025。没有使用MUR重权、MoE/Fourier读出、GAN或新增神经分类头。

LR在CUDA float64上充分求解，复用既有1024 LBFGS+最多32 Newton政策；max_iter=4000、max_eval=20000，原坐标最大梯度≤1e−5、目标独立重放误差<1e−10，bias不正则。4个持久workers/streams，确定性、TF32关闭，Pandas/Arrow先于Torch。

## 4. 执行步骤与已完成范围

1. 认证120个META作用域、840个窄训练包、360个旧同风险参照；当前数值能力仅开放12先导作用域。
2. 冻结源码、合成CUDA及调度验收，验证旧路径、解析条件均值、四格公式、PERM/G独立性、质量守恒和安全退出。
3. 完成12任务九臂风险；逐个独立重放旧参照，充分拟合新增端点。
4. 四伪目标各取MIX0和LOBO0，共8个C9头；训练9内容、36访问，donor-LOCO再排除自身，最近内容数仍为8。
5. 重建16个P/G C9池，拟合8个严格探针：源侧排除当前内容，目标侧排除整个被诊断业务，先过滤后另建尺度。
6. 每头首个held内容的4访问完成M64袋诊断；补测首个固定头的T4/S8入口、七输出和四层成本。
7. 独立核验参数、源代码、权限日志和封存；72份新增风险逐字节匹配对应模型风险指纹。

| 产物 | 完成数量 | 解释 |
| --- | --- | --- |
| 九臂策略端点 | 108 | 12任务×9 |
| 新核科学LR | 60 | 五新臂×12 |
| 新增Raw基线LR | 12 | 不是历史复用 |
| 复用S/K00P/K00G | 36 | 原风险及参数认证后复用 |
| 严格探针LR | 8 | 另计，不藏入72 |
| 全部新增LR | 80 | 60+12+8 |
| C9核 | 16 | 8头×P/G |
| 核Ridge逻辑拟合 | 160 | 每核1个full+9个LOCO |
| 首轮M64评分单元 | 16 | 每代表头首held内容，K11P/G |
| 完整路径补测 | 14 | T/S×七输出 |
| 逐父M64重放行 | 84 | (T4+S8)×七输出，逐父后等权 |

## 5. 数值与代码验收结果

```json
{
  "passed": true,
  "K00_native_max_abs": 0.0,
  "original_coordinate_gradient_max": 9.979028389971764e-06,
  "objective_replay_max_error": 0.0,
  "active_K11_visit_occurrences": 1728,
  "K11_visit_occurrences": 1728,
  "M64_per_parent_equal_weight_replay": true,
  "original_pilot_and_v1_preserved": true
}
```

旧K00原材料在12任务的最大绝对误差均为0；新条件分支在1728个父访问出现次数上均产生非零解析均值位移，这只证明计算分支被使用，不证明业务效力。M² proper score独立合成枚举误差≤4.44e−16，条件均值独立枚举误差约1.8e−16。

全部108端点满足原梯度门，最大值约9.97903e−6；原风险目标重放误差为0。未放宽数值门。严格路径的P/G和逐连接truth能力分开；S及匿名G不被擅自赋予连接对应。

评分聚合记录：初版费用补测v1将同内容父访问拼成经验混合袋，这个分布评分有效，但含跨父self-pair项；不能冒充逐父M64评分。v2从原封存预测重放，逐父M64评分后等权，不重生成、不拟合，v1完全保留。完整运行采用v2逐父口径。主先导的早期袋评分仅作工程计时，不作完整统计结论。

首份自动报告中的forecast只外推了局部C9工作，其`complete_budget_not_yet_certified=false`不是完整预算通过。本结项以独立全工作量核算为准；原记录不改写，工作副本已修正该预算标注。

## 6. 实际耗时及CUDA

| 项目 | 实测 |
| --- | --- |
| 主数值driver | 571.09秒（约9分31秒） |
| 12任务合计 | 533.74秒 |
| 每任务范围 | 42.22—46.70秒 |
| 条件生成合计 | 373.37秒 |
| LR并行壁钟合计 | 53.49秒 |
| 8个C9头含探针/诊断 | 29.92秒 |
| 严格探针拟合合计 | 7.05秒（在C9头中） |
| 七输出T/S四层费用补测 | 8.17秒 |
| v2逐父评分回放 | 2.36秒 |
| GPU平均／峰值利用率 | 34.44%／89% |
| 设备级显存峰值 | 2205MiB |

GPU样本为设备级，不是进程独占读数；数值窗口均值约35.37%。当前耗时主体为许多小型条件概率、变长访问和采样操作及调度，LR仅占约53.5秒壁钟，因此显存未占满不能解释为未使用CUDA。没有通过增加无关并发或改精度追求占用率。

本结项前累计活动约53.23分钟，包含开发与全部核验，低于批准的60分钟。最终精确值见结项预算快照。

## 7. 完整源内预算建议

完整分析远大于120个分类任务：960个MIX/LOBO头、1920个P/G核、最多19200个核Ridge逻辑拟合、1440个严格探针；每头三个held内容、T与两源入口、七核输出，共241920个访问预测云。核评分不增加独立内容数。

按已认证包的行数，目标held连接出现次数566072；源入口使用全部18训练内容给出上界1698216（真正被评分的C12只占其子集），没有为估计预算读取未授权作用域的数值。逐连接M64评分是主要成本之一，不能沿用旧“数百个小LR”的时间估计。

```json
{
  "actual_H_included": false,
  "actual_H_reads": 0,
  "components": [
    {
      "formula": "max pilot source scope ×120",
      "name": "classification-fullC-M8",
      "seconds": 5604.536244012415
    },
    {
      "formula": "max probe ×1440",
      "name": "strict-probes",
      "seconds": 1805.4145438224077
    },
    {
      "formula": "max C9 phase ×960; intentionally overlaps some probe/partial generation",
      "name": "C9-preparation-inclusive",
      "seconds": 4050.202751979232
    },
    {
      "formula": "observed seconds/161 ×566072 connections",
      "name": "M64-T-seven-outputs",
      "seconds": 5288.990713750665
    },
    {
      "formula": "observed seconds/364 ×1698216 all18-content upper-bound connections",
      "name": "M64-S-seven-outputs",
      "seconds": 13754.745281021776
    },
    {
      "formula": "five-stage sum/40 ×566072 connections",
      "name": "encoded-paired-five-P",
      "seconds": 12210.37541067037
    },
    {
      "formula": "V2 seven-stage sum/4 ×11520 parents",
      "name": "Z167-projection-perparent-T",
      "seconds": 1831.2811191380024
    },
    {
      "formula": "V2 seven-stage sum/8 ×23040 parents",
      "name": "Z167-projection-perparent-S",
      "seconds": 2782.8705610334873
    },
    {
      "formula": "T/S respective per-connection rate",
      "name": "input-support",
      "seconds": 120.33713609353865
    },
    {
      "formula": "T/S respective per-connection rate",
      "name": "codec-trace",
      "seconds": 272.5965270906114
    }
  ],
  "conservative_cumulative_seconds": 79682.02543291876,
  "created_utc": "2026-11-02T09:41:41.773735+00:00",
  "empirical_cumulative_seconds": 55821.350288612506,
  "extra_worst_arm_stress_seconds": 86367.5480451564,
  "feature_or_parameter_tensor_reads": 0,
  "full_design_budget_certified": false,
  "full_round_authorized": false,
  "future_empirical_base_seconds": 47721.350288612506,
  "inputs": {
    "outputs/kernel-transfer-analysis-kta1/run-01/P0-P2-complete.json": "f206b9b23aee5197882dfa8deec859090d8b5f2930abb7144d18fa5eeb25bb3e",
    "outputs/kernel-transfer-analysis-kta1/run-01/cost-probe-parentmean-v2/complete.json": "490a21a353f3a1183ff3ae7edb6e369e34b4669ad489580639b588c84ed74bf6",
    "outputs/kernel-transfer-analysis-kta1/run-01/cost-probe-parentmean-v2/summary.json": "4b825bc132fcb1b6de5a16bd5ed25dedfac3cbf642b617919bf6d56331abfd5e",
    "outputs/kernel-transfer-analysis-kta1/run-01/cost-probe/complete.json": "afb855ebf792d08c5f63fd14167a11c99dcf0d0529f71de4a5a676490f87f93c",
    "outputs/kernel-transfer-analysis-kta1/run-01/cost-probe/summary.json": "f1ed734e755ca8b3baa33f4c7cc80ebdc0250b38b222802fcfe894cc8ea244e4",
    "outputs/kernel-transfer-analysis-kta1/run-01/inventory.json": "a8e78a6a86acd30beb86807305b540ead46141ba0b8f94c5911c83ea620815a6",
    "outputs/kernel-transfer-analysis-kta1/run-01/timing.json": "e364335926afcc00edcd4b0bdd83014959ba941dfca5c0847612866769e99933"
  },
  "limitations": [
    "One fixed MIX/Wikipedia cost head; not a runtime guarantee.",
    "Source connection bound uses all18 source train contents, larger than required C12.",
    "C9 inclusive allowance deliberately overlaps probe/partial-score costs.",
    "Only V2 per-parent scores belong to full scientific evaluation; V1 mixture score is cost-only.",
    "Physical atomic ledger/codec roundtrip/vectorized error has900s unmeasured reserve; no extra per-connection physical CRPS/energy is specified by current plan.",
    "If physical per-connection proper scores are added, add roughly3.4-3.6h base plus pressure and separately register scope/budget.",
    "No assumed faster implementation/cache-sharing discount.",
    "Original complete_budget_not_yet_certified=False remains an old partial-forecast field, not complete certification."
  ],
  "measured_activity_at_V2": 2775.0925936698914,
  "new_bootstrap": 0,
  "new_inference": 0,
  "new_scoring": 0,
  "new_training": 0,
  "observed_counts": {
    "S_connections": 364,
    "T_connections": 161,
    "paired_T_first_visit_connections": 40,
    "provenance": "root-reported pure workload counts from fixed cost probe, no tensor read by reviewer"
  },
  "passed": true,
  "pilot_activity_reserved_seconds": 3600,
  "pressure_multiplier": 1.5,
  "recommended_cumulative_hard_seconds": 108000,
  "recommended_forecast_gate_seconds": 86400,
  "reserves_seconds": {
    "full_scheduler_implementation": 1800,
    "statistics_IO_independent_closeout": 1800,
    "unmeasured_physical_vector_ledger": 900
  },
  "review_type": "independent-metadata-only-source-budget-proposal",
  "storage_policy": {
    "connection_upper_stress_may_exceed_GB": 200,
    "cost_v1_sample_duplicate_cloud_MB": 53.28,
    "do_not_duplicate_all_variant_latent_atomic_on_disk": true,
    "free_space_gate_and_safe_stop_required": true,
    "metadata_reported_free_GiB": 226.52,
    "minimum_free_reserve_GiB": 50,
    "retain_M64_Z167_and_layer_ledgers": true,
    "retain_pretruth_prediction_tensor_SHA_shape_seeds_provenance": true,
    "sample_scaled_2880_clouds_GB": 153.4464,
    "scientific_M_risk_math_and_order_unchanged": true,
    "stream_per_content": true,
    "verify_prediction_commit_unchanged_after_truth": true
  },
  "user_confirmation_required": true,
  "workload": {
    "C12_paired_rows": 283036,
    "M64_views": 15482880,
    "P_G_pools": 1920,
    "Raw_baseline_LR_max": 120,
    "S_connection_query_upper_bound": 1698216,
    "S_parent_queries": 23040,
    "T_connection_queries": 566072,
    "T_parent_queries": 11520,
    "calibration_heads": 960,
    "kernel_logical_Ridge_max": 19200,
    "kernel_outputs": 7,
    "new_scientific_LR_max": 600,
    "source_all18_rows": 849108,
    "source_tasks": 120,
    "strict_probes_max": 1440,
    "visit_clouds": 241920
  }
}
```

**建议下一合同仅批准完整120任务源内轮：累计硬上限30小时、保守预计门24小时，包含本次先导；到预计门或硬限按冻结政策安全停止，保留5分钟活动收尾预留。实际H仍需后续独立合同和预算。**

当前F盘剩余约226.52GiB。若全量复制本费用样本的latent/atomic重复副本，负载压力下可能超过可用空间。完整调度应逐内容流式计算，封存M64访问预测、各层账本、张量指纹/形状、随机种子及来源；先承诺预测再读truth，并复核预测未改动。避免为每臂重复永久保存可重建的raw12中间副本，固定至少50GiB可用空间保护。该存储政策不改变计算、M64或科学终点。

## 8. 当前能下什么结论

已经完成：新条件核具有可执行、可认证和可重放的实现；与原K00风险兼容；数值、权限及固定先导通过。
尚待完整源内：内容外/业务外、T/S入口及四层误差的完整比较，K11P相对L-P/S/Raw/G/PERM的五项正式业务比较，C代价和错误翻转。当前没有新的F1增益结论。
核概率迁移当前只允许held-C业务外代理；query-pre未获授权，不能写成已经直接验证真实U的条件核。原历史CMA1审计缺口和全部旧结果继续保留。

## 9. 主要文件

- 主工程报告：`docs/kernel-transfer-analysis-kta1/pilot-engineering-report.md`。
- 完整预算范围审阅：`docs/kernel-transfer-analysis-kta1/full-budget-scope-review.md`。
- 主封存：`outputs/kernel-transfer-analysis-kta1/run-01/P0-P2-complete.json`。
- 独立核验：`postrun-closeout/complete.json`；风险字节身份：`postrun-closeout/materials-complete.json`。
- 成本补测：`cost-probe/complete.json`；逐父重放：`cost-probe-parentmean-v2/complete.json`。
- 本次最终结项：`pilot-closeout-complete.json`，全部完整运行能力仍关闭。
