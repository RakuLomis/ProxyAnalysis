# PTV1 伪目标部署轮换验证全过程与结果

2026-11-05。完整轮 `f1-01` 已结束，360 个角色、1,440 个模型端点和 34,560 条评分记录均已封存。累计活动为 **1 小时 58 分 42 秒**。

**原 L-P（K00P）的下游分类收益延续到了新增轮换方向。** 完整轮中，K00P 相对强 post 基线 S 的 $F1_U$ 从 78.36% 提升至 81.43%，增量为 **+3.07 个百分点**，家族校正后区间为 **[+1.85, +4.11]**。精细条件核 K11P 在交叉熵和 Brier 上有描述性改善，两项预登记的额外 $F1_U$ 比较均跨零。

## 1. 研究问题与固定设计

此前的源内实验只覆盖一组固定的伪目标方向。PTV1 将每个排除部署的伪目标从一个扩为三个，用相同四臂检验原增广收益是否依赖历史方向，以及精细条件残差和真实连接绑定是否在扩展后提供可识别的分类增量。轮换使用同批数据，两个源部署的组合随伪目标一起变化。方向差异描述这一迁移设置的整体变化。

四个部署是 SS、VLESS、Trojan 和 VMess。每个角色排除一个部署，在剩余三个部署中指定一个伪目标，另外两个作为源。采用原五外折、两内折和三组固定业务遮蔽，共 $4\times3\times5\times2\times3=360$ 个角色。其中 120 个保留历史方向与原 ID，240 个来自新增轮换。每个方向的每组遮蔽含十个折角色，构成 36 个等权统计格。[原子实施计划](F:/Program/VSCode/MyGit/ProxyAnalysis/plan/PTV1-pseudo-target-rotation-validation-plan-20261105.md)

| 遮蔽组 | 伪目标训练中遮蔽的 U 业务 |
| --- | --- |
| G0 | GitHub 仓库、YouTube 搜索 |
| G1 | Bing 搜索、Wikipedia 文章 |
| G2 | MDN 文档、YouTube 播放 |

每角色从两个源部署合计使用 18 个训练内容、144 次访问。伪目标侧仅允许四个 C 业务的 12 个内容、48 次访问进入训练与校准，另外两个 U 业务的六个训练内容在伪目标侧被遮蔽。评价使用六个整内容留出的 query 内容、24 次真实 post 访问，覆盖六个业务。同一内容的四次访问同属一个划分。实际排除部署的 H 数据保持封闭。

## 2. 四个方法如何比较

| 方法 | 训练材料 | 比较用途 |
| --- | --- | --- |
| S | 源真实 post、源 post 的 CORAL 视图、伪目标 C 真实 post | 强 post 基线 |
| K00P（原 L-P） | 原真配漂移核在选定供体访问内均匀抽取整 12 维残差，生成 M8 材料替换部分 CORAL 槽质量 | 检验既定生成增广方案的分类收益 |
| K11P | 保留原中心模型和供体选择规则，在同一槽位按连接条件加权抽样，改变条件均值与残差形状 | 检验精细条件核相对原核的增量 |
| K11Pperm | 保留真配中心、供体和残差池，在供体访问内部置换连接条件与整向量残差的绑定 | 检验该条件核中真实连接绑定的增量 |

输入统一为 H96+T11+Q60 的 167 维访问表示，采用带权六类线性 softmax（LR）、普通 CE、$t=4$ 和原分类器 W 的 L2 系数 0.0025，bias 无惩罚。特征标准化使用源真实 post 和合法的伪目标 C post。S 的 X、A、T 三槽分别有 144、144 和 48 行。三种 P 风险增加 144 个源父访问各八个生成视图，即 1,152 行 N 槽，共 1,488 行。

三种 P 风险将 A 槽原权重的 10% 分给 N 槽。总训练质量仍为 1，每类为 1/6，N 槽总体质量为 1/30。N 槽的父访问和标签来自独立排序的 source-pre。A 槽的具体来源是 `CORAL(source-post)`。所有新方向使用各自的角色 ID 和原 `classification-train` 规则生成 M8。核、尺度、风险和分类器的复用都要匹配相应的认证范围与指纹。[训练风险实现](F:/Program/VSCode/MyGit/ProxyAnalysis/eval/pseudo_target_rotation_ptv1/risk_math.py) [条件核实现](F:/Program/VSCode/MyGit/ProxyAnalysis/eval/kernel_transfer_analysis_kta1/conditional_kernel.py)

## 3. 从认证、先导到正式评价

| 阶段 | 执行及验收 | 活动计时 |
| --- | --- | --- |
| P0 来源与合成验收 | 认证历史 480 个端点的元数据，登记 360 角色和输入来源，验证窄包过滤、风险重建、预算停止、封存及统计接口 | 结束时累计 22 分 42 秒 |
| P1 固定先导 `p1-01` | 固定 `f0/i1` 的 36 个角色。12 个历史角色重放 48 个端点，24 个新增角色拟合 96 个 LR。24 个 C 核输入指纹均匹配。先导结束时 query 解码计数为零 | 累计 37 分 42 秒 |
| P2 完整轮 `f1-01` | 核验复用先导 144 个端点，补做 108 个历史角色的 432 次重放和 216 个新增角色的 864 次拟合，统一封存 1,440 个端点后推理 | 剩余角色训练和重放 1 小时 11 分 52 秒 |
| P3 评分、统计与归档 | 统一合并 23,040 条新预测和 11,520 条历史评分，重放历史指标，生成主比较、分层、混淆矩阵和错误账本 | 最终累计 1 小时 58 分 42 秒 |

### P0 输入重组与隔离

240 个新增角色的精确历史包路径尚未物化。P0 为每个角色登记可用的合法源组件、目标 C 核和 query 包候选，并验证允许的协议及内容范围。数值读取先在 Arrow 层按角色配方筛选，再物化所需列。目标 C 核在实际训练阶段经过精确输入指纹检查后复用。新增角色重建自身的尺度、CORAL 和 M8 材料。原 120 个角色保留旧风险与模型，由数值重放验证对应关系。[P0 认证报告](F:/Program/VSCode/MyGit/ProxyAnalysis/docs/pseudo-target-rotation-ptv1/P0-preparation-report-20261105.md)

### P1 工程验收和预算

先导上限为累计 1 小时，含已发生的准备活动和 5 分钟收尾预留。144 个端点全部通过验收。最大原坐标梯度为 $9.9976\times10^{-6}$，低于 $10^{-5}$ 门限。目标和梯度重放的最大误差分别为 $6.94\times10^{-17}$ 和 $1.97\times10^{-17}$，低于 $10^{-10}$ 门限。

新增角色用时中位数为 20.19 秒，其中 M8 生成和汇总为 17.62 秒，四臂拟合及逐端点封存为 1.75 秒。先导 GPU 利用率的观测均值为 37.9%，峰值为 61%。先导给出的完整轮保守累计预计为 2 小时 52 分 45 秒，含对当时尚未实测的预测、评分和统计开销预留。用户据此批准 4 小时累计硬上限及 3.2 小时保守预计门。[先导工程与预算报告](F:/Program/VSCode/MyGit/ProxyAnalysis/docs/pseudo-target-rotation-ptv1/pilot-report-p1-01-reviewed-20261105.md)

### P2 和 P3 启动、封存与真实评分

首次分离启动未写出进度，切换到受管会话后完成整轮。完整轮沿用 `Pytorch312` 和 RTX 4060 Ti，采用 CUDA float64 及四条持久 CUDA streams。完整轮新增活动约 1 小时 21 分钟，含开发、合同认证、执行和结项。运行阶段的完整模型屏障核验为 7.03 秒，query 推理与评分材料组合为 14.48 秒，统一概率评分为 0.68 秒，内容簇统计为 1.44 秒。正式轮采集 12,515 次 GPU 观测，平均利用率 33.38%，峰值 75%。主要计算时间集中在生成与汇总训练材料。[终态预算与进度](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/pseudo-target-rotation-ptv1/run-01/full/f1-01/progress.json) [完整阶段计时](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/pseudo-target-rotation-ptv1/run-01/full/f1-01/statistics/summary.json)

先封存全部模型及特征尺度，再读取 240 份新增角色的 query-post 并生成 960 个推理批次。23,040 条无标签 logits 全部封存后，才读取对应的 240 份 query 标签并接入历史的 11,520 条普通 CE 评分。历史预测标签、概率和评分精确重放，原 48 个方法统计格及 1,728 项六类混淆计数一致。最终确认实际 H、query-pre 和伪目标 U 训练数值读取计数均为零。[模型封存](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/pseudo-target-rotation-ptv1/run-01/full/f1-01/models-complete.json) [预测封存](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/pseudo-target-rotation-ptv1/run-01/full/f1-01/predictions-complete.json) [评分输入封存](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/pseudo-target-rotation-ptv1/run-01/full/f1-01/scored-inputs-complete.json) [历史重放核验](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/pseudo-target-rotation-ptv1/run-01/full/f1-01/statistics/historical-replay.json)

## 4. 统计口径和主结果

每个「排除部署 × 伪目标 × 遮蔽」格先汇总十个角色的完整六类混淆矩阵，再分别计算两项 U 业务、四项 C 业务和全六类的宏 F1。C→U 错分计入 U 业务的假阳性。主结果取 36 格等权平均。四臂各有 8,640 条角色预测事件，34,560 行评分去重后覆盖 **18 个不同内容、288 次访问**。每业务三个内容簇。主比较采用 10,000 次按业务分层的整内容簇 bootstrap，所有方法与方向共享同一组内容权重，seed 为 `2026110501`。三项双侧区间分别为 98.3333%，Bonferroni 家族标称覆盖率为 95%。CUDA64 与固定 64 次 CPU 重放的最大差为 $2.22\times10^{-16}$。[完整统计报告](F:/Program/VSCode/MyGit/ProxyAnalysis/docs/pseudo-target-rotation-ptv1/full-results-report-f1-01-20261105.md)

| 方法 | F1_U | F1_C | 全六类宏 F1 | CE_U ↓ | Brier_U ↓ |
| --- | ---: | ---: | ---: | ---: | ---: |
| S | 78.36% | 84.59% | 82.52% | 0.884955 | 0.415915 |
| K00P | **81.43%** | 86.10% | 84.55% | 0.769893 | 0.365277 |
| K11P | 81.41% | **86.23%** | **84.62%** | **0.755583** | **0.360275** |
| K11Pperm | 81.10% | 86.16% | 84.47% | 0.767660 | 0.364913 |

| 预登记比较 | ΔF1_U（百分点） | 校正后区间（百分点） | ΔCE_U | ΔBrier_U |
| --- | ---: | ---: | ---: | ---: |
| K00P − S | **+3.07** | **[+1.85, +4.11]** | −0.115062 | −0.050638 |
| K11P − K00P | −0.02 | [−0.68, +0.79] | −0.014310 | −0.005002 |
| K11P − K11Pperm | +0.32 | [−0.22, +0.87] | −0.012077 | −0.004638 |

这里的家族区间对应预登记的 $F1_U$ 终点。概率指标和业务分项作为描述性结果。跨零区间保留正、负增量的可能性。[精确主比较数据](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/pseudo-target-rotation-ptv1/run-01/full/f1-01/statistics/primary_comparisons.csv)

## 5. 历史环、新增方向和业务代价

| 方法 | 历史 12 格 F1_U | 新增 24 格 F1_U | 全部 36 格 F1_U |
| --- | ---: | ---: | ---: |
| S | 78.04% | 78.53% | 78.36% |
| K00P | 81.65% | 81.32% | 81.43% |
| K11P | 81.09% | 81.57% | 81.41% |
| K11Pperm | 81.20% | 81.05% | 81.10% |

相对 S，K00P 在历史格提升 3.61 个百分点，在新增格提升 2.79 个百分点。K11P 相对 K00P 的变化在历史格为 −0.57 个百分点，在新增格为 +0.26 个百分点。两部分以 1:2 汇总，因此完整轮的平均增量接近零。历史与新增格都使用相同的 18 个 query 内容，差异反映方向覆盖的变化。

| 排除部署 | 伪目标 | K00P − S 的 ΔF1_U | K11P − K00P 的 ΔF1_U | K11P − PERM 的 ΔF1_U |
| --- | --- | ---: | ---: | ---: |
| SS | Trojan | −2.55 | +1.88 | +1.32 |
| SS | VLESS | +0.84 | +0.27 | +1.33 |
| SS | VMess | +1.16 | +0.46 | +0.67 |
| Trojan | SS | +5.33 | −2.18 | −1.23 |
| Trojan | VLESS | +3.84 | +0.57 | +0.54 |
| Trojan | VMess | +4.25 | −0.15 | +0.01 |
| VLESS | SS | +5.93 | −0.58 | +0.66 |
| VLESS | Trojan | +3.12 | −0.99 | −0.85 |
| VLESS | VMess | +3.78 | −0.09 | +0.28 |
| VMess | SS | +6.24 | −1.39 | −0.92 |
| VMess | Trojan | +3.38 | +0.86 | +1.42 |
| VMess | VLESS | +1.47 | +1.12 | +0.55 |

表中单位均为百分点，各方向先对其三个遮蔽格等权汇总。K00P 相对 S 有 11 个方向点估计为正。唯一例外是排除 SS、以 Trojan 为伪目标。按实际 query 伪目标分别汇总，四个部署均有正增量，SS 最大，为 +5.83 个百分点。K11P 相对 K00P 有六个正向、六个负向，以 SS 为伪目标的三个方向均下降，其平均降幅为 1.38 个百分点。[12 个方向分项](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/pseudo-target-rotation-ptv1/run-01/full/f1-01/statistics/direction_metrics.csv) [伪目标部署分项](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/pseudo-target-rotation-ptv1/run-01/full/f1-01/statistics/deployment_metrics.csv)

K00P 相对 S 的整体 $F1_C$ 提升 1.51 个百分点。K11P 相对 K00P 和 S 的整体 $F1_C$ 分别提升 0.13 和 1.64 个百分点。预设的 C 代价范围为整体最多下降 1 个百分点、各伪目标部署最多下降 2 个百分点，K11P 对两项参照的十项检查均在范围内。该代价检查按伪目标汇总，单一方向仍可能出现更大的下降。[C 代价表](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/pseudo-target-rotation-ptv1/run-01/full/f1-01/statistics/C_cost.csv)

## 6. 下游改善从哪里来

| 比较 | U 修复 | U 新增错误 | 净减少错误 | U→C 错分（参照→候选） |
| --- | ---: | ---: | ---: | ---: |
| K00P − S | 159 | 54 | **105** | **783 → 681** |
| K11P − K00P | 40 | 39 | 1 | 681 → 682 |
| K11P − K11Pperm | 44 | 32 | 12 | 692 → 682 |

这里统计的是同一预测角色上的配对事件。K00P 相对 S 净减少 105 个 U 错误，其中 U→C 错分减少 102 个。改善体现为更少把缺少目标侧训练样本的 U 业务判为 C。业务分项上，MDN 文档、YouTube 播放和 Wikipedia 文章的 U F1 分别提高约 5.41、4.58 和 4.52 个百分点。按封存预测逐一剔除单个内容重算时，K00P−S 的增量落在 +2.72 至 +3.36 个百分点，作为同批内容的描述性敏感性检查。[错误翻转汇总](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/pseudo-target-rotation-ptv1/run-01/full/f1-01/statistics/error_flip_summary.csv) [业务分项](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/pseudo-target-rotation-ptv1/run-01/full/f1-01/statistics/overall_business_metrics.csv)

K11P 相对 K00P 的 CE 与 F1 分离可以由同一批预测解释。2,880 个 U 角色事件中有 2,792 个最高分标签保持一致，约 89% 的 CE 净下降来自这些事件。K11P 调整了许多样本分配给真实标签的概率，只有少量样本跨过决策边界。40 个修复与 39 个新增错误几乎相抵。Wikipedia U 分项有 3 个修复和 12 个新增错误，宏 F1 下降约 1.65 个百分点，交叉熵点估计仍略降。[逐事件概率与边际账本](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/pseudo-target-rotation-ptv1/run-01/full/f1-01/statistics/probability_margin_ledger.csv)

## 7. 结论及适用范围

1. **下游分类的正结果属于 K00P 增广方案。** 在合法 C 校准、整内容留出和固定六分类的条件下，它相对强 post 基线的收益扩展到了原历史环之外。现有分类方案以 K00P 为主有直接实验依据。
2. **精细条件核带来了较好的概率评分点估计。** K11P 相对 K00P 的总体 F1 差值接近零，方向分项有明显差异。K11P 与置换臂的对照仅针对当前供体访问内的条件与残差绑定，额外分类收益尚未确立。
3. **证据范围是同批数据的源内轮换。** 统计区间以现有固定模型与 18 个内容为条件。角色、方向和重复预测事件增加了对比覆盖。实际 H 表现、异批次复核和其他部署配置仍属于单独的评价范围。历史材料的全局封存缺口及 CMA1 历史访问审计缺口随原证据保留。

完整逐业务结果、四臂混淆矩阵和分层附表可从原正式报告复核。本文汇总全流程及封存结果，并补充基于已封存预测的错误和敏感性分析。[正式结果报告](F:/Program/VSCode/MyGit/ProxyAnalysis/docs/pseudo-target-rotation-ptv1/full-results-report-f1-01-20261105.md) [统计产物索引](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/pseudo-target-rotation-ptv1/run-01/full/f1-01/statistics/table-index.json) [完整轮结项封存](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/pseudo-target-rotation-ptv1/run-01/full/f1-01/complete.json)
