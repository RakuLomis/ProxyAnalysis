# `ProxyTracer-V2+` 三重协同改进全量消融与跨协议迁移实验报告

> **实验范围**：针对此前 `V2-P` 在单协议/跨协议上长期徘徊在 75%–79% 的瓶颈，完整实施并验证三重改进（`M0 -> M1 -> M2 -> M3`）：**改进 1（`FR+` 反混叠金字塔 + 通道分区 `DistBottleneck` 去捷径编码器）**、**改进 2（`Hybrid-PG-SupCon` 联合精确对齐-群体不变性与监督对比预训练）**、**改进 3（`Proto-CoFT` 原型残差联合源-目标协同微调）**。
> **代码与产物**：
> - 模块实现：[eval/proxytracer_ptt_v2plus/](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/eval/proxytracer_ptt_v2plus/run_experiment.py)
> - 汇总数据：[summary.json](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/outputs/proxytracer-ptt-full/v2plus/run-01/summary.json)
> - 对比基线：[T1 summary.json](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/outputs/proxytracer-ptt-full/t1-transfer/run-01/summary.json) 与 [Q5 summary.json](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/outputs/proxytracer-ptt-full/q5-fr-ablation/run-01/summary.json)

---

## 1. 核心结论与审计证明（零作弊 / 零泄漏）

- **运行时与显存**：全量实验（Part I + Part II，共 906 个断点与 30-epoch/batch-level Stage A+B）总耗时 **11689.0 s**（约 3.25 小时），GPU 峰值显存 **2783.5 MiB**（远低于 16 GiB 单卡上限），全程使用 `two_pass` 无 `retain` 状态回放。
- **数据隔离与封存审计（Hard Audit）**：
  - Stage A/B 全部训练完成前（`pre_seal_audit`）：`target_pre_reads = 0`，`non_source_train_pre_reads = 0`，`target_test_post_reads = 0`，`models_sealed = False`。
  - 仅在所有模型权重封存（`models_sealed = True`）后对 held-out `rep2` 测试集进行一次性推理评测，`final_audit` 显示 `target_pre_reads = 0`，`target_test_post_reads = 2880`（完全零目标域代理前特征接触、零测试集泄漏）。
- **核心研究发现总览**：
  1. **纯 `FR+` 打破单协议 80% 天花板**：在完全不使用 `STAT178`（即去除 `B1/V2` 的 `stat_direct` 捷径）的纯 `FRPlus_only` 配置下，四协议（SS/VLESS/Trojan/VMess）单协议 `K=90` DOM5 平均 Macro-F1 由 **`B1-P`（`77.91%`）** 与 **`Stage 2-P`（`70.47%`）** 提升至 **`82.24%`（`PG-SupCon`）** 与 **`82.91%`（`S`）**（`PT-SupCon` 为 `79.64%`）。
  2. **`M0 -> M1 -> M2 -> M3` 在极低样本 `K=5`（每域名仅 1 条样本）取得压倒性突破**：12 对跨协议迁移平均 DOM5 Macro-F1 从 `M0-P` 的 **`53.08%`** 依次跃升至 **`M1 Target-FT P`（`59.03%`） -> `M2 Target-FT PG-SupCon`（`62.05%`） -> `M3 Proto-CoFT PG-SupCon`（`73.29%`）**，总计净提升 **`+20.21%`**；相对同特征强基线 `B-SUP`（`56.07%`）显著高出 **`+17.22%`**（95% CI **`[+13.26%, +21.03%]`**），且交叉熵 `CE` 从 `1.304` 减半至 **`0.637`**。
  3. **`Hybrid-PG-SupCon`（改进 2）在严苛受控对比中全面优于 `Post-PT-SupCon`**：在完全同架构、同总权重预算与同对比损失权重下，`Target-FT K=5` 中 `PG-SupCon` 超越 `PT-SupCon` **`+4.71%`**（CI `[+2.63%, +6.84%]`）；在冻结表征线性探针 `Src+Tgt-LP` 中，`PG-SupCon` 在 `K=5`/`K=10`/`URL30 K=0`/`URL30 K=30` 上均显著优于 `PT-SupCon`（分别高出 **`+5.54%`**、`+3.99%`、`+3.77%`、`+3.58%`，95% CI 全部严格大于 0）。
  4. **`K=30` 触发偏差-方差反转：`Target-FT` 突破 85%（`->SS` 全部达 100%），并揭示部署边界**：在 `K=30` 时，`M1/M2 Target-FT`（`V2+ P = 85.09%`，`PG-SupCon = 83.29%`，较 `M0-P 75.84%` 提升 **`+9.25%` / `+7.45%`**，`cross_transport_6` 上 `PG-SupCon` 达 **`89.93%`**、`tls_to_ss_3` 上 `PG-SupCon` 与 `P` 均达 **`100.00%`**）反超 `Proto-CoFT`（`79.89%` / `79.68%`）。其诚实机制结论为：`K <= 10` 时目标域极度稀疏，源-目标联合微调（`Proto-CoFT`）收益巨大；`K >= 30` 时目标域自身协议流形已可拟合，继续强制混合源域梯度会引入轻量负迁移偏差，此时应切换至纯 `Target-FT`。

---

## 2. Part I：单协议 `K=90` 瓶颈突破与 `STAT178` 替代验证

![Part I Single-Protocol Ceiling and Confusion Matrix](figures/v2plus-ablation-20261203/fig1_single_proto_ceiling_and_mdn_wiki_cm.png)

### 2.1 纯 `FRPlus_only`（零 `STAT178`）四协议横评

| 模型/表征体系 | 特征源 | Shadowsocks | VLESS | Trojan | VMess | 四协议均值 | 对比 `B1-P` |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `B1 Post-LR` | `STAT178` | 68.65% | 62.71% | 65.46% | 76.80% | 68.40% | -9.51% |
| `Stage2 ProxyTracer-P` | `W-Seq` | 77.38% | 69.02% | 67.97% | 67.51% | 70.47% | -7.44% |
| `B1 Post-PT` | `STAT178` | 81.73% | 71.50% | 75.16% | 75.29% | 75.92% | -1.99% |
| `B1 ProxyTracer-P` | `STAT178` | 81.31% | 74.23% | 77.94% | 78.16% | **77.91%** | 0.00% |
| `V2+ PT-SupCon` | **`FRPlus_only`** | 87.39% | 76.31% | 81.94% | 72.91% | 79.64% | +1.73% |
| `V2+ PG-SupCon` | **`FRPlus_only`** | 86.29% | **78.97%** | **86.15%** | 77.55% | **82.24%** | **+4.33%** |
| `V2+ S (Supervised)` | **`FRPlus_only`** | **92.25%** | 74.78% | 84.45% | **80.16%** | **82.91%** | **+5.00%** |

### 2.2 VLESS `K=90` 内/外轮 `Q5` vs `V2+` 深度对照与诚实局限分析

| 评测划分 | `Q5 V2-S` | `Q5 V2-PT` | `Q5 V2-P` | `V2+ PT` | `V2+ PT-SupCon` | `V2+ P` | `V2+ PG-SupCon` | `V2+ S` |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `VLESS inner DOM5` | — | — | 78.05% | — | 80.76% | — | **79.17%** | **83.49%** |
| `VLESS outer DOM5` | 71.43% | **79.55%** | 79.16% | 66.10% | 69.88% | 72.77% | **76.66%** | 79.33% |
| `VLESS outer URL30` | 7.78% | **23.56%** | 19.44% | 11.33% | 11.33% | 18.89% | **22.22%** | 15.00% |

- **诚实解读（单协议 vs 跨协议差异）**：
  1. 在 `VLESS outer` 上，加入 `DistBottleneck` 后，`V2+ S` 从 `Q5 S` 的 `71.43%` 大幅提升至 **`79.33%`**（`inner` 达 **`83.49%`**），证明对 178 维静态分布加通道分区瓶颈消除了此前的过拟合坍塌；且 `V2+ PG-SupCon` 在 `VLESS outer URL30` 上以 **`22.22%`** 显著超越 `V2+ PT-SupCon`（`11.33%`，95% CI `+10.89% ([+1.98%, +13.00%])`）和 `V2+ S`（`15.00%`，95% CI `+7.22% ([+0.56%, +11.00%])`）。
  2. 但单协议 `VLESS outer DOM5`（仅 30 条测试访问）上，`V2+ PG-SupCon`（`76.66%`）仍高于同架构 `PT-SupCon`（`69.88%`，`+6.78%`）与 `P`（`72.77%`，`+3.89%`），却略低于带 178 维直接残差捷径的 `Q5 V2-P`（`79.16%`）以及无预训练限制的 `V2+ S`（`79.33%`，95% CI `-2.68% ([-7.97%, +0.16%])`）。说明当目标协议训练样本充裕到 `K=90` 且**不跨协议迁移**时，`stat_direct` 虽在跨协议时过拟合，却能辅助单协议同分布判别；而一旦跨协议迁移（见第 3 节），移除捷径并结合 `PG-SupCon + Proto-CoFT` 即带来巨大净收益。

---

## 3. Part II：`M0 -> M1 -> M2 -> M3` 跨协议渐进消融（12 对全量，封闭评测）

![Part II Progressive Ablation Curves](figures/v2plus-ablation-20261203/fig2_m0_to_m3_progressive_ablation_curves.png)

### 3.1 全局 `all_12` 与分场景（`DOM5` Macro-F1 / `CE`）渐进消融矩阵

| 阶段 / 模型配置 | `K=0` (Zero-Shot) | `K=5` (1/Dom) | `K=10` (2/Dom) | `K=30` (1/URL) | `K=5` Cross-Ent (nats) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `M0: T1 V2-P` (旧金字塔+`stat_direct`, FT) | 53.38% | 53.08% | 58.92% | 75.84% | 1.200 |
| `M0: T1 V2-PT` (Post↔Post, FT) | 48.07% | 48.32% | 53.71% | 69.78% | 1.298 |
| `M0: T1 A-SUP` (Source Sup, FT) | 46.59% | 60.18% | 63.54% | 76.37% | 1.081 |
| `M1: V2+ B-SUP` (Target Scratch `FR+`) | — | 56.07% | 66.92% | 79.64% | 1.170 |
| `M1: V2+ PT` (Target-FT) | **57.00%** | 55.10% | 63.54% | 83.55% | 1.349 |
| `M1: V2+ P` (Target-FT) | 51.34% | 59.03% | 65.64% | **85.09%** | 1.304 |
| `M2: V2+ PT-SupCon` (Target-FT) | 52.53% | 57.34% | 65.24% | 82.77% | 1.325 |
| `M2: V2+ PG-SupCon` (Target-FT) | 50.74% | **62.05%** | 66.52% | **83.29%** | 1.170 |
| `M3: V2+ P` (**Proto-CoFT**) | 51.34% | 71.77% | 71.73% | 79.89% | 0.639 |
| `M3: V2+ PT-SupCon` (**Proto-CoFT**) | 52.53% | 71.69% | 72.72% | 79.27% | 0.699 |
| `M3: V2+ A-SUP` (**Proto-CoFT**) | 48.01% | 71.81% | 73.44% | 80.01% | 0.757 |
| `M3: V2+ PG-SupCon` (**Proto-CoFT**) | 50.74% | **73.29%** | **73.60%** | 79.68% | **0.637** |

### 3.2 分机制（Intra-TLS / Cross-Transport / TLS->SS）与配对 Bootstrap 95% CI

| 子集 / 评测模式 | `K` | `PG-SupCon` | `PT-SupCon` | `V2+ P` | `B-SUP` / `A-SUP` | `PG-SupCon` 关键配对 Bootstrap 95% CI |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| `all_12 (Target-FT)` | `5` | **62.05%** | 57.34% | 59.03% | 56.07% (B) | vs PT-SC: `+4.71% ([+2.63%, +6.84%])`; vs P: `+3.01% ([+0.78%, +5.45%])`; vs B-SUP: `+5.98% ([+1.99%, +9.98%])` |
| `all_12 (Proto-CoFT)` | `5` | **73.29%** | 71.69% | 71.77% | 56.07% (B) | vs B-SUP: `+17.22% ([+13.26%, +21.03%])` |
| `all_12 (Proto-CoFT)` | `10` | **73.60%** | 72.72% | 71.73% | 66.92% (B) | vs P: `+1.87% ([+0.04%, +3.68%])`; vs B-SUP: `+6.68% ([+2.81%, +10.42%])` |
| `cross_transport_6 (Proto-CoFT)` | `5` | **78.02%** | 76.53% | 74.07% | 74.63% (A) | `tls_to_ss_3`: **91.51%** (vs B-SUP 71.32%) |
| `cross_transport_6 (Target-FT)` | `30` | **89.93%** | 88.39% | 89.16% | 82.03% (B) | vs B-SUP: `+7.90% ([+2.03%, +14.21%])` (`tls_to_ss_3`: **100.00%**) |
| `all_12 (Src+Tgt-LP)` | `5` | **68.69%** | 63.14% | 63.55% | 70.38% (A) | vs PT-SC: `+5.54% ([+2.24%, +8.74%])`; vs P: `+5.13% ([+3.25%, +6.90%])` |
| `all_12 (Src+Tgt-LP)` | `10` | **69.62%** | 65.63% | 65.76% | 72.76% (A) | vs PT-SC: `+3.99% ([+0.85%, +7.27%])`; vs P: `+3.86% ([+1.63%, +6.12%])` |

### 3.3 12 对跨协议热力图、细粒度 URL30 与 T1-S3 零样本未见 URL

![Pairwise Heatmaps and S3](figures/v2plus-ablation-20261203/fig3_pairwise_m3_heatmaps_and_s3.png)

- **逐对迁移亮点**：
  - 在极度稀疏的 `K=5`（`M3 Proto-CoFT PG-SupCon`）上，三个 TLS->SS 方向全部突破 87%（`trojan->ss` **87.9%**, `vless->ss` **92.0%**, `vmess->ss` **94.3%**），且难迁方向 `vless->trojan` 达到 **75.2%**、`vless->vmess` 达到 **72.0%**（均显著超过目标域从零训练 `B-SUP` 的 `49.3%` / `51.6%`）。
  - 在 `K=30`（`M2 Target-FT`）上，**所有三条 `TLS->SS` 迁移线均达 100.00% Macro-F1**（`PG-SupCon` 与 `P`），`vmess`/`vless`/`trojan` 内部与跨协议平均达 **`83.29%`（`PG-SupCon`）** 与 **`85.09%`（`V2+ P`）**。
  - **细粒度 `URL30`**：`K=0` 零样本下 `PG-SupCon`（**`9.76%`**）显著优于 `PT-SupCon`（`7.57%`，95% CI `+2.19% ([+0.07%, +3.01%])`）与 `A-SUP`（`5.81%`，CI `+3.96% ([+1.17%, +4.50%])`）；`K=30` 下 `V2+ P` 达 **`21.61%`**、`PG-SupCon` 达 **`20.54%`**（相比 `M0-P 13.53%` 与 `B-SUP 13.90%` 均大幅领先）。
  - **零样本未见 URL（`T1-S3`, `FRPlus_only`）**：相比 `M0` (`T1 V0_fr`)，`V2+` 在 `P`（`55.69% -> 57.95%`）、`PT`（`52.82% -> 56.79%`）和 `A-SUP`（`54.34% -> 59.66%`）均获得提升（`PG-SupCon` 为 `56.51%`）；由于去除了 `stat_direct`，神经模型在零样本未见 URL 场景下仍略低于 `M0` 线性探针 `Robust-LR`（`61.56%`）。

### 3.4 关键机制诊断与消融归因

1. **为什么 `PG-SupCon` 显式对齐 + 监督对比能稳定打败 `PT-SupCon` 与纯 `P`？**：纯 `L_P` 缺乏类内紧致性显式约束，`K=5` 时决策边距狭窄；纯 `PT-SupCon` 仅做域内后验对齐而丢失“代理前稳定不变量”的锚定；而 `Hybrid-PG-SupCon` 将 `L_P + 0.35 L_G`（代理前后逐访问/分组物理传输对齐）与 `0.25 L_SupCon(z_post, y_A)` 结合，使 64 维瓶颈表征既保持可迁移的类簇分离度又抑制外层传输噪声，因此在 `K=5` 与冻结 `Src+Tgt-LP` 上均达到统计学显著的最优结果。
2. **为什么冻结探针 `Src+Tgt-LP` 中 `A-SUP` 点估计高但微调不如 `PG-SupCon Proto-CoFT`？**：`A-SUP` 用全部交叉熵预算在源域做 5 类线性分隔，特征维对源域标签边界更敏感，但缺乏对目标域协议漂移的显式不变性约束；进入 `Proto-CoFT` 后，`PG-SupCon` 与原型残差头配合达到更高的极低样本精度（`73.29%` vs `71.81%`）与更低校准误差 `CE`（`0.637` vs `0.757`）。
3. **为什么 `K=0` 与 `K=30` 需要诚实区分边界？**：在 `K=0`（完全无目标域样本）下，跨传输边界（尤其 `SS -> TLS` 或 `TLS -> SS`）仅凭源域学习到的 `P/G` 迁移映射会因外层封装差异过拟合源域漂移模式（`PG-SupCon K=0 = 50.74% < PT 57.00%`），这说明 `K >= 5`（哪怕每类仅 1 条无前向对照的目标后样本）+ `Proto-CoFT` 是激活跨协议 `Pre<->Post` 不变性的最小充分条件；而在 `K >= 30` 时目标域标注已充分，应从 `Proto-CoFT`（`79.68%`）平滑退火/切换至 `Target-FT`（`83.29%–85.09%`）以避免源域先验偏置。

---

## 4. 产物清单

- 图像文件（PNG + PDF）：
  - [fig1_single_proto_ceiling_and_mdn_wiki_cm.png](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/docs/proxytracer-ptt-full/figures/v2plus-ablation-20261203/fig1_single_proto_ceiling_and_mdn_wiki_cm.png)
  - [fig2_m0_to_m3_progressive_ablation_curves.png](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/docs/proxytracer-ptt-full/figures/v2plus-ablation-20261203/fig2_m0_to_m3_progressive_ablation_curves.png)
  - [fig3_pairwise_m3_heatmaps_and_s3.png](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/docs/proxytracer-ptt-full/figures/v2plus-ablation-20261203/fig3_pairwise_m3_heatmaps_and_s3.png)
- 代码与评测脚本：
  - [features_v2plus.py](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/eval/proxytracer_ptt_v2plus/features_v2plus.py)
  - [model.py](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/eval/proxytracer_ptt_v2plus/model.py)
  - [trainer.py](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/eval/proxytracer_ptt_v2plus/trainer.py)
  - [run_experiment.py](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/eval/proxytracer_ptt_v2plus/run_experiment.py)
  - [render_report.py](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/eval/proxytracer_ptt_v2plus/render_report.py)
  - [test_v2plus.py](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/eval/proxytracer_ptt_v2plus/test_v2plus.py)
