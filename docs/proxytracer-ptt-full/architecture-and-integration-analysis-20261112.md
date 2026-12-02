# PTT-Full结构分析与ProxyTracer融合设计

日期：2026-11-12。状态：源码分析及方案，不包含新真实数据训练结果。

## 1. 建议与研究问题

采用 **Sparse PTT-Full，128维隐藏表征、4头图注意力、五个协议专家**，作为下一阶段ProxyTracer的基础编码器。第一轮保留完整安全字段图，不做NGI选字段、PTG-d蒸馏或Lite宽度压缩。

分别检验两个问题：

1. 同一份逐包协议字段输入下，PTT-Full是否能建立更强的纯post域名/URL识别能力？
2. 同一PTT-Full推理结构下，真实pre/post训练是否优于纯post预训练、同资源无对应训练和同内容循环对应？

不能用“新字段＋Full＋真配”对比旧W6模型，将全部差异归因于配对。也不能因为Full来自用户以前的工作，就预先断言它在当前480访问上会有相同效果。

## 2. 源码依据

上游：`models/traffic_encoder`，分支`PTT-Lite`，固定提交`b4f90230f38dddf05992f419eccf68dccdb40ddc`。

| 检查对象 | 代码/文档 |
|---|---|
| Full/Distilled/Lite关系 | [main_model_description.md](../../models/traffic_encoder/docs/main_model_description.md) |
| 数值、类别、地址字段嵌入 | [FieldEmbedding.py](../../models/traffic_encoder/models/FieldEmbedding.py) |
| 协议树专家、共享嵌入、原分类头 | [ProtocolTreeGAttention_le.py](../../models/traffic_encoder/models/ProtocolTreeGAttention_le.py) |
| presence与grouped sparse执行 | [SparseProtocolTreeGAttention.py](../../models/traffic_encoder/models/SparseProtocolTreeGAttention.py) |
| 原Stage A/B、表示返回和冻结控制 | [ssl_distill_comparison.py](../../models/traffic_encoder/ssl_distill_comparison.py) |
| 原包到flow汇聚 | [flow_batch_components.py](../../models/traffic_encoder/utils/flow_batch_components.py) |
| 原字段、flow及专家存在性构造 | [data_loader_ptga_le.py](../../models/traffic_encoder/utils/data_loader_ptga_le.py) |
| 现有纯post/P/G训练 | [B1 network.py](../../eval/proxytracer_baseline/network.py)、[trainer.py](../../eval/proxytracer_baseline/trainer.py) |

上游文档中的模型压缩与历史数据集分数只用于理解实现，不当作本项目结果。

## 3. Full的实际结构

### 3.1 逐包字段嵌入

模型输入不是STAT178或包长序列，而是每个包按专家组织的字段张量和协议图。

- 数值字段：`BatchNorm1d(1) → Linear(1, d_field)`。
- 类别字段：各字段自己的`Embedding`。
- 原代码也支持IP/MAC地址嵌入；本项目禁用。
- 所有协议专家共享同一个`FieldEmbedding`对象。
- 不同字段原嵌入宽度通过aligner转换到128维。

字段词表、配置、图节点和图边都是模型版本的一部分。不是只换一个`hidden_dim=128`就完成Full输入复现。

### 3.2 五个协议专家

专家为`ip / tcp_core / tcp_options / tls_record / tls_handshake`。各自对所属字段树做：

```text
物理字段嵌入＋抽象节点token
 → 按原嵌入宽度对齐到128维
 → LayerNorm
 → 每节点sigmoid字段门
 → GATConv：128 → 4×128
 → ELU
 → GATConv：512 → 128
 → 图内全部节点均值池化
 → 128维专家表征
```

虚拟sink是图节点；当前实现最终对全部图节点池化，不是只取sink输出。抽象节点token不是另一个真实观测字段。

### 3.3 专家融合与分类

五份128维表征拼接为640维，门网络为`640 → 64 → 5`。权重由逐专家sigmoid产生，再乘实际presence mask；默认不重新归一化。各专家加权求和，得到128维包表征。

原分类头为：

```text
128维包表征 → LayerNorm → Linear(128,256)
 → LeakyReLU → Dropout → Linear(256,K)
```

这里的MoE不是学习式Top-k专家选择：是否执行某专家由协议字段presence决定。NGI TopK是后续Distilled/Lite的字段图压缩，与Full的逐包路由不是一回事。

### 3.4 原模型的预测粒度

每包得到logits，上游训练再按`mean_logits`聚合为flow logits后计算flow CE。

它没有直接对整条包序列执行时间注意力。字段图内部的GAT不等于包序列Transformer；默认均值汇聚也不能自动保留IAT、首尾顺序或方向交互。第一轮不一并增加时序Transformer，先把Full字段结构的贡献测清。

### 3.5 可直接使用的接口

`return_packet_repr=True`返回参与分类的128维`weighted_sum`，可用于访问汇聚和新增漂移头。`return_expert_embeddings=True`和`return_moe_details=True`可记录实际专家表征、门、mask及贡献。

实际门控参与反向传播；`_latest_expert_weights.detach()`只是遥测缓存，不能据此认为门被冻结。

## 4. 原训练流程与当前研究的差距

上游Stage A是同一侧、同一flow的两种字段mask/图增强，做实例对比；可选层间项是同flow内`tcp_core ↔ tls_record`。它本来不使用代理前后的身份。

正常Full分支的Stage A更新共享嵌入、专家和门控；分类头没有直接分类损失梯度。Stage B默认不冻结编码器，共同更新嵌入、专家、门与完整分类头。冻结骨架只训projector主要属于可选蒸馏支线，不能说Full必须永久冻结骨干。

迁移不能直接照搬原训练脚本的三处默认行为：

1. 原flow等权CE会使多连接访问获得更多训练权重，需改为父访问级CE。
2. 原NT-Xent将其他flow当负例，需屏蔽同父访问和同URL重复产生的假负例。
3. 原`first_n`/每flow32包改变观测范围，不能静默套到当前完整访问实验。

`requires_grad=False`也不等于冻结BatchNorm running statistics；如果后续做冻结读出，必须同时固定BN状态。第一轮正式后训练不采用永久冻结骨架。

## 5. 推荐的ProxyTracer-Full结构

```mermaid
flowchart TB
  A[训练pre访问：包字段与存在性] --> E[共享PTT-Full编码器：五专家，128维]
  B[训练post访问：同一字段合同] --> E
  E --> H[包表征与包logits]
  H --> V[同侧连接内均值，再按父访问均值汇聚]
  V --> Z[访问表征128维]
  Z --> P[训练期投影头与前向潜在漂移头]
  P --> L[同次pre→post访问级对比]
  V --> C[post访问logits与父访问级CE]
  T[测试时仅有post访问] --> F[封存的Full编码器＋同一访问汇聚＋分类头]
  F --> O[域名或URL预测]
```

图中的pre/post来自同一父访问；不假设两侧第j个包或第j条连接一一对应。编码器参数共享，训练后仅需一套Full。

对每个连接先均值汇聚包表征和包logits，再对该父访问的合格连接等权汇聚。标签、CE及评价仍在父访问级，不给每条连接创建一个独立业务训练样本。

保留原包分类头，并明确采用“均值包logits→均值连接logits”。它与“先平均128维特征再送入非线性分类头”不同，第一版不混用两种定义。

### 5.1 前训练：学习非恒等的关联

令访问表征为`h^-=E(a)`、`h^+=E(b)`，投影后为`z=P(h)`。训练期使用：

\[
q^-=z^-+R(z^-),\qquad q^-\leftrightarrow z^+.
\]

`P:128→128→64`，`R:64→128→64`。用合法负例mask下的对比损失训练共享Full、投影头和R。它允许非零变换，不将全部TCP/TLS专家强制拉成恒等，也不需要恢复原始明文。

第一版R是确定性的潜在表征预测头。它不是原始物理特征的完整概率漂移核，也不提供精确协议开销K、可逆性或条件分布恢复结论。旧CC1/PQ2生成器保持原样，不把其输出直接混进新包字段图。

### 5.2 后训练：真正使用post表征

移除投影头与R，重新初始化同结构分类头，使用合法训练post与标签共同更新Full全部参数和分类头。保留学习到的编码器，不固定在P-small或旧STAT178解附近。

预测时仅执行：

`post字段 → Full → 连接/访问汇聚 → K类logits`。

不读取pre、不读取协议标签或URL文本；真实pre表征不会在分类训练时充当输入再于测试时被估计值替换。

### 5.3 为什么采用共享骨干

共享骨干让“两侧各自SSL但不使用对应”的控制中，pre确实能影响最终post编码器。若把pre放入一个独立训练、最终删除、且从不影响post的网络，就不能把它当作充分的同资源控制。

共享骨干不等于强迫pre/post表征相同；正例规则和R负责学习跨侧关系。P与Group输入的边际、编码顺序和增强相同，仅在编码后按donor重排目标，避免BatchNorm或分桶顺序成为额外差别。

## 6. 输入覆盖与协议机制

当前Extend四TCP部署的栈证据见[注册报告](../mechanism-guided-drift/stage-1-registry-report.md)：SS为AES-256-GCM且无plugin/smux；VLESS为TCP/TLS、无REALITY/Vision；Trojan为TCP/TLS；VMess为WS/TLS。不能套用0914/0916的历史配置。

SS post通常不存在可解析外层TLS，应关闭对应专家；其他部署也只按实际可见语法激活。TLS1.3加密握手之后，不把type23自动解释成业务或某个代理阶段。严禁从加密payload中任意重新同步，伪造完整TLS字段。

Full主输入拟采用合格访问窗口/承载内全部TCP包，保留握手、纯ACK及结束包；另保存与旧W正payload成员一致的索引。它让TCP options专家有真实输入，但改变了旧W观测范围，因此必须给同字段的非图post控制相同输入。旧STAT178-W只是历史强参照。

## 7. 冻结与更新一览

| 阶段 | Full | 投影/潜在漂移头 | 分类头 | 数据 |
|---|---|---|---|---|
| PTT-SUP | 更新 | 不使用 | 更新 | 训练post＋标签 |
| SSL前训练 | 更新 | 更新 | 不参与SSL；随后重置 | 按实验臂提供post或pre/post |
| post后训练 | 全量更新 | 删除/不使用 | 同结构非零初始化后更新 | 相同训练post＋标签 |
| 内外层验证/测试 | 封存，eval，BN不更新 | 不存在于推理包 | 封存 | 仅相应留出post |

第一版不做固定G读出、固定基座残差、输出正交投影、GAN或傅里叶扩维。Full已有的协议MoE与此前LOCAL4等条件漂移专家是不同概念，不能混为一项已验证机制。

## 8. 实验判读

当前B1-A共享域名最强纯post STAT178-LR为80.31%，共享URL为21.09%；这些是相同已知URL新访问任务的参照，不是Full的目标分数保证。

最终需要分别报告Full基础能力、pre/post训练增量以及精确身份增量。若Full纯post明显改善而P没有增量，可以确认基础模型改善，不能同时宣称关联优势。如果P只超过SUP但不超过post-SSL，收益可能来自预训练；若不超过双侧无对应或Group，精确对应贡献仍未建立。

具体工程、字段、矩阵、数值核验、CUDA和预算步骤见[实施计划](../../plan/ProxyTracer-PTT-Full-foundation-and-paired-learning-plan-20261112.md)。
