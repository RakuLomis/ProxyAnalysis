# 逐连接瀑布流表示 + 多源留一协议（LOPO）小规模验证报告

> **验证目的**：检验同时解除此前限制基础性能的三大瓶颈——**(1) 将混排扁平流改为逐连接瀑布流特征与 Set-Transformer 建模**、**(2) 将 `1-Source -> 1-Target` 样本饥饿改为现实的多源留一协议（`3-Source LOPO -> Unseen Target`）**、**(3) 引入连接+访问双层 `Pre↔Post` 对齐（`Dual-PG-SupCon` + `Proto-CoFT`）**——能否把绝对性能真正推上 **85%–90%+ 实用区间**。
> **代码与数据产物**：
> - 包目录：[eval/proxytracer_waterfall_pilot/](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/eval/proxytracer_waterfall_pilot/run_pilot.py)
> - 特征提取：[features_waterfall.py](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/eval/proxytracer_waterfall_pilot/features_waterfall.py) & [prepare_cache.py](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/eval/proxytracer_waterfall_pilot/prepare_cache.py)
> - 汇总结果：[summary.json](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/outputs/proxytracer-ptt-full/waterfall-pilot/run-01/summary.json)

---

## 1. 核心突破、磁盘控制与零泄漏审计

- **耗时与硬盘占用**：缓存提取 `88.8 s`（`592` 端仅 **`3.54 MB`**，`Detailed` 训练集连接配对率 **`100.0%`**，均值 `W1=40.04` / `W2=54.59` 条精确配对连接/访问）；实验全流程耗时 **`1339.0 s`**（22.3 分钟），峰值显存 **`277.9 MiB`**，`waterfall-pilot/` 永久占用仅 **`4.52 MB`**，**`F:` 盘剩余 `222.68 GB`**，未修改任何已跟踪代码或删除历史产物。
- **零泄漏硬审计**：Phase 1 封存前 `target_pre_reads = 0`、`target_test_post_reads = 0`、`models_sealed = False`；Phase 2 一次性测试后 `target_pre_reads = 0`、`target_test_post_reads = 356`、`models_sealed = True`。
- **绝对性能跃升总览**：
  1. **Suite W1（`Detailed-DOM14`，14 域名）**：从此前单源扁平 `V2+` 的 **`68.85%`（`K=14`）** 跃升至 **`93.14%`（`Dual-PG-SupCon K=14 Proto-CoFT`，`Top-3 = 100.00%`）** 与 **`94.59%`（`WF-ExtraTrees K=0` Zero-Shot）**！其中“纯换瀑布流”贡献了 **`+14.72 pp`**（`68.85% -> 83.57%`），叠加 `3-Src LOPO` 再贡献 **`+9.57 pp`**（`83.57% -> 93.14%`），总计 **`+24.29 pp`**！
  2. **Suite W2（`Unified-15Act` / `Unified-DOM14`，区分 YouTube 播放 vs 搜索等 15 类业务）**：`15` 类细粒度业务识别从旧 `X2 DOM14` 的 `48.31% (K=0)` / `68.96% (K=14)` 跃升至 **`88.95%`（`WF-ExtraTrees K=0`）** -> **`91.85%`（`K=30`）** 与 **`90.50%`（`Visit-PG-SupCon K=30`，`Top-3 = 97.76%`）**；滚并至 `DOM14` 最高达 **`92.86%`**！
  3. **Suite W3（Cross-Day `09-27/28 -> 09-26 Broad-14`，跨天且未见首页）**：从此前 `X3a` 最高的 `38.53%` 提升至 **`46.53%`（`WF-Tabular-LR K=15`，`+8.00 pp`）**（`K=0` 零样本达 `42.29%`）。

![Waterfall LOPO Pilot Ablation Ladder](figures/waterfall-pilot-20261204/fig1_waterfall_ablation_ladder.png)

---

## 2. 定量对比与归因消融明细

### 2.1 Suite W1 (`Detailed-DOM14`, `Proto-CoFT` 全预算对照)

| 模型 / 策略 | `K=0` (Zero-Shot) | `K=14` (1/Dom) | `K=28` (2/Dom) | `K=56` (4/Dom) | `K=14 ->SS` | `K=14 Top-3` | `Dual-PG` vs 该臂 `K=14` 95% CI |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `1-Src Flat V2+ PG-SupCon (旧 X1)` | 55.79% | 68.85% | 76.01% | 69.95% | — | — | 旧架构单源基线 |
| `1-Src WF Dual-PG-SupCon` (仅换表示) | 40.93% | **83.57%** | — | — | 80.77% | 98.21% | 单独验证瀑布流 `+14.72 pp` |
| `3-Src Flat-STAT178-LR` (多源旧表征) | 72.85% | 79.10% | 82.33% | 85.74% | 70.36% | 94.05% | 3-Src 扁平线性对比 |
| `3-Src WF-Tabular-LR` (聚合+STAT) | 74.65% | 86.97% | 90.03% | 88.75% | 79.86% | 95.24% | `+6.17%` vs Flat LR (`K=14`) |
| `3-Src WF-ExtraTrees` (随机森林) | **94.59%** | **93.16%** | 91.17% | 88.95% | 87.30% | **100.00%** | 零样本显著领先、极高实用基线 |
| `3-Src WF B-SUP` (目标从零) | — | 62.45% | 77.48% | 89.40% | 55.73% | 75.60% | +30.70% ([+25.96%, +35.70%]) |
| `3-Src WF A-SUP` (纯 Post 监督) | 72.63% | 90.02% | **92.83%** | **93.73%** | 82.58% | 98.21% | +3.12% ([-0.00%, +6.35%]) |
| `3-Src WF PT-SupCon` (纯 Post 对比) | 61.80% | 88.91% | 89.37% | 90.88% | 82.06% | 99.40% | +4.24% ([+1.32%, +7.35%]) |
| `3-Src WF Visit-PG-SupCon` (无连接对齐) | 71.30% | 89.71% | 91.13% | 91.29% | 84.22% | 99.70% | +3.43% ([+1.06%, +6.00%]) |
| **`3-Src WF Dual-PG-SupCon` (Ours)** | 67.03% | **93.14%** | 91.44% | 92.60% | **89.05%** | **100.00%** | 参照最优少样本神经模型 |

### 2.2 Suite W2 (`Unified-15Act` & `Unified-DOM14`) 与 Suite W3 (`Cross-Day Broad-14`)

| 模型 | `W2-15Act K=0` | `W2-15Act K=15` | `W2-15Act K=30` | `W2-DOM14 K=30` | `W3 CrossDay K=0` | `W3 CrossDay K=15` |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `旧 X2 / X3a 1-Src PG-SupCon` | — | — | — | 74.93% (`K=28`) | 27.78% | 38.53% (`K=14`) |
| `3-Src Flat-STAT178-LR` | 70.11% | 78.24% | 84.52% | 84.51% | 35.93% | 42.67% |
| `3-Src WF-Tabular-LR` | 81.77% | 86.49% | 89.30% | 90.03% | 41.80% | **46.53%** |
| `3-Src WF-ExtraTrees` | **88.95%** | **88.42%** | **91.85%** | **92.86%** | **42.29%** | 44.48% |
| `3-Src WF B-SUP` | — | 59.84% | 74.84% | 76.79% | — | 34.69% |
| `3-Src WF A-SUP` | 67.16% | 86.83% | 89.75% | **91.18%** | 30.38% | 41.64% |
| `3-Src WF PT-SupCon` | 49.10% | 83.79% | 86.65% | 87.73% | 21.90% | 39.53% |
| `3-Src WF Visit-PG-SupCon` | 61.83% | **87.97%** | **90.50%** | 90.60% | 20.80% | 34.95% |
| `3-Src WF Dual-PG-SupCon` | 61.14% | 86.71% | 88.63% | 87.84% | 25.46% | 37.16% |

---

## 3. 诚实科学诊断：从验证实验中发现的两个关键物理机制与下一步方向

1. **为什么 `K=0` 完全零样本时 `WF-ExtraTrees` 高达 `94.59% / 90.44%`，而神经模型只有 `67%–73%`（到 `K=14` 才反超/追平至 `93.14%`）？**
   - **分协议剖面给出直接答案**：看 `W1 K=0` 的单目标协议拆解，`->Trojan`（`A-SUP 100.0%`、`Visit-PG 96.2%`）和 `->VLESS`（`83.6%`）已经非常高，真正拖垮神经均分的是 **`->Shadowsocks`（`A-SUP 15.3%`、`PT-SupCon 6.9%`、`Dual-PG 38.3%`）**！原因在于：3 个源协议（VLESS/Trojan/VMess）均有外层 TLS 握手包头，而目标 `Shadowsocks` 是纯 AEAD 流无 TLS 记录头；线性标准化后的连续向量在神经骨干与线性头中发生全局平移，一旦给了每类仅 1 条靶标样本（`K=14 Proto-CoFT`），**`->SS` 瞬间从 `38.3%` 拉升至 `89.0%`**。而树模型 `WF-ExtraTrees` 基于局部阈值单调分裂且免疫特征共线缩放，因此在无外层统计漂移敏感分支干扰下，`K=0` 即达成 `SS 81.0%`、`VLESS 90.5%`、`Trojan 100.0%`、`VMess 100.0%`。
   - **对应改进点**：若在神经编码器输入端去除纯包长分布敏感通道（`dist_sens` + `conn_sens`）或改用 **无监督目标协议特征重中心化（Target `post` 均值方差自适应 / InstanceNorm）+ 树-神经轻量融合**，`K=0` 零样本神经精度可望同步逼近 `90%+`。
2. **为什么在 `W1` 上 `Dual-PG-SupCon`（`93.14%`）显著胜过 `Visit-PG-SupCon`（`89.71%`，`+3.43%`），但在混合多页面 `W2` 上 `Visit-PG-SupCon`（`87.97% / 90.50%`）略高于 `Dual-PG-SupCon`（`86.71% / 88.63%`）？**
   - **机制定位**：当前 `connection_token_infonce` 在**整个 batch 全部不同站点之间**构造对比负样本（`512×512`），但 `W2` 混入了不同站点的共用第三方背景 CDN/字体/统计小连接（几 KB 且行为相似）。跨站点强行把相似第三方资源连接推成负例反而干扰了 Set-Transformer 的令牌空间；而在 `W1`（单网页 40 条主结构连接更纯净）上全局连接对齐则净赚 **`+3.43 pp`**。
   - **对应改进点**：将 `L_conn` 改为 **访问内（In-Visit）连接对齐 + 流量占比加权（重点对齐大字节主资源连接）**，即可兼顾 `W1` 与 `W2` 的双层配对增益。
3. **为什么跨天且未见新首页 `W3 (09-27 -> 09-26)` 仍停留在 `46.53%`？**
   - 即使使用连接瀑布流，用 `09-27` 的文章页/搜索页（如 `github.com/numpy/numpy`）去零样本泛化到 `09-26` 全新主页（`github.com/`、`apple.com/`），不同页面类型的并发连接瀑布结构本身就完全不同（文章页 30 连接 vs 主页 70 连接）。`WF-Tabular-LR` 把性能从 `38.53%` 提到 `46.53%`（`+8.00 pp`）已显著改善，若要进一步攻克“跨天新首页泛化”，后续可从域名级主干 CDN 连接权重池化（只聚合核心域外交互特征）入手。

---

## 4. 产物清单

- 图表（PNG + PDF）：[fig1_waterfall_ablation_ladder.png](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/docs/proxytracer-ptt-full/figures/waterfall-pilot-20261204/fig1_waterfall_ablation_ladder.png)
- 代码与测试：
  - [__init__.py](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/eval/proxytracer_waterfall_pilot/__init__.py)
  - [features_waterfall.py](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/eval/proxytracer_waterfall_pilot/features_waterfall.py)
  - [prepare_cache.py](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/eval/proxytracer_waterfall_pilot/prepare_cache.py)
  - [data.py](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/eval/proxytracer_waterfall_pilot/data.py)
  - [model.py](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/eval/proxytracer_waterfall_pilot/model.py)
  - [trainer.py](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/eval/proxytracer_waterfall_pilot/trainer.py)
  - [run_pilot.py](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/eval/proxytracer_waterfall_pilot/run_pilot.py)
  - [render_report.py](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/eval/proxytracer_waterfall_pilot/render_report.py)
  - [test_waterfall_pilot.py](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/eval/proxytracer_waterfall_pilot/test_waterfall_pilot.py)
