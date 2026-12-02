# 外部基础模型：PTT-Lite

更新日期：2026-11-12。

后续方向已确定：先使用PTT-Full的128维完整安全字段骨架作为ProxyTracer基础，暂不进行Lite压缩。结构核对见[Full分析](../docs/proxytracer-ptt-full/architecture-and-integration-analysis-20261112.md)，待实施步骤见[Full融合计划](../plan/ProxyTracer-PTT-Full-foundation-and-paired-learning-plan-20261112.md)。下文CUDA数值仍仅属于已经完成的20维合成兼容性检查，不是Full128实验。

## 1. 本地源码与版本

| 项目 | 当前值 |
|---|---|
| 上游仓库 | https://github.com/RakuLomis/traffic_encoder.git |
| 本地目录 | `models/traffic_encoder/` |
| 当前分支 | `PTT-Lite` |
| 固定提交 | `b4f90230f38dddf05992f419eccf68dccdb40ddc` |
| 提交说明 | `chore: archive historical experiments and document PTT mainline` |
| 提交时间 | 2026-11-12 12:13:07 +08:00 |
| 克隆方式 | 单分支、深度 1、blob 按需下载；最终已关闭稀疏检出 |
| 工作树核验 | 523 个受版本管理文件全部存在；上游工作树无修改 |

这是保留独立 Git 历史的上游检出，尚未注册为父项目的 submodule，也未向父仓库提交 gitlink。`models/.gitignore` 排除独立检出及失败下载留档；父项目保存本说明和兼容性检查脚本，避免把上游源码和历史图件重复纳入版本管理。失败下载保存在本机 `models/.clone-attempts/`。

获取同一版本可使用：

```powershell
git clone --depth 1 --single-branch --branch PTT-Lite https://github.com/RakuLomis/traffic_encoder.git models/traffic_encoder
git -C models/traffic_encoder rev-parse HEAD
```

本次没有修改上游模型、当前 ProxyTracer 数据、旧模型或旧实验结果，也没有安装或升级环境依赖。

## 2. 分支中实际提供的模型

该分支的当前训练主线为：

```text
Sparse PTT-Full
  → NGI 指导的 PTG-d 字段/图压缩
  → Sparse PTT-Distilled
  → 通道投影初始化与宽度压缩
  → Sparse PTT-Lite
```

活跃实现是 [`SparseHierarchicalMoE`](traffic_encoder/models/SparseProtocolTreeGAttention.py)，继承 [`HierarchicalMoE`](traffic_encoder/models/ProtocolTreeGAttention_le.py)。Full、Distilled 和 Lite 共用模型骨架，通过协议图和隐藏宽度区分。上游推荐的 Lite-Balanced 为 `K=10, hidden_dim=20`；Full 为 128 维、Distilled 为 32 维。配置来源见 [上游模型说明](traffic_encoder/docs/main_model_description.md)。

基本计算路径是：

```text
每包 IP/TCP/TLS 字段及存在性
  → 类型化字段嵌入
  → 协议树字段对齐、抽象节点 token、字段门
  → 各协议专家的两层 GAT 和图池化
  → presence mask 与按存在性跳过专家
  → 动态专家门控融合
  → 包级表征和分类 logits
  → 上游训练代码按包汇聚得到 flow logits
```

典型专家为 `ip / tcp_core / tcp_options / tls_record / tls_handshake`。这不是直接消费包长/IAT序列的 Transformer；原结构也不自动编码完整包序列的时间顺序。

需要区分两种后续使用方式：

1. **迁移 Lite 骨架、从零训练**：复用字段图、专家、GAT和门控实现，在本项目合法训练侧拟合。无需预先拥有历史教师权重，但不等于复现原压缩训练。
2. **复现 Full→Distilled→Lite 压缩链**：还需本项目训练侧 Full/Distilled 权重、训练侧 NGI 字段图、投影初始化及相应训练过程。不能把上游其他数据集的选字段与分数直接当作本任务结果。

当前先选择Full作为基础，不先启动上述两条Lite路线。已完成的计算仅为源码引入和合成兼容性核验，尚未得到新的真实分类性能。

## 3. 与当前任务的数据差距

当前 W 缓存只有 `timestamp_ns / raw_packet_ordinal / direction / payload_bytes / entity_id`，见 [`post_data.py`](../eval/proxytracer_stage1/post_data.py)。它可支持包长、方向、IAT与相对时间序列，但不足以直接还原 PTT 所需的逐包字段图。STAT178 或 Z167 也不能任意填入协议字段槽后称为原模型复现。

下一步需要从**已有 PCAP**补提独立定义的可见 IP/TCP/TLS 字段，无需新增采集。输入合同至少应包含：

- 明确的物理字段白名单、数值含义及训练侧词表；
- 字段存在性与专家存在性，区分缺失和物理零；
- 包到连接、连接到父访问的来源映射；
- 仅用于组织和划分的标签、访问键及连接键；
- 本项目定义的客户端相对方向和时间。若把它们加入模型，应明确登记为适配。

字段口径沿用本项目约定：不消费 Wireshark 内置统计或分析特征，原始字段值可以使用，所需派生量独立计算。上游默认发布提取器是 `tshark_fields`，不能直接执行其默认整套字段配置。原生提取器也需要语义核验，例如上游 `native_engine.py` 将 `tcp.seq/ack`直接设为原始序号、窗口直接设为原始窗口，同名列不代表与其他提取后端完全等价。

上游 U1 已关闭 IP/MAC/port 并删除 SNI 值，但原字段总配置仍包含这些信息，部分 Dataset 构造参数默认开启地址/端口。因此接入必须显式排除 IP、MAC、端口、SNI/domain、URL、访问/capture ID、文件路径及绝对时间。原始 seq/ack、IP ID、校验和及原始 TCP 时间戳等强连接或环境指示也不能自动进入主模型。组织键不进入前向输入。

当前研究的分类对象是**父访问**。同一父访问的包、连接、截取片段、pre/post必须整体进入相同集合。PTT 原训练的 flow 输出需要新增明确的访问级汇聚；W 的 `union:*` 实体不能直接认作唯一物理 flow。

上游 `first_n` / 每 flow 32 包等历史设置不自动继承。应独立登记观测范围，防止同时更换模型和输入采样后混淆结论。

## 4. Pytorch312 与 CUDA 合成核验

执行脚本：[`probes/ptt_lite_cuda_smoke.py`](probes/ptt_lite_cuda_smoke.py)。

```powershell
conda run -n Pytorch312 python models/probes/ptt_lite_cuda_smoke.py
```

该脚本先加载 pandas、Arrow，再加载 Torch；没有CPU回退，不读真实流量，不执行优化器更新。结果保存在 `outputs/ptt-lite-onboarding/cuda-smoke-20261112.json`。

| 环境项 | 实测值 |
|---|---|
| pandas / pyarrow | 2.2.3 / 24.0.0 |
| Torch / CUDA | 2.5.1 / 12.4 |
| PyG | 2.6.1 |
| GPU | NVIDIA GeForce RTX 4060 Ti |
| 安装依赖 | 无 |

合成图使用五个真实专家类型，每专家三节点、两个数值字段，`hidden_dim=20`、4 attention heads、32包。它没有执行 NGI、教师蒸馏或真实字段选择。

| 检查项 | 结果 |
|---|---|
| 5类输出 | `[32, 5]`，有限值，21,245参数 |
| 30类输出 | `[32, 30]`，有限值，22,270参数 |
| CUDA反向梯度 | 有限且存在非零梯度 |
| 全部缺失专家 | `tls_handshake`执行0次，输出表征为0 |
| 部分缺失专家 | `tls_record` / `tcp_options`正确跳过对应半批样本 |
| state_dict保存/读回 | 最大logits差 `1.1920928955078125e-07`，在预设 `atol=rtol=1e-6` 内 |
| 模型检查耗时 | 约0.69秒，不含解释器和依赖导入 |
| CUDA峰值 allocated / reserved | 约18.44 / 24 MiB |

这些参数量、耗时和显存属于本次**小型合成图**，不能当作正式Lite模型规模或真实训练吞吐；也未据此估计正式轮预算。当前环境无需 `torch_scatter` / `torch_sparse` 扩展即可完成此检查，不为缺少可选扩展而升级Torch。

## 5. 建议的首次真实比较

先完成小范围字段提取和访问汇聚适配，再沿用当前480父访问、40作用域的划分与纯post推理接口，给新基础模型一组独立、可复现的评价：

1. 以 PTT 同输入的纯post监督模型检验基础判别能力，保留现有 STAT178-LR 参照。
2. 再在相同输入、骨架、划分与公平训练预算下，比较post预训练、真实配对和Group控制，拆分字段/架构收益与精确关联收益。
3. 同时报告5域名与30URL、单协议与混合协议的表现、逐部署结果、错误类别对及概率质量；后续未知URL→已知domain和跨协议迁移另行评价。

真实实验的字段白名单、汇聚方式、采样政策、候选训练配置及计时预算仍需形成具体实施合同。本次没有启动这一训练矩阵。更丰富的字段和协议结构使该模型值得检验，但尚不能断言它会解决当前URL分类偏弱问题。
