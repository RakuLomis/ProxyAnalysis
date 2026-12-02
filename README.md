# ProxyAnalysis

ProxyAnalysis 是面向代理前后加密流量的研究代码库。TrafficTracer 提供双侧采集、访问边界和对应关系。本仓库负责清点观测数据、提取可复现的特征、分析代理造成的变化，并用 ProxyTracer 实验检验训练期的 pre/post 配对能否改善只使用 post 的分类。

## 代码导航

| 路径 | 主要职责 |
| --- | --- |
| [`src/proxy_analysis/cli.py`](src/proxy_analysis/cli.py) | `proxy-analysis` 命令行入口。清点数据、审计索引、提取特征、生成机器学习表和运行统计分析。 |
| [`parsing/`](src/proxy_analysis/parsing/) · [`indexing/`](src/proxy_analysis/indexing/) · [`schemas/`](src/proxy_analysis/schemas/) | 解码 PCAPNG 和可见协议字段，解析 TrafficTracer 索引，定义包、连接、访问和共享承载的身份与数据结构。 |
| [`pipeline/`](src/proxy_analysis/pipeline/) · [`sequences/`](src/proxy_analysis/sequences/) · [`features/`](src/proxy_analysis/features/) | 按捕获、连接或访问窗口提取包长、方向、IAT、方向段、Flow Reversals（FR）、并发量和双侧变化。派生统计由仓库代码计算。 |
| [`alignment/`](src/proxy_analysis/alignment/) · [`statistical/`](src/proxy_analysis/statistical/) · [`replication/`](src/proxy_analysis/replication/) | 对齐 URL 与资源访问，整理代理前后及协议间的对照表，比较分布、统计量和重复访问的一致性。 |
| [`extend_calibration/`](src/proxy_analysis/extend_calibration/) · [`protocol_normalization/`](src/proxy_analysis/protocol_normalization/) · [`observation/`](src/proxy_analysis/observation/) | 处理 Extend 数据的共同窗口与重组，区分连接与共享承载的观测范围，支持协议机制与记录级分析。 |
| [`modeling/`](src/proxy_analysis/modeling/) · [`crosscontent/`](src/proxy_analysis/crosscontent/) · [`paired_information/`](src/proxy_analysis/paired_information/) | 提供统计基线、内容划分、业务识别、跨部署迁移与配对信息诊断。 |
| [`eval/`](eval/) | 按实验组织数据许可、训练、推理、评分、审计和绘图。许多版本保留各自的输入和产物约定，可从对应报告定位入口。 |
| [`configs/`](configs/) · [`tests/`](tests/) · [`docs/`](docs/) | 特征与历史实验配置、核心包单元测试、阶段报告和论文源稿。部分实验的合成验收与运行代码一起保存在 `eval/`。 |

## 从哪里读 ProxyTracer

1. 从[研究主线](docs/ProxyTracer-research-mainline-20261110.md)了解样本、标签和划分。域名闭集识别允许同一 URL 的不同访问出现在训练和测试中。未知 URL 归属域名要求整个 URL 及其别名留出。跨协议适配另外记录源、目标及目标训练数据预算。
2. 从[第一阶段](eval/proxytracer_stage1/)了解访问清单、划分及 post 事件输入，再看[第二阶段](eval/proxytracer_stage2/)的纯 post 监督、post 预训练、真实配对与同内容错配控制。[B1 的 `features.py`](eval/proxytracer_baseline/features.py)给出 STAT178 的特征名、单位及转换，是统计基线的入口。
3. 从[PTT-Full 适配](eval/proxytracer_ptt_full/)了解协议字段、访问汇聚和训练日程。当前融合模型将 128 维 PTT 表征与 STAT178 的 64 维编码拼接，再把融合分类头与直接 STAT178 线性支路的 logits 相加。对应的[模型](eval/proxytracer_ptt_q4_f1_nr2/model.py)、[训练步骤](eval/proxytracer_ptt_q4_f1_nr2/trainer.py)和[数值汇聚](eval/proxytracer_ptt_q4_f1_nr2/pooling.py)位于 NR2。
4. 从[O1 编排](eval/proxytracer_ptt_q4_f1_o1_full/run.py)顺着[数据读取](eval/proxytracer_ptt_q4_f1_o1_full/reader.py)、[训练](eval/proxytracer_ptt_q4_f1_o1_full/fit.py)和[评价](eval/proxytracer_ptt_q4_f1_o1_full/evaluation.py)看完整流程。J-S 直接使用 post 监督，J-P 先做同次访问的 pre/post 对比预训练，再使用 post 监督微调。两个分类器都用 post 推理。

访问级实验按父访问分配包、连接及双侧观测。URL、域名与访问身份承担标签、分组和审计职责。对照前应核对访问范围、内容划分、部署和可用信息，尤其留意同一连接或共享承载在不同观测口径中的含义。

## 主要报告

| 想了解的问题 | 建议阅读 |
| --- | --- |
| 数据集与代理前后关联的研究历程 | [阶段性结果](docs/stage-results-summary.md)、[代理前后关联总结](docs/proxy-correspondence-stage-summary-20261014.md) |
| Extend 的观测和训练资源定义 | [v3 实验契约](docs/extend-calibration-20260930/v3-experiment-contract.md)、[复现指南](docs/extend-calibration-20260930/v3-reproduction-guide.md) |
| 漂移建模、训练材料与分类器的关系 | [前训练与后训练总结](docs/pretraining-posttraining-methods-and-results-summary-20261030.md)、[MoE 与傅里叶实验总结](docs/MoE-Fourier-experiments-comprehensive-summary-20261029.md) |
| ProxyTracer 的统计基线和配对对照 | [第一阶段](docs/ProxyTracer-stage1-results-20261110.md)、[第二阶段](docs/proxytracer-stage2/complete-results-analysis-20261111.md)、[B1-A](docs/proxytracer-baseline/B1-A-complete-results-analysis-20261112.md) |
| PTT 融合模型的训练与结果 | [结构适配](docs/proxytracer-ptt-full/architecture-and-integration-analysis-20261112.md)、[NR2 源内三折](docs/proxytracer-ptt-full/Q4-F1-NR2-full-results-report-20261116.md)、[O1 外层评价](docs/proxytracer-ptt-full/Q4-F1-O1-full-results-report-20261117.md) |
| 论文源稿与绘图 | [LaTeX 稿件](docs/paper/)、[`eval/proxy_boundary_paper`](eval/proxy_boundary_paper/) |

O1 对单 VLESS 部署下同一批 30 个已见 URL 的新访问评价，五类宏 F1 为 J-P **63.89%**、J-S **56.97%**、STAT178-LR **66.10%**。J-P 相对 J-S 多判对 1 次访问，宏 F1 点差为 **+6.92 个百分点**，95% 配对区间为 **[0，16.31] 个百分点**。NR2 的 85.63%／81.33% 来自另一套源内重复访问三折。两个报告分别说明划分、训练资源和适用范围。

## 本地使用

核心包要求 Python 3.12 或更新版本。团队已有 `Pytorch312` 环境时，可在仓库根目录执行以下命令验证 CLI 和运行核心测试。

```powershell
conda activate Pytorch312
python -m pip install -e ".[dev]"
proxy-analysis --help
proxy-analysis config-check configs/feature-defaults.yaml
python -m pytest
```

`inventory` 和 `index-audit` 接收本地数据集根目录，`run-dataset` 将会话特征写入指定结果目录。先用 `--help` 查看参数，再按实验报告确认观察窗口与配置。连接级 `extract-pair-features` 的命令入口支持 VLESS 和 Shadowsocks。Hysteria2 的共享承载使用 `extract-hy2-window-features`。

数据入口包括[原始采集目录配置](configs/dataset-layout.yaml)、[0914 复现实验配置](configs/replication-20260914.yaml)、[0916 内容泛化配置](configs/content-generalization-20260916-business.yaml)及 [Extend 校准配置](configs/extend-calibration-20260930.yaml)。PTT 实验还需要匹配的 PyTorch、CUDA、PyG 和上游 `traffic_encoder` 检出。依赖及版本固定方式见[模型接入说明](models/README.md)。

`Datasets/`（采集数据）、`outputs/`（运行产物）、`plan/`（本地计划）和 `models/traffic_encoder/`（独立上游检出）由 Git 忽略。复现实验时根据对应报告向团队取得相同数据和前置产物。个别历史入口绑定了本机路径、封存哈希或资源合同，运行前以该实验自己的配置和报告为准。
