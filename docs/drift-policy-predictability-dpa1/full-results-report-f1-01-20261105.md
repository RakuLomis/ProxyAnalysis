# DPA1 漂移增量的预判验证

固定 Q3 规则在 360 个角色中启用 K11P 243 次。轮换矩阵中规则的 $F1_U$ 为 81.36%，相对 Always-K00 为 -0.073 pp，相对 Always-K11 为 -0.055 pp。

## 规则和评价范围

用目标 C 的 48 次训练 pre 访问确定三维 Q3 边际范围。源 U 父访问的三维均在范围内时计为覆盖。分别计算两个源部署和两个 U 业务构成的四个小格，每格 3 个内容各 4 次访问。四个覆盖率的最小值达到 0.5 时，该角色选择 K11P，其余角色选择 K00P。三项条件分别是连接数、总唯一字节的 log1p，以及下行唯一字节为零的连接比例。

规则使用训练侧父访问与目标 C 范围，每角色只选一次端点。Always-K00 和 Always-K11 固定使用对应封存端点。Gate-PERM 使用与 Gate-K11 相同的选择掩码，启用时切换为置换端点。所有策略重放既有 PTV1 六分类 post 预测。

本轮采用 完整 360 角色、36 格。固定矩阵的内容支持为 18 个内容、288 次物理访问。原角色数和策略别名行表示重复评价事件。

### 训练审计来源

| 来源和覆盖字段 | 数值 |
| --- | --- |
| PTV1-rotated | 240 |
| KTA1-full-r1 | 23 |
| KTA1-pilot | 12 |
| KTA1-full-r2 | 85 |

## 严格双留出诊断

对每个确认部署 d，仅从 PTV1 排除 d 的开发角色中选择策略。开发基座、核、尺度与反馈均排除确认内容。三个开发块 f0/i0、f1/i0、f2/i0 裁切后分别保留 3、2、1 个内容。每个开发伪目标和遮蔽组合汇聚完整六类。确认使用 f3/i0 和 f4/i0 共同的六个内容。确认角色保留目标 C 校准。

开发只比较 Always-K00 和固定 Gate-K11。Gate-K11 达到 0.5 pp 的 U 改善、总体 C 代价不超过 1 pp、各开发伪目标 C 代价不超过 2 pp 时选用，否则沿用 Always-K00。开发选择封存后，再按角色提供确认侧合法训练状态。

| 留出部署 | 开发 ΔF1_U pp | C 范围 | 冻结选择 |
| --- | --- | --- | --- |
| SS | +5.776 | 范围内 | Gate-K11 |
| Trojan | -2.465 | 超出 | Always-K00 |
| VLESS | -0.423 | 范围内 | Always-K00 |
| VMess | +1.058 | 超出 | Always-K00 |

严格确认覆盖 72 个角色、每臂 1,728 条事件、6 个内容与 96 次访问。冻结选择最终启用 K11P 12 个角色。每业务一个内容，分业务内容 bootstrap 会退化，因此本节只报告描述性差异。

| 策略 | F1_U | F1_C | 六类 F1 | CE_U | Brier_U | CE_C | Brier_C |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Always-K00 | 78.71% | 83.63% | 81.99% | 0.903318 | 0.410002 | 0.457432 | 0.202623 |
| Always-K11 | 78.65% | 83.15% | 81.65% | 0.875259 | 0.403148 | 0.449757 | 0.198789 |
| 按开发选择的策略 | 78.23% | 83.42% | 81.69% | 0.899472 | 0.409230 | 0.457880 | 0.202950 |
| Gate-PERM | 78.26% | 83.57% | 81.80% | 0.907295 | 0.412690 | 0.457632 | 0.202868 |

| 策略 | 参照 | ΔF1_U pp | ΔF1_C pp |
| --- | --- | --- | --- |
| Gate-K11 | Always-K11 | -0.414 | +0.271 |
| Gate-K11 | Always-K11 | -0.414 | +0.271 |

各确认部署的 F1_U 如下。表中的 Gate-K11 列为该部署从开发区冻结的策略。

| 伪目标 | Always-K00 | Always-K11 | Gate-K11 | Gate-PERM | Gate − K00 pp |
| --- | --- | --- | --- | --- | --- |
| SS | 78.48% | 76.57% | 76.57% | 76.68% | -1.912 |
| Trojan | 83.88% | 83.74% | 83.88% | 83.88% | +0.000 |
| VLESS | 69.02% | 70.63% | 69.02% | 69.02% | +0.000 |
| VMess | 83.46% | 83.64% | 83.46% | 83.46% | +0.000 |

## 固定规则轮换矩阵

每个排除部署、伪目标和业务遮蔽格先池化完整六类混淆矩阵，再取两个 U 业务的宏 F1。各格等权，C→U 错误计入 U 类的假阳性。C、全六类 F1 和概率指标另列。

| 策略 | F1_U | F1_C | 六类 F1 | CE_U | Brier_U | CE_C | Brier_C |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Always-K00 | 81.43% | 86.10% | 84.55% | 0.769893 | 0.365277 | 0.375262 | 0.167278 |
| Always-K11 | 81.41% | 86.23% | 84.62% | 0.755583 | 0.360275 | 0.374206 | 0.166233 |
| Gate-K11 | 81.36% | 86.12% | 84.54% | 0.759394 | 0.360628 | 0.376193 | 0.167733 |
| Gate-PERM | 81.30% | 86.18% | 84.55% | 0.767761 | 0.364626 | 0.374086 | 0.167066 |

| 比较 | ΔF1_U pp | 97.5% 区间 pp | 区间判断 |
| --- | --- | --- | --- |
| Gate-K11 − Always-K00 | -0.073 | [-0.552, +0.466] | 区间包含零 |
| Gate-K11 − Always-K11 | -0.055 | [-0.361, +0.204] | 区间包含零 |

同一按业务分层的内容权重用于全部策略和格，共 10,000 次，seed `2026110501`。两项 97.5% 区间对应 95% 家族标称覆盖率。CUDA64 与固定 64 次 CPU 重放最大差 `3.33e-16`。这些区间以既有端点和同批内容为条件。

### C 业务实践范围

| 策略 | 参照 | 范围 | ΔF1_C pp | 允许代价 pp | 结果 |
| --- | --- | --- | --- | --- | --- |
| Gate-K11 | Always-K00 | overall | +0.020 | +1.000 | 范围内 |
| Gate-K11 | Always-K00 | SS | -0.140 | +2.000 | 范围内 |
| Gate-K11 | Always-K00 | Trojan | +0.426 | +2.000 | 范围内 |
| Gate-K11 | Always-K00 | VLESS | -0.189 | +2.000 | 范围内 |
| Gate-K11 | Always-K00 | VMess | -0.017 | +2.000 | 范围内 |

### 支持度鉴别力

过门和未过门角色使用同一批合法配对预测。正的 CE 获益表示 K11P 的 U 交叉熵低于 K00P。F1 以该层完整六类池化计算。空层及无法形成成对格差的情形记为 NA。

| 鉴别统计 | 数值 |
| --- | --- |
| strata/enabled/cells | 29 |
| strata/enabled/roles | 243 |
| strata/enabled/CE_U_benefit | 0.0177246 |
| strata/enabled/delta_F1_U | 0.000131091 |
| strata/disabled/cells | 20 |
| strata/disabled/roles | 117 |
| strata/disabled/CE_U_benefit | 0.0354083 |
| strata/disabled/delta_F1_U | 0.00622181 |
| matched_cells | 13 |
| discrimination_evaluable | True |
| matched_CE_U_benefit_difference | -0.0181534 |
| matched_delta_F1_U_difference | -0.00838526 |
| orientation | CE(K00)-CE(K11); positive favors K11 |
| aggregation | within-cell content-equal CE, equal nonempty cells; F1 from each full-six CM |

### 伪目标部署 F1_U

| 伪目标 | Always-K00 | Always-K11 | Gate-K11 | Gate-PERM | Gate − K00 pp |
| --- | --- | --- | --- | --- | --- |
| SS | 77.57% | 76.19% | 76.35% | 76.94% | -1.222 |
| Trojan | 85.72% | 86.30% | 86.32% | 85.78% | +0.601 |
| VLESS | 77.79% | 78.45% | 78.12% | 77.69% | +0.323 |
| VMess | 84.64% | 84.71% | 84.64% | 84.79% | +0.006 |

### 迁移配置 F1_U

| 排除部署 | 伪目标 | Always-K00 | Always-K11 | Gate-K11 | Gate-PERM | Gate − K00 pp |
| --- | --- | --- | --- | --- | --- | --- |
| SS | Trojan | 83.87% | 85.75% | 85.75% | 84.43% | +1.882 |
| SS | VLESS | 79.51% | 79.78% | 79.78% | 78.45% | +0.267 |
| SS | VMess | 87.64% | 88.10% | 87.92% | 87.43% | +0.283 |
| Trojan | SS | 78.62% | 76.44% | 76.92% | 77.91% | -1.696 |
| Trojan | VLESS | 73.72% | 74.30% | 73.75% | 74.18% | +0.031 |
| Trojan | VMess | 82.62% | 82.47% | 82.45% | 82.74% | -0.167 |
| VLESS | SS | 76.79% | 76.21% | 76.21% | 76.08% | -0.579 |
| VLESS | Trojan | 87.19% | 86.20% | 86.64% | 86.93% | -0.542 |
| VLESS | VMess | 83.66% | 83.57% | 83.56% | 84.19% | -0.098 |
| VMess | SS | 77.30% | 75.91% | 75.91% | 76.84% | -1.390 |
| VMess | Trojan | 86.10% | 86.96% | 86.56% | 85.97% | +0.463 |
| VMess | VLESS | 80.15% | 81.26% | 80.82% | 80.45% | +0.672 |

### 逐业务 F1

| 业务 | 范围 | Always-K00 | Always-K11 | Gate-K11 | Gate-PERM | Gate − K00 pp |
| --- | --- | --- | --- | --- | --- | --- |
| Bing 搜索 | C | 84.16% | 84.38% | 84.16% | 84.15% | -0.005 |
| Bing 搜索 | U | 83.20% | 84.15% | 84.02% | 83.05% | +0.818 |
| MDN 文档 | C | 76.12% | 76.04% | 75.99% | 76.10% | -0.133 |
| MDN 文档 | U | 67.22% | 66.85% | 67.59% | 66.90% | +0.369 |
| GitHub 仓库 | C | 94.54% | 94.94% | 94.75% | 94.60% | +0.205 |
| GitHub 仓库 | U | 91.59% | 92.04% | 92.00% | 91.78% | +0.415 |
| Wikipedia 文章 | C | 79.80% | 79.76% | 79.86% | 79.99% | +0.057 |
| Wikipedia 文章 | U | 70.70% | 69.06% | 69.07% | 70.95% | -1.638 |
| YouTube 搜索 | C | 89.44% | 89.63% | 89.35% | 89.36% | -0.092 |
| YouTube 搜索 | U | 90.49% | 90.93% | 90.52% | 90.77% | +0.031 |
| YouTube 播放 | C | 92.55% | 92.64% | 92.64% | 92.89% | +0.089 |
| YouTube 播放 | U | 85.38% | 85.45% | 84.95% | 84.34% | -0.432 |

### 配对错误翻转

| 比较 | 范围 | 角色事件 | 修复 | 新增错误 | 共同错 | U→C（参照→规则） | C→U（参照→规则） | ΔCE | ΔBrier |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Gate-K11 − Always-K00 | all | 8640 | 61 | 59 | 1256 | 681→681 | 215→212 | -0.002879 | -0.001246 |
| Gate-K11 − Always-K00 | U | 2880 | 30 | 30 | 672 | 681→681 | 0→0 | -0.010500 | -0.004649 |
| Gate-K11 − Always-K00 | C | 5760 | 31 | 29 | 584 | 0→0 | 215→212 | 0.000931 | 0.000455 |
| Gate-K11 − Always-K11 | all | 8640 | 16 | 25 | 1290 | 682→681 | 207→212 | 0.002595 | 0.001118 |
| Gate-K11 − Always-K11 | U | 2880 | 9 | 10 | 692 | 682→681 | 0→0 | 0.003810 | 0.000353 |
| Gate-K11 − Always-K11 | C | 5760 | 7 | 15 | 598 | 0→0 | 207→212 | 0.001987 | 0.001500 |
| Gate-K11 − Gate-PERM | all | 8640 | 59 | 58 | 1257 | 684→681 | 219→212 | -0.001385 | -0.000887 |
| Gate-K11 − Gate-PERM | U | 2880 | 29 | 26 | 676 | 684→681 | 0→0 | -0.008367 | -0.003998 |
| Gate-K11 − Gate-PERM | C | 5760 | 30 | 32 | 581 | 0→0 | 219→212 | 0.002107 | 0.000668 |

逐部署、方向、业务、内容、门状态和配对错误翻转见完整附表。

## 上游漂移证据

兼容的 KTA1 目标 C 留业务记录仅作上游描述。Q3 覆盖与 CRPS 分别报告，均与策略的最终分类结果分开。

| 上游证据字段 | 数值 |
| --- | --- |
| available | True |
| historical_roles | 120 |
| rotated_roles_available | 0 |
| held_role_content_rows | 1440 |
| distinct_held_contents | 30 |
| content_equal_K11P_minus_K00P_CRPS | -0.255712 |
| seconds | 51.828 |
| target_C_only | True |
| used_for_selection | False |
| score | T path, LOBO, ALL167 standardized CRPS, M64 |

## 结项判断

当前规则尚未同时满足相对两固定策略的正向区间要求。分类主方案保留 K00P，Q3 覆盖及概率分项作为后续可审查的诊断。

严格确认与轮换矩阵的评价使用同批历史内容。目标部署和两个源部署的组合随方向变化。实际 H、H-pre、query-pre、目标 U 训练数值以及新增拟合、生成和推理计数均为零。

## 工程与封存

| 计数或权限 | 数值 |
| --- | --- |
| roles | 360 |
| reused_pilot_roles | 36 |
| new_state_roles | 324 |
| gate_enabled | 243 |
| gate_disabled | 117 |
| parents | 51840 |
| historical_roles | 120 |
| material_branches/PTV1-rotated | 240 |
| material_branches/KTA1-full-r1 | 23 |
| material_branches/KTA1-pilot | 12 |
| material_branches/KTA1-full-r2 | 85 |
| actual_H_reads | 0 |
| actual_H_pre_reads | 0 |
| query_pre_reads | 0 |
| target_U_training_numeric_reads | 0 |
| source_query_prediction_decodes | 6 |
| source_query_label_decodes | 6 |
| new_LR_fits | 0 |
| new_kernel_fits | 0 |
| new_M8_generations | 0 |
| new_model_inference | 0 |
| scoped_archive_projections | 6 |
| prediction_alias_only | True |
| development_read_rows | 3456 |
| confirmation_read_rows | 6912 |
| matrix_read_rows | 34560 |

| 阶段 | 秒 |
| --- | --- |
| P0-reuse-and-freeze | 3.988854 |
| P0-integration-check | 4.466551 |
| P0-complete-training-states | 12.346839 |
| P1-strict-development | 0.661037 |
| P1-strict-confirmation | 0.364564 |
| P2-fixed-matrix | 2.359832 |
| P3-upstream-compatibility | 51.857985 |

| 预算字段 | 数值 |
| --- | --- |
| experiment | DPA1 |
| attempt | f1-01 |
| stage | P3-verification-and-report |
| activity_seconds | 0 小时 20 分 24 秒 |
| inherited_seconds | 0 小时 9 分 50 秒 |
| hard_seconds | 1 小时 0 分 0 秒 |
| forecast_gate_seconds | 0 小时 48 分 0 秒 |
| reserve_seconds | 0 小时 5 分 0 秒 |
| conservative_cumulative_seconds | 0 小时 35 分 22 秒 |
| remaining_historical_states | 0 |
| remaining_rotated_states | 0 |

## 附表与核验文件

- [strict-dev-shadowsocks-cells](../../outputs/drift-policy-predictability-dpa1/run-01/full/f1-01/report/strict-dev-shadowsocks-cells.csv)
- [strict-dev-shadowsocks-performance](../../outputs/drift-policy-predictability-dpa1/run-01/full/f1-01/report/strict-dev-shadowsocks-performance.csv)
- [strict-dev-shadowsocks-costs](../../outputs/drift-policy-predictability-dpa1/run-01/full/f1-01/report/strict-dev-shadowsocks-costs.csv)
- [strict-dev-shadowsocks-deployments](../../outputs/drift-policy-predictability-dpa1/run-01/full/f1-01/report/strict-dev-shadowsocks-deployments.csv)
- [strict-dev-trojan-cells](../../outputs/drift-policy-predictability-dpa1/run-01/full/f1-01/report/strict-dev-trojan-cells.csv)
- [strict-dev-trojan-performance](../../outputs/drift-policy-predictability-dpa1/run-01/full/f1-01/report/strict-dev-trojan-performance.csv)
- [strict-dev-trojan-costs](../../outputs/drift-policy-predictability-dpa1/run-01/full/f1-01/report/strict-dev-trojan-costs.csv)
- [strict-dev-trojan-deployments](../../outputs/drift-policy-predictability-dpa1/run-01/full/f1-01/report/strict-dev-trojan-deployments.csv)
- [strict-dev-vless-cells](../../outputs/drift-policy-predictability-dpa1/run-01/full/f1-01/report/strict-dev-vless-cells.csv)
- [strict-dev-vless-performance](../../outputs/drift-policy-predictability-dpa1/run-01/full/f1-01/report/strict-dev-vless-performance.csv)
- [strict-dev-vless-costs](../../outputs/drift-policy-predictability-dpa1/run-01/full/f1-01/report/strict-dev-vless-costs.csv)
- [strict-dev-vless-deployments](../../outputs/drift-policy-predictability-dpa1/run-01/full/f1-01/report/strict-dev-vless-deployments.csv)
- [strict-dev-vmess-cells](../../outputs/drift-policy-predictability-dpa1/run-01/full/f1-01/report/strict-dev-vmess-cells.csv)
- [strict-dev-vmess-performance](../../outputs/drift-policy-predictability-dpa1/run-01/full/f1-01/report/strict-dev-vmess-performance.csv)
- [strict-dev-vmess-costs](../../outputs/drift-policy-predictability-dpa1/run-01/full/f1-01/report/strict-dev-vmess-costs.csv)
- [strict-dev-vmess-deployments](../../outputs/drift-policy-predictability-dpa1/run-01/full/f1-01/report/strict-dev-vmess-deployments.csv)
- [strict-confirmation-cells](../../outputs/drift-policy-predictability-dpa1/run-01/full/f1-01/report/strict-confirmation-cells.csv)
- [strict-confirmation-performance](../../outputs/drift-policy-predictability-dpa1/run-01/full/f1-01/report/strict-confirmation-performance.csv)
- [strict-confirmation-deployments](../../outputs/drift-policy-predictability-dpa1/run-01/full/f1-01/report/strict-confirmation-deployments.csv)
- [strict-confirmation-directions](../../outputs/drift-policy-predictability-dpa1/run-01/full/f1-01/report/strict-confirmation-directions.csv)
- [strict-confirmation-contents](../../outputs/drift-policy-predictability-dpa1/run-01/full/f1-01/report/strict-confirmation-contents.csv)
- [strict-confirmation-comparisons](../../outputs/drift-policy-predictability-dpa1/run-01/full/f1-01/report/strict-confirmation-comparisons.csv)
- [strict-confirmation-deployment_comparisons](../../outputs/drift-policy-predictability-dpa1/run-01/full/f1-01/report/strict-confirmation-deployment_comparisons.csv)
- [strict-confirmation-content_comparisons](../../outputs/drift-policy-predictability-dpa1/run-01/full/f1-01/report/strict-confirmation-content_comparisons.csv)
- [strict-confirmation-choices](../../outputs/drift-policy-predictability-dpa1/run-01/full/f1-01/report/strict-confirmation-choices.csv)
- [matrix-cells](../../outputs/drift-policy-predictability-dpa1/run-01/full/f1-01/report/matrix-cells.csv)
- [matrix-performance](../../outputs/drift-policy-predictability-dpa1/run-01/full/f1-01/report/matrix-performance.csv)
- [matrix-signal_cells](../../outputs/drift-policy-predictability-dpa1/run-01/full/f1-01/report/matrix-signal_cells.csv)
- [matrix-signal_matched](../../outputs/drift-policy-predictability-dpa1/run-01/full/f1-01/report/matrix-signal_matched.csv)
- [matrix-costs](../../outputs/drift-policy-predictability-dpa1/run-01/full/f1-01/report/matrix-costs.csv)
- [matrix-directions](../../outputs/drift-policy-predictability-dpa1/run-01/full/f1-01/report/matrix-directions.csv)
- [matrix-deployments](../../outputs/drift-policy-predictability-dpa1/run-01/full/f1-01/report/matrix-deployments.csv)
- [matrix-masks](../../outputs/drift-policy-predictability-dpa1/run-01/full/f1-01/report/matrix-masks.csv)
- [matrix-activations](../../outputs/drift-policy-predictability-dpa1/run-01/full/f1-01/report/matrix-activations.csv)
- [matrix-class_cells](../../outputs/drift-policy-predictability-dpa1/run-01/full/f1-01/report/matrix-class_cells.csv)
- [matrix-by_business](../../outputs/drift-policy-predictability-dpa1/run-01/full/f1-01/report/matrix-by_business.csv)
- [matrix-confusion](../../outputs/drift-policy-predictability-dpa1/run-01/full/f1-01/report/matrix-confusion.csv)
- [matrix-flips](../../outputs/drift-policy-predictability-dpa1/run-01/full/f1-01/report/matrix-flips.csv)
- [matrix-flip_rows](../../outputs/drift-policy-predictability-dpa1/run-01/full/f1-01/report/matrix-flip_rows.csv)
- [matrix-flip_directions](../../outputs/drift-policy-predictability-dpa1/run-01/full/f1-01/report/matrix-flip_directions.csv)
- [matrix-flip_business](../../outputs/drift-policy-predictability-dpa1/run-01/full/f1-01/report/matrix-flip_business.csv)
- [matrix-direction_comparisons](../../outputs/drift-policy-predictability-dpa1/run-01/full/f1-01/report/matrix-direction_comparisons.csv)
- [matrix-deployment_comparisons](../../outputs/drift-policy-predictability-dpa1/run-01/full/f1-01/report/matrix-deployment_comparisons.csv)
- [upstream-historical-C-LOBO](../../outputs/drift-policy-predictability-dpa1/run-01/full/f1-01/report/upstream-historical-C-LOBO.csv)
- [summary](../../outputs/drift-policy-predictability-dpa1/run-01/full/f1-01/report/summary.json)
- [verification](../../outputs/drift-policy-predictability-dpa1/run-01/full/f1-01/report/verification.json)
