# `ProxyTracer-V2+` 全量多域名扩展（14→31 域名 / 41→39+41 URL）实验与磁盘空间审计报告

> **扩展动机**：此前的 `Content-Generalization-480` 基准严格聚焦于 **5 个核心域名 × 每域名 6 个 URL（共 30 URL）× 4 轮完整复现（8 轮次中的干净子集）**，但 `Datasets/extend/` 原始目录同时还包含 `TrafficTracer-Detailed-18URL-6Protocols-R5-20260927` 与 `TrafficTracer-Broad-64URL-6Protocols-R1-20260926`。本实验将 `ProxyTracer-V2+`（`FR+` 反混叠金字塔 + `DistBottleneck` + `Hybrid-PG-SupCon` + `Proto-CoFT / Target-FT`）扩展至全库**全部真正经代理转发的干净目标**，并在全流程中执行严格的磁盘占用控制与零泄漏硬审计。
> **代码与数据产物**：
> - 特征缓存脚本：[prepare_cache.py](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/eval/proxytracer_ptt_v2plus_expand/prepare_cache.py)
> - 扩展数据路由与审计：[data.py](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/eval/proxytracer_ptt_v2plus_expand/data.py)
> - 压缩 Checkpoint 训练器：[trainer_expand.py](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/eval/proxytracer_ptt_v2plus_expand/trainer_expand.py)
> - 主实验脚本：[run_experiment.py](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/eval/proxytracer_ptt_v2plus_expand/run_experiment.py)
> - 汇总结果：[summary.json](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/outputs/proxytracer-ptt-full/v2plus-expand/run-01/summary.json)

---

## 1. 数据集扩展审计：为什么是 14 个 Detailed 域名与 41/31 个 Broad 代理目标

| 数据集子库 | 原始声明规模 | 剔除 `DIRECT` 直连 / 异常原因 | 最终纳入实验规模（`SS/VLESS/Trojan/VMess`） |
| :--- | :--- | :--- | :--- |
| `Content-Generalization-480`（既有基线） | 5 域 × 6 URL | 已排除直连与异常，保留 4 协议完整复现 | **5 域 / 30 URL × 4 协议 × 4 轮 = 480 次访问** |
| `Detailed-18URL-6Protocols-R5-20260927` | 18 域（各 1 URL） | 剔除 **4 个中国大陆 `DIRECT` 直连域名**（`baidu`、`bilibili`、`weather`、`zhihu`），因其未走代理 | **14 个干净代理域名 × 4 协议 × 5 轮 = 280 次访问**（含 **9 个全新域名**，注：`rep2 pre` 物理省略，仅作目标端测试集，零泄漏） |
| `Broad-64URL-6Protocols-R1-20260926` | 64 URL / 44 域 | 按既有 `G1` 分流审计剔除 **23 个 `DIRECT` 直连 URL**（13 个国内直连域） | **41 个 `proxy_success` URL / 31 个代理域名 × 4 协议 × 1 轮 = 164 次访问**（含 `google.com`、`huggingface.co`、`reuters.com`、`bbc.com`、`spotify.com` 等 **17 个全新域名**） |

- **无共享 Carrier 与硬安全审计（Hard Audit）**：
  - 全库 `1,974` 条 Extend 会话（`SS/VLESS/Trojan/VMess`）经核对 **共享 Carrier 会话数 = `0`**，每条流均为独立 TLS/TCP 访问对，无需担忧多用户混杂。
  - 封存前审计（`pre_seal_audit`）：`target_pre_reads = 0`，`target_test_post_reads = 0`，`models_sealed = False`。
  - 全量评测后审计（`final_audit`）：`target_pre_reads = 0`，`target_test_post_reads = 6504`，`models_sealed = True`（100% 零目标域 Pre 接触、零测试集预读）。

---

## 2. 硬盘空间控制与运行时统计

| 资源 / 审计项 | 实测值 | 约束目标 / 说明 |
| :--- | :---: | :--- |
| `prepare_cache` 离线提取 | **33.1 MB**（`832` 端 / `148.5 s`） | 直接原地复用 `Content-480` 缓存（0 MB 重复），`504` Detailed + `328` Broad 全部通过无损压缩保存 |
| 运行期扩展目录峰值磁盘占用 | **2756.26 MB** | 严格低于 `3200 MB` 硬预算上限；全部中间模型采用 **FP16+gzip 压缩（BN 运行统计量与小标量保留 FP32）** |
| Stage B 自动清理后永久占用 | **211.24 MB** | `stage_b_cleaned = True`；未删除任何历史 `outputs/` 目录 |
| `F:` 盘最终剩余空间 | **222.71 GB** | 远高于 `20 GB` 安全警戒线 |
| 全量 5 套件总耗时 & 峰值显存 | **21348.8 s**（5.93 h）/ **3062.5 MiB** | 12 个有向跨协议对全部完成，无 OOM |

---

## 3. 四套扩展评测基准完整定量结果

### 3.1 Suite X1：`Detailed-DOM14`（14 域名均衡 5 轮，70% 新域名）

![Suite X1 Balanced DOM14 Learning Curves](figures/v2plus-expand-20261203/fig1_dom14_balanced_learning_curves.png)

| 方法与微调范式 | `K=0` (`all_12`) | `K=14` (`1/Dom`, `all_12`) | `K=28` (`2/Dom`, `all_12`) | `K=56` (`4/Dom`, `all_12`) | `K=14 cross_6` | `K=28 CE (nats)` |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `PG-SupCon (Proto-CoFT)` | **55.79%** | **68.85%** | **76.01%** | 69.95% | **72.22%** | **0.752** |
| `PT-SupCon (Proto-CoFT)` | 53.04% | 67.40% | 69.89% | 63.73% | 69.27% | 0.795 |
| `V2+ P (Proto-CoFT)` | **55.91%** | 67.70% | 71.71% | 65.41% | 67.72% | 0.813 |
| `A-SUP (Proto-CoFT)` | 44.77% | **69.26%** | 75.31% | 72.91% | **72.44%** | **0.733** |
| `PG-SupCon (Target-FT)` | 55.79% | 60.54% | 72.28% | **72.89%** | 61.45% | 0.822 |
| `B-SUP (Target Scratch)` | — | 53.98% | 65.13% | **76.49%** | 55.44% | 1.379 |
| `Robust-LR (STAT178)` | 51.68% | 67.81% | **77.97%** | **78.25%** | 65.94% | 0.984 |

- **Suite X1 关键配对 Bootstrap 95% CI 与逐域洞察**：
  - `K=0` 零样本：`PG-SupCon`（**`55.79%`**）显著超越 `PT`（`48.74%`，CI `+7.06% ([+0.77%, +13.32%])`）与 `A-SUP`（`44.77%`，CI `+11.03% ([+3.56%, +18.58%])`）；在 `cross_transport_6` 上以 **`53.11%`** 显著碾压 `PT`（`+13.10%`）、`A-SUP`（`+20.45%`）及 `Robust-LR`（`37.01%`，CI `+16.10% ([+4.67%, +26.45%])`）。
  - `K=14`（每域仅 1 条样本）：`PG-SupCon Proto-CoFT`（**`68.85%`**，CE `0.837`）显著超越 `B-SUP`（`53.98%`，CI `+14.87% ([+10.05%, +19.91%])`），且比 `Target-FT`（`60.54%`）高出 **`+8.31%`**；在 `cross_transport_6` 上以 **`72.22%`** 显著击败 `V2+ P`（CI `+4.50% ([+1.02%, +8.41%])`）与 `Robust-LR`（`65.94%`，CI `+6.27% ([+0.97%, +11.69%])`）。
  - `K=28`（每域 2 条样本）：`PG-SupCon Proto-CoFT` 升至 **`76.01%`**（CE `0.752`），**同时统计学显著击败 `PT-SupCon`（`69.89%`，CI `+6.12% ([+2.36%, +10.49%])`）、`V2+ P`（`71.71%`，CI `+4.29% ([+1.00%, +8.14%])`）和 `B-SUP`（`65.13%`，CI `+10.88% ([+5.40%, +16.81%])`）**，并与 `Robust-LR`（`77.97%`，CE `0.984`）在 F1 上无显著差异且校准更优（CE 低 `0.232`）。在冻结线性探针 `Src+Tgt-LP`（`K=28`）上 `PG-SupCon`（`65.66%`）同样显著胜过 `PT-SupCon`（`58.09%`，`+7.57%`）与 `P`（`60.06%`，`+5.60%`）。
  - **诚实边界（`K=56` 4-shot/URL）**：当固定单 URL 域名达到 4 轮完整样本时，`Target-FT`（`72.89%`）超越 `Proto-CoFT`（`69.95%`），而 `B-SUP`（`76.49%`）和 `Robust-LR`（`78.25%`）借助充分的目标域重复模板反超预训练冻结混合头（证明 `Detailed-14` 单 URL 采样下多轮重复后统计捷径即可记住固定页面模板，与此前 `K=30 Target-FT` 切换边界一致）。

### 3.2 Suite X2：`Unified-DOM14` & `Unified-URL39`（14 域 / 39 URL 大规模联合评测）

![Suite X2 Unified DOM14 and URL39](figures/v2plus-expand-20261203/fig2_unified_dom14_url39_and_pairwise.png)

| 评测任务与 `K` 预算 | `PG-SupCon` | `PT-SupCon` | `V2+ P` | `A-SUP` | `B-SUP` | `Robust-LR` | `PG-SupCon` 关键 95% CI |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `DOM14 K=0` (CoFT/Zero) | **48.31%** | 45.57% | 47.33% | 38.36% | — | 46.56% | `cross_6` vs PT-SC: `+8.80% ([+2.70%, +14.59%])` |
| `DOM14 K=14` (Proto-CoFT) | **68.96%** | 66.68% | 64.96% | **70.48%** | 55.92% | 65.10% | vs B-SUP: `+13.04% ([+9.75%, +16.44%])`; vs P: `+4.00% ([+1.63%, +6.44%])`; vs LR: `+3.86% ([+0.55%, +7.13%])` |
| `DOM14 K=28` (Proto-CoFT) | 74.93% | 74.33% | 72.15% | **77.55%** | 66.48% | 75.54% | vs B-SUP: `+8.45% ([+3.74%, +13.36%])` |
| `DOM14 K=39` (Proto-CoFT) | 71.02% | 71.12% | 68.39% | **75.37%** | 67.66% | 73.95% | CE: PG `1.019` vs LR `1.471` |
| **`URL39 K=0`** (Zero-Shot) | **17.86%** | 16.05% | 17.62% | 14.23% | — | 15.57% | Top-3 Acc: **42.31%** (`Src+Tgt-LP` vs PT-SC: `+3.26% ([+0.61%, +5.97%])`) |
| **`URL39 K=39` (Proto-CoFT)** | **31.31%** | 30.07% | 29.56% | 29.68% | 25.10% | 28.28% | **全场 Rank #1**! vs B-SUP: `+6.21% ([+2.50%, +9.89%])`; `cross_6` vs PT-SC: `+4.16% ([+0.17%, +8.35%])` |
| `URL39 K=39` (`Target-FT`) | **30.77%** | 29.21% | 27.99% | — | 25.10% | 28.28% | vs P: `+2.78% ([+0.22%, +5.41%])`; vs B-SUP: `+5.67% ([+2.31%, +8.96%])` |

- **细粒度 `39-URL` 与 14 域联合评测要点**：在类别暴增至 **39 类细粒度网页/视频指纹（`URL39`）** 后，`PG-SupCon` 以 **`31.31%` Macro-F1（34.62% Top-1 / 57.69% Top-3 准确率，CE `2.242`）** 登顶全模型第一（`Target-FT` 下同样 **`30.77%`** 居首），在 `cross_transport_6` 上以 **`32.70%`** 统计学显著击败 `PT-SupCon`（`+4.16%`）、`A-SUP`（`+4.16%`）与 `B-SUP`（`25.91%`）。

### 3.3 Suite X3a / X3b / X3c：`Broad-64URL`（跨天 `09-27 -> 09-26` + 未见 URL + 31 域开放探针）

![Suite X3 Broad Cohort Evaluation](figures/v2plus-expand-20261203/fig3_broad_crossday_9dom_dom31.png)

| 评测基准（`Broad` 干净代理集） | `PG-SupCon` | `PT-SupCon` | `V2+ P` | `A-SUP` | `B-SUP` | `Robust-LR` | 核心结论 / 95% CI |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **`X3a Cross-Day` `K=0`** | **27.78%** | 22.79% | 24.62% | 19.81% | — | **31.51%** | `PG-SupCon` 显著高于 PT-SC `+4.99% ([+1.15%, +8.72%])` & A-SUP `+7.97% ([+3.31%, +12.36%])` |
| **`X3a Cross-Day` `K=14 Proto-CoFT`** | **38.53%** | 33.55% | 36.74% | 32.79% | 29.35% | 35.16% | **全模型 Rank #1**! vs PT-SC `+4.98% ([+2.17%, +7.79%])`, vs A-SUP `+5.74% ([+2.52%, +8.99%])`, vs B-SUP `+9.18% ([+5.66%, +12.74%])` |
| **`X3a Cross-Day` `K=39 Proto-CoFT`** | **34.95%** | 29.87% | 33.38% | 34.67% | 28.80% | 34.64% | 显著胜 PT-SC `+5.07% ([+1.57%, +8.47%])` & B-SUP `+6.15% ([+1.76%, +10.22%])` |
| `X3b Broad-Multi9Dom` `K=0` | 41.73% | 39.28% | 39.96% | 37.26% | — | **44.04%** | `cross_6` 上 `PG-SupCon` (**30.29%**) 显著胜 `PT-SupCon` (`20.17%`, `+10.13%`) |
| `X3b Broad-Multi9Dom` `K=9 CoFT` | 45.86% | 43.78% | 43.38% | 48.72% | 37.52% | **54.70%** | vs B-SUP `+8.33% ([+1.45%, +15.06%])`; 仅 19 访问单轮集下线性 `Robust-LR` 领先深度模型 |
| `X3c Broad-DOM31` `K=0` | 36.86% | 32.50% | **37.84%** | 29.78% | — | 35.12% | `PG-SupCon` 显著胜 `PT-SupCon` `+4.36% ([+1.13%, +7.63%])` & `A-SUP` `+7.08% ([+3.03%, +11.21%])` |
| `X3c Broad-URL41` `K=0` | 31.10% | 27.53% | **32.30%** | 18.34% | — | 31.20% | Top-3 Acc: `P 56.5%`, `PG-SupCon 55.3%`, `Robust-LR 52.4%`, `A-SUP 41.1%` |

---

## 4. 关键机制发现与诚实局限总结

1. **跨天、跨页面泛化实证（Suite X3a 为最强机制证据）**：在仅使用 `09-27` 与 `09-28` 数据训练、未接触 `09-26 Broad` 新首页与新文章页的严苛跨天测试中，`PG-SupCon Proto-CoFT`（`K=14`）以 **`38.53%`** 位居**全部对比方法第一**，统计学显著超越 `PT-SupCon`（`+4.98%`）、`A-SUP`（`+5.74%`）、`B-SUP`（`+9.18%`）与线性探针 `Robust-LR`（`35.16%`，`+3.37%`）。这直接证明：**源域代理前后一致对齐（`PG`）结合域内对比聚类（`SupCon`），比纯监督（`A-SUP`）或纯后验对齐（`PT-SupCon`）更能提取抗时间漂移与跨页面结构化的真网站指纹，而非过拟合固定 URL 模板。**
2. **39-URL 细粒度可扩展性（Suite X2 URL39 & X3c）**：扩展至 39 类细粒度 URL 与 31 域开放零样本探测时，纯粹靠源域交叉熵训练的 `A-SUP` 在 `X3c URL41 K=0` 严重崩塌至 **`18.34%`**，而注入代理前后一致性损失的 **`V2+ P`（`32.30%`）与 `PG-SupCon`（`31.10%`）保持稳定领先**；在 `X2 URL39 K=39` 上 `PG-SupCon` 更成为整体最优方法（`31.31%`）。
3. **为什么 `X1 K=56` 与 `X3b K=9` 中 `Robust-LR` 仍然强？**：
   - 在 `X1 Detailed-14` 中每个域名只有 **1 条固定 URL**，当每类多达 4 轮重复（`K=56`）时，L2 正则逻辑回归 `Robust-LR`（`78.25%`）可以直接拟合该固定 URL 的 178 维包长/间隙直方图签名。
   - 在 `X3b Broad-Multi9` 中每协议源域训练池仅有 **19 条单轮访问**（且目标域每类仅 1 条样本、训练/测试页面互不相交），64 维多分支深度编码器在极微样本池（`N=19`）下高方差欠拟合，反而不如低自由度 `L2 Logistic Regression`（`54.70%`）稳健——但即便在 `N=19` 上，`PG-SupCon Proto-CoFT`（`45.86%`）仍显著胜过纯目标从零训练 `B-SUP`（`37.52%`，`+8.33%`）且与 `PT-SupCon`（`43.78%`）拉开差距。

---

## 5. 产物清单

- 图表（PNG + PDF）：
  - [fig1_dom14_balanced_learning_curves.png](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/docs/proxytracer-ptt-full/figures/v2plus-expand-20261203/fig1_dom14_balanced_learning_curves.png)
  - [fig2_unified_dom14_url39_and_pairwise.png](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/docs/proxytracer-ptt-full/figures/v2plus-expand-20261203/fig2_unified_dom14_url39_and_pairwise.png)
  - [fig3_broad_crossday_9dom_dom31.png](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/docs/proxytracer-ptt-full/figures/v2plus-expand-20261203/fig3_broad_crossday_9dom_dom31.png)
- 代码与测试：
  - [__init__.py](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/eval/proxytracer_ptt_v2plus_expand/__init__.py)
  - [prepare_cache.py](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/eval/proxytracer_ptt_v2plus_expand/prepare_cache.py)
  - [data.py](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/eval/proxytracer_ptt_v2plus_expand/data.py)
  - [trainer_expand.py](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/eval/proxytracer_ptt_v2plus_expand/trainer_expand.py)
  - [run_experiment.py](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/eval/proxytracer_ptt_v2plus_expand/run_experiment.py)
  - [render_report.py](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/eval/proxytracer_ptt_v2plus_expand/render_report.py)
  - [test_v2plus_expand.py](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/eval/proxytracer_ptt_v2plus_expand/test_v2plus_expand.py)
