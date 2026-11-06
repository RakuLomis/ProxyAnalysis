# PTV1 固定方法伪目标轮换完整报告（f1-01）

在 36 个轮换统计格中，K11P 的 $F1_U$ 为 81.41%，K00P 为 81.43%，K11Pperm 为 81.10%，S 为 78.36%。

## 设计与执行

SS、VLESS、Trojan、VMess 轮流充当排除部署。每个排除部署对应三个合法伪目标，剩余两个部署提供源训练访问。每个方向保留五个外折、两个内折和三个固定业务遮蔽，合计 360 角色。历史环包含 120 角色，新增轮换包含 240 角色。

每角色有 144 个源访问、48 个伪目标 C 校准访问和 24 个整内容留出的真实 query-post 访问。每个 query 内容的四次访问进入同一划分。每臂共有 8,640 条角色预测事件。合并 34,560 行后，按真实身份去重得到 18 个内容和 288 次访问。

四臂均使用 H96+T11+Q60 的 167 维表示及带权六类线性 softmax。S 的风险有 336 行。K00P、K11P、K11Pperm 保留相同的既有训练槽与 M8 生成槽，合计 1,488 行。总质量为 1，各业务质量为 1/6，生成槽质量为 1/30。使用普通 CE、原 W 的 0.0025 L2 和不惩罚的 bias。所有方法固定 t=4。原目标梯度门为 $10^{-5}$，独立目标和梯度重放误差门为 $10^{-10}$。

完整模型与尺度封存后生成新 query-post 预测。新预测全部封存后，统一接入 query 标签及历史普通 CE 评分行。统计阶段对完整四臂使用相同的六类概率与内容簇权重。

## 主指标和区间

每个「排除部署 × 伪目标 × 遮蔽」格内，先池化十个角色的六类混淆矩阵，再计算两项 U 业务宏 F1、四项 C 业务宏 F1 和六类宏 F1。36 格等权。CE 和 Brier 使用相同的格权重。

| 方法 | F1_U | F1_C | 六类 F1 | CE_U | Brier_U | CE_C | Brier_C | 最差伪目标 F1_U | 最差方向 F1_U |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| S | 78.36% | 84.59% | 82.52% | 0.884955 | 0.415915 | 0.404224 | 0.181748 | 71.74% | 69.89% |
| K00P | 81.43% | 86.10% | 84.55% | 0.769893 | 0.365277 | 0.375262 | 0.167278 | 77.57% | 73.72% |
| K11P | 81.41% | 86.23% | 84.62% | 0.755583 | 0.360275 | 0.374206 | 0.166233 | 76.19% | 74.30% |
| K11Pperm | 81.10% | 86.16% | 84.47% | 0.767660 | 0.364913 | 0.374639 | 0.166894 | 76.69% | 73.76% |

Bootstrap 在每个业务的三个内容内分层抽取整内容簇，共 10,000 次，seed 为 `2026110501`。同一抽样权重用于全部方法、方向和遮蔽。三项比较的家族标称覆盖率为 95%，每项双侧区间为 98.333333%。CUDA64 与固定 64 次 CPU 抽样的最大差为 `2.22e-16`。

| 比较 | ΔF1_U pp | 98.333333% 区间 pp | ΔCE_U | ΔBrier_U | 区间判断 |
| --- | --- | --- | --- | --- | --- |
| K11P − K00P | -0.02 | [-0.68, +0.79] | -0.014310 | -0.005002 | 区间跨越或触及零 |
| K11P − K11Pperm | +0.32 | [-0.22, +0.87] | -0.012077 | -0.004638 | 区间跨越或触及零 |
| K00P − S | +3.07 | [+1.85, +4.11] | -0.115062 | -0.050638 | 区间支持正增量 |

## 历史环与新增方向

历史 120 角色的普通 CE 原评分行经原 12 格口径重放。全部 48 个方法格的指标最大偏差为 `0`，1,728 项混淆计数逐项相等。历史 12 格和新增 24 格分别估计。两者以 1:2 权重组成主 36 格估计量。

| 方法 | 历史 12 格 F1_U | 新增 24 格 F1_U | 全 36 格 F1_U | 历史 CE_U | 新增 CE_U |
| --- | --- | --- | --- | --- | --- |
| S | 78.04% | 78.53% | 78.36% | 0.920352 | 0.867256 |
| K00P | 81.65% | 81.32% | 81.43% | 0.789082 | 0.760299 |
| K11P | 81.09% | 81.57% | 81.41% | 0.774600 | 0.746075 |
| K11Pperm | 81.20% | 81.05% | 81.10% | 0.783030 | 0.759976 |

下表各方向先在三个遮蔽格内计算指标，再做等权汇总。方向差同时反映伪目标和两个源部署的组合。

| 排除 | 伪目标 | S | K00P | K11P | K11Pperm | K11P−K00P pp | K11P−PERM pp | K00P−S pp |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| SS | Trojan | 86.42% | 83.87% | 85.75% | 84.43% | +1.88 | +1.32 | -2.55 |
| SS | VLESS | 78.67% | 79.51% | 79.78% | 78.45% | +0.27 | +1.33 | +0.84 |
| SS | VMess | 86.48% | 87.64% | 88.10% | 87.43% | +0.46 | +0.67 | +1.16 |
| Trojan | SS | 73.30% | 78.62% | 76.44% | 77.67% | -2.18 | -1.23 | +5.33 |
| Trojan | VLESS | 69.89% | 73.72% | 74.30% | 73.76% | +0.57 | +0.54 | +3.84 |
| Trojan | VMess | 78.36% | 82.62% | 82.47% | 82.46% | -0.15 | +0.01 | +4.25 |
| VLESS | SS | 70.86% | 76.79% | 76.21% | 75.55% | -0.58 | +0.66 | +5.93 |
| VLESS | Trojan | 84.07% | 87.19% | 86.20% | 87.05% | -0.99 | -0.85 | +3.12 |
| VLESS | VMess | 79.87% | 83.66% | 83.57% | 83.29% | -0.09 | +0.28 | +3.78 |
| VMess | SS | 71.06% | 77.30% | 75.91% | 76.84% | -1.39 | -0.92 | +6.24 |
| VMess | Trojan | 82.72% | 86.10% | 86.96% | 85.54% | +0.86 | +1.42 | +3.38 |
| VMess | VLESS | 78.67% | 80.15% | 81.26% | 80.71% | +1.12 | +0.55 | +1.47 |

## C 业务代价与错误翻转

C 实践范围按总体 1 个百分点、各伪目标部署 2 个百分点记录。

| 对照 | 范围 | ΔF1_C pp | 可接受代价 pp | 实践范围 |
| --- | --- | --- | --- | --- |
| K00P | overall | +0.13 | 1.00 | 范围内 |
| K00P | SS | -0.06 | 2.00 | 范围内 |
| K00P | Trojan | +0.62 | 2.00 | 范围内 |
| K00P | VLESS | -0.06 | 2.00 | 范围内 |
| K00P | VMess | +0.01 | 2.00 | 范围内 |
| S | overall | +1.64 | 1.00 | 范围内 |
| S | SS | +3.30 | 2.00 | 范围内 |
| S | Trojan | -0.19 | 2.00 | 范围内 |
| S | VLESS | +2.01 | 2.00 | 范围内 |
| S | VMess | +1.43 | 2.00 | 范围内 |

| 比较 | 子集 | 角色事件 | 修复 | 新增错误 | 共同错 | 错分方向（对照→候选） | ΔCE | ΔBrier |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| K11P − K00P | all | 8640 | 86 | 75 | 1231 | U→C 681→682；C→U 215→207 | -0.005474 | -0.002364 |
| K11P − K00P | U | 2880 | 40 | 39 | 662 | U→C 681→682；C→U 0→0 | -0.014310 | -0.005002 |
| K11P − K00P | C | 5760 | 46 | 36 | 569 | U→C 0→0；C→U 215→207 | -0.001056 | -0.001045 |
| K11P − K11Pperm | all | 8640 | 92 | 76 | 1230 | U→C 692→682；C→U 218→207 | -0.004314 | -0.001987 |
| K11P − K11Pperm | U | 2880 | 44 | 32 | 669 | U→C 692→682；C→U 0→0 | -0.012077 | -0.004638 |
| K11P − K11Pperm | C | 5760 | 48 | 44 | 561 | U→C 0→0；C→U 218→207 | -0.000433 | -0.000661 |
| K00P − S | all | 8640 | 298 | 133 | 1184 | U→C 783→681；C→U 233→215 | -0.057662 | -0.026525 |
| K00P − S | U | 2880 | 159 | 54 | 648 | U→C 783→681；C→U 0→0 | -0.115062 | -0.050638 |
| K00P − S | C | 5760 | 139 | 79 | 536 | U→C 0→0；C→U 233→215 | -0.028962 | -0.014469 |

## 业务与混淆矩阵

同一业务在不同遮蔽格中分别进入 U 或 C。以下业务分项按所属格等权，完整方向、部署、内容、边际分数和翻转记录见附表。

| 方法 | 业务 | 子集 | F1 | CE | Brier | 平均真类边际 |
| --- | --- | --- | --- | --- | --- | --- |
| K00P | Bing 搜索 | C | 84.16% | 0.668184 | 0.272174 | 2.698895 |
| K00P | Bing 搜索 | U | 83.20% | 0.894843 | 0.362008 | 1.979152 |
| K00P | MDN 文档 | C | 76.12% | 0.483028 | 0.250210 | 2.355193 |
| K00P | MDN 文档 | U | 67.22% | 1.121394 | 0.564470 | 0.485653 |
| K00P | GitHub 仓库 | C | 94.54% | 0.203609 | 0.078025 | 4.642733 |
| K00P | GitHub 仓库 | U | 91.59% | 0.365921 | 0.165270 | 3.330054 |
| K00P | Wikipedia 文章 | C | 79.80% | 0.545695 | 0.245001 | 2.280373 |
| K00P | Wikipedia 文章 | U | 70.70% | 1.294984 | 0.590770 | 0.420610 |
| K00P | YouTube 搜索 | C | 89.44% | 0.160274 | 0.074896 | 3.989070 |
| K00P | YouTube 搜索 | U | 90.49% | 0.350698 | 0.177337 | 2.676113 |
| K00P | YouTube 播放 | C | 92.55% | 0.190781 | 0.083365 | 3.867154 |
| K00P | YouTube 播放 | U | 85.38% | 0.591519 | 0.331808 | 1.846026 |
| K11P | Bing 搜索 | C | 84.38% | 0.672570 | 0.270232 | 2.724812 |
| K11P | Bing 搜索 | U | 84.15% | 0.869396 | 0.353044 | 2.017320 |
| K11P | MDN 文档 | C | 76.04% | 0.486563 | 0.252354 | 2.362912 |
| K11P | MDN 文档 | U | 66.85% | 1.129353 | 0.573393 | 0.499127 |
| K11P | GitHub 仓库 | C | 94.94% | 0.207549 | 0.078160 | 4.729389 |
| K11P | GitHub 仓库 | U | 92.04% | 0.336118 | 0.152395 | 3.491803 |
| K11P | Wikipedia 文章 | C | 79.76% | 0.540535 | 0.244237 | 2.304328 |
| K11P | Wikipedia 文章 | U | 69.06% | 1.287580 | 0.588640 | 0.455432 |
| K11P | YouTube 搜索 | C | 89.63% | 0.150935 | 0.070563 | 4.054156 |
| K11P | YouTube 搜索 | U | 90.93% | 0.341654 | 0.174557 | 2.726055 |
| K11P | YouTube 播放 | C | 92.64% | 0.187082 | 0.081852 | 3.881585 |
| K11P | YouTube 播放 | U | 85.45% | 0.569398 | 0.319621 | 1.859793 |
| K11Pperm | Bing 搜索 | C | 84.07% | 0.666463 | 0.270213 | 2.701192 |
| K11Pperm | Bing 搜索 | U | 82.91% | 0.904095 | 0.367140 | 1.955647 |
| K11Pperm | MDN 文档 | C | 76.12% | 0.483025 | 0.251223 | 2.349880 |
| K11Pperm | MDN 文档 | U | 66.12% | 1.111974 | 0.563164 | 0.498326 |
| K11Pperm | GitHub 仓库 | C | 94.56% | 0.206682 | 0.078762 | 4.630546 |
| K11Pperm | GitHub 仓库 | U | 91.62% | 0.368390 | 0.162575 | 3.345784 |
| K11Pperm | Wikipedia 文章 | C | 79.97% | 0.541741 | 0.242267 | 2.297189 |
| K11Pperm | Wikipedia 文章 | U | 70.90% | 1.285475 | 0.586621 | 0.431153 |
| K11Pperm | YouTube 搜索 | C | 89.36% | 0.158543 | 0.074947 | 3.986722 |
| K11Pperm | YouTube 搜索 | U | 90.67% | 0.350753 | 0.178697 | 2.675200 |
| K11Pperm | YouTube 播放 | C | 92.85% | 0.191378 | 0.083952 | 3.865808 |
| K11Pperm | YouTube 播放 | U | 84.36% | 0.585275 | 0.331278 | 1.841490 |
| S | Bing 搜索 | C | 83.27% | 0.684611 | 0.277186 | 2.768230 |
| S | Bing 搜索 | U | 80.90% | 0.971754 | 0.399476 | 1.865774 |
| S | MDN 文档 | C | 73.63% | 0.600169 | 0.302880 | 2.270704 |
| S | MDN 文档 | U | 61.81% | 1.413629 | 0.682301 | 0.049499 |
| S | GitHub 仓库 | C | 93.75% | 0.240543 | 0.093197 | 4.760124 |
| S | GitHub 仓库 | U | 91.46% | 0.438248 | 0.199561 | 3.254552 |
| S | Wikipedia 文章 | C | 77.00% | 0.536786 | 0.248207 | 2.342315 |
| S | Wikipedia 文章 | U | 66.18% | 1.420914 | 0.634978 | 0.341524 |
| S | YouTube 搜索 | C | 88.04% | 0.157183 | 0.076522 | 4.243137 |
| S | YouTube 搜索 | U | 89.04% | 0.369411 | 0.195340 | 2.821636 |
| S | YouTube 播放 | C | 91.85% | 0.206052 | 0.092495 | 4.022299 |
| S | YouTube 播放 | U | 80.80% | 0.695771 | 0.383833 | 1.984858 |

下列混淆矩阵合计所有角色事件。行是真类，列是预测类。主 F1 采用前述 36 格口径。

**S**

| 真类 / 预测 | Bing 搜索 | MDN 文档 | GitHub 仓库 | Wikipedia 文章 | YouTube 搜索 | YouTube 播放 |
| --- | --- | --- | --- | --- | --- | --- |
| Bing 搜索 | 1151 | 138 | 54 | 46 | 31 | 20 |
| MDN 文档 | 118 | 1020 | 9 | 292 | 1 | 0 |
| GitHub 仓库 | 24 | 5 | 1327 | 0 | 24 | 60 |
| Wikipedia 文章 | 7 | 295 | 0 | 1078 | 51 | 9 |
| YouTube 搜索 | 22 | 0 | 13 | 39 | 1320 | 46 |
| YouTube 播放 | 28 | 0 | 8 | 10 | 132 | 1262 |

**K00P**

| 真类 / 预测 | Bing 搜索 | MDN 文档 | GitHub 仓库 | Wikipedia 文章 | YouTube 搜索 | YouTube 播放 |
| --- | --- | --- | --- | --- | --- | --- |
| Bing 搜索 | 1166 | 130 | 51 | 40 | 37 | 16 |
| MDN 文档 | 111 | 1083 | 8 | 238 | 0 | 0 |
| GitHub 仓库 | 20 | 11 | 1342 | 4 | 18 | 45 |
| Wikipedia 文章 | 2 | 274 | 0 | 1104 | 57 | 3 |
| YouTube 搜索 | 15 | 0 | 22 | 15 | 1343 | 45 |
| YouTube 播放 | 32 | 0 | 6 | 9 | 108 | 1285 |

**K11P**

| 真类 / 预测 | Bing 搜索 | MDN 文档 | GitHub 仓库 | Wikipedia 文章 | YouTube 搜索 | YouTube 播放 |
| --- | --- | --- | --- | --- | --- | --- |
| Bing 搜索 | 1173 | 128 | 47 | 37 | 37 | 18 |
| MDN 文档 | 112 | 1076 | 3 | 249 | 0 | 0 |
| GitHub 仓库 | 19 | 6 | 1344 | 4 | 18 | 49 |
| Wikipedia 文章 | 2 | 275 | 0 | 1099 | 57 | 7 |
| YouTube 搜索 | 12 | 0 | 21 | 16 | 1347 | 44 |
| YouTube 播放 | 29 | 0 | 4 | 7 | 105 | 1295 |

**K11Pperm**

| 真类 / 预测 | Bing 搜索 | MDN 文档 | GitHub 仓库 | Wikipedia 文章 | YouTube 搜索 | YouTube 播放 |
| --- | --- | --- | --- | --- | --- | --- |
| Bing 搜索 | 1164 | 133 | 53 | 38 | 36 | 16 |
| MDN 文档 | 113 | 1071 | 7 | 249 | 0 | 0 |
| GitHub 仓库 | 22 | 8 | 1345 | 3 | 18 | 44 |
| Wikipedia 文章 | 2 | 265 | 0 | 1110 | 59 | 4 |
| YouTube 搜索 | 15 | 0 | 21 | 15 | 1348 | 41 |
| YouTube 播放 | 31 | 0 | 8 | 7 | 114 | 1280 |

## 工程与证据边界

本轮是同批数据上的固定方法方向轮换。区间以已拟合模型和 18 个内容为条件。伪目标接受 C 校准，方向结果的解释范围是内部迁移。实际 H、H-pre、query-pre 和目标 U 训练数值受权限屏障约束。历史材料全局封存缺口及 CMA1 访问审计缺口随来源记录保留。

- 继承先导活动 0 小时 37 分 42 秒。
- 报告开始时累计活动 1 小时 58 分 38 秒。
- 累计硬上限 4 小时 0 分 0 秒。
- 保守预计门 3 小时 12 分 0 秒。
- GPU 采样数 `12515`。
- GPU 平均利用率 % `33.37530962844586`。
- GPU 峰值利用率 % `75.0`。
- 全机显存峰值 MiB `2428.0`。
- CUDA 分配峰值 bytes `428284416`。
- CUDA 保留峰值 bytes `524288000`。

| 训练与复用计数 | 数值 |
| --- | ---: |
| 逻辑端点 | 1440 |
| 先导兼容端点 | 144 |
| 历史普通 CE 端点 | 480 |
| 本次新增 LR | 864 |
| 本次历史风险重放 | 432 |

| 阶段 | 活动秒数 |
| --- | --- |
| 统一概率评分 | 0.677 |
| 全部内容簇统计 | 1.437 |
| 历史行与统计重放 | 0.049 |


运行计数、阶段计时、预算、权限和封存屏障随 `summary.json` 保存。

## 可复核产物

- [primary_metrics](../../outputs/pseudo-target-rotation-ptv1/run-01/full/f1-01/statistics/primary_metrics.csv)
- [primary_36cell_metrics](../../outputs/pseudo-target-rotation-ptv1/run-01/full/f1-01/statistics/primary_36cell_metrics.csv)
- [direction_metrics](../../outputs/pseudo-target-rotation-ptv1/run-01/full/f1-01/statistics/direction_metrics.csv)
- [deployment_metrics](../../outputs/pseudo-target-rotation-ptv1/run-01/full/f1-01/statistics/deployment_metrics.csv)
- [excluded_deployment_metrics](../../outputs/pseudo-target-rotation-ptv1/run-01/full/f1-01/statistics/excluded_deployment_metrics.csv)
- [mask_metrics](../../outputs/pseudo-target-rotation-ptv1/run-01/full/f1-01/statistics/mask_metrics.csv)
- [business_metrics](../../outputs/pseudo-target-rotation-ptv1/run-01/full/f1-01/statistics/business_metrics.csv)
- [overall_business_metrics](../../outputs/pseudo-target-rotation-ptv1/run-01/full/f1-01/statistics/overall_business_metrics.csv)
- [historical_12cell_metrics](../../outputs/pseudo-target-rotation-ptv1/run-01/full/f1-01/statistics/historical_12cell_metrics.csv)
- [historical_metrics](../../outputs/pseudo-target-rotation-ptv1/run-01/full/f1-01/statistics/historical_metrics.csv)
- [rotated_24cell_metrics](../../outputs/pseudo-target-rotation-ptv1/run-01/full/f1-01/statistics/rotated_24cell_metrics.csv)
- [rotated_metrics](../../outputs/pseudo-target-rotation-ptv1/run-01/full/f1-01/statistics/rotated_metrics.csv)
- [confusion_36cells](../../outputs/pseudo-target-rotation-ptv1/run-01/full/f1-01/statistics/confusion_36cells.csv)
- [confusion_overall](../../outputs/pseudo-target-rotation-ptv1/run-01/full/f1-01/statistics/confusion_overall.csv)
- [confusion_direction](../../outputs/pseudo-target-rotation-ptv1/run-01/full/f1-01/statistics/confusion_direction.csv)
- [primary_comparisons](../../outputs/pseudo-target-rotation-ptv1/run-01/full/f1-01/statistics/primary_comparisons.csv)
- [C_cost](../../outputs/pseudo-target-rotation-ptv1/run-01/full/f1-01/statistics/C_cost.csv)
- [error_flip_summary](../../outputs/pseudo-target-rotation-ptv1/run-01/full/f1-01/statistics/error_flip_summary.csv)
- [probability_margin_ledger](../../outputs/pseudo-target-rotation-ptv1/run-01/full/f1-01/statistics/probability_margin_ledger.csv)
- [changed_predictions](../../outputs/pseudo-target-rotation-ptv1/run-01/full/f1-01/statistics/changed_predictions.csv)
- [error_flips_direction](../../outputs/pseudo-target-rotation-ptv1/run-01/full/f1-01/statistics/error_flips_direction.csv)
- [error_flips_deployment](../../outputs/pseudo-target-rotation-ptv1/run-01/full/f1-01/statistics/error_flips_deployment.csv)
- [error_flips_business](../../outputs/pseudo-target-rotation-ptv1/run-01/full/f1-01/statistics/error_flips_business.csv)
- [error_flips_content](../../outputs/pseudo-target-rotation-ptv1/run-01/full/f1-01/statistics/error_flips_content.csv)
- [error_flips_historical](../../outputs/pseudo-target-rotation-ptv1/run-01/full/f1-01/statistics/error_flips_historical.csv)
- [bootstrap-arrays](../../outputs/pseudo-target-rotation-ptv1/run-01/full/f1-01/statistics/bootstrap-arrays.npz)
- [scored-predictions](../../outputs/pseudo-target-rotation-ptv1/run-01/full/f1-01/statistics/scored-predictions.parquet)
- [historical-replay](../../outputs/pseudo-target-rotation-ptv1/run-01/full/f1-01/statistics/historical-replay.json)
- [summary](../../outputs/pseudo-target-rotation-ptv1/run-01/full/f1-01/statistics/summary.json)
