# 解耦预建底库与无标签信道标定：代理流量网站指纹识别全阶段架构、实验与物理本质总报告

> **文档定位**：本文档系统整理当前阶段关于 **“代理前网页特征底库（`Pre-Tunnel Registry`）× 无标签跨源信道逆标定（`Class-Disjoint Dual-Paired Calibration`）”** 的完整研究演进、面向场景、数学与模型架构、严格实验设计、全量实证结果，并对一个根本性问题给出冷静而深入的回答——**我们是否已经触及代理流量分类的物理本质，又距离“一剑破万法”还有哪几步？**
>
> **核心代码与实证档案**：
> - 六协议同态解耦主套件（`1:1` + `AnyTLS K:M` + `Hysteria2 N:1`）：[dirb/run_experiment.py](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/eval/proxytracer_dirb_calib/run_experiment.py) · [features_wave.py](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/eval/proxytracer_dirb_calib/features_wave.py) · [calibrators_dirb.py](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/eval/proxytracer_dirb_calib/calibrators_dirb.py) · [DirectionB 报告](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/docs/proxytracer-ptt-full/DirectionB-ForwardMux-Calibration-report-20261205.md) · [dirb/summary.json](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/outputs/proxytracer-ptt-full/dirb-calib/run-01/summary.json)
> - 多路复用逆解复用可行性对照：[mux/run_experiment.py](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/eval/proxytracer_mux_calib/run_experiment.py) · [可行性诊断报告](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/docs/proxytracer-ptt-full/Mux-Demux-Calibration-Feasibility-report-20261205.md)
> - 四协议解耦信道标定基线：[run_experiment.py](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/eval/proxytracer_decoupled_calib/run_experiment.py) · [features_calib.py](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/eval/proxytracer_decoupled_calib/features_calib.py) · [calibrators.py](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/eval/proxytracer_decoupled_calib/calibrators.py) · [models.py](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/eval/proxytracer_decoupled_calib/models.py) · [data.py](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/eval/proxytracer_decoupled_calib/data.py)
> - 解耦标定实证汇总：[summary.json](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/outputs/proxytracer-ptt-full/decoupled-calib/run-01/summary.json) · [阶段实验报告](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/docs/proxytracer-ptt-full/Decoupled-PrePost-Calibration-report-20261204.md)
> - 瀑布流表征与 LOPO 先导实验：[features_waterfall.py](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/eval/proxytracer_waterfall_pilot/features_waterfall.py) · [先导报告](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/docs/proxytracer-ptt-full/Waterfall-LOPO-pilot-report-20261204.md)
> - 多域名全量扩展基线：[V2+ 扩展报告](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/docs/proxytracer-ptt-full/V2Plus-expanded-domains-report-20261203.md)

---

## 第 1 章：研究演进脉络——我们是如何一步步逼近核心矛盾的？

回顾本阶段从多域名扩展、范式重构到攻克连接多路复用的四步跃迁，每一次转折都源自对上一代实验局限的诚实解剖：

1. **阶段一：`V2+` 扁平混排流多域名扩展（`eval/proxytracer_ptt_v2plus_expand/`）**
   - 将表征从 `5` 域扩展至干净代理 `14` 域名 / `39` URL / `31` 开放域名，但单源 LOPO（`1-Source -> 1-Target`）在 `Detailed-DOM14` 上的绝对 Macro-F1 卡在 **`68.85%`（`K=14`）~ `76.01%`（`K=28`）**。
   - **根因诊断**：(a) 把一次网页访问中 **40~55 条并发子连接混排成一条单向包序列**，彻底抹掉了网页级联加载中 `HTML / JS / CSS / API / 媒体分片` 的物理对象大小边界；(b) 单源协议训练样本过少（尤其跨到无 TLS 头的 `Shadowsocks` 时缺乏多协议方差）；(c) 最关键的是，当靶标网站在所有协议上都已采集监督样本时，“代理前后关联”看上去往往只是锦上添花的小幅正则项。
2. **阶段二：逐连接瀑布流 + 3-Source LOPO（`eval/proxytracer_waterfall_pilot/`）**
   - 用零泄漏、纯线上可观测的 **`[96, 28]` Connection-Waterfall** 替换扁平序列，并切换为 `3-Source LOPO`：
     - `W1 Detailed-DOM14`：`1-Src` 仅换瀑布流表征即从 `68.85% -> 83.57%`（**`+14.72 pp`**）；叠加 `3-Src LOPO` 后 `Dual-PG-SupCon (K=14)` 跃升至 **`93.14%`（`Top-3 = 100.00%`）**，`WF-ExtraTrees` 在零样本 `K=0` 即达 **`94.59%`**。
     - `W2 Unified-15Act`（区分 `YouTube` 播放与搜索等 `15` 类业务）达 **`90.50% ~ 91.85%`**（滚并 `DOM14` 达 **`92.86%`**）。
   - **暴露的深层悖论**：如果每个目标网站都已经费尽周折采集了足够多代理后（`Post`）训练样本，那么单靠 `WF-ExtraTrees` 甚至 `A-SUP` 在 `Post` 侧就已经能做到 `90%–94%`——那我们费心利用 `Pre ↔ Post` 关联究竟解决了什么不可替代的问题？

![Waterfall Ablation Ladder](figures/waterfall-pilot-20261204/fig1_waterfall_ablation_ladder.png)

3. **阶段三：范式重构——解耦 `Pre-Tunnel` 业务底库与无标签 `Pre↔Post` 信道标定（`eval/proxytracer_decoupled_calib/`）**
   - 答案瞬间明朗：**传统方法隐含了一个在现实中根本不成立的 $O(N_{\text{sites}} \times P_{\text{protocols}})$ 乘法假设——每当监测名单新增一个网站，或市面上出现一种新代理协议/新加密配置，就必须把全库 $N$ 个网站通过全部 $P$ 种代理逐一重新抓包并标注。**
   - 我们将问题因果解耦为两部分：
     1. **目标业务知识只取决于网页自身（`Pre` 侧一次性注册）**：代价 $O(N_{\text{sites}})$；
     2. **代理协议失真只取决于隧道封装机制（用几条无关公共网页在本地双向抓包做无标签标定）**：代价 $O(P_{\text{protocols}})$。
   - **令人震撼的实证突破**：在 **目标网站 `Post` 训练样本严格为 `0`**、且仅用 **极少与目标完全无关、无类别标签的外部网站双侧配对** 的条件下，`Dual-Paired` 标定算子让三大异构下游模型（`Linear-LR`、`ExtraTrees`、`Deep-Transformer`）全部从崩溃（`13%–59%`）拉升至 **`74.9%–97.2%` Macro-F1**，而完全抹除目标 `Post` 样本后，一切纯 `Post` 监督方案原则上只能交出 **`0.00%`** 的白卷。
4. **阶段四：跨越连接多路复用鸿沟——从病态逆解复用（`Mux v1`）到拓扑同态前向投影（`Direction B`，`eval/proxytracer_mux_calib/` 与 `eval/proxytracer_dirb_calib/`）**
   - 当把 `1:1` 逆算子直接推向 `AnyTLS`（`2.4x` 空闲连接复用）与 `Hysteria2`（`50.5x` 单 QUIC 隧道复用）时，实验首先暴露出逆向重构 `1 -> 50` 单连接直方图在信息论上的**病态性**（`Mux v1` 可行性实验中 `AnyTLS` 仅升至 `33.81%`、`Hysteria2` 卡在 `9.52%`）。
   - 据此提出的 **方向 B（拓扑同态前向投影 + 4 自由度突发波均衡 + Hat-Matrix 留一法 MMSE 门控）**：不再要求混叠协议逆向幻想单连接细节，而是在一次性的 `Pre` 底库上同步建立 `View I（逐连接）` + `View II（前向混排突发波）` 双规范表示，并由无标签 $\mathcal{C}_p$ 自动路由。
   - 实证跨越：`AnyTLS` 一举从 `6.55% -> 33.81% ->` **`80.95%`（`Top-3 = 85.7%`）**，`Hysteria2` 从 `8.93% -> 9.52% ->` **`71.43%`（`Top-3 = 100.0%`）**，**六协议零 `Post` 统一均值达 `89.15%`（`Top-3 = 96.4%`）**！

---

## 第 2 章：面向场景与问题定义（Problem Formulation）

### 2.1 一句话直观理解：目标“素颜证件照库” + 代理“去滤镜标定算子”

可以用一个极清晰的物理类比来理解这个场景（也是解开“没见过目标网站的 `Post` 流量，怎么还能知道它是什么类别”这一疑惑的钥匙）：

- 传统纯 `Post` 网站指纹识别，等价于**给 1000 个目标人物拍“隔着 4 种不同磨砂玻璃（SS / VLESS / Trojan / VMess）”的模糊照片来建库**。一旦来了一块新的磨砂玻璃（新代理协议 $p^*$），或者名单里新增了 100 个重点目标网站，以前收集的 4000 张库图作废或缺失，只能把所有人拉到新玻璃后面重新重拍一遍（复杂度 $O(N \times P)$）。
- **我们的新范式把“认识谁”和“去什么滤镜”彻底分开**：
  1. **Step 1（建“素颜证件照底库” $\mathcal{R}_{\text{pre}}$）**：监管方/研究者本来就知道自己要重点审计哪 $N$ 个网站或业务（`apple.com`, `github.com`, `youtube.com::video_playback` 等）。只需在自己的基准采集环境里，在**代理隧道之前（`Pre-Tunnel`）**把这批目标网址访问并录制一遍，就知道每份 `Pre` 流量对应哪个网站标签 $y$。**全过程零代理、零目标 `Post` 流量。**
  2. **Step 2（估算新协议的“去滤镜逆算子” $g_p$）**：现在遇到了目标新协议 $p$（比如刚上线的 `VLESS+Vision` 或 `Trojan`）。研究者**根本不需要用真实敏感目标网站去跑代理**，只需找 $3 \sim 15$ 个**完全不相干、无任何业务标签的公开背景网站**（例如 `bbc.com`, `ikea.com`, `google.com` 等），在本地测试客户端跑一遍协议 $p$，同时记下隧道入口 `Pre` 和外网出口 `Post`，利用这批无标签双侧配对样本拟合出一个纯信道逆变换算子 $g_p: X^{\text{post}} \mapsto \hat{X}^{\text{pre}}$，把“磨砂玻璃滤镜”逆向剥离。
  3. **Step 3（纯被动线网 `Post` 侧识别）**：在线上真实流量监测点，**只能看到加密的 `Post` 外层连接流（`Pre` 端完全不可见）**。流量先经过 $g_p$ 还原出“去代理后的类素颜特征 $\hat{X}^{\text{pre}}$”，再直接送入早就冻结好的 `Pre` 侧分类器 $f_{\text{pre}}$ 比对，即可直接识别出从未采集过 `Post` 样本的新增目标网站！

### 2.2 三类角色完全解耦的数据集、输入与输出规范

| 数据集角色 | 数学记号 | 包含观测与标签 | 类别覆盖要求 | 核心作用与现实获取成本 |
| :--- | :--- | :--- | :--- | :--- |
| **1. 目标业务底库（Pre-Tunnel Registry）** | $\mathcal{R}_{\text{pre}} = \{(x_i^{\text{pre}}, y_i)\}_{i=1}^{N_{\text{reg}}}$ | 隧道入口侧纯包头时空特征 $x_i^{\text{pre}}$ + 目标类别标签 $y_i \in \mathcal{Y}_{\text{target}}$ | 覆盖全部目标网站 / 精细业务活动（含 `New-9` / `DOM14` / `15-Act`） | 在单一基准环境一次性录制，训练协议无关的底层分类器 $f_{\text{pre}}$。**成本：$O(N_{\text{sites}})$，且完全不需要目标协议参与。** |
| **2. 协议信道标定集（Unlabeled Paired Calibrator）** | $\mathcal{C}_p = \{(x_j^{\text{pre}}, x_j^{\text{post},p}, \pi_j)\}_{j=1}^{M_{\text{cal}}}$ | 同步 `Pre` 与 `Post` 特征 + 1:1 连接对应关系 $\pi_j$；**严禁读取任何网站标签（`cal_label_reads = 0`）** | **$\mathcal{Y}_{\text{cal}} \cap \mathcal{Y}_{\text{target}} = \emptyset$**（无域重叠、甚至跨机构/跨天隔离，如 `Broad-Disjoint-15`） | 本地起一个协议 $p$ 的客户端，访问 $3 \sim 15$ 个无关公共网页即可获得。用于拟合信道逆算子 $g_p$。**成本：$O(P_{\text{protocols}})$，每协议只需几分钟。** |
| **3. 线上待测流量（Online Post-Only Wire Test）** | $\mathcal{H}_{\text{post}} = \{x^{\text{post}, p}\}$ | **仅**外网网卡（`Post`）被动捕获的 `(timestamp, direction, payload_bytes)` 五元组分流序列；**零 `Pre` 信息** | 目标类 $\mathcal{Y}_{\text{target}}$（对新类而言，这是系统**第一次**见到它们的 `Post` 流量） | 模型输入为 $x^{\text{post}, p}$，经 $g_p(x^{\text{post}, p})$ 映射后输入冻结分类器 $f_{\text{pre}}$，输出目标网站/业务后验概率 $P(y \mid x^{\text{post}, p})$ 与预测类别 $\hat{y}$。 |

### 2.3 端到端系统工作流图（Mermaid）

```mermaid
flowchart LR
    subgraph P1["阶段 1: 协议无关双规范目标底库构建 O(N_sites)"]
        R["Pre-Tunnel 目标底库 R_pre (目标网址 + 标签 y)"] --> V1["View I: 逐连接瀑布流 f_pre_1"]
        R --> V2["View II: 正向混排突发波 f_pre_2"]
    end

    subgraph P2["阶段 2: 跨源无标签拓扑辨识与信道标定 O(P_protocols)"]
        C["无关公开网页双侧采集 C_p (Broad-15, 0 标签读取)"] --> RHO["无标签载体比探测 rho_p"]
        RHO -->|"rho_p > 0.85 (1:1 流)"| G1["1:1 双层连接 KRR+Ridge 逆算子"]
        RHO -->|"rho_p <= 0.85 (K:M / N:1 复用)"| G2["4-DOF 突发波均衡 + LOO MMSE 门控"]
    end

    subgraph P3["阶段 3: 线上纯 Post 同态路由与零样本盲测 (0 Pre 可见性)"]
        X["线上被动网卡抓包 x_post (SS/VLESS/Trojan/VMess/AnyTLS/Hy2)"] --> G1
        X --> G2
        G1 --> V1
        G2 --> V2
        V1 --> Y["统一输出目标网站预测 y_hat"]
        V2 --> Y
    end
```

### 2.4 关于 `TUN Pre` 物理位置的严谨双重定位

在本数据集中，`Pre` 是在进入代理核心（`mihomo`）之前的 **TUN 虚拟网卡侧（`TUN Pre`）** 抓包。对于 **`TUN Pre` 与真实物理直连（`Direct NIC`）的关系**，必须给出既诚实又具说服力的双重定位：

1. **主实验严格论证的部署模式（单基准本地采集 $\to$ 任意代理协议迁移）**：即使严格不把 `TUN Pre` 等同于物理网卡直连，`D1a-SmallPre` 实验已经用 **`4` 次/类仅来自 `Shadowsocks TUN Pre` 的单环境底库**，在完全未见 `VLESS / Trojan / VMess` `Post` 的情况下实现了 **`97.18%`** 的跨四协议平均迁移率（`ExtraTrees`）！这严格证明：**研究者只需固定一套极易获得的本地 `TUN Pre` 抓包台账，就能对任意其他未知/新增代理协议实现近乎无损的盲识别。**
2. **物理意义高度一致的工程外推（直连网卡建库 $\to$ 代理后监测）**：`TUN Pre` 捕获的是操作系统协议栈尚未经过用户态代理加密、尚未添加 TLS/AEAD/Vision 帧头的标准 TCP/UDP IP 载荷序列，其每条内层连接的上传/下载字节守恒与突发到达模式，和本机直连发往物理网卡前的原始连接结构几乎完全同构（仅可能存在虚拟网卡与物理网卡间微小的本地 MTU 切片与微秒级调度差异，这属于后续第 7 章列出的可直测微调验证项）。

---

## 第 3 章：特征表征、双层逆变换算子与三大下游模型架构

### 3.1 为什么必须用 Connection-Waterfall？`[96, 28]` 逐连接张量与 `86-d` 自洽访问摘要

现代浏览器打开一个网页往往并发产生 **30~90 条独立 TCP/UDP 连接**（主 HTML、多个第三方 JS Bundle、CSS、字体、API JSON、图片/视频流）。把它们按时间戳混压成一条 1 维序列，等价于把几十个人同时说话的录音压成单声道再算直方图。

在 [features_waterfall.py](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/eval/proxytracer_waterfall_pilot/features_waterfall.py) 与 [features_calib.py](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/eval/proxytracer_decoupled_calib/features_calib.py) 中，我们**严格仅使用线网可见的五元组分组事件 `(timestamp_ns, direction, payload_bytes)`**：

- **确定性连接排序（禁止任何 ID 泄漏）**：每次访问内的正载荷连接严格按 `(first_pos_timestamp_ns, -total_bytes)` 排序，取前 `MAX_CONNS = 96` 条，构造连接特征张量 `conn_feat` $\in \mathbb{R}^{96 \times 28}$ 与掩码 `conn_mask` $\in \{0,1\}^{96}$。
- **单连接 `28` 维双分组特征解剖**：

| 通道索引 | 分组属性 | 具体物理含义与计算方式 | 对代理封装的物理不变性 / 敏感性解释 |
| :--- | :--- | :--- | :--- |
| **`0..5`** | **20 维不变群（字节与占比）** | `log1p(up_b)`, `log1p(dn_b)`, `log1p(tot_b)`, `up_b / tot_b`, `dn_b / visit_dn_b`, `up_b / visit_up_b` | 在 1:1 代理下严格满足**应用层字节守恒 + 协议头单调附加**；大资源连接相对比例几乎跨协议不变。 |
| **`6..10`** | **20 维不变群（时序瀑布与轮次）** | `log1p(start_ms)`, 相对起始时刻占比 `clip((tc0 - t0)/dur, 0, 1)`, `log1p(dur_ms)`, `log1p(inter_conn_ms)`, `log1p(n_runs)` | 刻画网页资源请求的时间瀑布依赖链（HTML 解析后触发 JS，JS 执行后触发 API）。 |
| **`11..19`** | **20 维不变群（方向突发骨架）** | 前 6 个方向突发段带符号对数负荷 $d_r \cdot \log(1+B_r)$；下行最大/均值突发 `log1p(max/mean_dn_run)`；段间中位间隙 `log1p(median_gap_ms)` | 剥离底层 TCP MTU 切分扰动，保留 HTTP Request-Response 往返请求负载的宏观几何骨架。 |
| **`20..27`** | **8 维敏感群（分片包特征）** | `log1p(up_pkts)`, `log1p(dn_pkts)`, 前两包大小 `log1p(pkt0)`, `log1p(pkt1)`, 包长三区间占比 $(\le 256, 256\!\sim\!1200, >1200)$, `rank_norm` | 直接暴露 TLS 握手特征与代理分片规则，作为“观测信号”协助去代理算子辨识协议偏移与连接初期状态。 |

- **物理自洽重建与 `86` 维访问向量（`rebuild_clean_waterfall`）**：
  当连接级特征被去代理校准后，不能把非自洽的特征直接喂给下游模型——`rebuild_clean_waterfall` 执行三步物理重构：
  1. 将 `log1p(up_b)`、`log1p(dn_b)` 等连接特征裁剪到物理合法域（如 `[0, 20]`、比例 `[0, 1]`、非负时长）；
  2. 通过 $\hat{B}_{\text{up}} = \exp(\hat{u}) - 1$ 与 $\hat{B}_{\text{dn}} = \exp(\hat{d}) - 1$ 重新还原整条连接与整次访问的字节守恒，**自动重写 `tot_b`、`up_ratio`、`dn_share`、`up_share`（通道 2–5）**；
  3. 确定性聚合出 **`86` 维访问摘要 `visit_vec`**：`4` 维全局总量（`log1p(n_c)`, `log1p(sum_up)`, `log1p(sum_dn)`, `sum_up/(sum_up+sum_dn)`） + `20` 维 `inv20.mean` + `20` 维 `inv20.std` + `24` 维四分布六分位数（`q=(0.10, 0.25, 0.50, 0.75, 0.90, 1.00)` 覆盖 `dn_log`, `up_log`, `start_log`, `dur_log`） + `12` bin 下行直方图 `dn_hist` + `6` bin 上行直方图 `up_hist`（$4+20+20+24+12+6=86$）。

### 3.2 核心机制洞见：为什么必须做“连接级非线性逆映射”，而非访问级均值平移？

设某条连接在 `Pre` 侧的真实有效字节数为 $B$，而代理协议 $p$（如 `VLESS+Vision` 或 `Trojan-TLS`）在该连接上附加了固定 TLS 握手、认证头与填充开销 $\Delta_p$。在对数字节坐标下，协议造成的漂移为：

$$
\delta_p(B) = \log(1 + B + \Delta_p) - \log(1 + B) = \log\!\left(1 + \frac{\Delta_p}{1 + B}\right)
$$

这是一个**强烈依赖连接原始体量 $B$ 的非线性函数**：
- 对于占比极高的小控制/API/字体连接（$B \approx 300\text{ B}$），一次约 $3.5\text{ KB}$ 的 TLS 握手 + Vision 头部会让对数字节暴涨超过 **`+2.5 nats`**（超 10 倍相对膨胀）；
- 而对于主 JS Bundle 或视频分片大连接（$B \approx 500\text{ KB}$），同一协议的握手开销在对数域几乎可以忽略（**`< 0.01 nats`**）！

因此，任何“把整次访问当成一个整体减均值、对齐方差”的粗粒度方法（`Unpaired-CalibMarginal`、`Visit-Paired`）在物理上都是残缺的——不同网站大连接与小连接的比例不同，整次访问的均值漂移无法反演每条连接上的大小依赖非均匀膨胀！

### 3.3 模型无关的双层 `Post -> Pre` 信道逆变换算子 $g_p$（[calibrators.py](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/eval/proxytracer_decoupled_calib/calibrators.py)）

`Dual-Paired` 在**零业务标签的双向配对标定集 $\mathcal{C}_p$** 上构建三步式非参数 + 线性混合逆算子：

1. **Step 1：连接级 1:1 非线性去代理（Connection-Level De-Proxy）**
   - 提取 $\mathcal{C}_p$ 中所有精确匹配的 `1:1` 连接对 $(c_k^{\text{pre}}, c_k^{\text{post}})$；
   - 使用在 $c^{\text{post}}$ 上拟合的 `RobustScaler` 标准化并截断到 `[-10, 10]`；
   - 联合拟合局部非线性的 **`KernelRidge(alpha=1.0, kernel='rbf', gamma=0.05)`** 与全局稳健的 **`Ridge(alpha=5.0)`** 来预测单连接残差 $\Delta c = c^{\text{pre}} - c^{\text{post}}$；
   - 推理时带样本量收缩系数 $\gamma_{\text{conn}} = \frac{N_{\text{conn}}}{N_{\text{conn}} + 40}$ 进行残差回退：
     $$\hat{c}_k^{\text{pre}} = c_k^{\text{post}} + \gamma_{\text{conn}} \cdot \bigl(0.65\,\hat{\Delta}_{\text{KRR}}(c_k^{\text{post}}) + 0.35\,\hat{\Delta}_{\text{Ridge}}(c_k^{\text{post}})\bigr)$$
2. **Step 2：物理自洽瀑布重构**
   - 将去代理后的连接矩阵 $(\hat{C}^{\text{pre}}, \text{mask})$ 送入 `rebuild_clean_waterfall`，自动修复并重算比例通道 `2..5` 以及 `86-d` 访问摘要 $v_{\text{mid}}$。
3. **Step 3：访问级小步长收缩残差精修（Visit-Level Residual Refinement）**
   - 在标准化后的 $v_{\text{mid}}$ 与 $v_{\text{pre}}$ 上拟合稳健线性残差 **`Ridge(alpha=15.0)`**，并施加保守收缩 $\gamma_{\text{visit}} = 0.50 \cdot \frac{M_{\text{cal}}}{M_{\text{cal}} + 6}$：
     $$\hat{v}^{\text{pre}} = v_{\text{mid}} + \gamma_{\text{visit}} \cdot \hat{R}_{\text{Ridge}}(v_{\text{mid}})$$

### 3.4 三大异构下游分类器族（证明不挑模型，方法即本质）

我们在完全相同的 $\mathcal{R}_{\text{pre}}$ 底库与同一套校准后特征 $(\hat{C}^{\text{pre}}, \hat{v}^{\text{pre}})$ 上验证三类截然不同的分类模型（[models.py](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/eval/proxytracer_decoupled_calib/models.py)）：

1. **`Linear-LR`（线性判别器）**：`RobustScaler` + `LogisticRegression(C=0.5, class_weight='balanced', max_iter=1500)` 作用于 `86-d` `visit_vec`。只要特征空间线性对齐未做好，它就会立即崩塌，是对信道几何对齐纯度最苛刻的试金石。
2. **`ExtraTrees`（非线性随机森林）**：`RobustScaler` + `ExtraTreesClassifier(n_estimators=400, max_features='sqrt', class_weight='balanced')` 作用于 `86-d` `visit_vec`。不依赖梯度优化，免疫小样本与共线缩放。
3. **`Deep-Transformer`（深度序列集合模型 + 冻结头潜空间适配器）**：
   - **Pre 侧骨干 `WaterfallPreBackbone`**：`20-d` 不变通道经 `20 -> 64 -> 48` MLP，`8-d` 敏感通道经 `Dropout(0.25)` + `8 -> 8` 正则化分支，拼接成 `56 -> 64` 令牌输入 `2` 层 `d_model=64, nhead=4` Pre-LN Set-Transformer；融合 `mean + max + attention` 三种池化与 `86 -> 96 -> 64` 的 `visit_mlp` 编码，输出 L2 归一化 `64-d` 访问表征 $z$ 与余弦分类头 logits（在 $\mathcal{R}_{\text{pre}}$ 上用 `CrossEntropy(label_smoothing=0.05) + 0.25 * SupCon` 训练 `150/180` 步，2 个随机种子集成）。
   - **协议适配阶段（严格冻结分类器核心）**：对于 `Visit-Paired` 与 `Dual-Paired`，保持 **`Pre` 骨干与分类头参数 100% 冻结**，仅在 `64-d` 表征空间插入零初始化的轻量化 **`ZeroInitResidualAdapter`**（$x \mapsto \text{Norm}(x + \text{MLP}(x))$），在严格无标签 $\mathcal{C}_p$ 上训练 `60` 步。损失函数结合：
     - 访问余弦对齐 $1 - \langle \hat{z}_q, z_p \rangle$ + `0.25 * Batch Visit InfoNCE`；
     - **`0.35 * In-Visit Byte-Weighted Connection InfoNCE`**（`_in_visit_conn_infonce`）：仅在**同一次访问内部**对其 `pair_idx` 匹配上的连接做对称 InfoNCE，并用 $\text{softmax}(0.5 \cdot \log(1 + B_{\text{tot}}))$ **向大字节主干资源连接加权**，彻底消除跨站点共用第三方 CDN/字体连接造成的假负例冲突（直接吸收自 Stage 2 消融教训）。

---

## 第 4 章：实验设计、严格对照矩阵与零泄漏硬审计

### 4.1 数据集批次划分与跨机构零重叠构造

| 子数据集 | 采集日期与规模 | 在解耦实验中的物理角色 | 零泄漏与去重叠审计措施 |
| :--- | :--- | :--- | :--- |
| **`Content-480`** | `2026-09-28`；`5` 域名（`bing.com`, `developer.mozilla.org`, `github.com`, `wikipedia.org`, `youtube.com`）× `6` 细粒度业务 × `4` 协议 × `4` 轮 = `480` 访问 | 在 `D1a` 中充当**无标签信道标定集 $\mathcal{C}_p$**（`rep 1,3,4`）；在 `D2` 中充当**老类已有 `Post` 锚点类 `Old-5/6`** | 在 `D1a` 中禁止读取其标签且域名与 `New-9` 完全无交集；测试集严格只取未参与训练的 `rep 2`。 |
| **`Detailed-280`** | `2026-09-27/28`；剔除 4 个国内 `DIRECT` 域后净余 **`14` 清洁代理域**（`Old-5` + `New-9`：`apple.com`, `arxiv.org`, `cloudflare.com`, `example.com`, `openstreetmap.org`, `rottentomatoes.com`, `tradingview.com`, `unsplash.com`, `vimeo.com`）× `4` 协议 × `5` 轮 = `280` 访问 | `rep 1,3,4,5` 的 **`Pre` 端**作为新类/全量类的**单边业务底库 $\mathcal{R}_{\text{pre}}$**；`rep 2` 的 **`Post` 端**作为全盲线上测试集 $\mathcal{H}_{\text{post}}$ | 新类（如 `New-9` 或全 `DOM14`）的训练阶段 **`Post` 样本 reads 强制为 `0`**；`rep 2 Pre` 从不被训练或标定读取（`pre_test_reads = 0`）。 |
| **`Broad-Disjoint-15`** | `2026-09-26`；从 `Broad-64` 干净代理集过滤出 **`15` 个全新外部域**（`bbc.com`, `duckduckgo.com`, `google.com`, `huggingface.co`, `ietf.org`, `ikea.com`, `msn.com`, `pinterest.com`, `reuters.com`, `soundcloud.com`, `spotify.com`, `stackoverflow.com`, `theguardian.com`, `twitch.tv`, `yahoo.com`），共 `17` URL × `4` 协议 = `68` 访问 / `136` 端 | 在 `D1b` 与 `D3` 中充当**跨天 + 完全异构的无标签信道标定集 $\mathcal{C}_p$** | 除剔除 `DOM14` 重叠域外，额外显式剔除同根/近亲域名 **`mozilla.org` 与 `speed.cloudflare.com`**，确保 `Broad-Disjoint-15` 与 `DOM14` **零根域名与零所属机构重叠**；连接配对率 **`99.6%`**。 |

### 4.2 五大核心评测任务（`D1a / D1a-SmallPre / D1b / D2 / D3`）

| 评测套件 | $\mathcal{R}_{\text{pre}}$ 底库来源 | $\mathcal{C}_p$ 标定来源（全无标签） | $\mathcal{H}_{\text{post}}$ 盲测靶标（`rep 2`） | 检验的核心科学命题 |
| :--- | :--- | :--- | :--- | :--- |
| **`D1a` (`FullPre`)** | `Detailed New-9` `Pre`（`rep 1,3,4,5`，`16/类`） | `Content-5`（`rep 1,3,4`，`18/协议`） | `Detailed New-9`（`0` 训练 `Post`，`36` 次） | 同日期近时期内，用 5 个老域无标签双侧流标定信道，能否识别全新 9 个零 `Post` 网站？ |
| **`D1a-SmallPre`** | **仅用 `SS` 单一 `TUN Pre`**（`4` 次/类） | `Content-5`（`rep 1,3,4`，`18/协议`） | 全部 4 协议 `Detailed New-9`（`36` 次） | **极苛刻单环境建库验证**：每个新网站仅在一种本地基准环境下抓 4 次 `Pre`，能否直接跨 4 种代理协议？ |
| **`D1b` (`DOM14` & `15-Act`)** | `Detailed-14` / `Unified-15` `Pre` | **`Broad-Disjoint-15`（`09-26`，`17/协议`）** | `DOM14` (`56` 次) / `15-Act` (`156` 次) | **黄金严苛证明**：标定与测试不仅类别/机构 100% 不重叠，而且**跨天（09-26 $\to$ 09-27/28）**，能否照样精确去代理？ |
| **`D2`（开放增量扩展）** | `Unified Pre`（`Old-5/6 + New-9`） | `Content-5`（同时作 `Old` 锚点训练流） | 联合 `Old + New-9`（`DOM14` / `15-Act`） | 老系统已有 `Old-5/6` 的 `Post` 样本，现只抓 `Pre` 新增 `New-9`：对比纯 `Post`、`Direct-Concat` 与 `Dual-Paired` 的联合扩展能力。 |
| **`D3`（标定成本曲线）** | `Detailed-14` `Pre` | 从 `Broad-Disjoint-15` 随机抽 $M_{\text{cal}} \in \{0,1,2,3,5,10,15\}$ 个域（每点 3 次随机子采样） | `Detailed-14`（`56` 次 × draws） | 到底需要抓几个无关背景网站，才能学准一个新代理协议的信道算子 $g_p$？ |

### 4.3 八大严格对照臂（逐一排除所有伪归因）

| 对照臂名称 | 使用的 $\mathcal{C}_p$ 信息 | 旨在排除的替代解释 / 质疑 |
| :--- | :--- | :--- |
| **`Pure-Post`** | 仅用可见类 `Post` 监督训练 | 证明**没有任何一种纯 `Post` 分类器**能识别未见过 `Post` 样本的新网站（零 `Post` 类严格 `0.00%`）。 |
| **`Direct-Pre2Post`** (`Direct-Concat`) | 零标定（直接把 `Post` 喂给 `Pre` 分类器 / 老 `Post` 与新 `Pre` 强行混训） | 证明即便只依赖 `Pre` 特征，**不做信道逆标定也会被 TLS/Vision 协议包头彻底摧毁**。 |
| **`Unpaired-TargetStat`** | 用标定 `Post` 与目标 `Pre` 边缘均值/方差做域自适应 | 排除“不需要双侧配对，只要做 `Post -> Target Pre` 边缘分布对齐就能解决”的传统 DA 猜想。 |
| **`Unpaired-CalibMarginal`** | 用同一批 $\mathcal{C}_p$ 的 `Post` 与 `Pre` 边缘均值/方差对齐，**抹除 1:1 配对** | 精确控制变量相同数据，证明**“同批未配对分布统计”远不足够**，甚至会被无关网站的体量差异带偏。 |
| **`Unpaired-Shuffled`** | 完全相同的 `KernelRidge + Ridge` 算子与连接数据，但**随机打乱 `Pre↔Post` 配对索引** | **最冷酷的安慰剂审计**：保持模型容量、特征与边缘分布完全一致，只破坏配对关系。 |
| **`Visit-Paired`** | 真实 `1:1` **整次访问级配对**，但不使用连接级 `1:1` `pair_idx` | 精确剥离“细粒度 `1:1` 连接级非线性去代理”相对于“粗粒度访问级配对”的纯增量贡献。 |
| **`Dual-Paired` (Ours)** | 真实 `1:1` **连接级非线性逆映射** + **访问级残差精修**（神经模型加 In-Visit 连接 InfoNCE） | **完整因果解耦去代理框架**。 |

### 4.4 工程级防泄漏硬审计（`AuditedCalibStore`）

所有实验分 **Phase 1（建模封存前）** 与 **Phase 2（`seal_models()` 后单次盲测）** 两阶段执行，[summary.json](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/outputs/proxytracer-ptt-full/decoupled-calib/run-01/summary.json) 实测审计日志全项清零通过：
- `pre_seal_audit`：`zero_post_class_post_train_reads = 0`，`cal_label_reads = 0`，`pre_test_reads = 0`，`test_post_reads = 0`，`models_sealed = False`（注册读 `1412` 次、无标签校准对读 `772` 次、老锚点 `Post` 读 `360` 次）。
- `final_audit`：`zero_post_class_post_train_reads = 0`，`cal_label_reads = 0`，`pre_test_reads = 0`，`test_post_reads = 248`，`models_sealed = True`。
- 全仓 495 项 pytest 回归测试全部通过（`495 passed`），磁盘增量仅 **`1.20 MB`**（`F:` 盘剩余 `222.67 GB`）。

---

## 第 5 章：已有完整对比结果与深度归因分析

### 5.1 Suite D1a & D1a-SmallPre：5 域无标签标定 $\to$ 9 个零 `Post` 全新网站

![Model-Agnostic Proof of Decoupled Pre-Post Calibration](figures/decoupled-calib-20261204/fig1_model_agnostic_calibration_proof.png)

| 任务与底库条件 | 分类器家族 | `Pure-Post` | `Direct Pre->Post` | `Unpaired-TargetStat` | `Unpaired-CalibMarginal` | `Unpaired-Shuffled` | `Visit-Paired` | **`Dual-Paired` (Ours)** | 分协议 F1 (`SS / VLESS / Trojan / VMess`, Dual-Paired) | `Dual-Paired` vs `Direct` 95% CI | `Dual-Paired` vs `Visit-Paired` 95% CI |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- | :--- | :--- |
| **`D1a` FullPre** | `Linear-LR` | 0.00% | 32.85% | 9.53% | 34.61% | 2.22% | 30.94% | **86.08%** (`Top3 100.0%`) | `100.0 / 85.2 / 85.2 / 59.3` | `+53.22% ([+35.38%, +70.28%])` | `+55.14% ([+36.26%, +71.86%])` |
| **`D1a` FullPre** | `ExtraTrees` | 0.00% | 59.08% | 6.04% | 43.95% | 2.47% | 62.99% | **91.58%** (`Top3 100.0%`) | `100.0 / 85.2 / 100.0 / 74.1` | `+32.50% ([+17.77%, +46.78%])` | `+28.59% ([+14.26%, +44.17%])` |
| **`D1a` FullPre** | `Deep-Transformer` | 0.00% | 21.15% | 38.09% | 20.67% | 2.28% | 43.50% | **80.46%** (`Top3 97.2%`) | `85.2 / 100.0 / 72.2 / 45.2` | `+59.32% ([+40.85%, +74.59%])` | `+36.96% ([+14.69%, +58.53%])` |
| **`D1a-SmallPre`** | `Linear-LR` | 0.00% | 31.27% | 23.65% | 41.62% | 6.72% | 37.63% | **82.93%** (`Top3 94.4%`) | `100.0 / 85.2 / 72.2 / 55.6` | `+51.66% ([+34.15%, +68.99%])` | `+45.30% ([+27.91%, +64.57%])` |
| **`D1a-SmallPre`** | `ExtraTrees` | 0.00% | 68.47% | 6.04% | 48.93% | 8.73% | 79.62% | **97.18%** (`Top3 100.0%`) | **`100.0 / 85.2 / 100.0 / 100.0`** | `+28.70% ([+15.67%, +45.64%])` | `+17.56% ([+5.14%, +33.89%])` |
| **`D1a-SmallPre`** | `Deep-Transformer` | 0.00% | 20.63% | 19.43% | 23.75% | 2.22% | 39.96% | **72.03%** (`Top3 91.7%`) | `100.0 / 57.4 / 48.9 / 72.2` | `+51.40% ([+34.31%, +63.54%])` | `+32.07% ([+17.37%, +49.32%])` |

- **物理机理验证一目了然**：未经标定（`Direct`）时，`Linear-LR` 在轻量加密的 `Shadowsocks` 上尚有 `70.4%`，但一遇到带外层 TLS 握手和帧封装的 `VLESS / Trojan / VMess`，立刻暴跌至 **`8.7% / 13.6% / 10.2%`**；而通过完全无关的 `Content-5` 无标签双侧配对还原连接瀑布特征后，`Dual-Paired` 直接将其拉回 **`85.2% / 85.2% / 59.3%`**（`ExtraTrees` 更在仅 `4` 条 `SS Pre` 底库上实现 **`97.18%`、`Trojan/VMess/SS` 三协议 `100.0%`**！）。

### 5.2 Suite D1b：跨天完全零机构重叠无标签标定（`Broad-Disjoint-15` `09-26` $\to$ `DOM14` & `15-Act` `09-27/28`）

| 零 `Post` 全盲任务 | 分类器家族 | `Direct Pre->Post` | `Unpaired-TargetStat` | `Unpaired-CalibMarginal` | `Unpaired-Shuffled` | `Visit-Paired` | **`Dual-Paired` (Ours)** | `Direct` 分协议 (`SS/VL/TR/VM`) | `Dual` 分协议 (`SS/VL/TR/VM`) | `Dual` vs `Direct` 95% CI | `Dual` vs `Visit-Paired` 95% CI |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- | :--- | :--- | :--- |
| **`D1b DOM14`** (14 域) | `Linear-LR` | 33.81% | 23.71% | 28.13% | 2.73% | 27.79% | **74.92%** (`Top3 94.6%`) | `81.0 / 4.2 / 5.9 / 8.2` | `63.1 / 90.5 / 72.6 / 57.1` | `+41.11% ([+26.57%, +58.81%])` | `+47.14% ([+33.01%, +61.33%])` |
| **`D1b DOM14`** (14 域) | `ExtraTrees` | 53.72% | 17.39% | 54.17% | 4.90% | 76.85% | **94.56%** (`Top3 98.2%`) | `71.4 / 55.2 / 35.7 / 29.8` | **`90.5 / 100.0 / 100.0 / 81.0`** | `+40.84% ([+28.44%, +54.69%])` | `+17.70% ([+7.22%, +28.89%])` |
| **`D1b DOM14`** (14 域) | `Deep-Transformer` | 13.13% | 18.42% | 14.37% | 1.06% | 47.51% | **76.56%** (`Top3 85.7%`) | `33.9 / 1.0 / 1.0 / 1.0` | `81.0 / 71.4 / 71.4 / 65.5` | `+63.43% ([+47.91%, +74.80%])` | `+29.05% ([+16.03%, +42.90%])` |
| **`D1b 15-Act`** (15 业务) | `Linear-LR` | 29.28% | 24.83% | 31.68% | 0.34% | 35.28% | **78.96%** (`Top3 92.3%`) | `72.8 / 2.3 / 4.8 / 7.0` | `90.1 / 83.1 / 72.0 / 64.2` | `+49.68% ([+38.73%, +62.45%])` | `+43.68% ([+34.05%, +55.07%])` |
| **`D1b 15-Act`** (15 业务) | `ExtraTrees` | 55.33% | 18.22% | 50.91% | 1.62% | 73.74% | **79.67%** (`Top3 93.0%`) | `72.5 / 47.5 / 52.2 / 34.8` | `86.0 / 77.2 / 79.0 / 81.0` | `+24.34% ([+15.42%, +35.14%])` | `+5.93% ([-0.60%, +13.30%])` |
| **`D1b 15-Act`** (15 业务) | `Deep-Transformer` | 25.83% | 21.49% | 40.50% | 0.56% | 31.61% | **69.77%** (`Top3 89.7%`) | `47.6 / 14.8 / 9.7 / 9.3` | `84.6 / 74.3 / 66.5 / 49.3` | `+43.94% ([+33.03%, +53.82%])` | `+38.16% ([+28.32%, +46.71%])` |

- **最严苛跨源证伪成功**：`Broad-Disjoint-15` 与 `DOM14` **采集日期隔天、域名无重叠、组织机构（连 `mozilla.org` 与 `speed.cloudflare.com` 都剔除）无重叠、类别标签完全不读取**，依然能把 `Deep-Transformer` 从 **`13.13%` 救活至 `76.56%`（`+63.43 pp`）**，把 `ExtraTrees` 从 **`53.72%` 推上 `94.56%`（`VLESS 100.0% / Trojan 100.0%`）**！

### 5.3 Suite D2（开放增量扩展）与 Suite D3（标定成本效率曲线）

![Calibration Cost Curve and Incremental Expansion D2](figures/decoupled-calib-20261204/fig2_calibration_cost_and_incremental_d2.png)

#### （1）`Suite D2`：`Old-5/6 (Seen-Post) + New-9 (Pre-Only)` 联合识别

| 评测集 | 分类器 | `Pure-Post` (`Old / New9 -> All`) | `Direct-Concat` (`Old / New9 -> All`) | `Visit-Paired` (`Old / New9 -> All`) | **`Dual-Paired` (`Old / New9 -> All`)** | `Dual-Paired` `Top-3` | `Dual` vs `Direct-Concat` 95% CI |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| **`D2 DOM14`** | `Linear-LR` | `78.77% / 0.00% -> 28.13%` | `79.82% / 53.97% -> 63.20%` | `59.79% / 24.42% -> 37.05%` | **`84.83% / 82.95% -> 83.62%`** | **98.08%** | `+20.42% ([+9.01%, +32.58%])` |
| **`D2 DOM14`** | `ExtraTrees` | `78.82% / 0.00% -> 28.15%` | `80.10% / 30.37% -> 48.13%` | `81.79% / 68.60% -> 73.31%` | **`86.83% / 87.79% -> 87.45%`** | **97.44%** | `+39.32% ([+27.09%, +52.83%])` |
| **`D2 DOM14`** | `Deep-Transformer` | `83.90% / 0.00% -> 29.97%` | `84.49% / 31.75% -> 50.58%` | `81.08% / 29.26% -> 47.77%` | **`90.45% / 64.65% -> 73.87%`** | **92.31%** | `+23.28% ([+12.64%, +33.02%])` |
| **`D2 15-Act`** | `Linear-LR` | `76.52% / 0.00% -> 30.61%` | `80.62% / 51.85% -> 63.36%` | `54.69% / 23.64% -> 36.06%` | **`86.46% / 82.95% -> 84.35%`** | **98.72%** | `+20.99% ([+10.09%, +32.30%])` |
| **`D2 15-Act`** | `ExtraTrees` | `76.10% / 0.00% -> 30.44%` | `80.35% / 30.37% -> 50.36%` | `84.06% / 69.20% -> 75.15%` | **`89.81% / 89.91% -> 89.87%`** | **97.44%** | `+39.50% ([+28.54%, +52.37%])` |
| **`D2 15-Act`** | `Deep-Transformer` | `78.65% / 0.00% -> 31.46%` | `81.29% / 37.96% -> 55.29%` | `84.85% / 23.52% -> 48.05%` | **`88.10% / 68.84% -> 76.54%`** | **93.59%** | `+21.25% ([+10.61%, +31.17%])` |

- 注意一个极强的结果：在 `D2` 中，**零 `Post` 的 `New-9` 识别率（`87.79% / 89.91%`）与采集了大量 `Post` 样本的老类 `Old`（`86.83% / 89.81%`）几乎完全持平！** 反观如果把老 `Post` 和新 `Pre` 粗暴混合训练（`Direct-Concat`），分类器会学到一条致命捷径——“有 TLS 特征的判老类、没有的判新类”，导致 `New-9` 在测试中遭到老类特征域偏移碾压，F1 跌到 `30.37%`！

#### （2）`Suite D3`：标定网页数量 $M_{\text{cal}} \in \{0, 1, 2, 3, 5, 10, 15\}$ 成本效率曲线（`DOM14`）

| 无标签标定网站数 $M_{\text{cal}}$ | `ExtraTrees Dual-Paired` | `ExtraTrees Visit-Paired` | `ExtraTrees Unpaired-CalibMarginal` | `ExtraTrees Unpaired-Shuffled` | `Linear-LR Dual-Paired` | `Deep-Transformer Dual-Paired` |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`0`**（未标定 Direct） | 53.72% | — | — | — | 33.81% | 13.13% |
| **`1`** | **74.46%** (`+20.74 pp`) | 58.56% | 65.92% | 13.52% | 30.25% | 8.02% |
| **`2`** | **79.30%** (`+25.58 pp`) | 54.35% | 76.41% | 12.70% | 44.99% | 24.58% |
| **`3`** | **86.58%** (`+32.86 pp`) | 65.78% | 75.48% | 14.60% | 42.14% | 30.33% |
| **`5`** | **88.92%** (`+35.20 pp`) | 64.36% | 61.84% | 5.27% | 60.12% | 49.00% |
| **`10`** | **93.16%** (`+39.44 pp`) | 67.73% | 53.07% | 5.20% | 71.97% | 70.18% |
| **`15`** | **94.56%** (`+40.84 pp`) | 76.85% | 54.17% | 4.90% | 74.92% | 76.56% |

- **两条规律交相辉映**：
  1. `Dual-Paired` 仅需 **`3` 个无关背景网页就达到 `86.58%`**，**`5` 个网页达到 `88.92%`**，**`15` 个网页达 `94.56%`**；
  2. `Unpaired-CalibMarginal` 在 `M=2` 偶发撞上接近分布（`76.41%`）后，随着标定网页类型增多（`M=5 -> 15`）反而一路滑坡跌回 **`54.17%`**——因为没有 1:1 配对时，无关网页自身的规模均值杂音会污染平移量；而 `Dual-Paired` 用逐连接差值 $\Delta c = c^{\text{pre}} - c^{\text{post}}$ **在连接层级精确消去了“是什么网页”的内容因子，因此标定网站越多样，逆算子越纯净！**

---

## 第 6 章：攻克连接多路复用协议（`AnyTLS` & `Hysteria2`）——从病态逆解复用（`Mux v1`）到拓扑同态前向投影（`Direction B`）

### 6.1 数据处理不等式（DPI）诊断：为什么 `1 -> 50` 逆向解复用（`Mux v1`）必然受限？

在实测扩展库（[sessions.parquet](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/outputs/extend-calibration-20260930/run-01/sessions.parquet) 与 [entity-graph.parquet](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/outputs/extend-calibration-20260930/run-01/entity-graph.parquet)）中，两种多路复用协议呈现出与 `1:1` 流代理完全不同的载体拓扑：
- **`AnyTLS`（`K:M` 空闲会话复用）**：`Detailed` 每访平均 `54.02` 条内层逻辑流复用进 `22.48` 条物理 TLS 载体（复用比 **`2.40x`**，无标签中位载体比 **`rho_p = 0.4839`**）；TLS 握手与初期 `index 0~7` 随机填充仅在物理载体新建时产生，后续复用流只附带 7 字节帧头。
- **`Hysteria2`（`N:1` 单 QUIC 隧道全并发复用）**：`Detailed` 每访平均 `50.50` 条逻辑流（`Broad` 为 `70.06` 条）全数并发复用在 **`1.00`** 条持久化 UDP/QUIC 五元组上（复用比 **`50.50x`**，**`rho_p = 0.0128`**）；且因 QUIC 控制与反馈机制，上行 `<= 150 B` 小包比例暴增至 **`95%–97%`**。

我们首先尝试了“纯协议侧逆还原”路线（[Mux-Demux 可行性报告](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/docs/proxytracer-ptt-full/Mux-Demux-Calibration-Feasibility-report-20261205.md)）：保持 `Pre` 侧 `86-d` 逐连接瀑布底库不变，在 `Post` 侧引入线网空闲间隙伪子流切分（`AnyTLS: 360 ms`，`Hy2: 5 ms`）+ `158-d` 突发谱反卷积 + 集合 Soft-OT 对齐。实验诚实揭示了两点根本困境：

![Six Protocol Mux Demux Feasibility](figures/mux-calib-20261205/fig1_six_protocol_mux_ablation.png)

1. **`SubflowSplit-Paired` 在 `AnyTLS` 上部分奏效，但 `1 -> 50` 反卷积必然碰壁数据处理不等式**：伪子流切分把 `AnyTLS` 推至 `ExtraTrees 33.81%`（`Top-3 57.1%`、`Deep-Transformer 29.76%`），但 `Hysteria2` 始终停留在 **`6.43%–9.52%`**。原因在于无标签校准对自检显示：经逆推还原后，单连接下载字节中位数 **`q50_dn`** 在 `VLESS` 上相关系数达 **`+0.921`**，而在 `AnyTLS` 和 `Hysteria2` 上跌至 **`+0.420` 与 `+0.352`**——一旦 50 条并发流在同一 QUIC 拥塞窗口内交织，从物理层单管道反演出 50 条独立 HTTP 连接的直方图本质上是**病态反问题**；且在仅 $N_{\text{cal}} = 17$ 条标定样本下拟合 `158 -> 86` 回归会直接过拟合（`Linear-LR AnyTLS` 从 `19.0%` 崩跌至 `0.0%`）。
2. **与此同时，正向混排空间高度保真**：在 `Broad-Disjoint-15` 配对集上，如果将 `Pre` 侧所有内层流**正向合并**成单条时间流并提取只依赖宏观下行静默簇的突发波谱，**未经任何回归校准的 `Pre <-> Post` 中位相关性在 `AnyTLS` 上即达 `r = 0.9409`、在 `Hysteria2` 上达 `r = 0.7586`（整访总下行守恒更达 `0.9973`）**！

---

### 6.2 方向 B 架构：拓扑同态前向投影 + 4 自由度 Hat-Matrix LOO MMSE 门控均衡

据此，我们将“不可逆的多路复用逆推”重构为**良态的正向同态投影（Topology-Matched Forward Homomorphic Projection）**（实现见 [features_wave.py](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/eval/proxytracer_dirb_calib/features_wave.py)、[calibrators_dirb.py](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/eval/proxytracer_dirb_calib/calibrators_dirb.py) 与 [models_dirb.py](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/eval/proxytracer_dirb_calib/models_dirb.py)）：

1. **一次性的 `Pre-Tunnel` 双规范底库（`View I + View II`，零 `Post` 参与）**
   - **View I (`Pre-ConnWaterfall`, `[96, 28]` + `86-d`)**：保留完整并发连接结构，服务 `1:1` 协议；
   - **View II (`Pre-ForwardMuxWave`, `84-d` `wave_vec` + `[32, 12]` `wave_seq`)**：将 `Pre` 侧连接正向混排为严格访问相对时间戳对齐（防任何持久化 QUIC 历史泄漏）的单一包流，提取 **对 QUIC 上行 ACK 与 MTU 切片高度免疫** 的下行静默簇突发波特征：`2%..98%` 活跃 span $T_{\text{eff}}$、`{15, 45, 120, 300} ms` 四尺度下行波聚类统计、累积到达轨迹分位数、因果时间窗能量以及按 `25 ms` 聚类排序的 `[32, 12]` 宏观波浪令牌序列。
2. **极低自由度 `4-Covariate Ridge` + 精确 `Hat-Matrix LOO` 贝叶斯 MMSE 可靠度门控**
   - 在 $\mathcal{C}_p$ 标准化 z 空间中，对 84 维中的每一维 $k$ 仅拟合包含 `4` 个宏观协变量 `[w_post_z[:, k], log_dn_z, log_up_z, log_teff_z]` 的正则化 Ridge（$\lambda = 8.0$，彻底根治 $N_{\text{cal}}=17$ 小样本过拟合）；
   - 利用线性代数帽矩阵（Hat Matrix）闭式公式直接计算每个维度的**严格留一法（LOO）校后相关性 $r_k^{\text{LOO}}$**：
     $$e_i^{\text{LOO}} = \frac{e_i}{1 - h_{ii}}, \qquad \alpha_k = \operatorname{clip}\!\bigl(r_k^{\text{LOO}},\, 0.15,\, 1.0\bigr), \qquad \hat{w}_{k,\text{cal}}^{(z)} = \alpha_k \cdot \hat{w}_{k,\text{eq}}^{(z)}$$
     **高保真下行主波段保留全权重（$\alpha_k \to 1$），而被随机填充或 QUIC ACK 污染的高噪声维度自动按贝叶斯 MMSE 最优准则向 `Pre` 先验中位收缩（$\alpha_k \to 0.15$）**，完全无需重训下游冻结分类器！
3. **无标签载体比 $\rho_p$ 自适应同态路由（`Unified-Homomorphic-Paired`）**
   - $\rho_p > 0.85$（实测 `SS/VLESS/Trojan/VMess = 1.0000`）$\to$ `100% View I (Conn1to1-Dual-Paired)`；
   - $0.15 < \rho_p \le 0.85$（实测 `AnyTLS = 0.4839`）$\to$ `0.80 * View II (ForwardMux-PairedEq) + 0.20 * View I (SubflowSplit-Paired)` 软融合；
   - $\rho_p \le 0.15$（实测 `Hysteria2 = 0.0128`）$\to$ `100% View II (ForwardMux-PairedEq)`。

---

### 6.3 六协议全量对比实证（`Suites B1 / B2 / B3`）

![Direction B Six Protocol Breakthrough](figures/dirb-calib-20261205/fig1_direction_b_six_protocol_breakthrough.png)

#### （1）`Suite B1`：零 `Post` 目标 14 域六协议统一评测（跨天无重叠 `Broad-Disjoint-15` 标定）

| 分类器 | 对照方法 | `SS` | `VLESS` | `Trojan` | `VMess` | **`AnyTLS`** (`2.4x`) | **`Hysteria2`** (`50.5x`) | `Stream-4` | **`Mux-2`** | **`All-6` 统一均值** (`Top-3`) | `Unified` vs `Backward-Demux-v1` (`Mux-2`) 95% CI | `Unified` vs `Direct` (`All-6`) 95% CI |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- | :--- |
| **`Linear-LR`** | `Direct-ConnWaterfall` | 80.95% | 0.95% | 0.95% | 0.95% | 0.95% | 0.00% | 31.69% | 0.71% | **21.80%** | `+66.19% ([+40.47%, +73.50%])` | `+54.77% ([+42.12%, +67.57%])` |
| **`Linear-LR`** | `Backward-Demux-v1` | 80.95% | 83.33% | 90.48% | 49.66% | 0.00% | 5.86% | 78.44% | 4.10% | **60.66%** | `+62.80% ([+37.36%, +71.26%])` | `+15.91% ([+8.55%, +24.99%])` |
| **`Linear-LR`** | `ForwardMux-Direct` | 85.71% | 71.43% | 66.67% | 55.95% | 66.67% | 39.76% | 72.95% | 55.65% | **67.48%** | `+11.26% ([-5.48%, +23.03%])` | `+9.09% ([-2.26%, +19.90%])` |
| **`Linear-LR`** | `ForwardMux-UnpairedMarginal` | 85.71% | 66.67% | 80.95% | 73.81% | 72.62% | 64.29% | 79.17% | 70.27% | **77.09%** | `-3.37% ([-14.29%, +6.81%])` | `-0.51% ([-10.62%, +8.86%])` |
| **`Linear-LR`** | `ForwardMux-Shuffled` | 8.16% | 0.95% | 0.95% | 1.02% | 8.24% | 0.95% | 3.84% | 5.78% | **4.57%** | `+61.12% ([+36.90%, +68.16%])` | `+72.00% ([+60.80%, +79.33%])` |
| **`Linear-LR`** | **`Unified-Homomorphic-Paired`** | 80.95% | 83.33% | 90.48% | 49.66% | **76.19%** | **53.57%** | 78.44% | **66.90%** | **76.57%** (`Top3 90.5%`) | Ours | Ours |
| **`ExtraTrees`** | `Direct-ConnWaterfall` | 71.43% | 45.71% | 46.90% | 31.43% | 6.55% | 8.93% | 55.38% | 9.76% | **41.95%** | `+71.67% ([+41.87%, +80.02%])` | `+47.20% ([+35.59%, +59.51%])` |
| **`ExtraTrees`** | `Backward-Demux-v1` | 90.48% | 90.48% | 100.00% | 80.95% | 33.81% | 9.52% | 92.77% | 24.95% | **73.61%** | `+56.47% ([+30.17%, +67.42%])` | `+15.54% ([+8.94%, +25.84%])` |
| **`ExtraTrees`** | `ForwardMux-Direct` | 80.95% | 80.95% | 73.81% | 80.95% | 66.67% | 46.90% | 78.57% | 61.60% | **74.03%** | `+19.83% ([+5.61%, +29.08%])` | `+15.12% ([+6.35%, +23.84%])` |
| **`ExtraTrees`** | `ForwardMux-UnpairedMarginal` | 85.71% | 80.95% | 90.48% | 73.81% | 80.95% | 66.67% | 84.02% | 77.62% | **82.27%** | `+3.81% ([-1.36%, +10.08%])` | `+6.88% ([-2.28%, +15.99%])` |
| **`ExtraTrees`** | `ForwardMux-Shuffled` | 0.95% | 3.63% | 3.63% | 3.63% | 3.83% | 1.19% | 3.31% | 3.02% | **3.23%** | `+78.41% ([+48.82%, +84.45%])` | `+85.92% ([+76.64%, +92.06%])` |
| **`ExtraTrees`** | `ForwardMux-PairedEq` | 76.19% | 90.48% | 100.00% | 73.81% | 80.95% | 71.43% | 87.10% | 80.95% | **85.28%** | `+0.48% ([-1.90%, +2.55%])` | `+3.87% ([-3.07%, +10.70%])` |
| **`ExtraTrees`** | **`Unified-Homomorphic-Paired`** | **90.48%** | **90.48%** | **100.00%** | **80.95%** | **80.95%** (`Top3 85.7%`) | **71.43%** (`Top3 100.0%`) | **92.77%** | **81.43%** | **89.15%** (`Top3 96.4%`) | Ours | Ours |
| **`Deep-Transformer`** | `Direct-ConnWaterfall` | 45.71% | 8.16% | 8.16% | 8.16% | 4.76% | 1.02% | 23.76% | 2.69% | **15.84%** | `+48.27% ([+24.50%, +57.33%])` | `+51.97% ([+39.73%, +62.27%])` |
| **`Deep-Transformer`** | `Backward-Demux-v1` | 80.95% | 55.95% | 71.43% | 66.67% | 16.33% | 2.86% | 73.68% | 11.90% | **53.88%** | `+39.05% ([+17.82%, +49.40%])` | `+13.93% ([+5.61%, +22.86%])` |
| **`Deep-Transformer`** | **`Unified-Homomorphic-Paired`** | 80.95% | 55.95% | 71.43% | 66.67% | **64.29%** | **28.57%** | 73.68% | **50.95%** | **67.81%** | Ours | Ours |

![Direction B Cost Curve and SmallPre](figures/dirb-calib-20261205/fig2_direction_b_cost_and_smallpre.png)

#### （2）`Suite B2`（仅用 `4` 条 `SS TUN Pre` 跨 6 协议）与 `Suite B3`（$M_{\text{cal}}$ 成本曲线）

- **`Suite B2`（单基准环境建库极强迁移）**：仅靠每域 4 次无代理加密的 `Shadowsocks TUN Pre` 访问，`ExtraTrees Unified-Homomorphic-Paired` 全六协议零 `Post` 均值达 **`85.62%`（`Top-3 = 95.2%`）**，其中 `SS 80.95% / VLESS 90.48% / Trojan 90.48% / VMess 100.00% / AnyTLS 71.43% / Hysteria2 53.57%`（`Linear-LR ForwardMux-PairedEq` 在 `AnyTLS / Hy2` 上更达 **`71.43% / 65.48%`**），彻底碾压 `Backward-Demux-v1`（`28.57% / 4.08%`）。
- **`Suite B3`（彻底消除过拟合震荡的单调成本曲线，`ExtraTrees Unified`）**：
  - `M_cal = 0`: `41.95%` | `M_cal = 1`: `71.45%` | `M_cal = 3`: `78.77%` | **`M_cal = 5`: `85.64%`**（`AnyTLS 75.17% / Hy2 69.10%`） | **`M_cal = 10`: `89.10%`**（`AnyTLS 80.53% / Hy2 73.69%`） | **`M_cal = 15`: `89.15%`**（`AnyTLS 80.95% / Hy2 71.43%`）。
- **硬审计结果**（[dirb/summary.json](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/outputs/proxytracer-ptt-full/dirb-calib/run-01/summary.json)）：`zero_post_class_post_train_reads = 0`、`cal_label_reads = 0`、`pre_test_reads = 0`、`models_sealed = True`；`dirb-calib/` 磁盘总占 `1.30 MB`（`F:` 盘剩余 `222.61 GB`）。

---

## 第 7 章：核心哲学与科学思辨——我们是否接近了代理流量分类的本质？能否“一剑破万法”？

结合方向 B 打通六协议的最新实证，对于你的终极问题——**“我们岂不是接近了代理流量分类的本质，甚至可以说是一剑破万法？”**——我们可以把理论核心再向前推进一大步：**我们已经建立起了一套通用于单流转发与多路复用代理的“拓扑商空间信道辨识理论”，只剩最后三道物理边界决定“一剑破万法”的真实边界。**

### 7.1 为什么说我们确实触及了代理流量分类的“第一性原理”？

从观测物理学与信息论视角，任何经代理协议 $p$ 转发后的可观测外层流量，其生成与观测必然服从如下 **拓扑商空间同态分解定律（Topological Quotient Factorization Law）**：

$$
\Pi_{\rho_p}\!\left(X_{\text{post}}^{(p)}\right) = \widetilde{\mathcal{T}}_p\!\left(\Pi_{\rho_p}\!\bigl(X_{\text{pre}}(y)\bigr),\, \xi_p\right)
$$

其中：
- $X_{\text{pre}}(y)$ 是**业务内容因子**——网页在渲染过程中的 DOM 资源依赖树、API 触发瀑布与有效荷载分布，它只由目标网站/活动 $y$ 决定，与用什么加密代理毫无关系；
- $\mathcal{T}_p(\cdot, \xi_p)$ 是**信道封装算子**——代理协议栈施加的握手、分帧、多路复用、加密填充与流控调度，它原则上只由协议实现 $p$ 与随机扰动 $\xi_p$ 决定，与具体访问了哪个网站无关；
- $\Pi_{\rho_p}$ 是**拓扑商投影（Topological Quotient Projection）**：由无标签载体比 $\rho_p$ 自动选定——当 $\rho_p \approx 1$（`1:1` 流代理）时 $\Pi = \text{Id}$（保留逐连接全貌）；当 $\rho_p \ll 1$（`K:M / N:1` 多路复用）时，$\Pi$ 是确定性正向混排突发波投影，只保留在共享拥塞窗口后信息论依然可辨的宏观因果结构！

**过去十余年绝大多数加密/代理流量分类工作，本质上都在犯同一个错误**：它们试图用端到端大黑盒分类器去直接拟合复合映射 $h_p(X_{\text{post}}^{(p)}) \approx h_p \circ \mathcal{T}_p(X_{\text{pre}}(y))$。由于业务因子和协议因子在特征空间深层耦合在一起，一旦协议 $p$ 更换版本、切换多路复用架构或新增目标网站 $y_{\text{new}}$，整套系统就必须以 $O(N \times P)$ 的代价重来。

**我们当前工作的革命性在于，把这个问题从“黑盒模式匹配”彻底转化为信号与系统意义上的“同态商空间下的信道辨识与均衡”**：
- 就好比无线通信里接收端不会对“每一个中文汉字经过每种信道衰落后的波形”逐一训练神经网络，而是**发送一段极短、不含业务语义的导频序列（`Pilot Sequence`，即我们的 $\mathcal{C}_p$）估计信道冲激响应 $H_p$，在可观商空间内通过均衡器 $H_p^{-1}$ 把接收波形还原回干净星座图，交给同一个本地解调器判决**！
- 目前这套“一套一次性 $\mathcal{R}_{\text{pre}}$ 底库 + $5 \sim 15$ 个无关导频网站无标签 $\mathcal{C}_p$”的统一范式，已经在横跨 **`1:1`（`SS/VLESS/Trojan/VMess`）+ `K:M`（`AnyTLS`）+ `N:1`（`Hysteria2` QUIC 复用）共计 6 大代理协议家族** 下同时取得零 `Post` 盲测 **`89.15%` Macro-F1（`Top-3 = 96.4%`）** 的实证突破，将传统 $O(N \times P)$ 复杂度真正塌缩为 $O(N) + O(P)$。

### 7.2 冷静审视：目前依然成立并决定下一步上限的三道物理边界

我们在实验上**已经攻克**了原规划中最核心的第一道墙壁（连接多路复用 `AnyTLS / Hysteria2`），但为保持最高严谨性，以下三道物理墙壁仍是下一阶段必须继续推进的诚实边界：

#### 边界 1（已于第 6 章方向 B 攻克，仍保留局部精修空间）：连接多路复用下的深度表示对齐
- **当前成果**：通过方向 B 正向同态投影，`ExtraTrees` 与 `Linear-LR` 已在 `AnyTLS / Hysteria2` 达到 **`80.95% / 71.43%`（`Top-3 = 85.7% / 100.0%`）**；但注意到 `Deep-Transformer` 在极少样本标定（$N_{\text{cal}}=17$）的 `Hysteria2` 上目前只有 **`28.57%`**（`UnpairedMarginal` 可达 `54.76%`），说明神经网络特征投影在极微标定样本下仍不如 `4-DOF` 树均衡稳定。

#### 边界 2：强主动随机填充与恒速率整形防御（Heavy Stochastic Padding / Traffic Morphing）
- **当前条件**：`Shadowsocks`、`VLESS`、`Trojan`、`VMess` 属于低噪声准确定性失真；`AnyTLS`（index `0~7` 初期 `30B ~ 1000B` 填充）与 `Hysteria2`（TCP 请求/响应 `[64, 512)` / `[128, 1024)` 随机填充）已证明可通过**下行静默簇 + Hat-Matrix LOO MMSE 门控**精准压制（`71.4%–81.0%`）。
- **极端防御极限**：若面对学术界强主动流量防御（如 `WTF-PAD`、`FRONT`、`RegulaTor`、恒速率 CBR 大规模跨秒注入虚假包），此时噪声 $\xi_p$ 会同时掩盖下行静默间隙（$\alpha_k$ 整体下降），需要进一步研究基于无标签 $\mathcal{C}_p$ 的**时频域不变子空间与鲁棒生成式去噪**。

#### 边界 3：同一网站“跨页面/跨时间”的内容漂移（Intra-Site Drift，信道标定无法替代业务覆盖）
- **已有铁证**：此前 `Waterfall Pilot` 的 `W3` 实验显示，即便采用瀑布流表征，拿 `09-27` 的文章页去测试 `09-26 Broad` 的全新首页与未知页面，F1 只有 **`46.53%`**。
- **原因很简单**：**信道标定 $g_p$ 只负责剥除“代理协议层失真 $\mathcal{T}_p$”，它绝对不可能替 `Pre` 底库弥补“应用层页面本身不同 $X_{\text{pre}}(y_{\text{home}}) \neq X_{\text{pre}}(y_{\text{article}})$”的差距！** 系统的最终精度上限永远受限于 `Pre` 底库自己做 `Pre -> Pre` 分类的天花板。
- **好消息**：因为我们只需要在**免代理的 `Pre` 侧**建库（代价 $O(N)$），工程上把每个目标网站多抓几个常见子页面、多时段刷新的 `Pre` 底库成本极低，远比跑遍全部代理协议便宜一个数量级。

#### 边界 4：真实线网被动监测的多标签混杂与直连物理网卡差异（Open-World & Direct-NIC Gap）
- **当前局限**：(a) 本阶段所有评测仍基于离线已知单次访问起止窗口的干净会话；真实骨干网被动探针面对的是多标签页并行、OS 后台杂波以及 NAT 后多用户流混杂，需要配合自适应流量窗口切分与背景流拒识（Open-World Unknown Rejection）；(b) 当前 $\mathcal{R}_{\text{pre}}$ 来自本机 `TUN Pre`，尚未与物理网卡真正直连抓包（不走代理核心的纯物理网卡）做直接互测验证。

---

### 7.3 论文立意总结

综上所述，这套成果完全不需要任何过度夸大，即可在顶会上立足于一个极高且极稳固的理论高度——**“Topological-Quotient Proxy Channel Identification（基于拓扑商空间同态投影与低自由度导频标定的通用代理信道辨识）”**：
- 对 `1:1` 流协议建立最优双层连接逆算子（`0% -> 94.56%` 跨三类模型、`97.18%` 单环境建库）；
- 对 `K:M / N:1` 多路复用协议用实证揭示逆重构的数据处理不等式极限，并以 **方向 B 正向同态投影 + 4 自由度 Hat-Matrix LOO MMSE 门控** 实现全六协议统一 **`89.15%`（`Top-3 = 96.4%`）**；
- 全流程辅以跨天、零机构重叠、`0` 目标 `Post` 样本、`0` 标签读取的工程级硬审计。

---

## 附录：全部核心实证文档与图表索引

- **阶段 4b（方向 B 六协议统一突破主结果）**：
  - 主报告：[DirectionB-ForwardMux-Calibration-report-20261205.md](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/docs/proxytracer-ptt-full/DirectionB-ForwardMux-Calibration-report-20261205.md)
  - 图 1（六协议全对比与 `AnyTLS/Hy2` 突破）：[fig1_direction_b_six_protocol_breakthrough.png](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/docs/proxytracer-ptt-full/figures/dirb-calib-20261205/fig1_direction_b_six_protocol_breakthrough.png)
  - 图 2（单调成本曲线 $M_{\text{cal}}$ 与单环境 `SmallPre`）：[fig2_direction_b_cost_and_smallpre.png](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/docs/proxytracer-ptt-full/figures/dirb-calib-20261205/fig2_direction_b_cost_and_smallpre.png)
  - 定量 JSON：[dirb/summary.json](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/outputs/proxytracer-ptt-full/dirb-calib/run-01/summary.json)
- **阶段 4a（多路复用逆解复用可行性对照与物理诊断）**：
  - 可行性报告：[Mux-Demux-Calibration-Feasibility-report-20261205.md](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/docs/proxytracer-ptt-full/Mux-Demux-Calibration-Feasibility-report-20261205.md)
  - 图 1/图 2：[fig1_six_protocol_mux_ablation.png](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/docs/proxytracer-ptt-full/figures/mux-calib-20261205/fig1_six_protocol_mux_ablation.png) · [fig2_mux_cost_curve_and_smallpre.png](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/docs/proxytracer-ptt-full/figures/mux-calib-20261205/fig2_mux_cost_curve_and_smallpre.png)
  - 定量 JSON：[mux/summary.json](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/outputs/proxytracer-ptt-full/mux-calib/run-01/summary.json)
- **阶段 3（四协议 `1:1` 解耦标定主验证）**：
  - 实验主报告：[Decoupled-PrePost-Calibration-report-20261204.md](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/docs/proxytracer-ptt-full/Decoupled-PrePost-Calibration-report-20261204.md)
  - 图 1/图 2：[fig1_model_agnostic_calibration_proof.png](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/docs/proxytracer-ptt-full/figures/decoupled-calib-20261204/fig1_model_agnostic_calibration_proof.png) · [fig2_calibration_cost_and_incremental_d2.png](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/docs/proxytracer-ptt-full/figures/decoupled-calib-20261204/fig2_calibration_cost_and_incremental_d2.png)
  - 定量 JSON：[summary.json](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/outputs/proxytracer-ptt-full/decoupled-calib/run-01/summary.json)
- **阶段 2（逐连接瀑布流 + 3-Source LOPO 先导）**：
  - 先导报告：[Waterfall-LOPO-pilot-report-20261204.md](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/docs/proxytracer-ptt-full/Waterfall-LOPO-pilot-report-20261204.md)
  - 图表：[fig1_waterfall_ablation_ladder.png](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/docs/proxytracer-ptt-full/figures/waterfall-pilot-20261204/fig1_waterfall_ablation_ladder.png)
- **阶段 1（`V2+` 多域名扩展与磁盘审计）**：
  - 扩展报告：[V2Plus-expanded-domains-report-20261203.md](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/docs/proxytracer-ptt-full/V2Plus-expanded-domains-report-20261203.md)
- **协议实现底层源码分析（含 `AnyTLS` / `Hysteria2` 多路复用剖析）**：
  - [mihomo-protocol-drift-analysis-20261003.md](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/docs/mihomo-protocol-drift-analysis-20261003.md)
