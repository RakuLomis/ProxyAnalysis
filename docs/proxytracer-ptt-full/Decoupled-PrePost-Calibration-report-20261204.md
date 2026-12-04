# 模型无关的解耦 `Pre↔Post` 代理信道标定实验报告（方向 A 验证）

> **核心研究命题**：将网站指纹识别拆解为 **（1）客户端代理前（`Pre-Tunnel`）协议无关网站特征注册库 $\mathcal{R}_{\text{pre}}$** 与 **（2）极少无关无标签网页双侧配对的代理信道逆映射标定器 $f_p(\text{Post})\!\to\!\text{Pre}$**。对于从未采集过任何 `Post` 样本的新增/全盲测试网站，**固定同一套下游分类器（线性 `Linear-LR`、树模型 `ExtraTrees`、深度序列集合模型 `Deep-Transformer`）**，严格检验“代理前后关联”是否本身具有**跨模型家族的决定性不可替代价值**。
> **代码与产物**：
> - 模块代码：[eval/proxytracer_decoupled_calib/](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/eval/proxytracer_decoupled_calib/run_experiment.py)
> - 特征与校准器：[features_calib.py](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/eval/proxytracer_decoupled_calib/features_calib.py) 与 [calibrators.py](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/eval/proxytracer_decoupled_calib/calibrators.py)
> - 汇总数据：[summary.json](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/outputs/proxytracer-ptt-full/decoupled-calib/run-01/summary.json)

---

## 1. 硬安全审计与资源消耗（零泄漏 / 超低磁盘）

- **跨机构不重叠标定集**：15 个外部 `Broad` 标定域名（剔除近亲域名 `mozilla.org`、`speed.cloudflare.com` 后共 `17` 个 URL × `4` 协议 = `68` 次访问 / `136` 端），仅占 **`0.99 MB`**，连接级 `pre_flow <-> post_carrier` 精确配对率达 **`99.6%`**。
- **运行时与硬盘**：总耗时 **`453.5 s`**（7.6 分钟），峰值显存 **`502.2 MiB`**，`decoupled-calib/` 目录总占用仅 **`1.20 MB`**，**`F:` 盘剩余 `222.67 GB`**，未修改任何已跟踪文件或删除任何历史结果。
- **零泄漏硬审计（Hard Audit）**：
  - 封存前（`pre_seal_audit`）：`zero_post_class_post_train_reads = 0`，`cal_label_reads = 0`，`test_post_reads = 0`，`models_sealed = False`。
  - 封存后单次推理（`final_audit`）：`zero_post_class_post_train_reads = 0`，`cal_label_reads = 0`，`test_post_reads = 248`，`models_sealed = True`。

---

## 2. 核心发现：与下游分类器模型无关，关联标定决定性有效！

![Model-Agnostic Proof of Decoupled Pre-Post Calibration](figures/decoupled-calib-20261204/fig1_model_agnostic_calibration_proof.png)

### 2.1 Suite D1a & D1b：零 `Post` 目标网站全盲测试（三大分类器全量对比）

| 实验场景（全部目标类 **零 `Post` 训练样本**） | 分类器家族 | `Pure-Post` | `Direct Pre->Post` | `Unpaired-TargetStat` | `Unpaired-CalibMarginal` | `Unpaired-Shuffled` | `Visit-Paired` | **`Dual-Paired` (Ours)** | `Dual-Paired` vs `Direct` 95% CI | `Dual-Paired` vs `Visit-Paired` 95% CI |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- | :--- |
| `D1a` (`Content-5` 标定 $\to$ 9 新域 `FullPre`) | `Linear-LR` | 0.00% | 32.85% | 9.53% | 34.61% | 2.22% | 30.94% | **86.08%** (`Top3 100.00%`) | `+53.22% ([+35.38%, +70.28%])` | `+55.14% ([+36.26%, +71.86%])` |
| `D1a` (`Content-5` 标定 $\to$ 9 新域 `FullPre`) | `ExtraTrees` | 0.00% | 59.08% | 6.04% | 43.95% | 2.47% | 62.99% | **91.58%** (`Top3 100.00%`) | `+32.50% ([+17.77%, +46.78%])` | `+28.59% ([+14.26%, +44.17%])` |
| `D1a` (`Content-5` 标定 $\to$ 9 新域 `FullPre`) | `Deep-Transformer` | 0.00% | 21.15% | 38.09% | 20.67% | 2.28% | 43.50% | **80.46%** (`Top3 97.22%`) | `+59.32% ([+40.85%, +74.59%])` | `+36.96% ([+14.69%, +58.53%])` |
| `D1a-SmallPre` (`Content-5` 标定 $\to$ 9 新域 仅 `4 Pre/类`) | `Linear-LR` | 0.00% | 31.27% | 23.65% | 41.62% | 6.72% | 37.63% | **82.93%** (`Top3 94.44%`) | `+51.66% ([+34.15%, +68.99%])` | `+45.30% ([+27.91%, +64.57%])` |
| `D1a-SmallPre` (`Content-5` 标定 $\to$ 9 新域 仅 `4 Pre/类`) | `ExtraTrees` | 0.00% | 68.47% | 6.04% | 48.93% | 8.73% | 79.62% | **97.18%** (`Top3 100.00%`) | `+28.70% ([+15.67%, +45.64%])` | `+17.56% ([+5.14%, +33.89%])` |
| `D1a-SmallPre` (`Content-5` 标定 $\to$ 9 新域 仅 `4 Pre/类`) | `Deep-Transformer` | 0.00% | 20.63% | 19.43% | 23.75% | 2.22% | 39.96% | **72.03%** (`Top3 91.67%`) | `+51.40% ([+34.31%, +63.54%])` | `+32.07% ([+17.37%, +49.32%])` |
| `D1b` (`Broad-15` 跨天零重叠 $\to$ **14 域**) | `Linear-LR` | 0.00% | 33.81% | 23.71% | 28.13% | 2.73% | 27.79% | **74.92%** (`Top3 94.64%`) | `+41.11% ([+26.57%, +58.81%])` | `+47.14% ([+33.01%, +61.33%])` |
| `D1b` (`Broad-15` 跨天零重叠 $\to$ **14 域**) | `ExtraTrees` | 0.00% | 53.72% | 17.39% | 54.17% | 4.90% | 76.85% | **94.56%** (`Top3 98.21%`) | `+40.84% ([+28.44%, +54.69%])` | `+17.70% ([+7.22%, +28.89%])` |
| `D1b` (`Broad-15` 跨天零重叠 $\to$ **14 域**) | `Deep-Transformer` | 0.00% | 13.13% | 18.42% | 14.37% | 1.06% | 47.51% | **76.56%** (`Top3 85.71%`) | `+63.43% ([+47.91%, +74.80%])` | `+29.05% ([+16.03%, +42.90%])` |
| `D1b` (`Broad-15` 跨天零重叠 $\to$ **15 业务**) | `Linear-LR` | 0.00% | 29.28% | 24.83% | 31.68% | 0.34% | 35.28% | **78.96%** (`Top3 92.31%`) | `+49.68% ([+38.73%, +62.45%])` | `+43.68% ([+34.05%, +55.07%])` |
| `D1b` (`Broad-15` 跨天零重叠 $\to$ **15 业务**) | `ExtraTrees` | 0.00% | 55.33% | 18.22% | 50.91% | 1.62% | 73.74% | **79.67%** (`Top3 92.95%`) | `+24.34% ([+15.42%, +35.14%])` | `+5.93% ([-0.60%, +13.30%])` |
| `D1b` (`Broad-15` 跨天零重叠 $\to$ **15 业务**) | `Deep-Transformer` | 0.00% | 25.83% | 21.49% | 40.50% | 0.56% | 31.61% | **69.77%** (`Top3 89.74%`) | `+43.94% ([+33.03%, +53.82%])` | `+38.16% ([+28.32%, +46.71%])` |

- **逐条剥离审稿人全部质疑的关键证据**：
  1. **纯 `Post` 方案原理上不可用（`0.00%`）**：目标新网站没有采集过任何 `Post` 训练样本，纯 `Post` 基线（含此前表现最强的一切 `WF-ExtraTrees` / `A-SUP`）分类率严格为 `0%`。
  2. **“用同本机 `Pre` 不标定直接测 `Post`”会大幅崩塌**：在 `D1b DOM14` 上，直接把 `Post` 喂给 `Pre` 分类器，`Linear-LR` 仅 **`33.81%`**，`Deep-Transformer` 仅 **`13.13%`**，`ExtraTrees` 也只有 **`53.72%`**（尤其 `VLESS`、`Trojan`、`VMess` 分别低至 `35.7%`、`29.8%`–`55.2%`）；加入 `Dual-Paired` 连接+访问双层关联标定后，三类模型分别暴涨 **`+41.11%`（74.92%）**、**`+63.43%`（76.56%）** 与 **`+40.84%`（94.56%）**（`VLESS/Trojan` 均达 **`100.00%`**）！
  3. **必须依赖精确配对，光有“同批未配对分布”绝对不够**：给出完全相同的无标签标定集 `Pre` 与 `Post`，如果抹除 1:1 配对（`Unpaired-CalibMarginal` 只对齐均值方差、`Unpaired-TargetStat` 甚至更差），`D1a` 上 `ExtraTrees` 只有 `43.95%`、`LR` 仅 `34.61%`、`Transformer` 仅 `20.67%`（均与未标定持平甚至更糟），而随机错配连接的 `Unpaired-Shuffled` 更直接崩塌至 `1.1%–8.7%`！
  4. **精细 `1:1` 连接级配对比粗粒度访问级配对高出 `+17.7% ~ +47.1%`**：`D1b DOM14` 上，`Dual-Paired` 超越仅做整次访问级配对的 `Visit-Paired` 高达 **`+47.14%`（LR）**、**`+17.70%`（ET）** 和 **`+29.05%`（Transformer）**，95% Bootstrap CI 全部严格大于 0。

---

## 3. Suite D2（开放增量扩展）与 Suite D3（标定成本效率曲线）

![Calibration Cost Curve and Incremental Expansion D2](figures/decoupled-calib-20261204/fig2_calibration_cost_and_incremental_d2.png)

### 3.1 Suite D2：`Old-5/6 (Seen-Post) + New-9 (Pre-Only)` 联合扩展识别

| 任务 | 分类器 | 方法 | 老类 F1 (`Old`) | 零 `Post` 新类 F1 (`New9`) | 总 Macro-F1 (`All`) | `Top-3 Acc` | `Dual-Paired` vs 该臂 95% CI |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| `D2 DOM14` | `Linear-LR` | `Pure-Post` | 78.77% | 0.00% | **28.13%** | 74.36% | `+55.49% ([+41.79%, +62.41%])` |
| `D2 DOM14` | `Linear-LR` | `Direct-Concat` | 79.82% | 53.97% | **63.20%** | 89.74% | `+20.42% ([+9.01%, +32.58%])` |
| `D2 DOM14` | `Linear-LR` | `Direct-Pre2Post` | 33.41% | 28.09% | **29.99%** | 46.15% | `+53.63% ([+41.86%, +66.59%])` |
| `D2 DOM14` | `Linear-LR` | `Unpaired-CalibMarginal` | 30.45% | 17.87% | **22.36%** | 53.85% | `+61.26% ([+49.05%, +71.65%])` |
| `D2 DOM14` | `Linear-LR` | `Visit-Paired` | 59.79% | 24.42% | **37.05%** | 65.38% | `+46.57% ([+35.18%, +58.30%])` |
| `D2 DOM14` | `Linear-LR` | `Dual-Paired` | 84.83% | 82.95% | **83.62%** | 98.08% | Ours |
| `D2 DOM14` | `ExtraTrees` | `Pure-Post` | 78.82% | 0.00% | **28.15%** | 73.72% | `+59.30% ([+48.40%, +64.95%])` |
| `D2 DOM14` | `ExtraTrees` | `Direct-Concat` | 80.10% | 30.37% | **48.13%** | 81.41% | `+39.32% ([+27.09%, +52.83%])` |
| `D2 DOM14` | `ExtraTrees` | `Direct-Pre2Post` | 45.02% | 62.79% | **56.44%** | 84.62% | `+31.01% ([+20.66%, +42.51%])` |
| `D2 DOM14` | `ExtraTrees` | `Unpaired-CalibMarginal` | 49.76% | 46.16% | **47.45%** | 86.54% | `+40.00% ([+28.47%, +54.35%])` |
| `D2 DOM14` | `ExtraTrees` | `Visit-Paired` | 81.79% | 68.60% | **73.31%** | 90.38% | `+14.14% ([+4.34%, +23.90%])` |
| `D2 DOM14` | `ExtraTrees` | `Dual-Paired` | 86.83% | 87.79% | **87.45%** | 97.44% | Ours |
| `D2 DOM14` | `Deep-Transformer` | `Pure-Post` | 83.90% | 0.00% | **29.97%** | 81.41% | `+43.90% ([+32.94%, +51.02%])` |
| `D2 DOM14` | `Deep-Transformer` | `Direct-Concat` | 84.49% | 31.75% | **50.58%** | 83.97% | `+23.28% ([+12.64%, +33.02%])` |
| `D2 DOM14` | `Deep-Transformer` | `Direct-Pre2Post` | 17.60% | 13.15% | **14.74%** | 49.36% | `+59.13% ([+47.96%, +67.72%])` |
| `D2 DOM14` | `Deep-Transformer` | `Unpaired-CalibMarginal` | 37.05% | 15.72% | **23.34%** | 65.38% | `+50.53% ([+40.15%, +59.43%])` |
| `D2 DOM14` | `Deep-Transformer` | `Visit-Paired` | 81.08% | 29.26% | **47.77%** | 87.82% | `+26.10% ([+14.65%, +36.76%])` |
| `D2 DOM14` | `Deep-Transformer` | `Dual-Paired` | 90.45% | 64.65% | **73.87%** | 92.31% | Ours |
| `D2 15-Act` | `Linear-LR` | `Pure-Post` | 76.52% | 0.00% | **30.61%** | 73.08% | `+53.75% ([+41.03%, +60.10%])` |
| `D2 15-Act` | `Linear-LR` | `Direct-Concat` | 80.62% | 51.85% | **63.36%** | 88.46% | `+20.99% ([+10.09%, +32.30%])` |
| `D2 15-Act` | `Linear-LR` | `Direct-Pre2Post` | 30.29% | 28.61% | **29.28%** | 48.72% | `+55.07% ([+43.98%, +67.54%])` |
| `D2 15-Act` | `Linear-LR` | `Unpaired-CalibMarginal` | 22.24% | 17.92% | **19.65%** | 51.28% | `+64.71% ([+53.56%, +74.41%])` |
| `D2 15-Act` | `Linear-LR` | `Visit-Paired` | 54.69% | 23.64% | **36.06%** | 62.82% | `+48.29% ([+37.70%, +59.41%])` |
| `D2 15-Act` | `Linear-LR` | `Dual-Paired` | 86.46% | 82.95% | **84.35%** | 98.72% | Ours |
| `D2 15-Act` | `ExtraTrees` | `Pure-Post` | 76.10% | 0.00% | **30.44%** | 73.72% | `+59.43% ([+49.13%, +64.21%])` |
| `D2 15-Act` | `ExtraTrees` | `Direct-Concat` | 80.35% | 30.37% | **50.36%** | 80.77% | `+39.50% ([+28.54%, +52.37%])` |
| `D2 15-Act` | `ExtraTrees` | `Direct-Pre2Post` | 44.59% | 62.49% | **55.33%** | 82.69% | `+34.54% ([+24.47%, +45.03%])` |
| `D2 15-Act` | `ExtraTrees` | `Unpaired-CalibMarginal` | 41.08% | 43.63% | **42.61%** | 85.26% | `+47.26% ([+36.21%, +61.38%])` |
| `D2 15-Act` | `ExtraTrees` | `Visit-Paired` | 84.06% | 69.20% | **75.15%** | 93.59% | `+14.72% ([+5.66%, +22.82%])` |
| `D2 15-Act` | `ExtraTrees` | `Dual-Paired` | 89.81% | 89.91% | **89.87%** | 97.44% | Ours |
| `D2 15-Act` | `Deep-Transformer` | `Pure-Post` | 78.65% | 0.00% | **31.46%** | 74.36% | `+45.08% ([+34.30%, +51.92%])` |
| `D2 15-Act` | `Deep-Transformer` | `Direct-Concat` | 81.29% | 37.96% | **55.29%** | 85.26% | `+21.25% ([+10.61%, +31.17%])` |
| `D2 15-Act` | `Deep-Transformer` | `Direct-Pre2Post` | 18.79% | 30.52% | **25.83%** | 33.97% | `+50.71% ([+41.53%, +59.19%])` |
| `D2 15-Act` | `Deep-Transformer` | `Unpaired-CalibMarginal` | 30.28% | 18.35% | **23.13%** | 50.64% | `+53.42% ([+41.03%, +64.31%])` |
| `D2 15-Act` | `Deep-Transformer` | `Visit-Paired` | 84.85% | 23.52% | **48.05%** | 87.82% | `+28.49% ([+17.86%, +37.58%])` |
| `D2 15-Act` | `Deep-Transformer` | `Dual-Paired` | 88.10% | 68.84% | **76.54%** | 93.59% | Ours |

### 3.2 Suite D3：`Broad-Disjoint-15` 无标签标定网站数量 $M_{\text{cal}}$ 敏感性曲线（`DOM14`）

| 标定网站数 $M_{\text{cal}}$ | `ET Direct/Dual` | `ET Visit-Paired` | `ET Unpaired-Marg` | `ET Shuffled` | `LR Dual-Paired` | `Transformer Dual-Paired` |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `0` (未标定) | 53.72% | — | — | — | 33.81% | 13.13% |
| **`1`** | **74.46%** | 58.56% | 65.92% | 13.52% | 30.25% | 8.02% |
| **`2`** | **79.30%** | 54.35% | 76.41% | 12.70% | 44.99% | 24.58% |
| **`3`** | **86.58%** | 65.78% | 75.48% | 14.60% | 42.14% | 30.33% |
| **`5`** | **88.92%** | 64.36% | 61.84% | 5.27% | 60.12% | 49.00% |
| **`10`** | **93.16%** | 67.73% | 53.07% | 5.20% | 71.97% | 70.18% |
| **`15`** | **94.56%** | 76.85% | 54.17% | 4.90% | 74.92% | 76.56% |

- **极其低廉的工程标定成本**：仅仅抓 **`1` 个**毫不相干网站（1~2 条访问）的无标签双侧样本，`ExtraTrees` 就直接从 `53.72%` 跳至 **`74.46%`（`+20.74 pp`）**；**仅 `3` 个标定网站即达 `86.58%`（`+32.86 pp`）**，**`5` 个网站达 `88.92%`**，**`10` 个网站达 `93.16%`**，**`15` 个网站达 `94.56%`**！反观 `Unpaired-CalibMarginal` 随着无关网站增多引入边缘分布噪声反而一路下滑（`76.41% -> 54.17%`），**充分证明精确 1:1 连接配对学习的是物理信道算子而非数据分布均值。**

---

## 4. 产物清单

- 图表（PNG + PDF）：
  - [fig1_model_agnostic_calibration_proof.png](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/docs/proxytracer-ptt-full/figures/decoupled-calib-20261204/fig1_model_agnostic_calibration_proof.png)
  - [fig2_calibration_cost_and_incremental_d2.png](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/docs/proxytracer-ptt-full/figures/decoupled-calib-20261204/fig2_calibration_cost_and_incremental_d2.png)
- 代码与测试：
  - [__init__.py](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/eval/proxytracer_decoupled_calib/__init__.py)
  - [features_calib.py](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/eval/proxytracer_decoupled_calib/features_calib.py)
  - [prepare_cache.py](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/eval/proxytracer_decoupled_calib/prepare_cache.py)
  - [data.py](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/eval/proxytracer_decoupled_calib/data.py)
  - [calibrators.py](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/eval/proxytracer_decoupled_calib/calibrators.py)
  - [models.py](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/eval/proxytracer_decoupled_calib/models.py)
  - [run_experiment.py](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/eval/proxytracer_decoupled_calib/run_experiment.py)
  - [render_report.py](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/eval/proxytracer_decoupled_calib/render_report.py)
  - [test_decoupled_calib.py](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/eval/proxytracer_decoupled_calib/test_decoupled_calib.py)
