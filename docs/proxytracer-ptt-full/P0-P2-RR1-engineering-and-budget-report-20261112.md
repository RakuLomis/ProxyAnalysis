# ProxyTracer-PTT-Full：P0—P2工程续跑与完整预算报告

日期：2026-11-12。本文接续[P0、P1与部分P2报告](P0-P1-and-partial-P2-engineering-report-20261112.md)。

> 24条真实短程CUDA训练与独立端点封存已通过，输入缓存与合法post推理的结果见下文。**完整预算验收尚未放行；尚未启动完整40角色性能矩阵，没有新增验证/外层F1。** 本报告保留此前停止、修订和日志缺口。

## 1. 本轮范围与研究对象

科学问题和模型目标保持不变：用PTT-Full作为较强逐包协议字段编码器，先区分其纯post基础能力，再比较同结构下的post自监督、双侧各自自监督、真配和同内容跨重复控制。

冻结数据仍为480父访问、四个TCP代理部署、30个已知URL、5个域名和四轮重复。当前实施的是S1单部署和S2已见多部署的已知URL新访问识别；S3未知URL归属域名、跨协议迁移及64URL探索不混入此次结果。

本次工程续跑使用合法训练成员和内层验证post，不读取外层测试数值、验证pre或测试pre；访问标签、连接、包及chunk始终随父访问整体划分。先导中一个或少数优化更新仅验证执行链路，不能用于宣称F1、精确配对增量或泛化收益。

## 2. 批准资源与保留原则

原先导上限为3,600秒。用户批准追加45分钟，将累计工程上限提高至6,300秒（1小时45分钟），保留5分钟收尾。恢复以已发生的3,457秒为继承值，再累计本轮活动；等待用户确认的空闲不重新计为活动，亦不重置已发生成本。

新资源政策由独立认证的`budget-r1.json`管理。历史基础合同中的原预算字段保持原值，避免仅提高活动上限就改变全部raw缓存的科学兼容hash。实际停止仍由继承预算和新资源政策决定，不能把历史3,600秒字段当作本轮实际硬限。

以下内容全部保留：

- TCP-only v1、TCP＋UDP v2合同及各自源码快照；
- 原12条SS工程端点、原不合格pre缓存及原停止记录；
- 新旧源码、缓存质量判定和读取审计中的已知缺口；
- 本轮接口或报告写盘的停止记录，不能覆盖为一次从未中断的运行。

完整科学实验的预算尚未批准。本轮6,300秒额度不授权启动数百小时的完整矩阵。

## 3. 输入v2与PTT-Full结构

### 3.1 输入观测

前一轮发现原W含大量UDP，部分入口UDP通过代理后表现为TCP承载。用户据此批准输入v2：保留合格TCP和UDP；UDP只提供IP字段，其他四个协议专家自然关闭，不新增UDP专家或伪造TCP/TLS字段。

第一版共29个原始可见安全字段，按IP、TCP core、TCP options、TLS record、TLS handshake组织。地址、MAC、端口、SNI及其派生长度、证书、ID、路径、绝对时间、原始seq/ack、IP ID、校验和、TCP时间戳值等均不进入模型。UDP载荷量和五元组只用于审计或分组。

`ip.proto`公共枚举由TCP的6扩为6/17。五专家、128维骨架和图构造保持同一设计，但相对于v1，这个词表增加一行，因此不能把v1 checkpoint声称为全部形状严格相同的v2端点。

每父访问基础包预算512，优先保留全部非空连接的首尾包；连接很多时按合同允许预算超过512。剩余预算按平方根质量及等间距规则确定。所有臂共用同一选择清单，不依据标签或分类结果挑包。

### 3.2 模型与学习流程

上游固定提交`b4f90230f38dddf05992f419eccf68dccdb40ddc`；上游工作树只读。

```text
逐包29字段与自然观测mask
 → 共享字段embedding（数值BN→Linear、类别Embedding）
 → 五协议专家：字段门、128维对齐、两层4头/1头GAT、图均值
 → presence-aware grouped执行、sigmoid专家门、128维包表征
 → 原Full分类头产生包logits
 → 连接内均值，再父访问连接等权均值
 → 域名5类或URL30类访问预测
```

训练期投影为`128→128→64`，潜在残差预测器为`64→128→64`。四个SSL臂每步四份视图、两项等权对比；P/G仅改变编码后目标身份，输入边际、顺序及增强日程相同。Stage A不训练类别头；Stage B删除训练期投影/漂移模块，重新初始化原类别头，并全量更新Full和分类头。推理只读取post。

同字段FieldMLP保留嵌入、presence、门及汇聚，只把图消息层替换为逐节点MLP。它是图结构控制；STAT178-LR保留为历史强post参照。

## 4. 零窗口探针修订：改流重组解释，不改原包观测

原不合格侧为`2a04ede3-e579-490e-999c-7b320a943252/pre`。原解析器将一个已确认位置前1字节的TCP控制探针当成应用流重叠冲突。独立上下文为：

1. 18068包发送至相对字节位置2,229,124；
2. 18082包确认该位置并通告窗口0；
3. 18145包在已确认位置前1字节发送1字节；
4. 18146仍确认原位置、窗口仍为0；
5. 18214窗口恢复，18215从原位置继续发送295字节。

本轮登记`zero_window_probe_v1`，依据TCP状态、对端ACK/窗口及后续恢复确认控制探针。不得以“哪个字节更像TLS”判定，也不忽略任意1字节冲突。

已封存的[真实探针重放](../../../outputs/proxytracer-ptt-full/run-01/input-v2/parse-r1/engineering/probe-real-replay.json)确认1个探针及后续恢复；排除其1个控制字节进入应用流重组，原包字段、原W成员和采样模型输入不变。普通应用字节重叠冲突仍受原严格门约束，不通过删访问、补零或任意重新同步来规避。

## 5. 合成修复验收与模型数值路径

[repair-synthetic.json](../../../outputs/proxytracer-ptt-full/run-01/input-v2/parse-r1/engineering/repair-synthetic.json)记录37项合成测试通过，真实数据读取和模型拟合均为0。这是相关修复验收数量，不把它扩写成所有上游测试或完整P2已通过。

已完成的模型工程验证还包括：

- mixed TCP/UDP、全UDP 8/2/1包前后向；UDP只有IP专家活跃；
- singleton数值BN：0行跳过，1行用running统计且不更新buffer，2行及以上原训练BN；
- 同microbatch保留计算图与两遍VJP重放，保留访问CE而非chunk CE；
- BN/RNG、梯度、AdamW一步及checkpoint读回；
- repr/logits独立聚合，未使用的分类头保持`grad=None`；
- Stage A明确排除类别头，Stage B重新初始化并全部解冻；
- 工程端点禁止用于生产；来源、成员、分批或artifact改变需拒绝复用。

数值门保持原FP32 `atol=rtol=1e-4`，没有因中断放宽。早先新增测试误用bitwise相等而出现约1e-7 CUDA scatter差异的记录保留；修订为原合同门，不改模型输出或科学成功标准。

## 6. 新旧缓存材料的独立比较

[source-equivalence-r1.json](../../../outputs/proxytracer-ptt-full/run-01/input-v2/parse-r1/engineering/source-equivalence-r1.json)与[逐侧账本](../../../outputs/proxytracer-ptt-full/run-01/input-v2/parse-r1/engineering/source-equivalence-r1-sides.json)给出：

| 项目 | 结果 |
|---|---:|
| 旧侧缓存 | 156（78 post＋78 pre） |
| 原complete/summary均合格 | 155 |
| 这155侧source/window一致 | 155 |
| 这155侧采样模型输入完全相等 | 155 |
| 这155侧字面连接标签一致 | 155 |
| 原不合格侧 | 1，pre |
| 原不合格侧在新修订下合格 | 1，单独记录 |
| 由此认证的旧模型端点 | 0 |

比较保留采样记录顺序、ordinal、timestamp、方向、连接分组、29字段值及自然观测键；新旧侧文件的selected、summary、raw-fields和TLS-source四类hash均检查。共核验299,576,461字节，诊断耗时约6.89秒，不重新读PCAP或运行模型。

旧不合格pre的采样材料也相等，但它不被加入155份原合格材料集合。**材料相等不补齐旧模型训练前源码锁。**旧12条工程端点均保留，不冒充本轮24条认证新端点；其中6条旧post-only记录可用于受限数值比较，6条旧双侧记录此前使用了未合格pre，不据此恢复旧资格。

## 7. 新端点身份、独立读回与复用政策

新fit在更新参数前封存：

- 原始源码及对应归档、固定上游与运行环境；
- 作用域、内折、臂、训练成员、seed、配方、阶段长度和工程step limit；
- 字段schema、codec语义hash、图hash、raw-cache三类侧证书；
- microbatch及retain/two-pass执行政策。

`identity_context`和其digest进入complete、训练资产和post快照。`endpoint.verify_endpoint`独立核对源码归档、身份锁、raw-cache/hash、CPU weights-only张量读回、状态shape/dtype、类别坐标和纯post接口。`closeout_ref`另行绑定complete及最终写回计时，避免complete自引用。

工程产物即使所有数值检查通过，仍为`engineering_override=True`、`production_complete=False`。工程用途的核验不会出生产资格；历史缺训练前source身份的端点不会由当前重新取hash变成可信历史产物。

已完成CPU-only封存接口合成测试：[engineering-handoff-final-sup-zero.json](../../../outputs/proxytracer-ptt-full/run-01/input-v2/parse-r1/engineering/engineering-handoff-final-sup-zero.json)。SUP/FieldMLP无Stage A，身份中的A epoch为0；SSL工程A为正，正式SSL另要求固定100 epoch。

## 8. 新24条真实短程工程矩阵

四类工程角色均已完成六臂：SS单部署DOM/URL和pooled DOM/URL，均为外层留出重复1、内层留出重复2，仅重复3/4训练。SS每角色60训练访问，pooled每角色240训练访问。

每SSL臂仅1个A更新和1个B更新，监督臂仅1个B更新；共16次A更新、24次B更新。这不是完整100/200 epoch训练；24个模型均明确为工程端点，不能用于正式候选选择或外层评价。`requests`在fit前独立生成预期上下文，`receipts`在fit后核验身份、源码、cache、tensor和外置closeout。

| 作用域 | 方法 | A阶段秒 | B阶段秒 | fit秒（含准备及封存，不含调用者预期构造/独立验收） |
|---|---|---:|---:|---:|
| S1-DOM-shadowsocks-1 | Full-SUP | 0.000 | 2.065 | 10.189 |
| S1-DOM-shadowsocks-1 | Full-PostSSL | 8.452 | 0.949 | 12.137 |
| S1-DOM-shadowsocks-1 | Full-BothSSL | 10.173 | 0.970 | 14.903 |
| S1-DOM-shadowsocks-1 | Full-P | 10.264 | 1.002 | 14.990 |
| S1-DOM-shadowsocks-1 | Full-G | 10.045 | 0.960 | 14.772 |
| S1-DOM-shadowsocks-1 | FieldMLP-SUP | 0.000 | 1.351 | 3.905 |
| S1-URL-shadowsocks-1 | Full-SUP | 0.000 | 1.569 | 4.140 |
| S1-URL-shadowsocks-1 | Full-PostSSL | 8.402 | 0.949 | 12.045 |
| S1-URL-shadowsocks-1 | Full-BothSSL | 9.295 | 0.874 | 14.027 |
| S1-URL-shadowsocks-1 | Full-P | 9.163 | 0.887 | 13.427 |
| S1-URL-shadowsocks-1 | Full-G | 8.216 | 0.873 | 12.529 |
| S1-URL-shadowsocks-1 | FieldMLP-SUP | 0.000 | 1.280 | 3.603 |
| S2-DOM-pooled-1 | Full-SUP | 0.000 | 2.132 | 9.385 |
| S2-DOM-pooled-1 | Full-PostSSL | 9.246 | 1.319 | 18.090 |
| S2-DOM-pooled-1 | Full-BothSSL | 9.762 | 1.307 | 21.652 |
| S2-DOM-pooled-1 | Full-P | 9.925 | 1.294 | 21.830 |
| S2-DOM-pooled-1 | Full-G | 9.890 | 1.342 | 21.806 |
| S2-DOM-pooled-1 | FieldMLP-SUP | 0.000 | 1.632 | 8.966 |
| S2-URL-pooled-1 | Full-SUP | 0.000 | 1.817 | 9.174 |
| S2-URL-pooled-1 | Full-PostSSL | 9.336 | 1.324 | 18.067 |
| S2-URL-pooled-1 | Full-BothSSL | 9.972 | 1.299 | 21.917 |
| S2-URL-pooled-1 | Full-P | 10.086 | 1.288 | 22.045 |
| S2-URL-pooled-1 | Full-G | 9.892 | 1.302 | 21.961 |
| S2-URL-pooled-1 | FieldMLP-SUP | 0.000 | 1.515 | 8.842 |

以上计时是冷启动极短轨迹，不能视为稳态每步价格。独立元数据及张量读回另计。原12条旧端点没有直接复用；本次没有执行旧/新模型权重逐tensor的数值等同性比较，不能从155侧材料相等推断模型等同。

### 8.1 输入覆盖

新缓存共600侧：重复3/4的240训练访问双侧480份，以及重复2的120合法验证post。600/600质量合格、硬失败0，所登记原W包均成功对应。训练四部署×双侧各60份；每侧选512包。验证各部署30份post，未提取其pre，也未请求重复1的测试数值。

这些数值是对完整访问窗口及原W对应的覆盖核验；512包模型抽样不表示每个原W包都进入模型。原TCP-only与TCP＋UDP缓存均保留，模型只读取各角色当前权限允许的v2合格侧。

### 8.2 CUDA利用率

24管线全过程采样506次：GPU平均**37.69%**、中位数38%、峰值**99%**，显存峰值约**2863 MiB**。采样包含raw缓存认证、字段打包、模型构造、源码复制、读回与GC间隙，不是稳定训练段的平均利用率。模型前后向确实在CUDA执行；未以显存是否占满代替吞吐验收。

旧先导的2048包压力测量提供参考：1/2/4模型streams约35,942/35,949/36,404包/秒，GPU平均70.55%/72.32%/71.23%。4模型吞吐只比1模型高约1.29%，不能在预算中除以4；它也不是当前真实24角色的长程利用率。

### 8.3 真实合法验证post推理验收

24/24工程模型已通过CUDA严格加载与真实验证post前向。SS模型各30访问，pooled模型各120访问，合计1800条逻辑前向结果，独立物理访问仍只有120次。全过程约139.59秒，不读取验证pre或外层测试数值，不执行标签评分。

检查包括保存codec不重拟合、类别顺序、图和执行源码hash、strict state加载、全模型eval/冻结、BN等buffer前后不变、包→连接→访问双均值、输出shape/有限性与概率归一。工程模型不得开放实际test；生产test另需完整模型封存状态机。

`validation-inference-complete.json`保存的是每模型工程接受摘要，不是可重新评分的完整预测数组。当前没有验证F1或外层性能结论，也没有由这些输出选取模型。

外置验收driver首遍因用CPU常量检查CUDA概率而停止；保留原driver和`validation-driver-device-check.json`，仅将比较常量改为同设备后重新前向。模型、快照、损失、字段及容差没有改变。

### 8.4 独立结项读回

`final-independent-readback-r1.json`独立核验600侧全部文件、成员与质量，以及24套request→receipt→complete→closeout、训练资产来源、codec/classes和live/archive源码链。共核验4,387个文件hash，耗时9.80秒；没有再次加载tensor、读取PCAP、训练或推理。原端点tensor独立CPU读回已在24条receipt验收中完成。

独立审计首遍因把回执包装误作verification字典而触发KeyError；保留`final-independent-readback-r1-stop.json`，仅修外置审计取值后重放成功，不修改原产物。该元数据验收不补齐历史并发访问日志缺口。

## 9. 并发进度/日志停止与审计缺口

本轮在并发元数据/验证活动中出现共享`progress`文件写盘的WinError 13。直接原因是多进程竞争同一可变进度文件；共享access-event日志也不具备可靠的多写者合并能力。

已发生的停止必须保留。计划采用串行补齐验证/收尾及独立端点封存，避免共享可变进度与event日志竞争。120份验证post缓存随后已通过串行调度重新核验并封存；未重新解析已经合格的缓存。旧时段缺失的逐次读取日志不能凭缓存存在、模型可读或后续数值重放补写成完整历史审计。

日志监控只保存到3份原始快照（4,496→4,736→5,216行）及5,216项观测union；观测窗口未发现冲突，但不覆盖并发全过程，不能称完整历史审计。后续完整多进程调度必须使用单writer或独立进程日志段；本轮后续改为串行，不宣称共享接口已变为多writer安全。

最终可分别报告文件hash/材料/端点数值核验成功，以及历史审计链存在缺口；二者不能互相替代。此问题若发生在数值训练后，不因此自动判定模型失败，也不因模型文件存在而自动宣布整轮完成。

## 10. 完整矩阵：候选、轨迹与优化步分别计数

### 10.1 固定数量

40角色＝32个S1单部署角色＋8个S2 pooled角色。每角色6臂、2配方、3内折，形成1,440条内层训练轨迹。每轨迹有3个预登记B快照，不能把快照当成另一次从头拟合。

最终每角色每臂按内层选择的配置运行3个固定seed，共720条最终管线。三个seed不分别选最好结果，也不以最终test反选epoch或配方。

| 阶段 | 物理轨迹（按仅DOM/URL共享A） | 优化步 |
|---|---:|---:|
| 内层Stage A | 480 | 76,800 |
| 内层Stage B | 1,440 | 614,400 |
| 最终Stage A | 240—480 | 38,400—76,800 |
| 最终Stage B | 720 | 92,160—460,800 |
| 合计阶段优化步 | A/B是同管线的阶段，不冒充独立科学样本 | 821,760—1,228,800 |

### 10.2 内层步数

内层训练每URL有2次重复。Stage A逻辑批包含30URL的全部两次重复，因此每步60父访问、四视图；S1每epoch 1步，pooled每epoch 4步。

仅按DOM/URL相同训练成员、seed、编码、输入及配方共享A：S1有384条A轨迹，pooled有96条，均100 epoch，故：

\[
N_{A,\mathrm{inner}}=384\times100+96\times400=76,800.
\]

B逻辑批每URL1访问，共30访问，S1每epoch 2步、pooled每epoch 8步。四个SSL臂B训练至100 epoch；两个监督臂至200 epoch：S1与pooled各307,200步，合计614,400。

### 10.3 最终选择尚未知的部分

最终训练每URL有3次重复，A批为90父访问、四视图，B批仍为30访问、一视图。最终DOM/URL可能选到不同A配方。

设S1的64个“数据作用域×SSL臂”对中，DOM/URL所选配方不同的数量为`d_S∈[0,64]`；pooled的16对中相应数量为`d_P∈[0,16]`，则：

\[
\text{最终A物理拟合}=240+3(d_S+d_P),
\]

\[
N_{A,\mathrm{final}}=38,400+300d_S+1200d_P.
\]

令内层选中的B epoch为`E_{r,m}`，SSL取20/50/100，监督取40/100/200。三个最终seed使用共同选定配置：

\[
N_{B,\mathrm{final}}=9\sum_{r\in S1,m}E_{r,m}
 +36\sum_{r\in pooled,m}E_{r,m},
\]

范围为92,160—460,800。不能在尚未选择配置时，将所有角色按最短epoch写成确定成本。

### 10.4 当前实现与计划复用的区别

当前`fit_pipeline`会从头执行每条管线的A；`pipeline`已有复用身份key，但尚无完整的A实物导入/别名执行链。上表的A数量是**实现并认证DOM/URL共享后的计划成本**，不是当前代码已兑现的节省。

如果完整runner不增加实物A复用，A应计1,440条物理阶段轨迹、230,400步。不同角色间可能还存在相同训练重复对，但本预算没有额外假设跨外折复用，更没有跨seed复用。

此外，内层选择、最终调度、推理/评分全矩阵及恢复整合尚未形成可直接启动的完整runner。可调用的fit函数、状态机与短程角色runner不能代替该事实。

## 11. 完整时长：条件数量级，不给“几小时”承诺

旧SS工程参考A一步约6.5—7.7秒，B约0.7—1.3秒。第8节新24短程的阶段计时显示，冷步A约8.2—10.3秒、直接监督B约1.5—2.1秒、SSL后的B约0.87—1.34秒；FieldMLP首B也约1.3—1.6秒。逐项来源见第8节及roles-complete.json。

直接监督和SSL后B的准备状态不同，首步可能包含首次字段转换、分配和CUDA启动开销，不能将冷步线性复制到全部epoch，也不能把较快的一档称为保守上界。目前只有SS/pooled两个真实输入桶、每个极短轨迹，最终90访问A形状尚未测量，**无法据此提供可验收的完整硬预算**。

下面沿用旧参考值只用于暴露全矩阵规模与排期风险，**不是新的预算验收通过，也不是准确完工时间**。

若暂把所有A步粗略视为6.5—7.7秒、B步视为0.7—1.3秒，并假定DOM/URL A共享已经实现：

| 条件项 | 下端情景 | 上端情景 |
|---|---:|---:|
| A总步数×单步成本 | 115,200×6.5s＝208.0h | 153,600×7.7s＝328.5h |
| B总步数×单步成本 | 706,560×0.7s＝137.4h | 1,075,200×1.3s＝388.3h |
| 合计纯训练 | **约345.4h** | **约716.8h** |

这约为连续14.4—29.9天，尚不含输入提取、验证、源码与模型复制、读回、预测、统计和收尾。它不是概率区间；两端结合了不同选参及成本假设。最终A每步90访问，不能默认与60访问A同价。

若仅作敏感性说明，把最终A90访问单步价格按60访问的1.5倍计，条件总量约380—799小时；该比例需要最终形状计时验证，不能当作已测结果。

若尚未实现A实物共享，即使仍沿用较乐观的同价假设，条件量也约553—881小时。因此当前不能直接批准或启动一个“预计几小时”的完整轮。

正式外推应分开：

\[
T_{A,\mathrm{inner}}=38,400\,t_{A60,S1}+38,400\,t_{A60,pooled},
\]

\[
T_{A,\mathrm{final}}=(19,200+300d_S)t_{A90,S1}
 +(19,200+1200d_P)t_{A90,pooled}.
\]

B按各角色选定E、Full/FieldMLP、任务类别数和协议组成分别累计。四视图A与一视图B不共用一个“每模型秒数”，并发压力也不提供4倍折扣。

当前600个合格侧缓存包括固定内层的240训练父访问双侧，以及120个验证post；并非全数据集960侧全部准备完成。完整四轮角色覆盖还需按各角色权限准备其他训练成员；不得从当前缓存量推断全部原始准备成本已经清零。

## 12. 收尾决定与下一关键节点

| 项目 | 决定 |
|---|---|
| 新输入与缓存 | 600侧合格，原始W对应成功 |
| 四角色×六臂短程训练 | 24/24合格；40次工程优化更新 |
| 逐端点独立封存与源码身份 | 24/24通过，旧模型不升级复用 |
| 合法验证post CUDA前向 | 24/24通过，不评分 |
| 历史审计日志完整性 | 保留并发时段缺口，不追补认证 |
| 完整稳态计时及预算 | 尚未验收；冷步不够支持严谨硬预算 |
| 完整40角色性能实验 | 未启动，正式模型0、外层预测0 |

本轮数值工程和post-only执行链已打通，但不能将完整预算、全部调度实现或分类收益一并标为通过。当前停止在原定完整实验确认节点，没有自动启动数百小时矩阵。

下一步应先完成有限的执行准备：

1. 实现并认证Stage A物理资产导入及DOM/URL别名，不能只有复用key；
2. 完成内层候选、三折OOF选择、最终三seed、模型→预测→评分及恢复的完整runner；多writer需独立进度/审计分段；
3. 固定少量合法训练输入桶，分别测60/90父访问A和30访问B的预热后多步成本，按Full/FieldMLP及协议组成计时；不读测试pre或用F1选计时桶；
4. 据此提出完整预算。若完整矩阵仍需数百小时，可另提交分阶段矩阵供用户选择；不能擅自删臂、改epoch、样本/标签或减少公平内层选择。

本轮没有证明PTT-Full优于旧基础模型，也没有证明pre/post配对胜过纯post。其实际进展是：在保留UDP及严格来源/权限边界后，Full五专家、四种前训练及完整解冻后训练链可以执行并经真实post加载核验；随后才能公平检验性能。

## 13. 产物索引

- 主要新命名空间：`outputs/proxytracer-ptt-full/run-01/input-v2/parse-r1/`。
- 科学计划：[PTT-Full实施计划](../../plan/ProxyTracer-PTT-Full-foundation-and-paired-learning-plan-20261112.md)。
- 37项修复：[repair-synthetic.json](../../../outputs/proxytracer-ptt-full/run-01/input-v2/parse-r1/engineering/repair-synthetic.json)。
- 探针真实重放：[probe-real-replay.json](../../../outputs/proxytracer-ptt-full/run-01/input-v2/parse-r1/engineering/probe-real-replay.json)。
- 材料比较：[source-equivalence-r1.json](../../../outputs/proxytracer-ptt-full/run-01/input-v2/parse-r1/engineering/source-equivalence-r1.json)。
- 独立封存接口：[engineering-handoff-final-sup-zero.json](../../../outputs/proxytracer-ptt-full/run-01/input-v2/parse-r1/engineering/engineering-handoff-final-sup-zero.json)。
- 真实角色：`engineering/roles-complete.json`；独立请求与回执：`engineering/requests`、`engineering/receipts`；GPU采样及汇总：`engineering/gpu-roles-*.json`；输入覆盖：`engineering/input-coverage-closeout.json`。

最终累计活动与封存引用见 `outputs/proxytracer-ptt-full/run-01/input-v2/parse-r1/engineering/partial-closeout-r1.json`。完整预算未通过不是数值训练失败；两类状态分别记录。
