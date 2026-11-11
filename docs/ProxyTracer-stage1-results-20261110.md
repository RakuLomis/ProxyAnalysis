# ProxyTracer 第一阶段 · Post-LR 结果

2026-11-10 · Extend Content · P0–P5

## 队列和观测

正式矩阵覆盖 SS、VLESS、Trojan 和 VMess 四个 TCP 部署。30 个配置目标各有四轮访问，每个部署 120 次，共 480 次物理访问。URL 任务有 30 类，域名任务有 5 类。25 个目标直接按配置 URL 对齐，5 个 YouTube 视频按规范视频 ID 对齐。三次路由台账修正沿用既有审核通过的 lineage 记录。 [P0 队列](../outputs/proxytracer-stage1/run-01/p0/complete.json) · [原队列定义](extend-calibration-20260930/v3-cohort-and-observation.md)

正式表示采用 W6，特征是上行、下行各自的正载荷字节数、正载荷事件数和方向连续段数。从 480 份分别封存的 post 事件文件重放 11,390,266 条事件。采用登记的离线访问范围、承载索引和双侧共同就绪至浏览器结束的窗口。Z167 的历史共同连接集合经过双侧资格筛选，W6 的六项数值则能直接从 post 事件重放。 [post 特征构造](../eval/proxytracer_stage1/post_data.py) · [历史 W 与 T 口径](extend-calibration-20260930/v3-cohort-and-observation.md)

新轮次划分补查 365 份物理 post 捕获、1,186 个路径与访问组合。登记承载、捕获摘要、SYN 签名和完整正载荷包指纹均未发现跨训练测试边界冲突。三条窗口内有 TCP 事件但缺 SYN 的路径绑定了历史独立建连记录。补审计没有打开 pre 捕获。 [补充审计](../outputs/proxytracer-stage1/run-01/p0/identity.json) · [独立建连证据收据](../outputs/proxytracer-stage1/run-01/p0/identity-complete.json)

## 训练、推理和评分

- S1 和 S2 对 URL30 与域名5 分别拟合。四次外层每次同步留一个重复轮次。S1 每部署每折为 90 次训练与 30 次测试。S2 共用一个模型，每折为 360 次训练与 120 次测试。
- S3 单列未知 URL 归属已知域名。五折整 URL 留出，所有重复和跨协议副本同折。S3 单协议每折为 96 次训练与 24 次测试，共用模型为 384 次训练与 96 次测试。
- 分类器采用 Pytorch312 CUDA float64 多项 LR，训练 post 计算均值与尺度，类别等权，联合模型先在各类内部署等权。原坐标权重 L2 为 0.0025，截距无惩罚。固定 SS 第 1 轮的两个合格先导端点直接纳入完整矩阵。训练、测试 post 和评分标签分别落盘。先封存模型，再封存无标签预测，最后评分。
- S1/S2 完成 40 个模型、1,920 条预测。S3 完成 25 个模型、960 条预测。用独立实现从封存预测复算了 24 个任务与部署汇总单元，宏 F1 和准确率与原汇总一致。哈希核验覆盖全部模型、训练包、测试 post 包和评分标签包。两次运行的 post 特征访问审计都记录 pre 数值读取为 0、历史 H 数值包读取为 0。

## 正式结果

每部署先汇合全部外层折，再计算完整标签集宏 F1。表中分数为四部署等权平均。

| 任务 | 单协议宏 F1 | 共用模型宏 F1 | 共用减单协议 | 单协议准确率 | 共用模型准确率 |
| --- | ---: | ---: | ---: | ---: | ---: |
| URL30 已知 URL 新访问 | 15.11% | 10.48% | −4.63 pp | 19.38% | 13.75% |
| 域名5 已知域名新访问 | 67.90% | 59.48% | −8.42 pp | 72.29% | 65.83% |
| S3 未知 URL 归属域名 | 68.32% | 60.50% | −7.82 pp | 72.92% | 67.71% |

同一轮次留出下，六项流量总量和方向摘要对站点类别的辨识远高于 30 个具体 URL。共用模型在三个任务上的部署等权宏 F1 均较低。其中闭集 URL 在 VLESS 与 Trojan 的结果方向不同，逐部署分项保留在原表。S3 和域名闭集使用不同的留出单位和训练样本量，绝对分数分别报告。

本阶段提供的是 W6 Post-LR 基线。后续 ProxyTracer 真配预训练、跨协议 A→B 后训练以及 Broad 扩类各有独立合同。Broad 目前仍以 41 个代理 URL 和 31 个配置域名的历史资格清单为候选。 [研究主线](ProxyTracer-research-mainline-20261110.md) · [Broad 资格](url64-flow-transfer-extend/qualification-g1.md)

- [S1/S2 详细统计](../outputs/proxytracer-stage1/run-01/closed-set/statistics.json) · [完成收据](../outputs/proxytracer-stage1/run-01/closed-set/complete.json)
- [S3 详细统计](../outputs/proxytracer-stage1/run-01/url-held-out/statistics.json) · [完成收据](../outputs/proxytracer-stage1/run-01/url-held-out/complete.json)
