# Q4-F1-O1完整外层实验报告：固定融合基座与配对训练

报告日期：2026-11-17。正式运行完成于北京时间2026-11-16 21:38:56。本报告基于冻结产物做独立核验和只读分析；未重训、未重新推理，也未修改模型或原成绩。

## 1. 核心判断

**实验正常完成，但没有建立当前融合基座稳定、较强的外层能力。**J-P外层宏F1为63.8876%，J-S为56.9706%，LR为66.0952%。配对程序相对同架构纯post仍有+6.9170pp点增量，CE和Brier也改善；但只多修复1次访问，95%主比较区间下限为0，而且没有超过LR。

源内85.63%／81.33%的能力水平未在外层重复1复现。当前应保留“配对有正向点增量”及“外层基础泛化明显不足”这两个不同层级的事实，不把一个替代另一个，也不将结果解释成程序没有训练或实验又中断。

## 2. 实验设计与真实样本范围

| 项目 | 固定合同 |
|---|---|
| scope／部署 | S1-DOM-vless-1，VLESS单部署 |
| 分类单位／标签 | 父访问；五domain：Bing、MDN、GitHub、Wikipedia、YouTube |
| 内容 | 原30个URL／内容身份，未删样本 |
| 训练 | 重复2／3／4，90访问；前四类各15，YouTube30 |
| 外层测试 | 重复1，30访问；前四类各5，YouTube10 |
| 训练／测试关系 | 访问ID不交叉；同一URL的不同重复分属训练／测试 |
| 任务含义 | 已见URL的新访问识别，不是未知URL归属domain |
| seed | 20261112，固定，无外层选参／epoch／seed回选 |
| 主比较 | J-P − J-S的完整五类宏F1 |
| 测试输入 | 仅post；test-pre始终禁止 |

这是一轮对固定融合程序的新拟合及外层留出评价；该批外层曾被历史方法研究，不称全新外部盲测。30测试访问对应30个内容，不能将三模型90条逻辑预测、20000次bootstrap或训练重复当成独立新增测试样本。

## 3. 三臂与上下游模型结构

| 方法 | 结构和训练 | 正式新增计算 |
|---|---|---|
| J-S | PTT128＋STAT178编码64融合192，加direct-stat线性路径；纯post B100 | B300更新 |
| J-P | 同一融合结构；真实同访问pre/post A100后，再post B100完整微调 | A100＋B300更新 |
| LR | 固定历史L3、lambda0.01、STAT178纯post逻辑回归 | 认证复用，无新拟合 |

当前分类logits为：

[
z=operatorname{MLP}igl([h_{PTT128};,E_{stat64}(s_{178})]igr)+W_d s_{178}.
]

包支路保留29字段五专家、TCP＋UDP自然presence、512基础包预算、2048微批、连接内包均值与访问内连接等权。统计支路来自同侧完整W事件，方向、时间、总量等不局限于包支路抽样预算；IP地址、端口、SNI及URL／domain文本不是分类输入。

A用pre/post/pre/post四view，原已观测字段mask0.15、温度0.2、同访问正例及其他URL负例，同URL其他重复不作负例。A训练PTT、stat encoder与transport，冻结融合类别头和direct-stat；B重新初始化这两个分类输出路径，使用post CE，完整微调编码器和分类分支，只有BN人口统计／counter固定。推理删除transport，只读post。

因此当前并非“编码器冻结导致无法适配”；B阶段编码器确实参与训练。但direct-stat绕过预训练后的stat encoder，其分类权重只在B中学习；关联知识主要经预训练编码器进入融合路径，并不构成对直接统计路径外推的硬保护。

## 4. 配置、执行与封存步骤

- 90训练post新拟合的codec、FixedPopulation BN和STAT178尺度经认证后复用；没有平均内折坐标，也没有测试适配。
- Conservative-rate，AdamW，A学习率0.0003、B学习率0.00015、decay1e-4、clip5、dropout0.3。
- A100每epoch90访问一批，共100更新；B100每epoch三批30访问，共300更新／模型。类质量沿原约定，不另除以行数。
- 原NR2数值政策：包权重／乘积FP32，固定parent分段及跨微批FP64累加，最终FP32，VJP仍FP32；神经参数／损失／优化器FP32。
- typed_q4_f1_o1；Pytorch312，Torch2.5.1／CUDA12.4，RTX4060Ti；依赖版本不变。

步骤为：来源与坐标认证 → 34项生产接口合成验收 → LR权重／尺度资格核验 → A100 → J-S B300 → J-P B300 → 全模型封存 → 30测试post字段／统计投影 → 三份预测封存 → 统一标签评分与固定bootstrap。

生产总计100A＋600B更新。先导21次工程更新全部单列，未充当生产初始化；旧结果与停止保留。完整B100是唯一神经业务终态，训练轨迹不用于回选更好epoch。

## 5. 最终完整结果

| 模型 | 宏F1 | Accuracy | 正确／30 | Balanced Acc. | CE↓ | Brier↓ |
| --- | --- | --- | --- | --- | --- | --- |
| JS | 56.9706% | 63.3333% | 19 | 62.0000% | 1.305144 | 0.537579 |
| JP | 63.8876% | 66.6667% | 20 | 66.0000% | 1.190575 | 0.498079 |
| LR | 66.0952% | 73.3333% | 22 | 68.0000% | 3.492402 | 0.428099 |


LR分类成绩最高，J-P的CE最低，不能用单一指标将本轮描述成全方面成功或全方面失败。三方法都有明显概率质量问题，LR尤其有极端高置信错误。

| 比较 | Δ宏F1（pp） | 修复 | 新增错误 | 其他错→错改判 | ΔCE | ΔBrier |
| --- | --- | --- | --- | --- | --- | --- |
| JP-JS | +6.9170 | 1 | 0 | 2 | -0.114570 | -0.039499 |
| JP-LR | -2.2076 | 4 | 6 | 2 | -2.301828 | +0.069980 |
| JS-LR | -9.1246 | 4 | 7 | 2 | -2.187258 | +0.109480 |


J-P相对J-S：宏F1+6.9170pp，正确数19→20，CE下降0.114570，Brier下降0.039499。相对LR：宏F1−2.2076pp、正确数22→20；4次修复但6次新增错误。配对并未使融合模型成为本轮最强分类器。

## 6. 主比较不确定性

预登记20000次domain内分层URL配对bootstrap，seed2026111601，分层支持5／5／5／5／10，从完整混淆矩阵计算宏F1。J-P−J-S的95%区间为：

[
Delta F1=+6.9170,mathrm{pp},qquad CI_{95%}=[0.0000,16.3081],mathrm{pp}.
]

下限触零，**不是严格为正的区间**。保存的重采样中62次负、816次零、19122次正；这些频数只解释离散小样本结果，不另造p值或“方法获胜概率”。区间条件于固定模型和当前30内容，不覆盖训练随机性和新部署／新批次。

## 7. 为什么多判对1次，宏F1却增加6.92pp

J-P与J-S只有三个访问改变argmax：

| 内容 | 真类 | JS→JP | 含义 |
| --- | --- | --- | --- |
| https://www.youtube.com/results?search_query=piano+practice | youtube.com | github.com→bing.com | 仍错误 |
| https://www.bing.com/search?q=indoor+plant+care | bing.com | developer.mozilla.org→wikipedia.org | 仍错误 |
| https://en.wikipedia.org/wiki/Transport_Layer_Security | wikipedia.org | developer.mozilla.org→wikipedia.org | 修复 |


其中唯一额外修复是Wikipedia的Transport Layer Security访问；另外两个仍错误。它们改变了各类预测列的误投分布与precision，因此宏F1变化不等于Accuracy变化，也不是评分计算错误。

| 类 | 支持 | JS召回 | JP召回 | LR召回 | JS F1 | JP F1 | LR F1 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Bing | 5 | 60.0000% | 60.0000% | 60.0000% | 60.0000% | 54.5455% | 60.0000% |
| MDN | 5 | 100.0000% | 100.0000% | 20.0000% | 62.5000% | 71.4286% | 33.3333% |
| GitHub | 5 | 80.0000% | 80.0000% | 80.0000% | 80.0000% | 88.8889% | 80.0000% |
| Wikipedia | 5 | 0.0000% | 20.0000% | 80.0000% | 0.0000% | 22.2222% | 57.1429% |
| YouTube | 10 | 70.0000% | 70.0000% | 100.0000% | 82.3529% | 82.3529% | 100.0000% |


具体F1点差：Bing−5.4545pp、MDN+8.9286pp、GitHub+8.8889pp、Wikipedia+22.2222pp、YouTube不变；五类平均后得到+6.9170pp。

![外层三方法混淆矩阵](F:/Program/VSCode/MyGit/ProxyAnalysis/docs/proxytracer-ptt-full/figures/q4-f1-o1-full-20261117/confusion-JS-JP-LR.png)

### J-S混淆矩阵

| 真类／预测 | Bing | MDN | GitHub | Wikipedia | YouTube |
| --- | --- | --- | --- | --- | --- |
| Bing | 3 | 1 | 0 | 1 | 0 |
| MDN | 0 | 5 | 0 | 0 | 0 |
| GitHub | 0 | 0 | 4 | 1 | 0 |
| Wikipedia | 0 | 5 | 0 | 0 | 0 |
| YouTube | 2 | 0 | 1 | 0 | 7 |


### J-P混淆矩阵

| 真类／预测 | Bing | MDN | GitHub | Wikipedia | YouTube |
| --- | --- | --- | --- | --- | --- |
| Bing | 3 | 0 | 0 | 2 | 0 |
| MDN | 0 | 5 | 0 | 0 | 0 |
| GitHub | 0 | 0 | 4 | 1 | 0 |
| Wikipedia | 0 | 4 | 0 | 1 | 0 |
| YouTube | 3 | 0 | 0 | 0 | 7 |


### LR混淆矩阵

| 真类／预测 | Bing | MDN | GitHub | Wikipedia | YouTube |
| --- | --- | --- | --- | --- | --- |
| Bing | 3 | 0 | 1 | 1 | 0 |
| MDN | 1 | 1 | 0 | 3 | 0 |
| GitHub | 0 | 0 | 4 | 1 | 0 |
| Wikipedia | 1 | 0 | 0 | 4 | 0 |
| YouTube | 0 | 0 | 0 | 0 | 10 |


J-S把5/5个Wikipedia判成MDN；J-P仍有4/5如此。J-P另有2个Bing和1个GitHub判成Wikipedia，3个YouTube判成Bing。MDN本身两模型都5/5正确，所以当前不是MDN类别消失，而是MDN吸收其他类别、Wikipedia与YouTube的新访问泛化不足。

## 8. 与源内结果的关系

| 方法 | 源内90合并F1（fit60） | 外层30 F1（fit90） | 描述性点差（pp） |
| --- | --- | --- | --- |
| JS | 81.3300% | 56.9706% | -24.3594 |
| JP | 85.6323% | 63.8876% | -21.7447 |
| LR | 79.8103% | 66.0952% | -13.7151 |


![源内、外层及主比较区间](F:/Program/VSCode/MyGit/ProxyAnalysis/docs/proxytracer-ptt-full/figures/q4-f1-o1-full-20261117/source-vs-outer-and-primary-CI.png)

源内高分没有在外层复现。最明显的是Wikipedia召回：J-P源内73.33%→外层20%，J-S源内60%→外层0%；YouTube两者100%→70%；MDN反而都到100%。

这些是描述性跨划分对照，不是同一模型的纯因果迁移：训练成员60→90、B更新200→300、训练坐标人口和A负例集合均按final程序改变，测试重复也改变。尚不能仅凭这些表格唯一归因为冷缓存、页面是否完整加载或某个协议阶段，更不能通过回选某内折模型替换正式外层成绩。

## 9. 训练是否正常、是否又发生终态边界消失

| 模型 | 训练正确／90 | 训练宏F1 | 训练CE | 训练MDN召回 | 训练Wiki召回 | 外层宏F1 |
| --- | --- | --- | --- | --- | --- | --- |
| JS | 88 | 97.3214% | 0.070568 | 15/15 | 13/15 | 56.9706% |
| JP | 89 | 98.6652% | 0.032717 | 15/15 | 14/15 | 63.8876% |


A目标从4.343617下降到1.218395；J-S训练loss从1.729711到0.024431，J-P从1.640215到0.019363。

![训练post正常eval轨迹](F:/Program/VSCode/MyGit/ProxyAnalysis/docs/proxytracer-ptt-full/figures/q4-f1-o1-full-20261117/training-normal-eval.png)

J-S从epoch60起MDN保持15/15；J-P也从epoch60起保持15/15。训练Wikipedia终态13/15和14/15，外层却0/5和1/5。规定训练量已完成且训练拟合良好，不能把低外层性能简单解释为没有训练起来；也不能由此证明神经优化已达全局最优。

J-P在epoch90训练F1曾为100%，B100为98.6652%；它只是训练轨迹，未读取对应外层预测，不据此改用epoch90，也未对其他checkpoint重新推理。

## 10. 冻结logits分量揭示的具体竞争

以下仅分析已保存的fusion-head和direct-stat输出，不加载权重、不重新推理、不将分量单独包装成新模型。错误例的margin为“真类−最终错误类”；最终正确但融合头原本错误的例子使用融合头的原错类，其余正确例使用最终最强非真类。

| 内容 | 真类对竞争类 | fusion margin | direct margin | 合计margin | 最终判断 |
| --- | --- | --- | --- | --- | --- |
| https://en.wikipedia.org/wiki/Transmission_Control_Protocol | wikipedia.org vs developer.mozilla.org | +3.1417 | -11.7964 | -8.6547 | developer.mozilla.org |
| youtube_video:aircAruvnKk | youtube.com vs bing.com | +1.7557 | -2.4173 | -0.6616 | bing.com |
| https://www.youtube.com/results?search_query=piano+practice | youtube.com vs bing.com | +0.2586 | -1.2625 | -1.0039 | bing.com |
| https://www.youtube.com/results?search_query=bicycle+maintenance | youtube.com vs bing.com | +2.0648 | -2.7404 | -0.6756 | bing.com |
| https://developer.mozilla.org/en-US/docs/Web/API/Fetch_API | developer.mozilla.org vs wikipedia.org | -2.8879 | +10.0174 | +7.1295 | developer.mozilla.org |


Wikipedia/TCP和三个YouTube错误中，融合头单独argmax是真类，但direct-stat负margin更大，最终变错。Wiki/TCP的margin约为fusion+3.1417、direct−11.7964、相加−8.6547。

反例同样重要：MDN/Fetch_API的融合头误判Wikipedia，强direct-stat信号将其救正；另三个Wikipedia→MDN错误中，fusion方向错误而direct方向相对有利，不能把所有错误归因于direct。

J-P中心化输出范数中位数：fusion **6.2100**，direct **0.8259**；direct最大约 **21.1736**。大多数样本并非direct主导，问题集中在若干响应与竞争关系。因此当前证据不足以支持直接删除direct路径。

![两例冻结margin分解](F:/Program/VSCode/MyGit/ProxyAnalysis/docs/proxytracer-ptt-full/figures/q4-f1-o1-full-20261117/frozen-logit-margin-examples.png)

## 11. 新增只读诊断：一个近常量统计量的外推

为解释上述两个最大direct响应，本报告另外读取了已合法封存的训练post90和测试post30 raw178，按**保存的训练尺度**重放统计变换；不改尺度、不拟合模型、不读pre、不重新执行神经推理。这是看到结果后的探索性解释，不回写正式主比较或其统计检验。

`length.all.p99`原始值：

| 范围 | 实际值与数量 |
|---|---|
| 90训练post | 2796字节87次；2818字节3次 |
| 两个特殊测试post | MDN/Fetch_API、Wikipedia/TCP均4194字节 |
| 保存的log1p标准差 | 0.001406389266 |
| 保存的非恒定floor | 0.001 |
| 两个测试标准化值 | 约+288.031753 |

该维训练近常量；原始约50%的增幅，在极窄训练尺度下成为288个训练标准差。其scale大于0.001，**不是这一维触发floor造成，也不是常数维scale1被误读**。

全178维的训练最大绝对标准化值约9.4340；测试最大约288.0318，但测试每访问最大值的中位数约2.5406。30个测试中3个超过10、2个超过50，说明不是所有访问均全面失配。

这两个特殊访问恰好也是direct中心化范数最大的两个，一个被救对、一个被推错。它支持优先检查**训练支持过窄时的统计坐标外推及分支响应**，但尚未用冻结权重逐维分解证明该单一坐标贡献了全部大logit，也没有独立协议／抓包证据证明4194来自GRO、MTU或某种封装机制。

这些值不是非法输出，不能把训练最大值当成协议上限，更不能通过在这30例上选裁剪阈值或删维来改写本轮结果。

## 12. 概率质量

J-P的最差CE来自Wiki/TCP→MDN（8.6981）和Wiki/Computer_network→MDN（4.7994），两条占其总CE约37.79%。LR的MDN/Fetch_API和Wiki/TCP错误更极端，两条占其总CE约83.82%，因此LR正确数较多而CE最差并不矛盾。

J-P相对J-S的CE、Brier改善应保留；它们没有弥补Wikipedia和YouTube的分类错误。仅做正温度概率校准不能改变argmax，也不能作为提高宏F1的主要修复。当前没有拟合温度或删除任何异常样本。

## 13. 完整性、权限与实际成本

独立核验通过：191份live／archive源码一致；1份A100、2份B300生产资格完整，33份轨迹／B快照及1份A资产逐字节认证；LR使用原90训练post参数及其保存的mu／scale，没有新拟合。

913条日志根事件、78073条展开记录通过，pre仅A训练；测试只投影30个父访问post，test-pre为0。30份测试统计证书绑定同一model seal，声明W6精确重放、正载荷限定和0PCAP重扫，来源raw／W事件hash均一致；本次独立审计未重做原事件提取。

封存次序：model-seal活动 **4710.680176秒** < 首次test读取 **4711.758176秒** < prediction-seal **4725.508176秒** < 标签评分 **4725.555176秒**。10个调度检查点顺序正确，无本轮停止，原失败记录保持。

三方法冻结预测独立重算CM／F1／Accuracy／balanced accuracy／CE／Brier，最大误差6.66e-16。主bootstrap保存分布及95%分位数一致。没有重新训练、加载模型张量或重新神经推理。

| 端点 | 更新数 | 端点总分钟 | 更新平均秒 | 首loss | 终loss |
| --- | --- | --- | --- | --- | --- |
| A | 100 | 27.876 | 16.586 | 4.343617 | 1.218395 |
| JS | 300 | 7.646 | 1.438 | 1.729711 | 0.024431 |
| JP | 300 | 6.685 | 1.253 | 1.640215 | 0.019363 |


累计执行 **78.84分钟（约1小时18分50.5秒）**，包括已封存先导21分13.7秒；正式恢复新增约57.61分钟，含开发、核验和全部数值流程。低于2.4小时预计门及3小时硬限。

整卡采样平均利用率44.14%，峰值98%，峰值显存2795 MiB。两个B的实测耗时不同，不构成配对方法天然更快的证据。

本报告分析活动从2026-11-17 UTC 01:13:56起另计并加到封存执行活动；完成后至用户发问的等待不计活动，未按旧start追计整夜等待。

## 14. 本轮能更新什么判断

1. **配对程序仍有正向点增量。**源内和本次外层都观察到J-P优于匹配J-S，但外层只多修复1个访问、CI触零，不能升级为稳定、显著、普遍的配对优势。
2. **当前基础模型的外层泛化没有解决。**训练拟合好、外层较弱，且JP未超过LR，不能继续用源内85.63%代表实际新访问能力。
3. **有一个可具体核查的结构入口。**统计直接路径绕过预训练表征，在训练近常量统计坐标上可能发生较大外推；已见到伤错和救对两面，不能预设删除它就是答案。
4. **不能据此否定代理关联或全部漂移方法。**此轮并未使用MoE、傅里叶或生成式漂移核，检验的是当前PTT／统计融合的访问级配对预训练程序。

下一步若继续，建议冻结当前训练和30例外层结果，先核对同URL跨重复的统计响应与支路逐维贡献，再设计训练内选择的稳定表示／分支融合对照。不立即增加epoch、换大网络或依据本次外层挑温度／删维；新假设若由这30例形成，后续同批重评不能再被描述成独立新验证。

## 15. 产物入口

- 完整根封存：`outputs/proxytracer-ptt-full/q4-f1/run-01/o1/full/run-01/complete.json`，SHA256 `8f7181a4c230d06dbf13354e4f314c88339b063b8b43341710af2ef5269ace3a`。
- 正式评分：`outputs/proxytracer-ptt-full/q4-f1/run-01/o1/full/run-01/evaluation/scores.json`，SHA256 `d6216dd1e0a808ef412d66645ef50b73210c1b97c11063402184ea5ba61fb50e`。
- 独立核验：`outputs/proxytracer-ptt-full/q4-f1/run-01/o1/full/run-01/closeout/results-audit.json`。
- 探索性冻结输入／logit诊断：`outputs/proxytracer-ptt-full/q4-f1/run-01/o1/full/run-01/analysis/frozen-post-stat-scale-and-logit-diagnostic.json`。
- 本报告与绘图生成：`eval/report_ptt_q4_f1_o1_full_20261117.py`。
- 三份逐访问预测、全部训练轨迹、30份test-stat缓存、bootstrap原分布、原始来源和旧停止均保留。
