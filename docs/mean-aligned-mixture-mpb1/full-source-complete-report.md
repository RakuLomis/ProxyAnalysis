# MPB1：C风险背景与均值对齐混合材料——完整源内实验报告

生成日期：2026-10-29。运行状态：**complete**。

**本轮是原120个源内任务的完整真实query-post评价，不是实际H实验。** 主候选为F-P；名称中的F表示Full-C风险政策，**不表示傅里叶读出**。七臂都使用同一种167维六类LR。

## 1. 研究问题与固定改变

本轮检验：在不改变原生成器、U材料位置、比例及分类器的条件下，将C业务的分类风险从真实目标C扩充为原StrongPost的完整C风险，能否改变P/G生成材料相对真实源post的下游用途。

这是Thin／Full两种C风险与RR／MIX-P／MIX-G三种U风险的2×3设计，另保留原S。同一U列在两种C政策下的x/y/mass逐字节相同，同一C政策在三种U列下的C行也逐字节相同。Full-C改变了C风险的来源、类中心和类内覆盖，不能称为固定C中心的纯样本数干预。

## 2. 数据集、标签和权限

| 项目 | 固定口径 |
| --- | --- |
| 部署 | SS、VLESS、Trojan、VMess四TCP部署 |
| 原采集支持 | 30全局内容×4部署×4重复，共480次登记访问 |
| 源内任务 | 60个父角色各两个原源内任务，共120 |
| 每任务源训练 | 两源部署，18训练内容、144真实访问，六业务均合法 |
| 伪目标C | 四业务、12内容、48真实访问 |
| 合法源U材料 | 两业务、六内容、48源父；原P/G各384个M8视图 |
| 禁止目标U训练 | 24次访问的两侧数值均禁用 |
| 源内query | 每任务六内容24访问，U8／C16 |
| 去重query支持 | 18个全局内容、288次不同登记访问 |
| 分类单位 | 一次父访问，不是单flow、PCAP碎片或生成视图 |

| 类号 | domain | activity |
| --- | --- | --- |
| 0 | bing.com | 搜索结果浏览 |
| 1 | developer.mozilla.org | 文档浏览 |
| 2 | github.com | 仓库浏览 |
| 3 | wikipedia.org | 文章浏览 |
| 4 | youtube.com | 搜索结果浏览 |
| 5 | youtube.com | 视频播放 |

同内容的协议副本、全部重复、两侧及内部连接整体划分；报告实际测试部署使用query_deployment，role_target仅组织父角色。协议身份、IP、端口、SNI、URL字符串和访问键均不是数值分类输入。

本轮只消费已经认证的RR/S/P/G训练包与旧模型，不新增NATIVE、源同父身份或source-post-flow能力，不重新生成M8。源C本来就是合法资源，且此前参与过尺度和CORAL；MPB1改变的是显式分类风险，不是首次获得源C观测。

U三列不新增source-raw U。RR-U仍为原CORAL＋Post-delta，不能替换成S的plain CORAL。只有独立S参照保留其既有source-raw U与CORAL U风险。实际H、query-pre和目标U训练数值保持关闭。

## 3. 七臂完整矩阵

| 方法 | C政策 | U政策 | C行 | U行 | 总行 | 来源 |
| --- | --- | --- | ---: | ---: | ---: | --- |
| T-RR | Thin | 原RR | 48 | 48 | 96 | 复用原RR |
| T-P | Thin | 0.5 RR＋0.5 P混合风险 | 48 | 432 | 480 | 复用原SPB1 MIX-P |
| T-G | Thin | 0.5 RR＋0.5 G混合风险 | 48 | 432 | 480 | 新LR |
| F-RR | Full S-C | 原RR | 240 | 48 | 288 | 新LR |
| F-P | Full S-C | 0.5 RR＋0.5 P混合风险 | 240 | 432 | 672 | 主候选、新LR |
| F-G | Full S-C | 0.5 RR＋0.5 G混合风险 | 240 | 432 | 672 | 新LR |
| S | 原Full S-C | 原source-raw＋CORAL U | 240 | 96 | 336 | 原StrongPost |

这里的0.5/0.5是两个样本集在风险中的质量分配，**不是两个向量取中点**。因此MIX-P／MIX-G无需知道哪一个RR父对应哪一个生成父；没有新源同父监督。

### 3.1 精确质量

| 风险槽 | 行数 | 每行质量 | 总质量 |
| --- | ---: | ---: | ---: |
| Thin目标C | 48 | 1/72 | 2/3 |
| Full源原post C | 96 | 1/576 | 1/6 |
| Full源CORAL C | 96 | 1/576 | 1/6 |
| Full目标C | 48 | 1/144 | 1/3 |
| RR列的RR-U | 48 | 1/144 | 1/3 |
| P/G混合列的RR-U | 48 | 1/288 | 1/6 |
| P/G混合列的原M8 U | 384 | 1/2304 | 1/6 |

每臂总质量1、每类1/6。Full-C用原S子集直接替换Thin-C，没有保留Thin的目标C每行1/72后再追加源C；CORAL96行是同96次源C访问的变换视图，240个C计算行来自144次真实访问，不是240次独立采集。损失不再除行数或父数。

### 3.2 类别位置与风险一致性

$$\mu^{Full}_{C,y}=0.25\mu^{source}_{C,y}+0.25\mu^{CORAL}_{C,y}+0.5\mu^{target}_{C,y}.$$

U侧P/G原类中心已与RR对齐，0.5/0.5风险混合继续保持该U中心。C侧Full相对Thin的中心移动会实际进入分类风险，相关向量和来源账本随材料封存。

## 4. 模型、配置和数值政策

$$\ell(x)=Wx+b,\qquad J=\sum_iw_iCE(\ell(x_i),y_i)+0.0025\|W\|_F^2.$$

| 项目 | 固定设置 |
| --- | --- |
| 表示 | Z167-POS＝H96＋T11＋Q60-POS |
| 分类器 | 六类多项LR，6×167权重及6维bias |
| 正则 | 原t=4对应有效L2为0.0025；bias不惩罚；t不是新温度 |
| 混合强度 | beta＝0.5，无网格或query选参 |
| 环境 | Pytorch312，先pandas/Arrow再Torch，依赖版本不变 |
| 计算 | 确定性CUDA float64，标签long，4个有界CUDA streams |
| 求解 | 原零初始化／可逆预条件化，1024 LBFGS＋最多32 Newton |
| 预算 | 4000迭代／20000函数评价，原坐标梯度≤1e−5 |
| 独立验收 | 目标及梯度重放误差<1e−10 |
| 推理 | 真实post167维→原mu/scale→冻结LR→六类概率 |

288/672行只是在独立MPB1风险验收中登记的新尺寸，不改变CE、L2或数值门。不新增RFF、MoE、GAN、margin保护、分块正则、测试归一化或新的特征。

## 5. 实施步骤与实际规模

1. P0从已完成SPB1回执认证原训练包、参数及sidecar；冻结120任务和f0/inner0四角色×三mask先导。
2. P1完成三mask材料合成、Full-C来源/质量、S重组、相同C/U槽位、672行风险及封存门验收；12任务48个新LR、36个旧参照原风险重放，真实query关闭。
3. 完整合同继承所有已发生活动，核验复用先导；其余108任务补432个新LR、324个旧端点。
4. 全120×7＝840端点统一封存后读取真实query-post，七臂统一冻结前向。
5. 全20160条无标签预测封存后，读取原源内query标签，完整六类统一评分。
6. 执行预登记五项家族、C代价、分项和错误分析，独立统计重放及报告封存。

总科学新模型登记：**480**（计划480＝48先导＋432完整补齐）；本次完整执行实际新增拟合：**432**；旧模型参照360。“480个本轮新科学端点”与“完整阶段再拟合432次”不可混写。

每臂2880条角色访问事件，其中U960/C1920；七臂合计20160条预测。18内容、288不同query访问的独立支持没有因任务、模型或M8扩充。

## 6. 七臂全部主要结果

| 方法 | U F1（%） | C F1（%） | 全六类F1（%） | U准确率（%） | C准确率（%） |
| --- | --- | --- | --- | --- | --- |
| T-RR | 78.5287 | 81.2373 | 80.3345 | 74.3750 | 83.5417 |
| T-P | 79.8434 | 81.3628 | 80.8564 | 77.1875 | 82.8646 |
| T-G | 79.6447 | 80.7393 | 80.3744 | 77.8125 | 81.7188 |
| F-RR | 77.8398 | 84.6158 | 82.3571 | 70.5208 | 88.8542 |
| F-P | 80.6743 | 85.8471 | 84.1229 | 74.7917 | 89.2188 |
| F-G | 79.6173 | 85.3824 | 83.4607 | 74.8958 | 88.1771 |
| S | 78.0415 | 84.9400 | 82.6405 | 71.1458 | 88.9583 |

F1／准确率展示为百分比。先从完整六类混淆矩阵计算U/C指标，再按实际部署×mask等权汇总。C→U误报影响U precision，不能将U-F1当作仅两个U业务之间的二分类。

### 6.1 概率质量

| 方法 | U CE | C CE | 全类CE | U Brier | C Brier | 全类Brier |
| --- | --- | --- | --- | --- | --- | --- |
| T-RR | 0.884085 | 0.536154 | 0.652131 | 0.385312 | 0.245173 | 0.291886 |
| T-P | 0.771373 | 0.534475 | 0.613441 | 0.342184 | 0.254194 | 0.283524 |
| T-G | 0.670659 | 0.584516 | 0.613230 | 0.331248 | 0.279356 | 0.296654 |
| F-RR | 0.993276 | 0.394528 | 0.594111 | 0.444020 | 0.176031 | 0.265361 |
| F-P | 0.845998 | 0.394043 | 0.544695 | 0.385280 | 0.173171 | 0.243874 |
| F-G | 0.741440 | 0.423874 | 0.529729 | 0.373126 | 0.192398 | 0.252640 |
| S | 0.920352 | 0.396259 | 0.570957 | 0.430066 | 0.176505 | 0.261025 |

CE/Brier越低越好。F1、概率质量及正确/错误预测置信度均保留；不要求它们机械同步。

## 7. 五项确认性比较与交互

| 比较 | 候选 | 参照 | 差值（百分点） | 区间下界（百分点） | 区间上界（百分点） | 严格为正 | 严格为负 | 交互对照 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| M1-F-P-vs-F-RR | F-P | F-RR | 2.8345 | 0.9485 | 4.7861 | 是 | 否 | 否 |
| M2-F-P-vs-S | F-P | S | 2.6328 | 0.8016 | 4.7570 | 是 | 否 | 否 |
| M3-F-P-vs-F-G | F-P | F-G | 1.0570 | -0.1710 | 2.4097 | 否 | 否 | 否 |
| M4-F-P-vs-T-P | F-P | T-P | 0.8309 | -0.3176 | 2.0881 | 否 | 否 | 否 |
| M5-C-policy-by-P-augmentation-interaction | [F-P minus F-RR] | [T-P minus T-RR] | 1.5198 | 0.0451 | 2.9808 | 是 | 否 | 是 |

五项为F-P−F-RR、F-P−S、F-P−F-G、F-P−T-P，以及：

$$\Delta_{\mathrm{interaction}}=[F1_U(\mathrm{F-P})-F1_U(\mathrm{F-RR})]-[F1_U(\mathrm{T-P})-F1_U(\mathrm{T-RR})].$$

10000次业务分层的共享全局内容簇bootstrap，seed=2026102903，五项Bonferroni双侧99%区间。表中估计和区间以百分点展示。交互由同一重采样的四列直接组合，不相减两条独立区间。

| 比较 | 交互对照 | 组合项 |
| --- | --- | --- |
| M1-F-P-vs-F-RR | 否 | {"F-P": 1.0, "F-RR": -1.0} |
| M2-F-P-vs-S | 否 | {"F-P": 1.0, "S": -1.0} |
| M3-F-P-vs-F-G | 否 | {"F-G": -1.0, "F-P": 1.0} |
| M4-F-P-vs-T-P | 否 | {"F-P": 1.0, "T-P": -1.0} |
| M5-C-policy-by-P-augmentation-interaction | 是 | {"F-P": 1.0, "F-RR": -1.0, "T-P": -1.0, "T-RR": 1.0} |

- Full-C下P增广相对RR：家族区间整体为正。
- 相对StrongPost：家族区间整体为正。
- Full-C下P相对G：区间包含或接触零，尚未建立可靠正增量。
- 相同P混合下Full-C相对Thin-C：区间包含或接触零，尚未建立可靠正增量。
- P相对RR的增量是否随C风险政策增强：家族区间整体为正。

未可靠超过F-G时，精确目标C对应相对组级生成控制的新增贡献仍未建立。

若同时满足上述整体效力与C实践范围，可保留固定F-P作为后续实际H独立合同候选；这仍不是已完成H验证。

## 8. 部署、业务、mask和完整混淆矩阵

### 8.1 实际query部署

| 方法 | 实际query部署 | U F1（%） | C F1（%） | 全六类F1（%） | U CE | U Brier |
| --- | --- | --- | --- | --- | --- | --- |
| F-G | shadowsocks | 74.3091 | 86.1310 | 82.1903 | 0.828406 | 0.460406 |
| F-G | trojan | 82.6421 | 88.8778 | 86.7992 | 0.570375 | 0.304181 |
| F-G | vless | 78.5346 | 80.5021 | 79.8462 | 0.898008 | 0.404612 |
| F-G | vmess | 82.9834 | 86.0189 | 85.0071 | 0.668971 | 0.323305 |
| F-P | shadowsocks | 78.5693 | 86.4175 | 83.8014 | 0.866785 | 0.459355 |
| F-P | trojan | 85.4155 | 89.7196 | 88.2849 | 0.608874 | 0.295239 |
| F-P | vless | 77.8858 | 81.2899 | 80.1552 | 1.088304 | 0.438918 |
| F-P | vmess | 80.8267 | 85.9615 | 84.2499 | 0.820030 | 0.347609 |
| F-RR | shadowsocks | 73.4768 | 83.5451 | 80.1890 | 1.113010 | 0.530695 |
| F-RR | trojan | 82.2506 | 89.0599 | 86.7902 | 0.707106 | 0.332880 |
| F-RR | vless | 75.7242 | 79.4767 | 78.2259 | 1.209473 | 0.506243 |
| F-RR | vmess | 79.9075 | 86.3814 | 84.2234 | 0.943516 | 0.406261 |
| S | shadowsocks | 71.0623 | 83.4381 | 79.3128 | 1.176256 | 0.575421 |
| S | trojan | 84.0668 | 90.2599 | 88.1955 | 0.618140 | 0.309225 |
| S | vless | 78.6736 | 79.9025 | 79.4928 | 1.039480 | 0.421604 |
| S | vmess | 78.3634 | 86.1596 | 83.5608 | 0.847531 | 0.414016 |
| T-G | shadowsocks | 76.5298 | 77.6583 | 77.2821 | 0.778112 | 0.423594 |
| T-G | trojan | 80.0919 | 85.3652 | 83.6075 | 0.550193 | 0.292168 |
| T-G | vless | 78.3697 | 76.8342 | 77.3460 | 0.761797 | 0.324466 |
| T-G | vmess | 83.5872 | 83.0995 | 83.2621 | 0.592535 | 0.284763 |
| T-P | shadowsocks | 76.7290 | 78.8861 | 78.1671 | 0.829903 | 0.446542 |
| T-P | trojan | 83.0806 | 86.5376 | 85.3853 | 0.572827 | 0.267396 |
| T-P | vless | 78.4535 | 76.1971 | 76.9492 | 0.915905 | 0.346642 |
| T-P | vmess | 81.1106 | 83.8306 | 82.9239 | 0.766857 | 0.308157 |
| T-RR | shadowsocks | 71.9608 | 77.0164 | 75.3312 | 1.037915 | 0.505850 |
| T-RR | trojan | 83.5799 | 86.7554 | 85.6969 | 0.655499 | 0.283036 |
| T-RR | vless | 78.9480 | 77.7804 | 78.1696 | 0.981026 | 0.386163 |
| T-RR | vmess | 79.6263 | 83.3972 | 82.1403 | 0.861902 | 0.366199 |

### 8.2 六业务分项

| 方法 | 范围 | 业务 | 类号 | F1（%） | 准确率（%） | CE | Brier | correct | errors | prediction_events |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| F-G | C | bing.com::search_results_view | 0 | 84.4137 | 82.1875 | 0.714760 | 0.306404 | 32.875000 | 7.125000 | 40 |
| F-G | U | bing.com::search_results_view | 0 | 84.1648 | 78.7500 | 0.774928 | 0.369350 | 31.500000 | 8.500000 | 40 |
| F-G | C | developer.mozilla.org::document_view | 1 | 71.7816 | 80.6250 | 0.565258 | 0.287169 | 32.250000 | 7.750000 | 40 |
| F-G | U | developer.mozilla.org::document_view | 1 | 67.3797 | 61.2500 | 1.126414 | 0.583673 | 24.500000 | 15.500000 | 40 |
| F-G | C | github.com::repository_view | 2 | 95.7761 | 93.1250 | 0.348490 | 0.123683 | 37.250000 | 2.750000 | 40 |
| F-G | U | github.com::repository_view | 2 | 91.9827 | 89.3750 | 0.422009 | 0.163675 | 35.750000 | 4.250000 | 40 |
| F-G | C | wikipedia.org::article_view | 3 | 77.9850 | 81.8750 | 0.577915 | 0.284962 | 32.750000 | 7.250000 | 40 |
| F-G | U | wikipedia.org::article_view | 3 | 59.9770 | 53.7500 | 1.287601 | 0.638196 | 21.500000 | 18.500000 | 40 |
| F-G | C | youtube.com::search_results_view | 4 | 90.2503 | 96.5625 | 0.157632 | 0.069677 | 38.625000 | 1.375000 | 40 |
| F-G | U | youtube.com::search_results_view | 4 | 89.6906 | 87.5000 | 0.335361 | 0.183557 | 35.000000 | 5.000000 | 40 |
| F-G | C | youtube.com::video_playback | 5 | 92.0879 | 94.6875 | 0.179190 | 0.082490 | 37.875000 | 2.125000 | 40 |
| F-G | U | youtube.com::video_playback | 5 | 84.5089 | 78.7500 | 0.502326 | 0.300306 | 31.500000 | 8.500000 | 40 |
| F-P | C | bing.com::search_results_view | 0 | 84.6307 | 82.5000 | 0.647192 | 0.288568 | 33.000000 | 7.000000 | 40 |
| F-P | U | bing.com::search_results_view | 0 | 86.4293 | 80.6250 | 0.843227 | 0.362794 | 32.250000 | 7.750000 | 40 |
| F-P | C | developer.mozilla.org::document_view | 1 | 73.6657 | 82.1875 | 0.517366 | 0.259336 | 32.875000 | 7.125000 | 40 |
| F-P | U | developer.mozilla.org::document_view | 1 | 64.6184 | 56.2500 | 1.316905 | 0.607406 | 22.500000 | 17.500000 | 40 |
| F-P | C | github.com::repository_view | 2 | 95.3540 | 94.0625 | 0.351902 | 0.110941 | 37.625000 | 2.375000 | 40 |
| F-P | U | github.com::repository_view | 2 | 91.7873 | 88.1250 | 0.508120 | 0.208733 | 35.250000 | 4.750000 | 40 |
| F-P | C | wikipedia.org::article_view | 3 | 77.9640 | 82.5000 | 0.590420 | 0.272047 | 33.000000 | 7.000000 | 40 |
| F-P | U | wikipedia.org::article_view | 3 | 68.7842 | 59.3750 | 1.556518 | 0.638431 | 23.750000 | 16.250000 | 40 |
| F-P | C | youtube.com::search_results_view | 4 | 89.9009 | 97.5000 | 0.108227 | 0.044127 | 39.000000 | 1.000000 | 40 |
| F-P | U | youtube.com::search_results_view | 4 | 92.1098 | 90.6250 | 0.254246 | 0.134873 | 36.250000 | 3.750000 | 40 |
| F-P | C | youtube.com::video_playback | 5 | 93.5675 | 96.5625 | 0.149149 | 0.064008 | 38.625000 | 1.375000 | 40 |
| F-P | U | youtube.com::video_playback | 5 | 80.3169 | 73.7500 | 0.596973 | 0.359445 | 29.500000 | 10.500000 | 40 |
| F-RR | C | bing.com::search_results_view | 0 | 83.1813 | 83.1250 | 0.554862 | 0.266931 | 33.250000 | 6.750000 | 40 |
| F-RR | U | bing.com::search_results_view | 0 | 81.2730 | 74.3750 | 1.055631 | 0.429994 | 29.750000 | 10.250000 | 40 |
| F-RR | C | developer.mozilla.org::document_view | 1 | 72.9242 | 80.9375 | 0.578579 | 0.277530 | 32.375000 | 7.625000 | 40 |
| F-RR | U | developer.mozilla.org::document_view | 1 | 57.3183 | 45.6250 | 1.691296 | 0.772960 | 18.250000 | 21.750000 | 40 |
| F-RR | C | github.com::repository_view | 2 | 94.4630 | 93.4375 | 0.343622 | 0.115707 | 37.375000 | 2.625000 | 40 |
| F-RR | U | github.com::repository_view | 2 | 91.5772 | 86.8750 | 0.620731 | 0.235041 | 34.750000 | 5.250000 | 40 |
| F-RR | C | wikipedia.org::article_view | 3 | 76.2839 | 82.1875 | 0.618961 | 0.277343 | 32.875000 | 7.125000 | 40 |
| F-RR | U | wikipedia.org::article_view | 3 | 67.6850 | 58.1250 | 1.590483 | 0.658933 | 23.250000 | 16.750000 | 40 |
| F-RR | C | youtube.com::search_results_view | 4 | 89.3010 | 97.1875 | 0.119663 | 0.053094 | 38.875000 | 1.125000 | 40 |
| F-RR | U | youtube.com::search_results_view | 4 | 87.4652 | 84.3750 | 0.406311 | 0.215474 | 33.750000 | 6.250000 | 40 |
| F-RR | C | youtube.com::video_playback | 5 | 91.5412 | 96.2500 | 0.151481 | 0.065580 | 38.500000 | 1.500000 | 40 |
| F-RR | U | youtube.com::video_playback | 5 | 81.7201 | 73.7500 | 0.595205 | 0.351717 | 29.500000 | 10.500000 | 40 |
| S | C | bing.com::search_results_view | 0 | 83.6695 | 82.1875 | 0.578712 | 0.276227 | 32.875000 | 7.125000 | 40 |
| S | U | bing.com::search_results_view | 0 | 80.7452 | 73.1250 | 0.968902 | 0.441447 | 29.250000 | 10.750000 | 40 |
| S | C | developer.mozilla.org::document_view | 1 | 72.8211 | 82.1875 | 0.552242 | 0.272812 | 32.875000 | 7.125000 | 40 |
| S | U | developer.mozilla.org::document_view | 1 | 59.4032 | 48.1250 | 1.503047 | 0.712645 | 19.250000 | 20.750000 | 40 |
| S | C | github.com::repository_view | 2 | 94.3243 | 93.7500 | 0.342076 | 0.111039 | 37.500000 | 2.500000 | 40 |
| S | U | github.com::repository_view | 2 | 90.8568 | 86.2500 | 0.576843 | 0.240412 | 34.500000 | 5.500000 | 40 |
| S | C | wikipedia.org::article_view | 3 | 76.7875 | 82.5000 | 0.632511 | 0.277491 | 33.000000 | 7.000000 | 40 |
| S | U | wikipedia.org::article_view | 3 | 64.5258 | 54.3750 | 1.606879 | 0.710260 | 21.750000 | 18.250000 | 40 |
| S | C | youtube.com::search_results_view | 4 | 89.5433 | 96.5625 | 0.123761 | 0.056946 | 38.625000 | 1.375000 | 40 |
| S | U | youtube.com::search_results_view | 4 | 88.1998 | 86.2500 | 0.317030 | 0.165920 | 34.500000 | 5.500000 | 40 |
| S | C | youtube.com::video_playback | 5 | 92.4943 | 96.5625 | 0.148254 | 0.064514 | 38.625000 | 1.375000 | 40 |
| S | U | youtube.com::video_playback | 5 | 84.5184 | 78.7500 | 0.549407 | 0.309715 | 31.500000 | 8.500000 | 40 |
| T-G | C | bing.com::search_results_view | 0 | 75.7376 | 70.9375 | 1.112472 | 0.474835 | 28.375000 | 11.625000 | 40 |
| T-G | U | bing.com::search_results_view | 0 | 81.1570 | 78.7500 | 0.753866 | 0.369484 | 31.500000 | 8.500000 | 40 |
| T-G | C | developer.mozilla.org::document_view | 1 | 66.5186 | 73.4375 | 0.732942 | 0.380595 | 29.375000 | 10.625000 | 40 |
| T-G | U | developer.mozilla.org::document_view | 1 | 67.5346 | 66.8750 | 0.998096 | 0.507585 | 26.750000 | 13.250000 | 40 |
| T-G | C | github.com::repository_view | 2 | 94.1906 | 91.5625 | 0.335318 | 0.143247 | 36.625000 | 3.375000 | 40 |
| T-G | U | github.com::repository_view | 2 | 94.0545 | 93.7500 | 0.314522 | 0.111779 | 37.500000 | 2.500000 | 40 |
| T-G | C | wikipedia.org::article_view | 3 | 70.8657 | 72.5000 | 0.767788 | 0.400188 | 29.000000 | 11.000000 | 40 |
| T-G | U | wikipedia.org::article_view | 3 | 63.3469 | 58.1250 | 1.196377 | 0.579055 | 23.250000 | 16.750000 | 40 |
| T-G | C | youtube.com::search_results_view | 4 | 86.5575 | 91.5625 | 0.285160 | 0.135464 | 36.625000 | 3.375000 | 40 |
| T-G | U | youtube.com::search_results_view | 4 | 91.4110 | 92.5000 | 0.204626 | 0.102468 | 37.000000 | 3.000000 | 40 |
| T-G | C | youtube.com::video_playback | 5 | 90.5659 | 90.3125 | 0.273413 | 0.141810 | 36.125000 | 3.875000 | 40 |
| T-G | U | youtube.com::video_playback | 5 | 80.3638 | 76.8750 | 0.556468 | 0.317116 | 30.750000 | 9.250000 | 40 |
| T-P | C | bing.com::search_results_view | 0 | 76.4272 | 70.3125 | 0.952984 | 0.432136 | 28.125000 | 11.875000 | 40 |
| T-P | U | bing.com::search_results_view | 0 | 80.9597 | 76.8750 | 0.857631 | 0.385392 | 30.750000 | 9.250000 | 40 |
| T-P | C | developer.mozilla.org::document_view | 1 | 67.3845 | 75.0000 | 0.692943 | 0.351021 | 30.000000 | 10.000000 | 40 |
| T-P | U | developer.mozilla.org::document_view | 1 | 67.7752 | 63.7500 | 1.192657 | 0.523338 | 25.500000 | 14.500000 | 40 |
| T-P | C | github.com::repository_view | 2 | 93.7014 | 93.1250 | 0.293939 | 0.116361 | 37.250000 | 2.750000 | 40 |
| T-P | U | github.com::repository_view | 2 | 93.8981 | 91.8750 | 0.367900 | 0.139165 | 36.750000 | 3.250000 | 40 |
| T-P | C | wikipedia.org::article_view | 3 | 71.4469 | 74.6875 | 0.775441 | 0.381249 | 29.875000 | 10.125000 | 40 |
| T-P | U | wikipedia.org::article_view | 3 | 65.2529 | 58.1250 | 1.486383 | 0.594779 | 23.250000 | 16.750000 | 40 |
| T-P | C | youtube.com::search_results_view | 4 | 86.5185 | 92.1875 | 0.232101 | 0.120338 | 36.875000 | 3.125000 | 40 |
| T-P | U | youtube.com::search_results_view | 4 | 92.7056 | 97.5000 | 0.133170 | 0.055435 | 39.000000 | 1.000000 | 40 |
| T-P | C | youtube.com::video_playback | 5 | 92.6986 | 91.8750 | 0.259445 | 0.124057 | 36.750000 | 3.250000 | 40 |
| T-P | U | youtube.com::video_playback | 5 | 78.4690 | 75.0000 | 0.590496 | 0.354997 | 30.000000 | 10.000000 | 40 |
| T-RR | C | bing.com::search_results_view | 0 | 77.0941 | 73.7500 | 0.841499 | 0.395706 | 29.500000 | 10.500000 | 40 |
| T-RR | U | bing.com::search_results_view | 0 | 77.9002 | 73.1250 | 1.017048 | 0.438040 | 29.250000 | 10.750000 | 40 |
| T-RR | C | developer.mozilla.org::document_view | 1 | 67.3280 | 75.6250 | 0.758239 | 0.358841 | 30.250000 | 9.750000 | 40 |
| T-RR | U | developer.mozilla.org::document_view | 1 | 63.2028 | 56.2500 | 1.500054 | 0.640336 | 22.500000 | 17.500000 | 40 |
| T-RR | C | github.com::repository_view | 2 | 93.7270 | 93.4375 | 0.296085 | 0.112402 | 37.375000 | 2.625000 | 40 |
| T-RR | U | github.com::repository_view | 2 | 92.8209 | 89.3750 | 0.451427 | 0.157525 | 35.750000 | 4.250000 | 40 |
| T-RR | C | wikipedia.org::article_view | 3 | 69.7171 | 71.8750 | 0.831050 | 0.386541 | 28.750000 | 11.250000 | 40 |
| T-RR | U | wikipedia.org::article_view | 3 | 65.8252 | 58.7500 | 1.517894 | 0.620504 | 23.500000 | 16.500000 | 40 |
| T-RR | C | youtube.com::search_results_view | 4 | 86.7414 | 93.4375 | 0.238490 | 0.106030 | 37.375000 | 2.625000 | 40 |
| T-RR | U | youtube.com::search_results_view | 4 | 91.4765 | 93.7500 | 0.201542 | 0.099369 | 37.500000 | 2.500000 | 40 |
| T-RR | C | youtube.com::video_playback | 5 | 92.8164 | 93.1250 | 0.251562 | 0.111520 | 37.250000 | 2.750000 | 40 |
| T-RR | U | youtube.com::video_playback | 5 | 79.9469 | 75.0000 | 0.616548 | 0.356098 | 30.000000 | 10.000000 | 40 |

### 8.3 C/U遮蔽组

| 方法 | mask | U F1（%） | C F1（%） | U CE | U Brier |
| --- | --- | --- | --- | --- | --- |
| F-G | G0 | 90.8366 | 81.8029 | 0.378685 | 0.173616 |
| F-G | G1 | 72.0709 | 88.5554 | 1.031265 | 0.503773 |
| F-G | G2 | 75.9443 | 85.7889 | 0.814370 | 0.441989 |
| F-P | G0 | 91.9486 | 82.1521 | 0.381183 | 0.171803 |
| F-P | G1 | 77.6068 | 89.9319 | 1.199872 | 0.500613 |
| F-P | G2 | 72.4677 | 85.4574 | 0.956939 | 0.483425 |
| F-RR | G0 | 89.5212 | 81.4735 | 0.513521 | 0.225258 |
| F-RR | G1 | 74.4790 | 88.2713 | 1.323057 | 0.544464 |
| F-RR | G2 | 69.5192 | 84.1025 | 1.143251 | 0.562338 |
| S | G0 | 89.5283 | 82.1151 | 0.446937 | 0.203166 |
| S | G1 | 72.6355 | 88.0323 | 1.287891 | 0.575854 |
| S | G2 | 71.9608 | 84.6726 | 1.026227 | 0.511180 |
| T-G | G0 | 92.7327 | 76.1946 | 0.259574 | 0.107123 |
| T-G | G1 | 72.2520 | 86.5090 | 0.975121 | 0.474269 |
| T-G | G2 | 73.9492 | 79.5144 | 0.777282 | 0.412351 |
| T-P | G0 | 93.3019 | 77.2777 | 0.250535 | 0.097300 |
| T-P | G1 | 73.1063 | 86.8837 | 1.172007 | 0.490086 |
| T-P | G2 | 73.1221 | 79.9271 | 0.891577 | 0.439168 |
| T-RR | G0 | 92.1487 | 76.2814 | 0.326485 | 0.128447 |
| T-RR | G1 | 71.8627 | 86.7065 | 1.267471 | 0.529272 |
| T-RR | G2 | 71.5748 | 80.7242 | 1.058301 | 0.498217 |

### 8.4 完整六类混淆矩阵

完整长表保存每个部署×mask×方法的六类真实／预测计数：[confusion-matrices.csv](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/mean-aligned-mixture-mpb1/run-01/full/statistics/confusion-matrices.csv)。其角色事件计数不得称为新增独立访问；下表若提供总体矩阵摘要，按原统计口径展示。

| 方法 | 实际query部署 | mask | truth | 单元数 |
| --- | --- | --- | --- | --- |
| F-G | shadowsocks | G0 | 0.000000 | 34 |
| F-G | shadowsocks | G0 | 0.000000 | 2 |
| F-G | shadowsocks | G0 | 0.000000 | 0 |
| F-G | shadowsocks | G0 | 0.000000 | 2 |
| F-G | shadowsocks | G0 | 0.000000 | 0 |
| F-G | shadowsocks | G0 | 0.000000 | 2 |
| F-G | shadowsocks | G0 | 1.000000 | 2 |
| F-G | shadowsocks | G0 | 1.000000 | 34 |
| F-G | shadowsocks | G0 | 1.000000 | 0 |
| F-G | shadowsocks | G0 | 1.000000 | 4 |
| F-G | shadowsocks | G0 | 1.000000 | 0 |
| F-G | shadowsocks | G0 | 1.000000 | 0 |
| F-G | shadowsocks | G0 | 2.000000 | 3 |
| F-G | shadowsocks | G0 | 2.000000 | 1 |
| F-G | shadowsocks | G0 | 2.000000 | 34 |
| F-G | shadowsocks | G0 | 2.000000 | 0 |
| F-G | shadowsocks | G0 | 2.000000 | 1 |
| F-G | shadowsocks | G0 | 2.000000 | 1 |
| F-G | shadowsocks | G0 | 3.000000 | 0 |
| F-G | shadowsocks | G0 | 3.000000 | 10 |
| F-G | shadowsocks | G0 | 3.000000 | 0 |
| F-G | shadowsocks | G0 | 3.000000 | 29 |
| F-G | shadowsocks | G0 | 3.000000 | 1 |
| F-G | shadowsocks | G0 | 3.000000 | 0 |
| F-G | shadowsocks | G0 | 4.000000 | 0 |
| F-G | shadowsocks | G0 | 4.000000 | 0 |
| F-G | shadowsocks | G0 | 4.000000 | 0 |
| F-G | shadowsocks | G0 | 4.000000 | 0 |
| F-G | shadowsocks | G0 | 4.000000 | 38 |
| F-G | shadowsocks | G0 | 4.000000 | 2 |
| F-G | shadowsocks | G0 | 5.000000 | 0 |
| F-G | shadowsocks | G0 | 5.000000 | 0 |
| F-G | shadowsocks | G0 | 5.000000 | 0 |
| F-G | shadowsocks | G0 | 5.000000 | 0 |
| F-G | shadowsocks | G0 | 5.000000 | 1 |
| F-G | shadowsocks | G0 | 5.000000 | 39 |
| F-P | shadowsocks | G0 | 0.000000 | 34 |
| F-P | shadowsocks | G0 | 0.000000 | 2 |
| F-P | shadowsocks | G0 | 0.000000 | 0 |
| F-P | shadowsocks | G0 | 0.000000 | 4 |
| F-P | shadowsocks | G0 | 0.000000 | 0 |
| F-P | shadowsocks | G0 | 0.000000 | 0 |
| F-P | shadowsocks | G0 | 1.000000 | 2 |
| F-P | shadowsocks | G0 | 1.000000 | 37 |
| F-P | shadowsocks | G0 | 1.000000 | 0 |
| F-P | shadowsocks | G0 | 1.000000 | 1 |
| F-P | shadowsocks | G0 | 1.000000 | 0 |
| F-P | shadowsocks | G0 | 1.000000 | 0 |
| F-P | shadowsocks | G0 | 2.000000 | 3 |
| F-P | shadowsocks | G0 | 2.000000 | 1 |
| F-P | shadowsocks | G0 | 2.000000 | 33 |
| F-P | shadowsocks | G0 | 2.000000 | 0 |
| F-P | shadowsocks | G0 | 2.000000 | 0 |
| F-P | shadowsocks | G0 | 2.000000 | 3 |
| F-P | shadowsocks | G0 | 3.000000 | 0 |
| F-P | shadowsocks | G0 | 3.000000 | 13 |
| F-P | shadowsocks | G0 | 3.000000 | 0 |
| F-P | shadowsocks | G0 | 3.000000 | 27 |
| F-P | shadowsocks | G0 | 3.000000 | 0 |
| F-P | shadowsocks | G0 | 3.000000 | 0 |
| F-P | shadowsocks | G0 | 4.000000 | 0 |
| F-P | shadowsocks | G0 | 4.000000 | 0 |
| F-P | shadowsocks | G0 | 4.000000 | 0 |
| F-P | shadowsocks | G0 | 4.000000 | 0 |
| F-P | shadowsocks | G0 | 4.000000 | 36 |
| F-P | shadowsocks | G0 | 4.000000 | 4 |
| F-P | shadowsocks | G0 | 5.000000 | 0 |
| F-P | shadowsocks | G0 | 5.000000 | 0 |
| F-P | shadowsocks | G0 | 5.000000 | 0 |
| F-P | shadowsocks | G0 | 5.000000 | 1 |
| F-P | shadowsocks | G0 | 5.000000 | 0 |
| F-P | shadowsocks | G0 | 5.000000 | 39 |
| F-RR | shadowsocks | G0 | 0.000000 | 31 |
| F-RR | shadowsocks | G0 | 0.000000 | 4 |
| F-RR | shadowsocks | G0 | 0.000000 | 0 |
| F-RR | shadowsocks | G0 | 0.000000 | 2 |
| F-RR | shadowsocks | G0 | 0.000000 | 0 |
| F-RR | shadowsocks | G0 | 0.000000 | 3 |
| F-RR | shadowsocks | G0 | 1.000000 | 4 |
| F-RR | shadowsocks | G0 | 1.000000 | 36 |
| F-RR | shadowsocks | G0 | 1.000000 | 0 |
| F-RR | shadowsocks | G0 | 1.000000 | 0 |
| F-RR | shadowsocks | G0 | 1.000000 | 0 |
| F-RR | shadowsocks | G0 | 1.000000 | 0 |
| F-RR | shadowsocks | G0 | 2.000000 | 3 |
| F-RR | shadowsocks | G0 | 2.000000 | 1 |
| F-RR | shadowsocks | G0 | 2.000000 | 30 |
| F-RR | shadowsocks | G0 | 2.000000 | 0 |
| F-RR | shadowsocks | G0 | 2.000000 | 2 |
| F-RR | shadowsocks | G0 | 2.000000 | 4 |
| F-RR | shadowsocks | G0 | 3.000000 | 0 |
| F-RR | shadowsocks | G0 | 3.000000 | 13 |
| F-RR | shadowsocks | G0 | 3.000000 | 0 |
| F-RR | shadowsocks | G0 | 3.000000 | 27 |
| F-RR | shadowsocks | G0 | 3.000000 | 0 |
| F-RR | shadowsocks | G0 | 3.000000 | 0 |
| F-RR | shadowsocks | G0 | 4.000000 | 0 |
| F-RR | shadowsocks | G0 | 4.000000 | 0 |
| F-RR | shadowsocks | G0 | 4.000000 | 0 |
| F-RR | shadowsocks | G0 | 4.000000 | 0 |
| F-RR | shadowsocks | G0 | 4.000000 | 37 |
| F-RR | shadowsocks | G0 | 4.000000 | 3 |
| F-RR | shadowsocks | G0 | 5.000000 | 0 |
| F-RR | shadowsocks | G0 | 5.000000 | 0 |
| F-RR | shadowsocks | G0 | 5.000000 | 0 |
| F-RR | shadowsocks | G0 | 5.000000 | 1 |
| F-RR | shadowsocks | G0 | 5.000000 | 0 |
| F-RR | shadowsocks | G0 | 5.000000 | 39 |
| S | shadowsocks | G0 | 0.000000 | 31 |
| S | shadowsocks | G0 | 0.000000 | 4 |
| S | shadowsocks | G0 | 0.000000 | 0 |
| S | shadowsocks | G0 | 0.000000 | 2 |
| S | shadowsocks | G0 | 0.000000 | 0 |
| S | shadowsocks | G0 | 0.000000 | 3 |
| S | shadowsocks | G0 | 1.000000 | 4 |
| S | shadowsocks | G0 | 1.000000 | 36 |
| S | shadowsocks | G0 | 1.000000 | 0 |
| S | shadowsocks | G0 | 1.000000 | 0 |
| S | shadowsocks | G0 | 1.000000 | 0 |
| S | shadowsocks | G0 | 1.000000 | 0 |
| S | shadowsocks | G0 | 2.000000 | 3 |
| S | shadowsocks | G0 | 2.000000 | 1 |
| S | shadowsocks | G0 | 2.000000 | 29 |
| S | shadowsocks | G0 | 2.000000 | 0 |
| S | shadowsocks | G0 | 2.000000 | 2 |
| S | shadowsocks | G0 | 2.000000 | 5 |
| S | shadowsocks | G0 | 3.000000 | 0 |
| S | shadowsocks | G0 | 3.000000 | 13 |
| S | shadowsocks | G0 | 3.000000 | 0 |
| S | shadowsocks | G0 | 3.000000 | 27 |
| S | shadowsocks | G0 | 3.000000 | 0 |
| S | shadowsocks | G0 | 3.000000 | 0 |
| S | shadowsocks | G0 | 4.000000 | 0 |
| S | shadowsocks | G0 | 4.000000 | 0 |
| S | shadowsocks | G0 | 4.000000 | 0 |
| S | shadowsocks | G0 | 4.000000 | 2 |
| S | shadowsocks | G0 | 4.000000 | 35 |
| S | shadowsocks | G0 | 4.000000 | 3 |
| S | shadowsocks | G0 | 5.000000 | 0 |
| S | shadowsocks | G0 | 5.000000 | 0 |
| S | shadowsocks | G0 | 5.000000 | 0 |
| S | shadowsocks | G0 | 5.000000 | 1 |
| S | shadowsocks | G0 | 5.000000 | 0 |
| S | shadowsocks | G0 | 5.000000 | 39 |
| T-G | shadowsocks | G0 | 0.000000 | 23 |
| T-G | shadowsocks | G0 | 0.000000 | 10 |
| T-G | shadowsocks | G0 | 0.000000 | 0 |
| T-G | shadowsocks | G0 | 0.000000 | 3 |
| T-G | shadowsocks | G0 | 0.000000 | 0 |
| T-G | shadowsocks | G0 | 0.000000 | 4 |
| T-G | shadowsocks | G0 | 1.000000 | 3 |
| T-G | shadowsocks | G0 | 1.000000 | 27 |
| T-G | shadowsocks | G0 | 1.000000 | 0 |
| T-G | shadowsocks | G0 | 1.000000 | 10 |
| T-G | shadowsocks | G0 | 1.000000 | 0 |
| T-G | shadowsocks | G0 | 1.000000 | 0 |
| T-G | shadowsocks | G0 | 2.000000 | 0 |
| T-G | shadowsocks | G0 | 2.000000 | 0 |
| T-G | shadowsocks | G0 | 2.000000 | 39 |
| T-G | shadowsocks | G0 | 2.000000 | 0 |
| T-G | shadowsocks | G0 | 2.000000 | 1 |
| T-G | shadowsocks | G0 | 2.000000 | 0 |
| T-G | shadowsocks | G0 | 3.000000 | 2 |
| T-G | shadowsocks | G0 | 3.000000 | 12 |
| T-G | shadowsocks | G0 | 3.000000 | 0 |
| T-G | shadowsocks | G0 | 3.000000 | 26 |
| T-G | shadowsocks | G0 | 3.000000 | 0 |
| T-G | shadowsocks | G0 | 3.000000 | 0 |
| T-G | shadowsocks | G0 | 4.000000 | 0 |
| T-G | shadowsocks | G0 | 4.000000 | 0 |
| T-G | shadowsocks | G0 | 4.000000 | 0 |
| T-G | shadowsocks | G0 | 4.000000 | 0 |
| T-G | shadowsocks | G0 | 4.000000 | 39 |
| T-G | shadowsocks | G0 | 4.000000 | 1 |
| T-G | shadowsocks | G0 | 5.000000 | 2 |
| T-G | shadowsocks | G0 | 5.000000 | 1 |
| T-G | shadowsocks | G0 | 5.000000 | 0 |
| T-G | shadowsocks | G0 | 5.000000 | 0 |
| T-G | shadowsocks | G0 | 5.000000 | 2 |
| T-G | shadowsocks | G0 | 5.000000 | 35 |
| T-P | shadowsocks | G0 | 0.000000 | 22 |
| T-P | shadowsocks | G0 | 0.000000 | 10 |
| T-P | shadowsocks | G0 | 0.000000 | 0 |
| T-P | shadowsocks | G0 | 0.000000 | 6 |
| T-P | shadowsocks | G0 | 0.000000 | 0 |
| T-P | shadowsocks | G0 | 0.000000 | 2 |
| T-P | shadowsocks | G0 | 1.000000 | 2 |
| T-P | shadowsocks | G0 | 1.000000 | 27 |
| T-P | shadowsocks | G0 | 1.000000 | 0 |
| T-P | shadowsocks | G0 | 1.000000 | 11 |
| T-P | shadowsocks | G0 | 1.000000 | 0 |
| T-P | shadowsocks | G0 | 1.000000 | 0 |
| T-P | shadowsocks | G0 | 2.000000 | 0 |
| T-P | shadowsocks | G0 | 2.000000 | 0 |
| T-P | shadowsocks | G0 | 2.000000 | 39 |
| T-P | shadowsocks | G0 | 2.000000 | 0 |
| T-P | shadowsocks | G0 | 2.000000 | 1 |
| T-P | shadowsocks | G0 | 2.000000 | 0 |
| T-P | shadowsocks | G0 | 3.000000 | 0 |
| T-P | shadowsocks | G0 | 3.000000 | 12 |
| T-P | shadowsocks | G0 | 3.000000 | 0 |
| T-P | shadowsocks | G0 | 3.000000 | 28 |
| T-P | shadowsocks | G0 | 3.000000 | 0 |
| T-P | shadowsocks | G0 | 3.000000 | 0 |
| T-P | shadowsocks | G0 | 4.000000 | 0 |
| T-P | shadowsocks | G0 | 4.000000 | 0 |
| T-P | shadowsocks | G0 | 4.000000 | 0 |
| T-P | shadowsocks | G0 | 4.000000 | 0 |
| T-P | shadowsocks | G0 | 4.000000 | 37 |
| T-P | shadowsocks | G0 | 4.000000 | 3 |
| T-P | shadowsocks | G0 | 5.000000 | 2 |
| T-P | shadowsocks | G0 | 5.000000 | 1 |
| T-P | shadowsocks | G0 | 5.000000 | 0 |
| T-P | shadowsocks | G0 | 5.000000 | 0 |
| T-P | shadowsocks | G0 | 5.000000 | 1 |
| T-P | shadowsocks | G0 | 5.000000 | 36 |
| T-RR | shadowsocks | G0 | 0.000000 | 22 |
| T-RR | shadowsocks | G0 | 0.000000 | 10 |
| T-RR | shadowsocks | G0 | 0.000000 | 0 |
| T-RR | shadowsocks | G0 | 0.000000 | 5 |
| T-RR | shadowsocks | G0 | 0.000000 | 0 |
| T-RR | shadowsocks | G0 | 0.000000 | 3 |
| T-RR | shadowsocks | G0 | 1.000000 | 3 |
| T-RR | shadowsocks | G0 | 1.000000 | 26 |
| T-RR | shadowsocks | G0 | 1.000000 | 0 |
| T-RR | shadowsocks | G0 | 1.000000 | 11 |
| T-RR | shadowsocks | G0 | 1.000000 | 0 |
| T-RR | shadowsocks | G0 | 1.000000 | 0 |
| T-RR | shadowsocks | G0 | 2.000000 | 0 |
| T-RR | shadowsocks | G0 | 2.000000 | 2 |
| T-RR | shadowsocks | G0 | 2.000000 | 34 |
| T-RR | shadowsocks | G0 | 2.000000 | 0 |
| T-RR | shadowsocks | G0 | 2.000000 | 3 |
| T-RR | shadowsocks | G0 | 2.000000 | 1 |
| T-RR | shadowsocks | G0 | 3.000000 | 1 |
| T-RR | shadowsocks | G0 | 3.000000 | 12 |
| T-RR | shadowsocks | G0 | 3.000000 | 0 |
| T-RR | shadowsocks | G0 | 3.000000 | 27 |
| T-RR | shadowsocks | G0 | 3.000000 | 0 |
| T-RR | shadowsocks | G0 | 3.000000 | 0 |
| T-RR | shadowsocks | G0 | 4.000000 | 0 |
| T-RR | shadowsocks | G0 | 4.000000 | 0 |
| T-RR | shadowsocks | G0 | 4.000000 | 0 |
| T-RR | shadowsocks | G0 | 4.000000 | 0 |
| T-RR | shadowsocks | G0 | 4.000000 | 40 |
| T-RR | shadowsocks | G0 | 4.000000 | 0 |
| T-RR | shadowsocks | G0 | 5.000000 | 1 |
| T-RR | shadowsocks | G0 | 5.000000 | 1 |
| T-RR | shadowsocks | G0 | 5.000000 | 0 |
| T-RR | shadowsocks | G0 | 5.000000 | 0 |
| T-RR | shadowsocks | G0 | 5.000000 | 0 |
| T-RR | shadowsocks | G0 | 5.000000 | 38 |
| F-G | shadowsocks | G1 | 0.000000 | 33 |
| F-G | shadowsocks | G1 | 0.000000 | 5 |
| F-G | shadowsocks | G1 | 0.000000 | 0 |
| F-G | shadowsocks | G1 | 0.000000 | 1 |
| F-G | shadowsocks | G1 | 0.000000 | 0 |
| F-G | shadowsocks | G1 | 0.000000 | 1 |
| F-G | shadowsocks | G1 | 1.000000 | 0 |
| F-G | shadowsocks | G1 | 1.000000 | 40 |
| F-G | shadowsocks | G1 | 1.000000 | 0 |
| F-G | shadowsocks | G1 | 1.000000 | 0 |
| F-G | shadowsocks | G1 | 1.000000 | 0 |
| F-G | shadowsocks | G1 | 1.000000 | 0 |
| F-G | shadowsocks | G1 | 2.000000 | 1 |
| F-G | shadowsocks | G1 | 2.000000 | 0 |
| F-G | shadowsocks | G1 | 2.000000 | 39 |
| F-G | shadowsocks | G1 | 2.000000 | 0 |
| F-G | shadowsocks | G1 | 2.000000 | 0 |
| F-G | shadowsocks | G1 | 2.000000 | 0 |
| F-G | shadowsocks | G1 | 3.000000 | 0 |
| F-G | shadowsocks | G1 | 3.000000 | 35 |
| F-G | shadowsocks | G1 | 3.000000 | 0 |
| F-G | shadowsocks | G1 | 3.000000 | 5 |
| F-G | shadowsocks | G1 | 3.000000 | 0 |
| F-G | shadowsocks | G1 | 3.000000 | 0 |
| F-G | shadowsocks | G1 | 4.000000 | 0 |
| F-G | shadowsocks | G1 | 4.000000 | 1 |
| F-G | shadowsocks | G1 | 4.000000 | 0 |
| F-G | shadowsocks | G1 | 4.000000 | 0 |
| F-G | shadowsocks | G1 | 4.000000 | 39 |
| F-G | shadowsocks | G1 | 4.000000 | 0 |
| F-G | shadowsocks | G1 | 5.000000 | 1 |
| F-G | shadowsocks | G1 | 5.000000 | 0 |
| F-G | shadowsocks | G1 | 5.000000 | 0 |
| F-G | shadowsocks | G1 | 5.000000 | 1 |
| F-G | shadowsocks | G1 | 5.000000 | 1 |
| F-G | shadowsocks | G1 | 5.000000 | 37 |
| F-P | shadowsocks | G1 | 0.000000 | 34 |
| F-P | shadowsocks | G1 | 0.000000 | 3 |
| F-P | shadowsocks | G1 | 0.000000 | 0 |
| F-P | shadowsocks | G1 | 0.000000 | 1 |
| F-P | shadowsocks | G1 | 0.000000 | 0 |
| F-P | shadowsocks | G1 | 0.000000 | 2 |
| F-P | shadowsocks | G1 | 1.000000 | 1 |
| F-P | shadowsocks | G1 | 1.000000 | 39 |
| F-P | shadowsocks | G1 | 1.000000 | 0 |
| F-P | shadowsocks | G1 | 1.000000 | 0 |
| F-P | shadowsocks | G1 | 1.000000 | 0 |
| F-P | shadowsocks | G1 | 1.000000 | 0 |
| F-P | shadowsocks | G1 | 2.000000 | 0 |
| F-P | shadowsocks | G1 | 2.000000 | 0 |
| F-P | shadowsocks | G1 | 2.000000 | 39 |
| F-P | shadowsocks | G1 | 2.000000 | 0 |
| F-P | shadowsocks | G1 | 2.000000 | 0 |
| F-P | shadowsocks | G1 | 2.000000 | 1 |
| F-P | shadowsocks | G1 | 3.000000 | 0 |
| F-P | shadowsocks | G1 | 3.000000 | 25 |
| F-P | shadowsocks | G1 | 3.000000 | 0 |
| F-P | shadowsocks | G1 | 3.000000 | 15 |
| F-P | shadowsocks | G1 | 3.000000 | 0 |
| F-P | shadowsocks | G1 | 3.000000 | 0 |
| F-P | shadowsocks | G1 | 4.000000 | 0 |
| F-P | shadowsocks | G1 | 4.000000 | 0 |
| F-P | shadowsocks | G1 | 4.000000 | 0 |
| F-P | shadowsocks | G1 | 4.000000 | 0 |
| F-P | shadowsocks | G1 | 4.000000 | 40 |
| F-P | shadowsocks | G1 | 4.000000 | 0 |
| F-P | shadowsocks | G1 | 5.000000 | 0 |
| F-P | shadowsocks | G1 | 5.000000 | 0 |
| F-P | shadowsocks | G1 | 5.000000 | 0 |
| F-P | shadowsocks | G1 | 5.000000 | 0 |
| F-P | shadowsocks | G1 | 5.000000 | 0 |
| F-P | shadowsocks | G1 | 5.000000 | 40 |
| F-RR | shadowsocks | G1 | 0.000000 | 31 |
| F-RR | shadowsocks | G1 | 0.000000 | 3 |
| F-RR | shadowsocks | G1 | 0.000000 | 0 |
| F-RR | shadowsocks | G1 | 0.000000 | 2 |
| F-RR | shadowsocks | G1 | 0.000000 | 0 |
| F-RR | shadowsocks | G1 | 0.000000 | 4 |
| F-RR | shadowsocks | G1 | 1.000000 | 1 |
| F-RR | shadowsocks | G1 | 1.000000 | 36 |
| F-RR | shadowsocks | G1 | 1.000000 | 0 |
| F-RR | shadowsocks | G1 | 1.000000 | 3 |
| F-RR | shadowsocks | G1 | 1.000000 | 0 |
| F-RR | shadowsocks | G1 | 1.000000 | 0 |
| F-RR | shadowsocks | G1 | 2.000000 | 1 |
| F-RR | shadowsocks | G1 | 2.000000 | 0 |
| F-RR | shadowsocks | G1 | 2.000000 | 38 |
| F-RR | shadowsocks | G1 | 2.000000 | 0 |
| F-RR | shadowsocks | G1 | 2.000000 | 0 |
| F-RR | shadowsocks | G1 | 2.000000 | 1 |
| F-RR | shadowsocks | G1 | 3.000000 | 0 |
| F-RR | shadowsocks | G1 | 3.000000 | 26 |
| F-RR | shadowsocks | G1 | 3.000000 | 0 |
| F-RR | shadowsocks | G1 | 3.000000 | 14 |
| F-RR | shadowsocks | G1 | 3.000000 | 0 |
| F-RR | shadowsocks | G1 | 3.000000 | 0 |
| F-RR | shadowsocks | G1 | 4.000000 | 0 |
| F-RR | shadowsocks | G1 | 4.000000 | 0 |
| F-RR | shadowsocks | G1 | 4.000000 | 0 |
| F-RR | shadowsocks | G1 | 4.000000 | 0 |
| F-RR | shadowsocks | G1 | 4.000000 | 38 |
| F-RR | shadowsocks | G1 | 4.000000 | 2 |
| F-RR | shadowsocks | G1 | 5.000000 | 0 |
| F-RR | shadowsocks | G1 | 5.000000 | 0 |
| F-RR | shadowsocks | G1 | 5.000000 | 0 |
| F-RR | shadowsocks | G1 | 5.000000 | 0 |
| F-RR | shadowsocks | G1 | 5.000000 | 0 |
| F-RR | shadowsocks | G1 | 5.000000 | 40 |
| S | shadowsocks | G1 | 0.000000 | 29 |
| S | shadowsocks | G1 | 0.000000 | 6 |
| S | shadowsocks | G1 | 0.000000 | 0 |
| S | shadowsocks | G1 | 0.000000 | 2 |
| S | shadowsocks | G1 | 0.000000 | 0 |
| S | shadowsocks | G1 | 0.000000 | 3 |
| S | shadowsocks | G1 | 1.000000 | 2 |
| S | shadowsocks | G1 | 1.000000 | 37 |
| S | shadowsocks | G1 | 1.000000 | 1 |
| S | shadowsocks | G1 | 1.000000 | 0 |
| S | shadowsocks | G1 | 1.000000 | 0 |
| S | shadowsocks | G1 | 1.000000 | 0 |
| S | shadowsocks | G1 | 2.000000 | 1 |
| S | shadowsocks | G1 | 2.000000 | 0 |
| S | shadowsocks | G1 | 2.000000 | 38 |
| S | shadowsocks | G1 | 2.000000 | 0 |
| S | shadowsocks | G1 | 2.000000 | 0 |
| S | shadowsocks | G1 | 2.000000 | 1 |
| S | shadowsocks | G1 | 3.000000 | 0 |
| S | shadowsocks | G1 | 3.000000 | 29 |
| S | shadowsocks | G1 | 3.000000 | 0 |
| S | shadowsocks | G1 | 3.000000 | 11 |
| S | shadowsocks | G1 | 3.000000 | 0 |
| S | shadowsocks | G1 | 3.000000 | 0 |
| S | shadowsocks | G1 | 4.000000 | 0 |
| S | shadowsocks | G1 | 4.000000 | 0 |
| S | shadowsocks | G1 | 4.000000 | 0 |
| S | shadowsocks | G1 | 4.000000 | 0 |
| S | shadowsocks | G1 | 4.000000 | 38 |
| S | shadowsocks | G1 | 4.000000 | 2 |
| S | shadowsocks | G1 | 5.000000 | 0 |
| S | shadowsocks | G1 | 5.000000 | 0 |
| S | shadowsocks | G1 | 5.000000 | 0 |
| S | shadowsocks | G1 | 5.000000 | 0 |
| S | shadowsocks | G1 | 5.000000 | 0 |
| S | shadowsocks | G1 | 5.000000 | 40 |
| T-G | shadowsocks | G1 | 0.000000 | 31 |
| T-G | shadowsocks | G1 | 0.000000 | 7 |
| T-G | shadowsocks | G1 | 0.000000 | 0 |
| T-G | shadowsocks | G1 | 0.000000 | 2 |
| T-G | shadowsocks | G1 | 0.000000 | 0 |
| T-G | shadowsocks | G1 | 0.000000 | 0 |
| T-G | shadowsocks | G1 | 1.000000 | 1 |
| T-G | shadowsocks | G1 | 1.000000 | 36 |
| T-G | shadowsocks | G1 | 1.000000 | 0 |
| T-G | shadowsocks | G1 | 1.000000 | 3 |
| T-G | shadowsocks | G1 | 1.000000 | 0 |
| T-G | shadowsocks | G1 | 1.000000 | 0 |
| T-G | shadowsocks | G1 | 2.000000 | 2 |
| T-G | shadowsocks | G1 | 2.000000 | 0 |
| T-G | shadowsocks | G1 | 2.000000 | 38 |
| T-G | shadowsocks | G1 | 2.000000 | 0 |
| T-G | shadowsocks | G1 | 2.000000 | 0 |
| T-G | shadowsocks | G1 | 2.000000 | 0 |
| T-G | shadowsocks | G1 | 3.000000 | 0 |
| T-G | shadowsocks | G1 | 3.000000 | 26 |
| T-G | shadowsocks | G1 | 3.000000 | 0 |
| T-G | shadowsocks | G1 | 3.000000 | 14 |
| T-G | shadowsocks | G1 | 3.000000 | 0 |
| T-G | shadowsocks | G1 | 3.000000 | 0 |
| T-G | shadowsocks | G1 | 4.000000 | 0 |
| T-G | shadowsocks | G1 | 4.000000 | 0 |
| T-G | shadowsocks | G1 | 4.000000 | 0 |
| T-G | shadowsocks | G1 | 4.000000 | 0 |
| T-G | shadowsocks | G1 | 4.000000 | 38 |
| T-G | shadowsocks | G1 | 4.000000 | 2 |
| T-G | shadowsocks | G1 | 5.000000 | 2 |
| T-G | shadowsocks | G1 | 5.000000 | 0 |
| T-G | shadowsocks | G1 | 5.000000 | 0 |
| T-G | shadowsocks | G1 | 5.000000 | 1 |
| T-G | shadowsocks | G1 | 5.000000 | 0 |
| T-G | shadowsocks | G1 | 5.000000 | 37 |
| T-P | shadowsocks | G1 | 0.000000 | 30 |
| T-P | shadowsocks | G1 | 0.000000 | 9 |
| T-P | shadowsocks | G1 | 0.000000 | 0 |
| T-P | shadowsocks | G1 | 0.000000 | 1 |
| T-P | shadowsocks | G1 | 0.000000 | 0 |
| T-P | shadowsocks | G1 | 0.000000 | 0 |
| T-P | shadowsocks | G1 | 1.000000 | 2 |
| T-P | shadowsocks | G1 | 1.000000 | 38 |
| T-P | shadowsocks | G1 | 1.000000 | 0 |
| T-P | shadowsocks | G1 | 1.000000 | 0 |
| T-P | shadowsocks | G1 | 1.000000 | 0 |
| T-P | shadowsocks | G1 | 1.000000 | 0 |
| T-P | shadowsocks | G1 | 2.000000 | 0 |
| T-P | shadowsocks | G1 | 2.000000 | 0 |
| T-P | shadowsocks | G1 | 2.000000 | 40 |
| T-P | shadowsocks | G1 | 2.000000 | 0 |
| T-P | shadowsocks | G1 | 2.000000 | 0 |
| T-P | shadowsocks | G1 | 2.000000 | 0 |
| T-P | shadowsocks | G1 | 3.000000 | 0 |
| T-P | shadowsocks | G1 | 3.000000 | 24 |
| T-P | shadowsocks | G1 | 3.000000 | 0 |
| T-P | shadowsocks | G1 | 3.000000 | 16 |
| T-P | shadowsocks | G1 | 3.000000 | 0 |
| T-P | shadowsocks | G1 | 3.000000 | 0 |
| T-P | shadowsocks | G1 | 4.000000 | 0 |
| T-P | shadowsocks | G1 | 4.000000 | 0 |
| T-P | shadowsocks | G1 | 4.000000 | 0 |
| T-P | shadowsocks | G1 | 4.000000 | 0 |
| T-P | shadowsocks | G1 | 4.000000 | 39 |
| T-P | shadowsocks | G1 | 4.000000 | 1 |
| T-P | shadowsocks | G1 | 5.000000 | 2 |
| T-P | shadowsocks | G1 | 5.000000 | 0 |
| T-P | shadowsocks | G1 | 5.000000 | 0 |
| T-P | shadowsocks | G1 | 5.000000 | 1 |
| T-P | shadowsocks | G1 | 5.000000 | 0 |
| T-P | shadowsocks | G1 | 5.000000 | 37 |
| T-RR | shadowsocks | G1 | 0.000000 | 30 |
| T-RR | shadowsocks | G1 | 0.000000 | 9 |
| T-RR | shadowsocks | G1 | 0.000000 | 0 |
| T-RR | shadowsocks | G1 | 0.000000 | 1 |
| T-RR | shadowsocks | G1 | 0.000000 | 0 |
| T-RR | shadowsocks | G1 | 0.000000 | 0 |
| T-RR | shadowsocks | G1 | 1.000000 | 1 |
| T-RR | shadowsocks | G1 | 1.000000 | 36 |
| T-RR | shadowsocks | G1 | 1.000000 | 0 |
| T-RR | shadowsocks | G1 | 1.000000 | 3 |
| T-RR | shadowsocks | G1 | 1.000000 | 0 |
| T-RR | shadowsocks | G1 | 1.000000 | 0 |
| T-RR | shadowsocks | G1 | 2.000000 | 2 |
| T-RR | shadowsocks | G1 | 2.000000 | 0 |
| T-RR | shadowsocks | G1 | 2.000000 | 38 |
| T-RR | shadowsocks | G1 | 2.000000 | 0 |
| T-RR | shadowsocks | G1 | 2.000000 | 0 |
| T-RR | shadowsocks | G1 | 2.000000 | 0 |
| T-RR | shadowsocks | G1 | 3.000000 | 0 |
| T-RR | shadowsocks | G1 | 3.000000 | 23 |
| T-RR | shadowsocks | G1 | 3.000000 | 0 |
| T-RR | shadowsocks | G1 | 3.000000 | 17 |
| T-RR | shadowsocks | G1 | 3.000000 | 0 |
| T-RR | shadowsocks | G1 | 3.000000 | 0 |
| T-RR | shadowsocks | G1 | 4.000000 | 0 |
| T-RR | shadowsocks | G1 | 4.000000 | 1 |
| T-RR | shadowsocks | G1 | 4.000000 | 0 |
| T-RR | shadowsocks | G1 | 4.000000 | 0 |
| T-RR | shadowsocks | G1 | 4.000000 | 38 |
| T-RR | shadowsocks | G1 | 4.000000 | 1 |
| T-RR | shadowsocks | G1 | 5.000000 | 3 |
| T-RR | shadowsocks | G1 | 5.000000 | 0 |
| T-RR | shadowsocks | G1 | 5.000000 | 0 |
| T-RR | shadowsocks | G1 | 5.000000 | 0 |
| T-RR | shadowsocks | G1 | 5.000000 | 0 |
| T-RR | shadowsocks | G1 | 5.000000 | 37 |
| F-G | shadowsocks | G2 | 0.000000 | 35 |
| F-G | shadowsocks | G2 | 0.000000 | 0 |
| F-G | shadowsocks | G2 | 0.000000 | 0 |
| F-G | shadowsocks | G2 | 0.000000 | 4 |
| F-G | shadowsocks | G2 | 0.000000 | 1 |
| F-G | shadowsocks | G2 | 0.000000 | 0 |
| F-G | shadowsocks | G2 | 1.000000 | 4 |
| F-G | shadowsocks | G2 | 1.000000 | 32 |
| F-G | shadowsocks | G2 | 1.000000 | 0 |
| F-G | shadowsocks | G2 | 1.000000 | 4 |
| F-G | shadowsocks | G2 | 1.000000 | 0 |
| F-G | shadowsocks | G2 | 1.000000 | 0 |
| F-G | shadowsocks | G2 | 2.000000 | 2 |
| F-G | shadowsocks | G2 | 2.000000 | 0 |
| F-G | shadowsocks | G2 | 2.000000 | 37 |
| F-G | shadowsocks | G2 | 2.000000 | 0 |
| F-G | shadowsocks | G2 | 2.000000 | 0 |
| F-G | shadowsocks | G2 | 2.000000 | 1 |
| F-G | shadowsocks | G2 | 3.000000 | 2 |
| F-G | shadowsocks | G2 | 3.000000 | 5 |
| F-G | shadowsocks | G2 | 3.000000 | 0 |
| F-G | shadowsocks | G2 | 3.000000 | 33 |
| F-G | shadowsocks | G2 | 3.000000 | 0 |
| F-G | shadowsocks | G2 | 3.000000 | 0 |
| F-G | shadowsocks | G2 | 4.000000 | 0 |
| F-G | shadowsocks | G2 | 4.000000 | 0 |
| F-G | shadowsocks | G2 | 4.000000 | 0 |
| F-G | shadowsocks | G2 | 4.000000 | 0 |
| F-G | shadowsocks | G2 | 4.000000 | 40 |
| F-G | shadowsocks | G2 | 4.000000 | 0 |
| F-G | shadowsocks | G2 | 5.000000 | 0 |
| F-G | shadowsocks | G2 | 5.000000 | 0 |
| F-G | shadowsocks | G2 | 5.000000 | 0 |
| F-G | shadowsocks | G2 | 5.000000 | 0 |
| F-G | shadowsocks | G2 | 5.000000 | 19 |
| F-G | shadowsocks | G2 | 5.000000 | 21 |
| F-P | shadowsocks | G2 | 0.000000 | 35 |
| F-P | shadowsocks | G2 | 0.000000 | 0 |
| F-P | shadowsocks | G2 | 0.000000 | 0 |
| F-P | shadowsocks | G2 | 0.000000 | 5 |
| F-P | shadowsocks | G2 | 0.000000 | 0 |
| F-P | shadowsocks | G2 | 0.000000 | 0 |
| F-P | shadowsocks | G2 | 1.000000 | 7 |
| F-P | shadowsocks | G2 | 1.000000 | 32 |
| F-P | shadowsocks | G2 | 1.000000 | 0 |
| F-P | shadowsocks | G2 | 1.000000 | 1 |
| F-P | shadowsocks | G2 | 1.000000 | 0 |
| F-P | shadowsocks | G2 | 1.000000 | 0 |
| F-P | shadowsocks | G2 | 2.000000 | 2 |
| F-P | shadowsocks | G2 | 2.000000 | 0 |
| F-P | shadowsocks | G2 | 2.000000 | 37 |
| F-P | shadowsocks | G2 | 2.000000 | 0 |
| F-P | shadowsocks | G2 | 2.000000 | 0 |
| F-P | shadowsocks | G2 | 2.000000 | 1 |
| F-P | shadowsocks | G2 | 3.000000 | 1 |
| F-P | shadowsocks | G2 | 3.000000 | 7 |
| F-P | shadowsocks | G2 | 3.000000 | 0 |
| F-P | shadowsocks | G2 | 3.000000 | 32 |
| F-P | shadowsocks | G2 | 3.000000 | 0 |
| F-P | shadowsocks | G2 | 3.000000 | 0 |
| F-P | shadowsocks | G2 | 4.000000 | 0 |
| F-P | shadowsocks | G2 | 4.000000 | 0 |
| F-P | shadowsocks | G2 | 4.000000 | 0 |
| F-P | shadowsocks | G2 | 4.000000 | 0 |
| F-P | shadowsocks | G2 | 4.000000 | 40 |
| F-P | shadowsocks | G2 | 4.000000 | 0 |
| F-P | shadowsocks | G2 | 5.000000 | 0 |
| F-P | shadowsocks | G2 | 5.000000 | 0 |
| F-P | shadowsocks | G2 | 5.000000 | 0 |
| F-P | shadowsocks | G2 | 5.000000 | 1 |
| F-P | shadowsocks | G2 | 5.000000 | 21 |
| F-P | shadowsocks | G2 | 5.000000 | 18 |
| F-RR | shadowsocks | G2 | 0.000000 | 35 |
| F-RR | shadowsocks | G2 | 0.000000 | 0 |
| F-RR | shadowsocks | G2 | 0.000000 | 0 |
| F-RR | shadowsocks | G2 | 0.000000 | 5 |
| F-RR | shadowsocks | G2 | 0.000000 | 0 |
| F-RR | shadowsocks | G2 | 0.000000 | 0 |
| F-RR | shadowsocks | G2 | 1.000000 | 10 |
| F-RR | shadowsocks | G2 | 1.000000 | 24 |
| F-RR | shadowsocks | G2 | 1.000000 | 0 |
| F-RR | shadowsocks | G2 | 1.000000 | 6 |
| F-RR | shadowsocks | G2 | 1.000000 | 0 |
| F-RR | shadowsocks | G2 | 1.000000 | 0 |
| F-RR | shadowsocks | G2 | 2.000000 | 2 |
| F-RR | shadowsocks | G2 | 2.000000 | 0 |
| F-RR | shadowsocks | G2 | 2.000000 | 37 |
| F-RR | shadowsocks | G2 | 2.000000 | 0 |
| F-RR | shadowsocks | G2 | 2.000000 | 0 |
| F-RR | shadowsocks | G2 | 2.000000 | 1 |
| F-RR | shadowsocks | G2 | 3.000000 | 2 |
| F-RR | shadowsocks | G2 | 3.000000 | 9 |
| F-RR | shadowsocks | G2 | 3.000000 | 0 |
| F-RR | shadowsocks | G2 | 3.000000 | 29 |
| F-RR | shadowsocks | G2 | 3.000000 | 0 |
| F-RR | shadowsocks | G2 | 3.000000 | 0 |
| F-RR | shadowsocks | G2 | 4.000000 | 0 |
| F-RR | shadowsocks | G2 | 4.000000 | 0 |
| F-RR | shadowsocks | G2 | 4.000000 | 0 |
| F-RR | shadowsocks | G2 | 4.000000 | 0 |
| F-RR | shadowsocks | G2 | 4.000000 | 40 |
| F-RR | shadowsocks | G2 | 4.000000 | 0 |
| F-RR | shadowsocks | G2 | 5.000000 | 0 |
| F-RR | shadowsocks | G2 | 5.000000 | 0 |
| F-RR | shadowsocks | G2 | 5.000000 | 0 |
| F-RR | shadowsocks | G2 | 5.000000 | 4 |
| F-RR | shadowsocks | G2 | 5.000000 | 17 |
| F-RR | shadowsocks | G2 | 5.000000 | 19 |
| S | shadowsocks | G2 | 0.000000 | 35 |
| S | shadowsocks | G2 | 0.000000 | 0 |
| S | shadowsocks | G2 | 0.000000 | 0 |
| S | shadowsocks | G2 | 0.000000 | 5 |
| S | shadowsocks | G2 | 0.000000 | 0 |
| S | shadowsocks | G2 | 0.000000 | 0 |
| S | shadowsocks | G2 | 1.000000 | 12 |
| S | shadowsocks | G2 | 1.000000 | 22 |
| S | shadowsocks | G2 | 1.000000 | 0 |
| S | shadowsocks | G2 | 1.000000 | 6 |
| S | shadowsocks | G2 | 1.000000 | 0 |
| S | shadowsocks | G2 | 1.000000 | 0 |
| S | shadowsocks | G2 | 2.000000 | 2 |
| S | shadowsocks | G2 | 2.000000 | 0 |
| S | shadowsocks | G2 | 2.000000 | 37 |
| S | shadowsocks | G2 | 2.000000 | 0 |
| S | shadowsocks | G2 | 2.000000 | 0 |
| S | shadowsocks | G2 | 2.000000 | 1 |
| S | shadowsocks | G2 | 3.000000 | 1 |
| S | shadowsocks | G2 | 3.000000 | 7 |
| S | shadowsocks | G2 | 3.000000 | 0 |
| S | shadowsocks | G2 | 3.000000 | 32 |
| S | shadowsocks | G2 | 3.000000 | 0 |
| S | shadowsocks | G2 | 3.000000 | 0 |
| S | shadowsocks | G2 | 4.000000 | 0 |
| S | shadowsocks | G2 | 4.000000 | 0 |
| S | shadowsocks | G2 | 4.000000 | 0 |
| S | shadowsocks | G2 | 4.000000 | 0 |
| S | shadowsocks | G2 | 4.000000 | 40 |
| S | shadowsocks | G2 | 4.000000 | 0 |
| S | shadowsocks | G2 | 5.000000 | 0 |
| S | shadowsocks | G2 | 5.000000 | 0 |
| S | shadowsocks | G2 | 5.000000 | 0 |
| S | shadowsocks | G2 | 5.000000 | 3 |
| S | shadowsocks | G2 | 5.000000 | 17 |
| S | shadowsocks | G2 | 5.000000 | 20 |
| T-G | shadowsocks | G2 | 0.000000 | 23 |
| T-G | shadowsocks | G2 | 0.000000 | 1 |
| T-G | shadowsocks | G2 | 0.000000 | 0 |
| T-G | shadowsocks | G2 | 0.000000 | 12 |
| T-G | shadowsocks | G2 | 0.000000 | 4 |
| T-G | shadowsocks | G2 | 0.000000 | 0 |
| T-G | shadowsocks | G2 | 1.000000 | 4 |
| T-G | shadowsocks | G2 | 1.000000 | 32 |
| T-G | shadowsocks | G2 | 1.000000 | 0 |
| T-G | shadowsocks | G2 | 1.000000 | 4 |
| T-G | shadowsocks | G2 | 1.000000 | 0 |
| T-G | shadowsocks | G2 | 1.000000 | 0 |
| T-G | shadowsocks | G2 | 2.000000 | 2 |
| T-G | shadowsocks | G2 | 2.000000 | 0 |
| T-G | shadowsocks | G2 | 2.000000 | 37 |
| T-G | shadowsocks | G2 | 2.000000 | 0 |
| T-G | shadowsocks | G2 | 2.000000 | 0 |
| T-G | shadowsocks | G2 | 2.000000 | 1 |
| T-G | shadowsocks | G2 | 3.000000 | 2 |
| T-G | shadowsocks | G2 | 3.000000 | 8 |
| T-G | shadowsocks | G2 | 3.000000 | 0 |
| T-G | shadowsocks | G2 | 3.000000 | 30 |
| T-G | shadowsocks | G2 | 3.000000 | 0 |
| T-G | shadowsocks | G2 | 3.000000 | 0 |
| T-G | shadowsocks | G2 | 4.000000 | 1 |
| T-G | shadowsocks | G2 | 4.000000 | 0 |
| T-G | shadowsocks | G2 | 4.000000 | 0 |
| T-G | shadowsocks | G2 | 4.000000 | 1 |
| T-G | shadowsocks | G2 | 4.000000 | 35 |
| T-G | shadowsocks | G2 | 4.000000 | 3 |
| T-G | shadowsocks | G2 | 5.000000 | 0 |
| T-G | shadowsocks | G2 | 5.000000 | 0 |
| T-G | shadowsocks | G2 | 5.000000 | 0 |
| T-G | shadowsocks | G2 | 5.000000 | 0 |
| T-G | shadowsocks | G2 | 5.000000 | 22 |
| T-G | shadowsocks | G2 | 5.000000 | 18 |
| T-P | shadowsocks | G2 | 0.000000 | 23 |
| T-P | shadowsocks | G2 | 0.000000 | 0 |
| T-P | shadowsocks | G2 | 0.000000 | 1 |
| T-P | shadowsocks | G2 | 0.000000 | 12 |
| T-P | shadowsocks | G2 | 0.000000 | 3 |
| T-P | shadowsocks | G2 | 0.000000 | 1 |
| T-P | shadowsocks | G2 | 1.000000 | 3 |
| T-P | shadowsocks | G2 | 1.000000 | 31 |
| T-P | shadowsocks | G2 | 1.000000 | 0 |
| T-P | shadowsocks | G2 | 1.000000 | 6 |
| T-P | shadowsocks | G2 | 1.000000 | 0 |
| T-P | shadowsocks | G2 | 1.000000 | 0 |
| T-P | shadowsocks | G2 | 2.000000 | 2 |
| T-P | shadowsocks | G2 | 2.000000 | 0 |
| T-P | shadowsocks | G2 | 2.000000 | 38 |
| T-P | shadowsocks | G2 | 2.000000 | 0 |
| T-P | shadowsocks | G2 | 2.000000 | 0 |
| T-P | shadowsocks | G2 | 2.000000 | 0 |
| T-P | shadowsocks | G2 | 3.000000 | 1 |
| T-P | shadowsocks | G2 | 3.000000 | 10 |
| T-P | shadowsocks | G2 | 3.000000 | 0 |
| T-P | shadowsocks | G2 | 3.000000 | 29 |
| T-P | shadowsocks | G2 | 3.000000 | 0 |
| T-P | shadowsocks | G2 | 3.000000 | 0 |
| T-P | shadowsocks | G2 | 4.000000 | 0 |
| T-P | shadowsocks | G2 | 4.000000 | 0 |
| T-P | shadowsocks | G2 | 4.000000 | 0 |
| T-P | shadowsocks | G2 | 4.000000 | 0 |
| T-P | shadowsocks | G2 | 4.000000 | 39 |
| T-P | shadowsocks | G2 | 4.000000 | 1 |
| T-P | shadowsocks | G2 | 5.000000 | 0 |
| T-P | shadowsocks | G2 | 5.000000 | 0 |
| T-P | shadowsocks | G2 | 5.000000 | 0 |
| T-P | shadowsocks | G2 | 5.000000 | 0 |
| T-P | shadowsocks | G2 | 5.000000 | 24 |
| T-P | shadowsocks | G2 | 5.000000 | 16 |
| T-RR | shadowsocks | G2 | 0.000000 | 24 |
| T-RR | shadowsocks | G2 | 0.000000 | 0 |
| T-RR | shadowsocks | G2 | 0.000000 | 1 |
| T-RR | shadowsocks | G2 | 0.000000 | 11 |
| T-RR | shadowsocks | G2 | 0.000000 | 3 |
| T-RR | shadowsocks | G2 | 0.000000 | 1 |
| T-RR | shadowsocks | G2 | 1.000000 | 8 |
| T-RR | shadowsocks | G2 | 1.000000 | 23 |
| T-RR | shadowsocks | G2 | 1.000000 | 0 |
| T-RR | shadowsocks | G2 | 1.000000 | 9 |
| T-RR | shadowsocks | G2 | 1.000000 | 0 |
| T-RR | shadowsocks | G2 | 1.000000 | 0 |
| T-RR | shadowsocks | G2 | 2.000000 | 2 |
| T-RR | shadowsocks | G2 | 2.000000 | 0 |
| T-RR | shadowsocks | G2 | 2.000000 | 38 |
| T-RR | shadowsocks | G2 | 2.000000 | 0 |
| T-RR | shadowsocks | G2 | 2.000000 | 0 |
| T-RR | shadowsocks | G2 | 2.000000 | 0 |
| T-RR | shadowsocks | G2 | 3.000000 | 2 |
| T-RR | shadowsocks | G2 | 3.000000 | 13 |
| T-RR | shadowsocks | G2 | 3.000000 | 0 |
| T-RR | shadowsocks | G2 | 3.000000 | 25 |
| T-RR | shadowsocks | G2 | 3.000000 | 0 |
| T-RR | shadowsocks | G2 | 3.000000 | 0 |
| T-RR | shadowsocks | G2 | 4.000000 | 0 |
| T-RR | shadowsocks | G2 | 4.000000 | 0 |
| T-RR | shadowsocks | G2 | 4.000000 | 0 |
| T-RR | shadowsocks | G2 | 4.000000 | 0 |
| T-RR | shadowsocks | G2 | 4.000000 | 37 |
| T-RR | shadowsocks | G2 | 4.000000 | 3 |
| T-RR | shadowsocks | G2 | 5.000000 | 1 |
| T-RR | shadowsocks | G2 | 5.000000 | 0 |
| T-RR | shadowsocks | G2 | 5.000000 | 0 |
| T-RR | shadowsocks | G2 | 5.000000 | 0 |
| T-RR | shadowsocks | G2 | 5.000000 | 25 |
| T-RR | shadowsocks | G2 | 5.000000 | 14 |
| F-G | trojan | G0 | 0.000000 | 36 |
| F-G | trojan | G0 | 0.000000 | 2 |
| F-G | trojan | G0 | 0.000000 | 1 |
| F-G | trojan | G0 | 0.000000 | 0 |
| F-G | trojan | G0 | 0.000000 | 1 |
| F-G | trojan | G0 | 0.000000 | 0 |
| F-G | trojan | G0 | 1.000000 | 3 |
| F-G | trojan | G0 | 1.000000 | 33 |
| F-G | trojan | G0 | 1.000000 | 0 |
| F-G | trojan | G0 | 1.000000 | 4 |
| F-G | trojan | G0 | 1.000000 | 0 |
| F-G | trojan | G0 | 1.000000 | 0 |
| F-G | trojan | G0 | 2.000000 | 0 |
| F-G | trojan | G0 | 2.000000 | 1 |
| F-G | trojan | G0 | 2.000000 | 38 |
| F-G | trojan | G0 | 2.000000 | 0 |
| F-G | trojan | G0 | 2.000000 | 0 |
| F-G | trojan | G0 | 2.000000 | 1 |
| F-G | trojan | G0 | 3.000000 | 0 |
| F-G | trojan | G0 | 3.000000 | 5 |
| F-G | trojan | G0 | 3.000000 | 0 |
| F-G | trojan | G0 | 3.000000 | 35 |
| F-G | trojan | G0 | 3.000000 | 0 |
| F-G | trojan | G0 | 3.000000 | 0 |
| F-G | trojan | G0 | 4.000000 | 0 |
| F-G | trojan | G0 | 4.000000 | 0 |
| F-G | trojan | G0 | 4.000000 | 1 |
| F-G | trojan | G0 | 4.000000 | 0 |
| F-G | trojan | G0 | 4.000000 | 36 |
| F-G | trojan | G0 | 4.000000 | 3 |
| F-G | trojan | G0 | 5.000000 | 0 |
| F-G | trojan | G0 | 5.000000 | 0 |
| F-G | trojan | G0 | 5.000000 | 4 |
| F-G | trojan | G0 | 5.000000 | 0 |
| F-G | trojan | G0 | 5.000000 | 0 |
| F-G | trojan | G0 | 5.000000 | 36 |
| F-P | trojan | G0 | 0.000000 | 36 |
| F-P | trojan | G0 | 0.000000 | 3 |
| F-P | trojan | G0 | 0.000000 | 1 |
| F-P | trojan | G0 | 0.000000 | 0 |
| F-P | trojan | G0 | 0.000000 | 0 |
| F-P | trojan | G0 | 0.000000 | 0 |
| F-P | trojan | G0 | 1.000000 | 3 |
| F-P | trojan | G0 | 1.000000 | 33 |
| F-P | trojan | G0 | 1.000000 | 0 |
| F-P | trojan | G0 | 1.000000 | 4 |
| F-P | trojan | G0 | 1.000000 | 0 |
| F-P | trojan | G0 | 1.000000 | 0 |
| F-P | trojan | G0 | 2.000000 | 0 |
| F-P | trojan | G0 | 2.000000 | 1 |
| F-P | trojan | G0 | 2.000000 | 38 |
| F-P | trojan | G0 | 2.000000 | 0 |
| F-P | trojan | G0 | 2.000000 | 0 |
| F-P | trojan | G0 | 2.000000 | 1 |
| F-P | trojan | G0 | 3.000000 | 0 |
| F-P | trojan | G0 | 3.000000 | 5 |
| F-P | trojan | G0 | 3.000000 | 0 |
| F-P | trojan | G0 | 3.000000 | 34 |
| F-P | trojan | G0 | 3.000000 | 1 |
| F-P | trojan | G0 | 3.000000 | 0 |
| F-P | trojan | G0 | 4.000000 | 0 |
| F-P | trojan | G0 | 4.000000 | 0 |
| F-P | trojan | G0 | 4.000000 | 0 |
| F-P | trojan | G0 | 4.000000 | 0 |
| F-P | trojan | G0 | 4.000000 | 38 |
| F-P | trojan | G0 | 4.000000 | 2 |
| F-P | trojan | G0 | 5.000000 | 0 |
| F-P | trojan | G0 | 5.000000 | 0 |
| F-P | trojan | G0 | 5.000000 | 2 |
| F-P | trojan | G0 | 5.000000 | 0 |
| F-P | trojan | G0 | 5.000000 | 0 |
| F-P | trojan | G0 | 5.000000 | 38 |
| F-RR | trojan | G0 | 0.000000 | 38 |
| F-RR | trojan | G0 | 0.000000 | 2 |
| F-RR | trojan | G0 | 0.000000 | 0 |
| F-RR | trojan | G0 | 0.000000 | 0 |
| F-RR | trojan | G0 | 0.000000 | 0 |
| F-RR | trojan | G0 | 0.000000 | 0 |
| F-RR | trojan | G0 | 1.000000 | 3 |
| F-RR | trojan | G0 | 1.000000 | 33 |
| F-RR | trojan | G0 | 1.000000 | 0 |
| F-RR | trojan | G0 | 1.000000 | 4 |
| F-RR | trojan | G0 | 1.000000 | 0 |
| F-RR | trojan | G0 | 1.000000 | 0 |
| F-RR | trojan | G0 | 2.000000 | 0 |
| F-RR | trojan | G0 | 2.000000 | 1 |
| F-RR | trojan | G0 | 2.000000 | 38 |
| F-RR | trojan | G0 | 2.000000 | 0 |
| F-RR | trojan | G0 | 2.000000 | 0 |
| F-RR | trojan | G0 | 2.000000 | 1 |
| F-RR | trojan | G0 | 3.000000 | 0 |
| F-RR | trojan | G0 | 3.000000 | 3 |
| F-RR | trojan | G0 | 3.000000 | 0 |
| F-RR | trojan | G0 | 3.000000 | 36 |
| F-RR | trojan | G0 | 3.000000 | 1 |
| F-RR | trojan | G0 | 3.000000 | 0 |
| F-RR | trojan | G0 | 4.000000 | 0 |
| F-RR | trojan | G0 | 4.000000 | 0 |
| F-RR | trojan | G0 | 4.000000 | 0 |
| F-RR | trojan | G0 | 4.000000 | 1 |
| F-RR | trojan | G0 | 4.000000 | 36 |
| F-RR | trojan | G0 | 4.000000 | 3 |
| F-RR | trojan | G0 | 5.000000 | 0 |
| F-RR | trojan | G0 | 5.000000 | 0 |
| F-RR | trojan | G0 | 5.000000 | 1 |
| F-RR | trojan | G0 | 5.000000 | 0 |
| F-RR | trojan | G0 | 5.000000 | 1 |
| F-RR | trojan | G0 | 5.000000 | 38 |
| S | trojan | G0 | 0.000000 | 37 |
| S | trojan | G0 | 0.000000 | 2 |
| S | trojan | G0 | 0.000000 | 0 |
| S | trojan | G0 | 0.000000 | 0 |
| S | trojan | G0 | 0.000000 | 1 |
| S | trojan | G0 | 0.000000 | 0 |
| S | trojan | G0 | 1.000000 | 1 |
| S | trojan | G0 | 1.000000 | 36 |
| S | trojan | G0 | 1.000000 | 0 |
| S | trojan | G0 | 1.000000 | 3 |
| S | trojan | G0 | 1.000000 | 0 |
| S | trojan | G0 | 1.000000 | 0 |
| S | trojan | G0 | 2.000000 | 0 |
| S | trojan | G0 | 2.000000 | 1 |
| S | trojan | G0 | 2.000000 | 38 |
| S | trojan | G0 | 2.000000 | 0 |
| S | trojan | G0 | 2.000000 | 0 |
| S | trojan | G0 | 2.000000 | 1 |
| S | trojan | G0 | 3.000000 | 0 |
| S | trojan | G0 | 3.000000 | 3 |
| S | trojan | G0 | 3.000000 | 0 |
| S | trojan | G0 | 3.000000 | 36 |
| S | trojan | G0 | 3.000000 | 1 |
| S | trojan | G0 | 3.000000 | 0 |
| S | trojan | G0 | 4.000000 | 0 |
| S | trojan | G0 | 4.000000 | 0 |
| S | trojan | G0 | 4.000000 | 0 |
| S | trojan | G0 | 4.000000 | 1 |
| S | trojan | G0 | 4.000000 | 37 |
| S | trojan | G0 | 4.000000 | 2 |
| S | trojan | G0 | 5.000000 | 0 |
| S | trojan | G0 | 5.000000 | 0 |
| S | trojan | G0 | 5.000000 | 1 |
| S | trojan | G0 | 5.000000 | 0 |
| S | trojan | G0 | 5.000000 | 1 |
| S | trojan | G0 | 5.000000 | 38 |
| T-G | trojan | G0 | 0.000000 | 36 |
| T-G | trojan | G0 | 0.000000 | 2 |
| T-G | trojan | G0 | 0.000000 | 1 |
| T-G | trojan | G0 | 0.000000 | 0 |
| T-G | trojan | G0 | 0.000000 | 1 |
| T-G | trojan | G0 | 0.000000 | 0 |
| T-G | trojan | G0 | 1.000000 | 2 |
| T-G | trojan | G0 | 1.000000 | 31 |
| T-G | trojan | G0 | 1.000000 | 0 |
| T-G | trojan | G0 | 1.000000 | 7 |
| T-G | trojan | G0 | 1.000000 | 0 |
| T-G | trojan | G0 | 1.000000 | 0 |
| T-G | trojan | G0 | 2.000000 | 0 |
| T-G | trojan | G0 | 2.000000 | 0 |
| T-G | trojan | G0 | 2.000000 | 39 |
| T-G | trojan | G0 | 2.000000 | 0 |
| T-G | trojan | G0 | 2.000000 | 0 |
| T-G | trojan | G0 | 2.000000 | 1 |
| T-G | trojan | G0 | 3.000000 | 0 |
| T-G | trojan | G0 | 3.000000 | 8 |
| T-G | trojan | G0 | 3.000000 | 0 |
| T-G | trojan | G0 | 3.000000 | 30 |
| T-G | trojan | G0 | 3.000000 | 0 |
| T-G | trojan | G0 | 3.000000 | 2 |
| T-G | trojan | G0 | 4.000000 | 0 |
| T-G | trojan | G0 | 4.000000 | 0 |
| T-G | trojan | G0 | 4.000000 | 2 |
| T-G | trojan | G0 | 4.000000 | 0 |
| T-G | trojan | G0 | 4.000000 | 35 |
| T-G | trojan | G0 | 4.000000 | 3 |
| T-G | trojan | G0 | 5.000000 | 0 |
| T-G | trojan | G0 | 5.000000 | 0 |
| T-G | trojan | G0 | 5.000000 | 3 |
| T-G | trojan | G0 | 5.000000 | 0 |
| T-G | trojan | G0 | 5.000000 | 0 |
| T-G | trojan | G0 | 5.000000 | 37 |
| T-P | trojan | G0 | 0.000000 | 35 |
| T-P | trojan | G0 | 0.000000 | 2 |
| T-P | trojan | G0 | 0.000000 | 1 |
| T-P | trojan | G0 | 0.000000 | 1 |
| T-P | trojan | G0 | 0.000000 | 1 |
| T-P | trojan | G0 | 0.000000 | 0 |
| T-P | trojan | G0 | 1.000000 | 1 |
| T-P | trojan | G0 | 1.000000 | 32 |
| T-P | trojan | G0 | 1.000000 | 0 |
| T-P | trojan | G0 | 1.000000 | 7 |
| T-P | trojan | G0 | 1.000000 | 0 |
| T-P | trojan | G0 | 1.000000 | 0 |
| T-P | trojan | G0 | 2.000000 | 0 |
| T-P | trojan | G0 | 2.000000 | 1 |
| T-P | trojan | G0 | 2.000000 | 38 |
| T-P | trojan | G0 | 2.000000 | 0 |
| T-P | trojan | G0 | 2.000000 | 0 |
| T-P | trojan | G0 | 2.000000 | 1 |
| T-P | trojan | G0 | 3.000000 | 1 |
| T-P | trojan | G0 | 3.000000 | 6 |
| T-P | trojan | G0 | 3.000000 | 0 |
| T-P | trojan | G0 | 3.000000 | 31 |
| T-P | trojan | G0 | 3.000000 | 2 |
| T-P | trojan | G0 | 3.000000 | 0 |
| T-P | trojan | G0 | 4.000000 | 0 |
| T-P | trojan | G0 | 4.000000 | 0 |
| T-P | trojan | G0 | 4.000000 | 0 |
| T-P | trojan | G0 | 4.000000 | 0 |
| T-P | trojan | G0 | 4.000000 | 39 |
| T-P | trojan | G0 | 4.000000 | 1 |
| T-P | trojan | G0 | 5.000000 | 0 |
| T-P | trojan | G0 | 5.000000 | 0 |
| T-P | trojan | G0 | 5.000000 | 2 |
| T-P | trojan | G0 | 5.000000 | 0 |
| T-P | trojan | G0 | 5.000000 | 0 |
| T-P | trojan | G0 | 5.000000 | 38 |
| T-RR | trojan | G0 | 0.000000 | 36 |
| T-RR | trojan | G0 | 0.000000 | 2 |
| T-RR | trojan | G0 | 0.000000 | 1 |
| T-RR | trojan | G0 | 0.000000 | 1 |
| T-RR | trojan | G0 | 0.000000 | 0 |
| T-RR | trojan | G0 | 0.000000 | 0 |
| T-RR | trojan | G0 | 1.000000 | 1 |
| T-RR | trojan | G0 | 1.000000 | 33 |
| T-RR | trojan | G0 | 1.000000 | 0 |
| T-RR | trojan | G0 | 1.000000 | 6 |
| T-RR | trojan | G0 | 1.000000 | 0 |
| T-RR | trojan | G0 | 1.000000 | 0 |
| T-RR | trojan | G0 | 2.000000 | 0 |
| T-RR | trojan | G0 | 2.000000 | 0 |
| T-RR | trojan | G0 | 2.000000 | 38 |
| T-RR | trojan | G0 | 2.000000 | 0 |
| T-RR | trojan | G0 | 2.000000 | 0 |
| T-RR | trojan | G0 | 2.000000 | 2 |
| T-RR | trojan | G0 | 3.000000 | 1 |
| T-RR | trojan | G0 | 3.000000 | 7 |
| T-RR | trojan | G0 | 3.000000 | 0 |
| T-RR | trojan | G0 | 3.000000 | 30 |
| T-RR | trojan | G0 | 3.000000 | 2 |
| T-RR | trojan | G0 | 3.000000 | 0 |
| T-RR | trojan | G0 | 4.000000 | 0 |
| T-RR | trojan | G0 | 4.000000 | 0 |
| T-RR | trojan | G0 | 4.000000 | 0 |
| T-RR | trojan | G0 | 4.000000 | 0 |
| T-RR | trojan | G0 | 4.000000 | 37 |
| T-RR | trojan | G0 | 4.000000 | 3 |
| T-RR | trojan | G0 | 5.000000 | 0 |
| T-RR | trojan | G0 | 5.000000 | 0 |
| T-RR | trojan | G0 | 5.000000 | 1 |
| T-RR | trojan | G0 | 5.000000 | 0 |
| T-RR | trojan | G0 | 5.000000 | 1 |
| T-RR | trojan | G0 | 5.000000 | 38 |
| F-G | trojan | G1 | 0.000000 | 36 |
| F-G | trojan | G1 | 0.000000 | 3 |
| F-G | trojan | G1 | 0.000000 | 0 |
| F-G | trojan | G1 | 0.000000 | 0 |
| F-G | trojan | G1 | 0.000000 | 1 |
| F-G | trojan | G1 | 0.000000 | 0 |
| F-G | trojan | G1 | 1.000000 | 2 |
| F-G | trojan | G1 | 1.000000 | 30 |
| F-G | trojan | G1 | 1.000000 | 0 |
| F-G | trojan | G1 | 1.000000 | 8 |
| F-G | trojan | G1 | 1.000000 | 0 |
| F-G | trojan | G1 | 1.000000 | 0 |
| F-G | trojan | G1 | 2.000000 | 0 |
| F-G | trojan | G1 | 2.000000 | 1 |
| F-G | trojan | G1 | 2.000000 | 38 |
| F-G | trojan | G1 | 2.000000 | 0 |
| F-G | trojan | G1 | 2.000000 | 0 |
| F-G | trojan | G1 | 2.000000 | 1 |
| F-G | trojan | G1 | 3.000000 | 0 |
| F-G | trojan | G1 | 3.000000 | 12 |
| F-G | trojan | G1 | 3.000000 | 0 |
| F-G | trojan | G1 | 3.000000 | 28 |
| F-G | trojan | G1 | 3.000000 | 0 |
| F-G | trojan | G1 | 3.000000 | 0 |
| F-G | trojan | G1 | 4.000000 | 0 |
| F-G | trojan | G1 | 4.000000 | 0 |
| F-G | trojan | G1 | 4.000000 | 0 |
| F-G | trojan | G1 | 4.000000 | 0 |
| F-G | trojan | G1 | 4.000000 | 40 |
| F-G | trojan | G1 | 4.000000 | 0 |
| F-G | trojan | G1 | 5.000000 | 1 |
| F-G | trojan | G1 | 5.000000 | 0 |
| F-G | trojan | G1 | 5.000000 | 0 |
| F-G | trojan | G1 | 5.000000 | 0 |
| F-G | trojan | G1 | 5.000000 | 2 |
| F-G | trojan | G1 | 5.000000 | 37 |
| F-P | trojan | G1 | 0.000000 | 35 |
| F-P | trojan | G1 | 0.000000 | 4 |
| F-P | trojan | G1 | 0.000000 | 0 |
| F-P | trojan | G1 | 0.000000 | 0 |
| F-P | trojan | G1 | 0.000000 | 1 |
| F-P | trojan | G1 | 0.000000 | 0 |
| F-P | trojan | G1 | 1.000000 | 2 |
| F-P | trojan | G1 | 1.000000 | 35 |
| F-P | trojan | G1 | 1.000000 | 0 |
| F-P | trojan | G1 | 1.000000 | 3 |
| F-P | trojan | G1 | 1.000000 | 0 |
| F-P | trojan | G1 | 1.000000 | 0 |
| F-P | trojan | G1 | 2.000000 | 0 |
| F-P | trojan | G1 | 2.000000 | 0 |
| F-P | trojan | G1 | 2.000000 | 39 |
| F-P | trojan | G1 | 2.000000 | 0 |
| F-P | trojan | G1 | 2.000000 | 0 |
| F-P | trojan | G1 | 2.000000 | 1 |
| F-P | trojan | G1 | 3.000000 | 0 |
| F-P | trojan | G1 | 3.000000 | 11 |
| F-P | trojan | G1 | 3.000000 | 0 |
| F-P | trojan | G1 | 3.000000 | 28 |
| F-P | trojan | G1 | 3.000000 | 1 |
| F-P | trojan | G1 | 3.000000 | 0 |
| F-P | trojan | G1 | 4.000000 | 0 |
| F-P | trojan | G1 | 4.000000 | 0 |
| F-P | trojan | G1 | 4.000000 | 0 |
| F-P | trojan | G1 | 4.000000 | 0 |
| F-P | trojan | G1 | 4.000000 | 40 |
| F-P | trojan | G1 | 4.000000 | 0 |
| F-P | trojan | G1 | 5.000000 | 0 |
| F-P | trojan | G1 | 5.000000 | 0 |
| F-P | trojan | G1 | 5.000000 | 1 |
| F-P | trojan | G1 | 5.000000 | 0 |
| F-P | trojan | G1 | 5.000000 | 0 |
| F-P | trojan | G1 | 5.000000 | 39 |
| F-RR | trojan | G1 | 0.000000 | 34 |
| F-RR | trojan | G1 | 0.000000 | 4 |
| F-RR | trojan | G1 | 0.000000 | 1 |
| F-RR | trojan | G1 | 0.000000 | 0 |
| F-RR | trojan | G1 | 0.000000 | 1 |
| F-RR | trojan | G1 | 0.000000 | 0 |
| F-RR | trojan | G1 | 1.000000 | 5 |
| F-RR | trojan | G1 | 1.000000 | 33 |
| F-RR | trojan | G1 | 1.000000 | 0 |
| F-RR | trojan | G1 | 1.000000 | 2 |
| F-RR | trojan | G1 | 1.000000 | 0 |
| F-RR | trojan | G1 | 1.000000 | 0 |
| F-RR | trojan | G1 | 2.000000 | 0 |
| F-RR | trojan | G1 | 2.000000 | 1 |
| F-RR | trojan | G1 | 2.000000 | 38 |
| F-RR | trojan | G1 | 2.000000 | 0 |
| F-RR | trojan | G1 | 2.000000 | 0 |
| F-RR | trojan | G1 | 2.000000 | 1 |
| F-RR | trojan | G1 | 3.000000 | 0 |
| F-RR | trojan | G1 | 3.000000 | 11 |
| F-RR | trojan | G1 | 3.000000 | 0 |
| F-RR | trojan | G1 | 3.000000 | 27 |
| F-RR | trojan | G1 | 3.000000 | 2 |
| F-RR | trojan | G1 | 3.000000 | 0 |
| F-RR | trojan | G1 | 4.000000 | 0 |
| F-RR | trojan | G1 | 4.000000 | 0 |
| F-RR | trojan | G1 | 4.000000 | 0 |
| F-RR | trojan | G1 | 4.000000 | 0 |
| F-RR | trojan | G1 | 4.000000 | 40 |
| F-RR | trojan | G1 | 4.000000 | 0 |
| F-RR | trojan | G1 | 5.000000 | 0 |
| F-RR | trojan | G1 | 5.000000 | 0 |
| F-RR | trojan | G1 | 5.000000 | 1 |
| F-RR | trojan | G1 | 5.000000 | 0 |
| F-RR | trojan | G1 | 5.000000 | 1 |
| F-RR | trojan | G1 | 5.000000 | 38 |
| S | trojan | G1 | 0.000000 | 33 |
| S | trojan | G1 | 0.000000 | 4 |
| S | trojan | G1 | 0.000000 | 1 |
| S | trojan | G1 | 0.000000 | 0 |
| S | trojan | G1 | 0.000000 | 2 |
| S | trojan | G1 | 0.000000 | 0 |
| S | trojan | G1 | 1.000000 | 3 |
| S | trojan | G1 | 1.000000 | 36 |
| S | trojan | G1 | 1.000000 | 0 |
| S | trojan | G1 | 1.000000 | 1 |
| S | trojan | G1 | 1.000000 | 0 |
| S | trojan | G1 | 1.000000 | 0 |
| S | trojan | G1 | 2.000000 | 0 |
| S | trojan | G1 | 2.000000 | 0 |
| S | trojan | G1 | 2.000000 | 39 |
| S | trojan | G1 | 2.000000 | 0 |
| S | trojan | G1 | 2.000000 | 0 |
| S | trojan | G1 | 2.000000 | 1 |
| S | trojan | G1 | 3.000000 | 0 |
| S | trojan | G1 | 3.000000 | 12 |
| S | trojan | G1 | 3.000000 | 0 |
| S | trojan | G1 | 3.000000 | 27 |
| S | trojan | G1 | 3.000000 | 1 |
| S | trojan | G1 | 3.000000 | 0 |
| S | trojan | G1 | 4.000000 | 0 |
| S | trojan | G1 | 4.000000 | 0 |
| S | trojan | G1 | 4.000000 | 0 |
| S | trojan | G1 | 4.000000 | 0 |
| S | trojan | G1 | 4.000000 | 40 |
| S | trojan | G1 | 4.000000 | 0 |
| S | trojan | G1 | 5.000000 | 0 |
| S | trojan | G1 | 5.000000 | 0 |
| S | trojan | G1 | 5.000000 | 0 |
| S | trojan | G1 | 5.000000 | 0 |
| S | trojan | G1 | 5.000000 | 2 |
| S | trojan | G1 | 5.000000 | 38 |
| T-G | trojan | G1 | 0.000000 | 36 |
| T-G | trojan | G1 | 0.000000 | 3 |
| T-G | trojan | G1 | 0.000000 | 0 |
| T-G | trojan | G1 | 0.000000 | 1 |
| T-G | trojan | G1 | 0.000000 | 0 |
| T-G | trojan | G1 | 0.000000 | 0 |
| T-G | trojan | G1 | 1.000000 | 3 |
| T-G | trojan | G1 | 1.000000 | 27 |
| T-G | trojan | G1 | 1.000000 | 0 |
| T-G | trojan | G1 | 1.000000 | 10 |
| T-G | trojan | G1 | 1.000000 | 0 |
| T-G | trojan | G1 | 1.000000 | 0 |
| T-G | trojan | G1 | 2.000000 | 0 |
| T-G | trojan | G1 | 2.000000 | 1 |
| T-G | trojan | G1 | 2.000000 | 38 |
| T-G | trojan | G1 | 2.000000 | 0 |
| T-G | trojan | G1 | 2.000000 | 0 |
| T-G | trojan | G1 | 2.000000 | 1 |
| T-G | trojan | G1 | 3.000000 | 0 |
| T-G | trojan | G1 | 3.000000 | 14 |
| T-G | trojan | G1 | 3.000000 | 0 |
| T-G | trojan | G1 | 3.000000 | 26 |
| T-G | trojan | G1 | 3.000000 | 0 |
| T-G | trojan | G1 | 3.000000 | 0 |
| T-G | trojan | G1 | 4.000000 | 0 |
| T-G | trojan | G1 | 4.000000 | 0 |
| T-G | trojan | G1 | 4.000000 | 0 |
| T-G | trojan | G1 | 4.000000 | 3 |
| T-G | trojan | G1 | 4.000000 | 37 |
| T-G | trojan | G1 | 4.000000 | 0 |
| T-G | trojan | G1 | 5.000000 | 2 |
| T-G | trojan | G1 | 5.000000 | 0 |
| T-G | trojan | G1 | 5.000000 | 0 |
| T-G | trojan | G1 | 5.000000 | 0 |
| T-G | trojan | G1 | 5.000000 | 2 |
| T-G | trojan | G1 | 5.000000 | 36 |
| T-P | trojan | G1 | 0.000000 | 34 |
| T-P | trojan | G1 | 0.000000 | 4 |
| T-P | trojan | G1 | 0.000000 | 0 |
| T-P | trojan | G1 | 0.000000 | 1 |
| T-P | trojan | G1 | 0.000000 | 1 |
| T-P | trojan | G1 | 0.000000 | 0 |
| T-P | trojan | G1 | 1.000000 | 3 |
| T-P | trojan | G1 | 1.000000 | 29 |
| T-P | trojan | G1 | 1.000000 | 0 |
| T-P | trojan | G1 | 1.000000 | 8 |
| T-P | trojan | G1 | 1.000000 | 0 |
| T-P | trojan | G1 | 1.000000 | 0 |
| T-P | trojan | G1 | 2.000000 | 0 |
| T-P | trojan | G1 | 2.000000 | 1 |
| T-P | trojan | G1 | 2.000000 | 38 |
| T-P | trojan | G1 | 2.000000 | 0 |
| T-P | trojan | G1 | 2.000000 | 0 |
| T-P | trojan | G1 | 2.000000 | 1 |
| T-P | trojan | G1 | 3.000000 | 0 |
| T-P | trojan | G1 | 3.000000 | 15 |
| T-P | trojan | G1 | 3.000000 | 0 |
| T-P | trojan | G1 | 3.000000 | 25 |
| T-P | trojan | G1 | 3.000000 | 0 |
| T-P | trojan | G1 | 3.000000 | 0 |
| T-P | trojan | G1 | 4.000000 | 0 |
| T-P | trojan | G1 | 4.000000 | 0 |
| T-P | trojan | G1 | 4.000000 | 0 |
| T-P | trojan | G1 | 4.000000 | 0 |
| T-P | trojan | G1 | 4.000000 | 40 |
| T-P | trojan | G1 | 4.000000 | 0 |
| T-P | trojan | G1 | 5.000000 | 0 |
| T-P | trojan | G1 | 5.000000 | 0 |
| T-P | trojan | G1 | 5.000000 | 0 |
| T-P | trojan | G1 | 5.000000 | 0 |
| T-P | trojan | G1 | 5.000000 | 1 |
| T-P | trojan | G1 | 5.000000 | 39 |
| T-RR | trojan | G1 | 0.000000 | 34 |
| T-RR | trojan | G1 | 0.000000 | 5 |
| T-RR | trojan | G1 | 0.000000 | 0 |
| T-RR | trojan | G1 | 0.000000 | 1 |
| T-RR | trojan | G1 | 0.000000 | 0 |
| T-RR | trojan | G1 | 0.000000 | 0 |
| T-RR | trojan | G1 | 1.000000 | 5 |
| T-RR | trojan | G1 | 1.000000 | 29 |
| T-RR | trojan | G1 | 1.000000 | 0 |
| T-RR | trojan | G1 | 1.000000 | 6 |
| T-RR | trojan | G1 | 1.000000 | 0 |
| T-RR | trojan | G1 | 1.000000 | 0 |
| T-RR | trojan | G1 | 2.000000 | 0 |
| T-RR | trojan | G1 | 2.000000 | 0 |
| T-RR | trojan | G1 | 2.000000 | 39 |
| T-RR | trojan | G1 | 2.000000 | 0 |
| T-RR | trojan | G1 | 2.000000 | 0 |
| T-RR | trojan | G1 | 2.000000 | 1 |
| T-RR | trojan | G1 | 3.000000 | 0 |
| T-RR | trojan | G1 | 3.000000 | 9 |
| T-RR | trojan | G1 | 3.000000 | 0 |
| T-RR | trojan | G1 | 3.000000 | 29 |
| T-RR | trojan | G1 | 3.000000 | 2 |
| T-RR | trojan | G1 | 3.000000 | 0 |
| T-RR | trojan | G1 | 4.000000 | 0 |
| T-RR | trojan | G1 | 4.000000 | 0 |
| T-RR | trojan | G1 | 4.000000 | 0 |
| T-RR | trojan | G1 | 4.000000 | 1 |
| T-RR | trojan | G1 | 4.000000 | 38 |
| T-RR | trojan | G1 | 4.000000 | 1 |
| T-RR | trojan | G1 | 5.000000 | 0 |
| T-RR | trojan | G1 | 5.000000 | 0 |
| T-RR | trojan | G1 | 5.000000 | 0 |
| T-RR | trojan | G1 | 5.000000 | 0 |
| T-RR | trojan | G1 | 5.000000 | 2 |
| T-RR | trojan | G1 | 5.000000 | 38 |
| F-G | trojan | G2 | 0.000000 | 36 |
| F-G | trojan | G2 | 0.000000 | 3 |
| F-G | trojan | G2 | 0.000000 | 0 |
| F-G | trojan | G2 | 0.000000 | 0 |
| F-G | trojan | G2 | 0.000000 | 1 |
| F-G | trojan | G2 | 0.000000 | 0 |
| F-G | trojan | G2 | 1.000000 | 2 |
| F-G | trojan | G2 | 1.000000 | 19 |
| F-G | trojan | G2 | 1.000000 | 0 |
| F-G | trojan | G2 | 1.000000 | 19 |
| F-G | trojan | G2 | 1.000000 | 0 |
| F-G | trojan | G2 | 1.000000 | 0 |
| F-G | trojan | G2 | 2.000000 | 0 |
| F-G | trojan | G2 | 2.000000 | 0 |
| F-G | trojan | G2 | 2.000000 | 39 |
| F-G | trojan | G2 | 2.000000 | 0 |
| F-G | trojan | G2 | 2.000000 | 0 |
| F-G | trojan | G2 | 2.000000 | 1 |
| F-G | trojan | G2 | 3.000000 | 0 |
| F-G | trojan | G2 | 3.000000 | 2 |
| F-G | trojan | G2 | 3.000000 | 0 |
| F-G | trojan | G2 | 3.000000 | 37 |
| F-G | trojan | G2 | 3.000000 | 1 |
| F-G | trojan | G2 | 3.000000 | 0 |
| F-G | trojan | G2 | 4.000000 | 0 |
| F-G | trojan | G2 | 4.000000 | 0 |
| F-G | trojan | G2 | 4.000000 | 0 |
| F-G | trojan | G2 | 4.000000 | 0 |
| F-G | trojan | G2 | 4.000000 | 40 |
| F-G | trojan | G2 | 4.000000 | 0 |
| F-G | trojan | G2 | 5.000000 | 1 |
| F-G | trojan | G2 | 5.000000 | 0 |
| F-G | trojan | G2 | 5.000000 | 0 |
| F-G | trojan | G2 | 5.000000 | 0 |
| F-G | trojan | G2 | 5.000000 | 7 |
| F-G | trojan | G2 | 5.000000 | 32 |
| F-P | trojan | G2 | 0.000000 | 34 |
| F-P | trojan | G2 | 0.000000 | 2 |
| F-P | trojan | G2 | 0.000000 | 1 |
| F-P | trojan | G2 | 0.000000 | 1 |
| F-P | trojan | G2 | 0.000000 | 2 |
| F-P | trojan | G2 | 0.000000 | 0 |
| F-P | trojan | G2 | 1.000000 | 3 |
| F-P | trojan | G2 | 1.000000 | 20 |
| F-P | trojan | G2 | 1.000000 | 0 |
| F-P | trojan | G2 | 1.000000 | 17 |
| F-P | trojan | G2 | 1.000000 | 0 |
| F-P | trojan | G2 | 1.000000 | 0 |
| F-P | trojan | G2 | 2.000000 | 0 |
| F-P | trojan | G2 | 2.000000 | 0 |
| F-P | trojan | G2 | 2.000000 | 39 |
| F-P | trojan | G2 | 2.000000 | 0 |
| F-P | trojan | G2 | 2.000000 | 0 |
| F-P | trojan | G2 | 2.000000 | 1 |
| F-P | trojan | G2 | 3.000000 | 0 |
| F-P | trojan | G2 | 3.000000 | 1 |
| F-P | trojan | G2 | 3.000000 | 0 |
| F-P | trojan | G2 | 3.000000 | 38 |
| F-P | trojan | G2 | 3.000000 | 1 |
| F-P | trojan | G2 | 3.000000 | 0 |
| F-P | trojan | G2 | 4.000000 | 0 |
| F-P | trojan | G2 | 4.000000 | 0 |
| F-P | trojan | G2 | 4.000000 | 0 |
| F-P | trojan | G2 | 4.000000 | 0 |
| F-P | trojan | G2 | 4.000000 | 40 |
| F-P | trojan | G2 | 4.000000 | 0 |
| F-P | trojan | G2 | 5.000000 | 0 |
| F-P | trojan | G2 | 5.000000 | 0 |
| F-P | trojan | G2 | 5.000000 | 1 |
| F-P | trojan | G2 | 5.000000 | 0 |
| F-P | trojan | G2 | 5.000000 | 6 |
| F-P | trojan | G2 | 5.000000 | 33 |
| F-RR | trojan | G2 | 0.000000 | 36 |
| F-RR | trojan | G2 | 0.000000 | 0 |
| F-RR | trojan | G2 | 0.000000 | 0 |
| F-RR | trojan | G2 | 0.000000 | 1 |
| F-RR | trojan | G2 | 0.000000 | 3 |
| F-RR | trojan | G2 | 0.000000 | 0 |
| F-RR | trojan | G2 | 1.000000 | 5 |
| F-RR | trojan | G2 | 1.000000 | 15 |
| F-RR | trojan | G2 | 1.000000 | 0 |
| F-RR | trojan | G2 | 1.000000 | 20 |
| F-RR | trojan | G2 | 1.000000 | 0 |
| F-RR | trojan | G2 | 1.000000 | 0 |
| F-RR | trojan | G2 | 2.000000 | 0 |
| F-RR | trojan | G2 | 2.000000 | 0 |
| F-RR | trojan | G2 | 2.000000 | 39 |
| F-RR | trojan | G2 | 2.000000 | 0 |
| F-RR | trojan | G2 | 2.000000 | 0 |
| F-RR | trojan | G2 | 2.000000 | 1 |
| F-RR | trojan | G2 | 3.000000 | 0 |
| F-RR | trojan | G2 | 3.000000 | 0 |
| F-RR | trojan | G2 | 3.000000 | 0 |
| F-RR | trojan | G2 | 3.000000 | 38 |
| F-RR | trojan | G2 | 3.000000 | 2 |
| F-RR | trojan | G2 | 3.000000 | 0 |
| F-RR | trojan | G2 | 4.000000 | 0 |
| F-RR | trojan | G2 | 4.000000 | 0 |
| F-RR | trojan | G2 | 4.000000 | 0 |
| F-RR | trojan | G2 | 4.000000 | 0 |
| F-RR | trojan | G2 | 4.000000 | 40 |
| F-RR | trojan | G2 | 4.000000 | 0 |
| F-RR | trojan | G2 | 5.000000 | 0 |
| F-RR | trojan | G2 | 5.000000 | 0 |
| F-RR | trojan | G2 | 5.000000 | 1 |
| F-RR | trojan | G2 | 5.000000 | 0 |
| F-RR | trojan | G2 | 5.000000 | 8 |
| F-RR | trojan | G2 | 5.000000 | 31 |
| S | trojan | G2 | 0.000000 | 35 |
| S | trojan | G2 | 0.000000 | 1 |
| S | trojan | G2 | 0.000000 | 1 |
| S | trojan | G2 | 0.000000 | 1 |
| S | trojan | G2 | 0.000000 | 2 |
| S | trojan | G2 | 0.000000 | 0 |
| S | trojan | G2 | 1.000000 | 5 |
| S | trojan | G2 | 1.000000 | 19 |
| S | trojan | G2 | 1.000000 | 0 |
| S | trojan | G2 | 1.000000 | 16 |
| S | trojan | G2 | 1.000000 | 0 |
| S | trojan | G2 | 1.000000 | 0 |
| S | trojan | G2 | 2.000000 | 0 |
| S | trojan | G2 | 2.000000 | 0 |
| S | trojan | G2 | 2.000000 | 39 |
| S | trojan | G2 | 2.000000 | 0 |
| S | trojan | G2 | 2.000000 | 0 |
| S | trojan | G2 | 2.000000 | 1 |
| S | trojan | G2 | 3.000000 | 0 |
| S | trojan | G2 | 3.000000 | 0 |
| S | trojan | G2 | 3.000000 | 0 |
| S | trojan | G2 | 3.000000 | 38 |
| S | trojan | G2 | 3.000000 | 2 |
| S | trojan | G2 | 3.000000 | 0 |
| S | trojan | G2 | 4.000000 | 0 |
| S | trojan | G2 | 4.000000 | 0 |
| S | trojan | G2 | 4.000000 | 0 |
| S | trojan | G2 | 4.000000 | 0 |
| S | trojan | G2 | 4.000000 | 40 |
| S | trojan | G2 | 4.000000 | 0 |
| S | trojan | G2 | 5.000000 | 0 |
| S | trojan | G2 | 5.000000 | 0 |
| S | trojan | G2 | 5.000000 | 2 |
| S | trojan | G2 | 5.000000 | 0 |
| S | trojan | G2 | 5.000000 | 7 |
| S | trojan | G2 | 5.000000 | 31 |
| T-G | trojan | G2 | 0.000000 | 35 |
| T-G | trojan | G2 | 0.000000 | 3 |
| T-G | trojan | G2 | 0.000000 | 1 |
| T-G | trojan | G2 | 0.000000 | 0 |
| T-G | trojan | G2 | 0.000000 | 1 |
| T-G | trojan | G2 | 0.000000 | 0 |
| T-G | trojan | G2 | 1.000000 | 5 |
| T-G | trojan | G2 | 1.000000 | 22 |
| T-G | trojan | G2 | 1.000000 | 0 |
| T-G | trojan | G2 | 1.000000 | 13 |
| T-G | trojan | G2 | 1.000000 | 0 |
| T-G | trojan | G2 | 1.000000 | 0 |
| T-G | trojan | G2 | 2.000000 | 0 |
| T-G | trojan | G2 | 2.000000 | 0 |
| T-G | trojan | G2 | 2.000000 | 38 |
| T-G | trojan | G2 | 2.000000 | 0 |
| T-G | trojan | G2 | 2.000000 | 0 |
| T-G | trojan | G2 | 2.000000 | 2 |
| T-G | trojan | G2 | 3.000000 | 1 |
| T-G | trojan | G2 | 3.000000 | 9 |
| T-G | trojan | G2 | 3.000000 | 0 |
| T-G | trojan | G2 | 3.000000 | 29 |
| T-G | trojan | G2 | 3.000000 | 1 |
| T-G | trojan | G2 | 3.000000 | 0 |
| T-G | trojan | G2 | 4.000000 | 0 |
| T-G | trojan | G2 | 4.000000 | 0 |
| T-G | trojan | G2 | 4.000000 | 0 |
| T-G | trojan | G2 | 4.000000 | 0 |
| T-G | trojan | G2 | 4.000000 | 40 |
| T-G | trojan | G2 | 4.000000 | 0 |
| T-G | trojan | G2 | 5.000000 | 0 |
| T-G | trojan | G2 | 5.000000 | 0 |
| T-G | trojan | G2 | 5.000000 | 0 |
| T-G | trojan | G2 | 5.000000 | 0 |
| T-G | trojan | G2 | 5.000000 | 10 |
| T-G | trojan | G2 | 5.000000 | 30 |
| T-P | trojan | G2 | 0.000000 | 32 |
| T-P | trojan | G2 | 0.000000 | 1 |
| T-P | trojan | G2 | 0.000000 | 3 |
| T-P | trojan | G2 | 0.000000 | 1 |
| T-P | trojan | G2 | 0.000000 | 3 |
| T-P | trojan | G2 | 0.000000 | 0 |
| T-P | trojan | G2 | 1.000000 | 4 |
| T-P | trojan | G2 | 1.000000 | 25 |
| T-P | trojan | G2 | 1.000000 | 0 |
| T-P | trojan | G2 | 1.000000 | 11 |
| T-P | trojan | G2 | 1.000000 | 0 |
| T-P | trojan | G2 | 1.000000 | 0 |
| T-P | trojan | G2 | 2.000000 | 0 |
| T-P | trojan | G2 | 2.000000 | 0 |
| T-P | trojan | G2 | 2.000000 | 38 |
| T-P | trojan | G2 | 2.000000 | 0 |
| T-P | trojan | G2 | 2.000000 | 0 |
| T-P | trojan | G2 | 2.000000 | 2 |
| T-P | trojan | G2 | 3.000000 | 1 |
| T-P | trojan | G2 | 3.000000 | 6 |
| T-P | trojan | G2 | 3.000000 | 0 |
| T-P | trojan | G2 | 3.000000 | 32 |
| T-P | trojan | G2 | 3.000000 | 1 |
| T-P | trojan | G2 | 3.000000 | 0 |
| T-P | trojan | G2 | 4.000000 | 0 |
| T-P | trojan | G2 | 4.000000 | 0 |
| T-P | trojan | G2 | 4.000000 | 0 |
| T-P | trojan | G2 | 4.000000 | 0 |
| T-P | trojan | G2 | 4.000000 | 38 |
| T-P | trojan | G2 | 4.000000 | 2 |
| T-P | trojan | G2 | 5.000000 | 0 |
| T-P | trojan | G2 | 5.000000 | 0 |
| T-P | trojan | G2 | 5.000000 | 1 |
| T-P | trojan | G2 | 5.000000 | 0 |
| T-P | trojan | G2 | 5.000000 | 7 |
| T-P | trojan | G2 | 5.000000 | 32 |
| T-RR | trojan | G2 | 0.000000 | 35 |
| T-RR | trojan | G2 | 0.000000 | 0 |
| T-RR | trojan | G2 | 0.000000 | 1 |
| T-RR | trojan | G2 | 0.000000 | 2 |
| T-RR | trojan | G2 | 0.000000 | 2 |
| T-RR | trojan | G2 | 0.000000 | 0 |
| T-RR | trojan | G2 | 1.000000 | 7 |
| T-RR | trojan | G2 | 1.000000 | 23 |
| T-RR | trojan | G2 | 1.000000 | 0 |
| T-RR | trojan | G2 | 1.000000 | 10 |
| T-RR | trojan | G2 | 1.000000 | 0 |
| T-RR | trojan | G2 | 1.000000 | 0 |
| T-RR | trojan | G2 | 2.000000 | 0 |
| T-RR | trojan | G2 | 2.000000 | 0 |
| T-RR | trojan | G2 | 2.000000 | 38 |
| T-RR | trojan | G2 | 2.000000 | 0 |
| T-RR | trojan | G2 | 2.000000 | 0 |
| T-RR | trojan | G2 | 2.000000 | 2 |
| T-RR | trojan | G2 | 3.000000 | 1 |
| T-RR | trojan | G2 | 3.000000 | 5 |
| T-RR | trojan | G2 | 3.000000 | 0 |
| T-RR | trojan | G2 | 3.000000 | 32 |
| T-RR | trojan | G2 | 3.000000 | 2 |
| T-RR | trojan | G2 | 3.000000 | 0 |
| T-RR | trojan | G2 | 4.000000 | 0 |
| T-RR | trojan | G2 | 4.000000 | 0 |
| T-RR | trojan | G2 | 4.000000 | 0 |
| T-RR | trojan | G2 | 4.000000 | 0 |
| T-RR | trojan | G2 | 4.000000 | 40 |
| T-RR | trojan | G2 | 4.000000 | 0 |
| T-RR | trojan | G2 | 5.000000 | 0 |
| T-RR | trojan | G2 | 5.000000 | 0 |
| T-RR | trojan | G2 | 5.000000 | 1 |
| T-RR | trojan | G2 | 5.000000 | 0 |
| T-RR | trojan | G2 | 5.000000 | 8 |
| T-RR | trojan | G2 | 5.000000 | 31 |
| F-G | vless | G0 | 0.000000 | 31 |
| F-G | vless | G0 | 0.000000 | 7 |
| F-G | vless | G0 | 0.000000 | 0 |
| F-G | vless | G0 | 0.000000 | 0 |
| F-G | vless | G0 | 0.000000 | 0 |
| F-G | vless | G0 | 0.000000 | 2 |
| F-G | vless | G0 | 1.000000 | 7 |
| F-G | vless | G0 | 1.000000 | 25 |
| F-G | vless | G0 | 1.000000 | 0 |
| F-G | vless | G0 | 1.000000 | 8 |
| F-G | vless | G0 | 1.000000 | 0 |
| F-G | vless | G0 | 1.000000 | 0 |
| F-G | vless | G0 | 2.000000 | 0 |
| F-G | vless | G0 | 2.000000 | 1 |
| F-G | vless | G0 | 2.000000 | 34 |
| F-G | vless | G0 | 2.000000 | 0 |
| F-G | vless | G0 | 2.000000 | 1 |
| F-G | vless | G0 | 2.000000 | 4 |
| F-G | vless | G0 | 3.000000 | 2 |
| F-G | vless | G0 | 3.000000 | 6 |
| F-G | vless | G0 | 3.000000 | 0 |
| F-G | vless | G0 | 3.000000 | 29 |
| F-G | vless | G0 | 3.000000 | 3 |
| F-G | vless | G0 | 3.000000 | 0 |
| F-G | vless | G0 | 4.000000 | 2 |
| F-G | vless | G0 | 4.000000 | 0 |
| F-G | vless | G0 | 4.000000 | 0 |
| F-G | vless | G0 | 4.000000 | 3 |
| F-G | vless | G0 | 4.000000 | 31 |
| F-G | vless | G0 | 4.000000 | 4 |
| F-G | vless | G0 | 5.000000 | 0 |
| F-G | vless | G0 | 5.000000 | 0 |
| F-G | vless | G0 | 5.000000 | 0 |
| F-G | vless | G0 | 5.000000 | 0 |
| F-G | vless | G0 | 5.000000 | 2 |
| F-G | vless | G0 | 5.000000 | 38 |
| F-P | vless | G0 | 0.000000 | 32 |
| F-P | vless | G0 | 0.000000 | 7 |
| F-P | vless | G0 | 0.000000 | 0 |
| F-P | vless | G0 | 0.000000 | 0 |
| F-P | vless | G0 | 0.000000 | 0 |
| F-P | vless | G0 | 0.000000 | 1 |
| F-P | vless | G0 | 1.000000 | 6 |
| F-P | vless | G0 | 1.000000 | 25 |
| F-P | vless | G0 | 1.000000 | 0 |
| F-P | vless | G0 | 1.000000 | 9 |
| F-P | vless | G0 | 1.000000 | 0 |
| F-P | vless | G0 | 1.000000 | 0 |
| F-P | vless | G0 | 2.000000 | 1 |
| F-P | vless | G0 | 2.000000 | 1 |
| F-P | vless | G0 | 2.000000 | 33 |
| F-P | vless | G0 | 2.000000 | 0 |
| F-P | vless | G0 | 2.000000 | 1 |
| F-P | vless | G0 | 2.000000 | 4 |
| F-P | vless | G0 | 3.000000 | 1 |
| F-P | vless | G0 | 3.000000 | 6 |
| F-P | vless | G0 | 3.000000 | 0 |
| F-P | vless | G0 | 3.000000 | 29 |
| F-P | vless | G0 | 3.000000 | 4 |
| F-P | vless | G0 | 3.000000 | 0 |
| F-P | vless | G0 | 4.000000 | 2 |
| F-P | vless | G0 | 4.000000 | 0 |
| F-P | vless | G0 | 4.000000 | 0 |
| F-P | vless | G0 | 4.000000 | 2 |
| F-P | vless | G0 | 4.000000 | 33 |
| F-P | vless | G0 | 4.000000 | 3 |
| F-P | vless | G0 | 5.000000 | 0 |
| F-P | vless | G0 | 5.000000 | 0 |
| F-P | vless | G0 | 5.000000 | 0 |
| F-P | vless | G0 | 5.000000 | 0 |
| F-P | vless | G0 | 5.000000 | 2 |
| F-P | vless | G0 | 5.000000 | 38 |
| F-RR | vless | G0 | 0.000000 | 32 |
| F-RR | vless | G0 | 0.000000 | 7 |
| F-RR | vless | G0 | 0.000000 | 0 |
| F-RR | vless | G0 | 0.000000 | 0 |
| F-RR | vless | G0 | 0.000000 | 0 |
| F-RR | vless | G0 | 0.000000 | 1 |
| F-RR | vless | G0 | 1.000000 | 6 |
| F-RR | vless | G0 | 1.000000 | 24 |
| F-RR | vless | G0 | 1.000000 | 0 |
| F-RR | vless | G0 | 1.000000 | 10 |
| F-RR | vless | G0 | 1.000000 | 0 |
| F-RR | vless | G0 | 1.000000 | 0 |
| F-RR | vless | G0 | 2.000000 | 0 |
| F-RR | vless | G0 | 2.000000 | 1 |
| F-RR | vless | G0 | 2.000000 | 34 |
| F-RR | vless | G0 | 2.000000 | 0 |
| F-RR | vless | G0 | 2.000000 | 1 |
| F-RR | vless | G0 | 2.000000 | 4 |
| F-RR | vless | G0 | 3.000000 | 1 |
| F-RR | vless | G0 | 3.000000 | 6 |
| F-RR | vless | G0 | 3.000000 | 0 |
| F-RR | vless | G0 | 3.000000 | 29 |
| F-RR | vless | G0 | 3.000000 | 4 |
| F-RR | vless | G0 | 3.000000 | 0 |
| F-RR | vless | G0 | 4.000000 | 5 |
| F-RR | vless | G0 | 4.000000 | 0 |
| F-RR | vless | G0 | 4.000000 | 0 |
| F-RR | vless | G0 | 4.000000 | 2 |
| F-RR | vless | G0 | 4.000000 | 27 |
| F-RR | vless | G0 | 4.000000 | 6 |
| F-RR | vless | G0 | 5.000000 | 1 |
| F-RR | vless | G0 | 5.000000 | 0 |
| F-RR | vless | G0 | 5.000000 | 0 |
| F-RR | vless | G0 | 5.000000 | 0 |
| F-RR | vless | G0 | 5.000000 | 2 |
| F-RR | vless | G0 | 5.000000 | 37 |
| S | vless | G0 | 0.000000 | 32 |
| S | vless | G0 | 0.000000 | 7 |
| S | vless | G0 | 0.000000 | 1 |
| S | vless | G0 | 0.000000 | 0 |
| S | vless | G0 | 0.000000 | 0 |
| S | vless | G0 | 0.000000 | 0 |
| S | vless | G0 | 1.000000 | 6 |
| S | vless | G0 | 1.000000 | 24 |
| S | vless | G0 | 1.000000 | 0 |
| S | vless | G0 | 1.000000 | 10 |
| S | vless | G0 | 1.000000 | 0 |
| S | vless | G0 | 1.000000 | 0 |
| S | vless | G0 | 2.000000 | 0 |
| S | vless | G0 | 2.000000 | 0 |
| S | vless | G0 | 2.000000 | 34 |
| S | vless | G0 | 2.000000 | 0 |
| S | vless | G0 | 2.000000 | 2 |
| S | vless | G0 | 2.000000 | 4 |
| S | vless | G0 | 3.000000 | 1 |
| S | vless | G0 | 3.000000 | 6 |
| S | vless | G0 | 3.000000 | 0 |
| S | vless | G0 | 3.000000 | 29 |
| S | vless | G0 | 3.000000 | 4 |
| S | vless | G0 | 3.000000 | 0 |
| S | vless | G0 | 4.000000 | 4 |
| S | vless | G0 | 4.000000 | 0 |
| S | vless | G0 | 4.000000 | 0 |
| S | vless | G0 | 4.000000 | 3 |
| S | vless | G0 | 4.000000 | 31 |
| S | vless | G0 | 4.000000 | 2 |
| S | vless | G0 | 5.000000 | 0 |
| S | vless | G0 | 5.000000 | 0 |
| S | vless | G0 | 5.000000 | 0 |
| S | vless | G0 | 5.000000 | 0 |
| S | vless | G0 | 5.000000 | 2 |
| S | vless | G0 | 5.000000 | 38 |
| T-G | vless | G0 | 0.000000 | 29 |
| T-G | vless | G0 | 0.000000 | 11 |
| T-G | vless | G0 | 0.000000 | 0 |
| T-G | vless | G0 | 0.000000 | 0 |
| T-G | vless | G0 | 0.000000 | 0 |
| T-G | vless | G0 | 0.000000 | 0 |
| T-G | vless | G0 | 1.000000 | 10 |
| T-G | vless | G0 | 1.000000 | 24 |
| T-G | vless | G0 | 1.000000 | 0 |
| T-G | vless | G0 | 1.000000 | 6 |
| T-G | vless | G0 | 1.000000 | 0 |
| T-G | vless | G0 | 1.000000 | 0 |
| T-G | vless | G0 | 2.000000 | 0 |
| T-G | vless | G0 | 2.000000 | 1 |
| T-G | vless | G0 | 2.000000 | 34 |
| T-G | vless | G0 | 2.000000 | 0 |
| T-G | vless | G0 | 2.000000 | 1 |
| T-G | vless | G0 | 2.000000 | 4 |
| T-G | vless | G0 | 3.000000 | 0 |
| T-G | vless | G0 | 3.000000 | 10 |
| T-G | vless | G0 | 3.000000 | 0 |
| T-G | vless | G0 | 3.000000 | 25 |
| T-G | vless | G0 | 3.000000 | 5 |
| T-G | vless | G0 | 3.000000 | 0 |
| T-G | vless | G0 | 4.000000 | 0 |
| T-G | vless | G0 | 4.000000 | 0 |
| T-G | vless | G0 | 4.000000 | 0 |
| T-G | vless | G0 | 4.000000 | 2 |
| T-G | vless | G0 | 4.000000 | 37 |
| T-G | vless | G0 | 4.000000 | 1 |
| T-G | vless | G0 | 5.000000 | 3 |
| T-G | vless | G0 | 5.000000 | 0 |
| T-G | vless | G0 | 5.000000 | 0 |
| T-G | vless | G0 | 5.000000 | 0 |
| T-G | vless | G0 | 5.000000 | 2 |
| T-G | vless | G0 | 5.000000 | 35 |
| T-P | vless | G0 | 0.000000 | 30 |
| T-P | vless | G0 | 0.000000 | 10 |
| T-P | vless | G0 | 0.000000 | 0 |
| T-P | vless | G0 | 0.000000 | 0 |
| T-P | vless | G0 | 0.000000 | 0 |
| T-P | vless | G0 | 0.000000 | 0 |
| T-P | vless | G0 | 1.000000 | 10 |
| T-P | vless | G0 | 1.000000 | 24 |
| T-P | vless | G0 | 1.000000 | 0 |
| T-P | vless | G0 | 1.000000 | 6 |
| T-P | vless | G0 | 1.000000 | 0 |
| T-P | vless | G0 | 1.000000 | 0 |
| T-P | vless | G0 | 2.000000 | 0 |
| T-P | vless | G0 | 2.000000 | 0 |
| T-P | vless | G0 | 2.000000 | 34 |
| T-P | vless | G0 | 2.000000 | 0 |
| T-P | vless | G0 | 2.000000 | 2 |
| T-P | vless | G0 | 2.000000 | 4 |
| T-P | vless | G0 | 3.000000 | 0 |
| T-P | vless | G0 | 3.000000 | 11 |
| T-P | vless | G0 | 3.000000 | 0 |
| T-P | vless | G0 | 3.000000 | 23 |
| T-P | vless | G0 | 3.000000 | 6 |
| T-P | vless | G0 | 3.000000 | 0 |
| T-P | vless | G0 | 4.000000 | 0 |
| T-P | vless | G0 | 4.000000 | 0 |
| T-P | vless | G0 | 4.000000 | 0 |
| T-P | vless | G0 | 4.000000 | 0 |
| T-P | vless | G0 | 4.000000 | 40 |
| T-P | vless | G0 | 4.000000 | 0 |
| T-P | vless | G0 | 5.000000 | 2 |
| T-P | vless | G0 | 5.000000 | 0 |
| T-P | vless | G0 | 5.000000 | 0 |
| T-P | vless | G0 | 5.000000 | 0 |
| T-P | vless | G0 | 5.000000 | 3 |
| T-P | vless | G0 | 5.000000 | 35 |
| T-RR | vless | G0 | 0.000000 | 30 |
| T-RR | vless | G0 | 0.000000 | 10 |
| T-RR | vless | G0 | 0.000000 | 0 |
| T-RR | vless | G0 | 0.000000 | 0 |
| T-RR | vless | G0 | 0.000000 | 0 |
| T-RR | vless | G0 | 0.000000 | 0 |
| T-RR | vless | G0 | 1.000000 | 8 |
| T-RR | vless | G0 | 1.000000 | 26 |
| T-RR | vless | G0 | 1.000000 | 0 |
| T-RR | vless | G0 | 1.000000 | 6 |
| T-RR | vless | G0 | 1.000000 | 0 |
| T-RR | vless | G0 | 1.000000 | 0 |
| T-RR | vless | G0 | 2.000000 | 0 |
| T-RR | vless | G0 | 2.000000 | 0 |
| T-RR | vless | G0 | 2.000000 | 34 |
| T-RR | vless | G0 | 2.000000 | 0 |
| T-RR | vless | G0 | 2.000000 | 2 |
| T-RR | vless | G0 | 2.000000 | 4 |
| T-RR | vless | G0 | 3.000000 | 1 |
| T-RR | vless | G0 | 3.000000 | 11 |
| T-RR | vless | G0 | 3.000000 | 0 |
| T-RR | vless | G0 | 3.000000 | 24 |
| T-RR | vless | G0 | 3.000000 | 4 |
| T-RR | vless | G0 | 3.000000 | 0 |
| T-RR | vless | G0 | 4.000000 | 3 |
| T-RR | vless | G0 | 4.000000 | 0 |
| T-RR | vless | G0 | 4.000000 | 0 |
| T-RR | vless | G0 | 4.000000 | 1 |
| T-RR | vless | G0 | 4.000000 | 35 |
| T-RR | vless | G0 | 4.000000 | 1 |
| T-RR | vless | G0 | 5.000000 | 3 |
| T-RR | vless | G0 | 5.000000 | 0 |
| T-RR | vless | G0 | 5.000000 | 0 |
| T-RR | vless | G0 | 5.000000 | 0 |
| T-RR | vless | G0 | 5.000000 | 2 |
| T-RR | vless | G0 | 5.000000 | 35 |
| F-G | vless | G1 | 0.000000 | 30 |
| F-G | vless | G1 | 0.000000 | 9 |
| F-G | vless | G1 | 0.000000 | 0 |
| F-G | vless | G1 | 0.000000 | 0 |
| F-G | vless | G1 | 0.000000 | 1 |
| F-G | vless | G1 | 0.000000 | 0 |
| F-G | vless | G1 | 1.000000 | 4 |
| F-G | vless | G1 | 1.000000 | 33 |
| F-G | vless | G1 | 1.000000 | 0 |
| F-G | vless | G1 | 1.000000 | 3 |
| F-G | vless | G1 | 1.000000 | 0 |
| F-G | vless | G1 | 1.000000 | 0 |
| F-G | vless | G1 | 2.000000 | 0 |
| F-G | vless | G1 | 2.000000 | 0 |
| F-G | vless | G1 | 2.000000 | 34 |
| F-G | vless | G1 | 2.000000 | 0 |
| F-G | vless | G1 | 2.000000 | 2 |
| F-G | vless | G1 | 2.000000 | 4 |
| F-G | vless | G1 | 3.000000 | 2 |
| F-G | vless | G1 | 3.000000 | 11 |
| F-G | vless | G1 | 3.000000 | 0 |
| F-G | vless | G1 | 3.000000 | 24 |
| F-G | vless | G1 | 3.000000 | 3 |
| F-G | vless | G1 | 3.000000 | 0 |
| F-G | vless | G1 | 4.000000 | 2 |
| F-G | vless | G1 | 4.000000 | 0 |
| F-G | vless | G1 | 4.000000 | 0 |
| F-G | vless | G1 | 4.000000 | 1 |
| F-G | vless | G1 | 4.000000 | 34 |
| F-G | vless | G1 | 4.000000 | 3 |
| F-G | vless | G1 | 5.000000 | 0 |
| F-G | vless | G1 | 5.000000 | 0 |
| F-G | vless | G1 | 5.000000 | 0 |
| F-G | vless | G1 | 5.000000 | 0 |
| F-G | vless | G1 | 5.000000 | 3 |
| F-G | vless | G1 | 5.000000 | 37 |
| F-P | vless | G1 | 0.000000 | 33 |
| F-P | vless | G1 | 0.000000 | 7 |
| F-P | vless | G1 | 0.000000 | 0 |
| F-P | vless | G1 | 0.000000 | 0 |
| F-P | vless | G1 | 0.000000 | 0 |
| F-P | vless | G1 | 0.000000 | 0 |
| F-P | vless | G1 | 1.000000 | 3 |
| F-P | vless | G1 | 1.000000 | 34 |
| F-P | vless | G1 | 1.000000 | 0 |
| F-P | vless | G1 | 1.000000 | 3 |
| F-P | vless | G1 | 1.000000 | 0 |
| F-P | vless | G1 | 1.000000 | 0 |
| F-P | vless | G1 | 2.000000 | 0 |
| F-P | vless | G1 | 2.000000 | 0 |
| F-P | vless | G1 | 2.000000 | 34 |
| F-P | vless | G1 | 2.000000 | 0 |
| F-P | vless | G1 | 2.000000 | 2 |
| F-P | vless | G1 | 2.000000 | 4 |
| F-P | vless | G1 | 3.000000 | 1 |
| F-P | vless | G1 | 3.000000 | 11 |
| F-P | vless | G1 | 3.000000 | 0 |
| F-P | vless | G1 | 3.000000 | 22 |
| F-P | vless | G1 | 3.000000 | 6 |
| F-P | vless | G1 | 3.000000 | 0 |
| F-P | vless | G1 | 4.000000 | 2 |
| F-P | vless | G1 | 4.000000 | 0 |
| F-P | vless | G1 | 4.000000 | 0 |
| F-P | vless | G1 | 4.000000 | 0 |
| F-P | vless | G1 | 4.000000 | 38 |
| F-P | vless | G1 | 4.000000 | 0 |
| F-P | vless | G1 | 5.000000 | 0 |
| F-P | vless | G1 | 5.000000 | 0 |
| F-P | vless | G1 | 5.000000 | 0 |
| F-P | vless | G1 | 5.000000 | 0 |
| F-P | vless | G1 | 5.000000 | 4 |
| F-P | vless | G1 | 5.000000 | 36 |
| F-RR | vless | G1 | 0.000000 | 32 |
| F-RR | vless | G1 | 0.000000 | 7 |
| F-RR | vless | G1 | 0.000000 | 0 |
| F-RR | vless | G1 | 0.000000 | 0 |
| F-RR | vless | G1 | 0.000000 | 1 |
| F-RR | vless | G1 | 0.000000 | 0 |
| F-RR | vless | G1 | 1.000000 | 3 |
| F-RR | vless | G1 | 1.000000 | 33 |
| F-RR | vless | G1 | 1.000000 | 0 |
| F-RR | vless | G1 | 1.000000 | 3 |
| F-RR | vless | G1 | 1.000000 | 1 |
| F-RR | vless | G1 | 1.000000 | 0 |
| F-RR | vless | G1 | 2.000000 | 0 |
| F-RR | vless | G1 | 2.000000 | 0 |
| F-RR | vless | G1 | 2.000000 | 34 |
| F-RR | vless | G1 | 2.000000 | 0 |
| F-RR | vless | G1 | 2.000000 | 2 |
| F-RR | vless | G1 | 2.000000 | 4 |
| F-RR | vless | G1 | 3.000000 | 1 |
| F-RR | vless | G1 | 3.000000 | 10 |
| F-RR | vless | G1 | 3.000000 | 0 |
| F-RR | vless | G1 | 3.000000 | 23 |
| F-RR | vless | G1 | 3.000000 | 6 |
| F-RR | vless | G1 | 3.000000 | 0 |
| F-RR | vless | G1 | 4.000000 | 1 |
| F-RR | vless | G1 | 4.000000 | 0 |
| F-RR | vless | G1 | 4.000000 | 0 |
| F-RR | vless | G1 | 4.000000 | 0 |
| F-RR | vless | G1 | 4.000000 | 37 |
| F-RR | vless | G1 | 4.000000 | 2 |
| F-RR | vless | G1 | 5.000000 | 0 |
| F-RR | vless | G1 | 5.000000 | 0 |
| F-RR | vless | G1 | 5.000000 | 0 |
| F-RR | vless | G1 | 5.000000 | 0 |
| F-RR | vless | G1 | 5.000000 | 4 |
| F-RR | vless | G1 | 5.000000 | 36 |
| S | vless | G1 | 0.000000 | 33 |
| S | vless | G1 | 0.000000 | 6 |
| S | vless | G1 | 0.000000 | 0 |
| S | vless | G1 | 0.000000 | 0 |
| S | vless | G1 | 0.000000 | 1 |
| S | vless | G1 | 0.000000 | 0 |
| S | vless | G1 | 1.000000 | 4 |
| S | vless | G1 | 1.000000 | 27 |
| S | vless | G1 | 1.000000 | 0 |
| S | vless | G1 | 1.000000 | 8 |
| S | vless | G1 | 1.000000 | 1 |
| S | vless | G1 | 1.000000 | 0 |
| S | vless | G1 | 2.000000 | 0 |
| S | vless | G1 | 2.000000 | 0 |
| S | vless | G1 | 2.000000 | 34 |
| S | vless | G1 | 2.000000 | 0 |
| S | vless | G1 | 2.000000 | 2 |
| S | vless | G1 | 2.000000 | 4 |
| S | vless | G1 | 3.000000 | 0 |
| S | vless | G1 | 3.000000 | 10 |
| S | vless | G1 | 3.000000 | 0 |
| S | vless | G1 | 3.000000 | 24 |
| S | vless | G1 | 3.000000 | 6 |
| S | vless | G1 | 3.000000 | 0 |
| S | vless | G1 | 4.000000 | 1 |
| S | vless | G1 | 4.000000 | 0 |
| S | vless | G1 | 4.000000 | 0 |
| S | vless | G1 | 4.000000 | 1 |
| S | vless | G1 | 4.000000 | 36 |
| S | vless | G1 | 4.000000 | 2 |
| S | vless | G1 | 5.000000 | 0 |
| S | vless | G1 | 5.000000 | 0 |
| S | vless | G1 | 5.000000 | 0 |
| S | vless | G1 | 5.000000 | 0 |
| S | vless | G1 | 5.000000 | 4 |
| S | vless | G1 | 5.000000 | 36 |
| T-G | vless | G1 | 0.000000 | 32 |
| T-G | vless | G1 | 0.000000 | 8 |
| T-G | vless | G1 | 0.000000 | 0 |
| T-G | vless | G1 | 0.000000 | 0 |
| T-G | vless | G1 | 0.000000 | 0 |
| T-G | vless | G1 | 0.000000 | 0 |
| T-G | vless | G1 | 1.000000 | 5 |
| T-G | vless | G1 | 1.000000 | 30 |
| T-G | vless | G1 | 1.000000 | 0 |
| T-G | vless | G1 | 1.000000 | 5 |
| T-G | vless | G1 | 1.000000 | 0 |
| T-G | vless | G1 | 1.000000 | 0 |
| T-G | vless | G1 | 2.000000 | 1 |
| T-G | vless | G1 | 2.000000 | 0 |
| T-G | vless | G1 | 2.000000 | 34 |
| T-G | vless | G1 | 2.000000 | 0 |
| T-G | vless | G1 | 2.000000 | 1 |
| T-G | vless | G1 | 2.000000 | 4 |
| T-G | vless | G1 | 3.000000 | 4 |
| T-G | vless | G1 | 3.000000 | 11 |
| T-G | vless | G1 | 3.000000 | 0 |
| T-G | vless | G1 | 3.000000 | 23 |
| T-G | vless | G1 | 3.000000 | 2 |
| T-G | vless | G1 | 3.000000 | 0 |
| T-G | vless | G1 | 4.000000 | 3 |
| T-G | vless | G1 | 4.000000 | 0 |
| T-G | vless | G1 | 4.000000 | 1 |
| T-G | vless | G1 | 4.000000 | 0 |
| T-G | vless | G1 | 4.000000 | 34 |
| T-G | vless | G1 | 4.000000 | 2 |
| T-G | vless | G1 | 5.000000 | 2 |
| T-G | vless | G1 | 5.000000 | 0 |
| T-G | vless | G1 | 5.000000 | 0 |
| T-G | vless | G1 | 5.000000 | 0 |
| T-G | vless | G1 | 5.000000 | 7 |
| T-G | vless | G1 | 5.000000 | 31 |
| T-P | vless | G1 | 0.000000 | 31 |
| T-P | vless | G1 | 0.000000 | 8 |
| T-P | vless | G1 | 0.000000 | 0 |
| T-P | vless | G1 | 0.000000 | 0 |
| T-P | vless | G1 | 0.000000 | 0 |
| T-P | vless | G1 | 0.000000 | 1 |
| T-P | vless | G1 | 1.000000 | 4 |
| T-P | vless | G1 | 1.000000 | 31 |
| T-P | vless | G1 | 1.000000 | 0 |
| T-P | vless | G1 | 1.000000 | 5 |
| T-P | vless | G1 | 1.000000 | 0 |
| T-P | vless | G1 | 1.000000 | 0 |
| T-P | vless | G1 | 2.000000 | 0 |
| T-P | vless | G1 | 2.000000 | 0 |
| T-P | vless | G1 | 2.000000 | 34 |
| T-P | vless | G1 | 2.000000 | 0 |
| T-P | vless | G1 | 2.000000 | 2 |
| T-P | vless | G1 | 2.000000 | 4 |
| T-P | vless | G1 | 3.000000 | 2 |
| T-P | vless | G1 | 3.000000 | 10 |
| T-P | vless | G1 | 3.000000 | 0 |
| T-P | vless | G1 | 3.000000 | 23 |
| T-P | vless | G1 | 3.000000 | 5 |
| T-P | vless | G1 | 3.000000 | 0 |
| T-P | vless | G1 | 4.000000 | 5 |
| T-P | vless | G1 | 4.000000 | 0 |
| T-P | vless | G1 | 4.000000 | 2 |
| T-P | vless | G1 | 4.000000 | 1 |
| T-P | vless | G1 | 4.000000 | 31 |
| T-P | vless | G1 | 4.000000 | 1 |
| T-P | vless | G1 | 5.000000 | 4 |
| T-P | vless | G1 | 5.000000 | 0 |
| T-P | vless | G1 | 5.000000 | 0 |
| T-P | vless | G1 | 5.000000 | 0 |
| T-P | vless | G1 | 5.000000 | 5 |
| T-P | vless | G1 | 5.000000 | 31 |
| T-RR | vless | G1 | 0.000000 | 31 |
| T-RR | vless | G1 | 0.000000 | 8 |
| T-RR | vless | G1 | 0.000000 | 1 |
| T-RR | vless | G1 | 0.000000 | 0 |
| T-RR | vless | G1 | 0.000000 | 0 |
| T-RR | vless | G1 | 0.000000 | 0 |
| T-RR | vless | G1 | 1.000000 | 3 |
| T-RR | vless | G1 | 1.000000 | 32 |
| T-RR | vless | G1 | 1.000000 | 0 |
| T-RR | vless | G1 | 1.000000 | 5 |
| T-RR | vless | G1 | 1.000000 | 0 |
| T-RR | vless | G1 | 1.000000 | 0 |
| T-RR | vless | G1 | 2.000000 | 0 |
| T-RR | vless | G1 | 2.000000 | 0 |
| T-RR | vless | G1 | 2.000000 | 34 |
| T-RR | vless | G1 | 2.000000 | 0 |
| T-RR | vless | G1 | 2.000000 | 2 |
| T-RR | vless | G1 | 2.000000 | 4 |
| T-RR | vless | G1 | 3.000000 | 3 |
| T-RR | vless | G1 | 3.000000 | 11 |
| T-RR | vless | G1 | 3.000000 | 0 |
| T-RR | vless | G1 | 3.000000 | 22 |
| T-RR | vless | G1 | 3.000000 | 4 |
| T-RR | vless | G1 | 3.000000 | 0 |
| T-RR | vless | G1 | 4.000000 | 4 |
| T-RR | vless | G1 | 4.000000 | 0 |
| T-RR | vless | G1 | 4.000000 | 2 |
| T-RR | vless | G1 | 4.000000 | 1 |
| T-RR | vless | G1 | 4.000000 | 32 |
| T-RR | vless | G1 | 4.000000 | 1 |
| T-RR | vless | G1 | 5.000000 | 1 |
| T-RR | vless | G1 | 5.000000 | 0 |
| T-RR | vless | G1 | 5.000000 | 0 |
| T-RR | vless | G1 | 5.000000 | 0 |
| T-RR | vless | G1 | 5.000000 | 6 |
| T-RR | vless | G1 | 5.000000 | 33 |
| F-G | vless | G2 | 0.000000 | 35 |
| F-G | vless | G2 | 0.000000 | 5 |
| F-G | vless | G2 | 0.000000 | 0 |
| F-G | vless | G2 | 0.000000 | 0 |
| F-G | vless | G2 | 0.000000 | 0 |
| F-G | vless | G2 | 0.000000 | 0 |
| F-G | vless | G2 | 1.000000 | 6 |
| F-G | vless | G2 | 1.000000 | 24 |
| F-G | vless | G2 | 1.000000 | 0 |
| F-G | vless | G2 | 1.000000 | 10 |
| F-G | vless | G2 | 1.000000 | 0 |
| F-G | vless | G2 | 1.000000 | 0 |
| F-G | vless | G2 | 2.000000 | 0 |
| F-G | vless | G2 | 2.000000 | 0 |
| F-G | vless | G2 | 2.000000 | 34 |
| F-G | vless | G2 | 2.000000 | 0 |
| F-G | vless | G2 | 2.000000 | 2 |
| F-G | vless | G2 | 2.000000 | 4 |
| F-G | vless | G2 | 3.000000 | 1 |
| F-G | vless | G2 | 3.000000 | 5 |
| F-G | vless | G2 | 3.000000 | 0 |
| F-G | vless | G2 | 3.000000 | 30 |
| F-G | vless | G2 | 3.000000 | 4 |
| F-G | vless | G2 | 3.000000 | 0 |
| F-G | vless | G2 | 4.000000 | 0 |
| F-G | vless | G2 | 4.000000 | 0 |
| F-G | vless | G2 | 4.000000 | 0 |
| F-G | vless | G2 | 4.000000 | 1 |
| F-G | vless | G2 | 4.000000 | 37 |
| F-G | vless | G2 | 4.000000 | 2 |
| F-G | vless | G2 | 5.000000 | 3 |
| F-G | vless | G2 | 5.000000 | 0 |
| F-G | vless | G2 | 5.000000 | 0 |
| F-G | vless | G2 | 5.000000 | 0 |
| F-G | vless | G2 | 5.000000 | 2 |
| F-G | vless | G2 | 5.000000 | 35 |
| F-P | vless | G2 | 0.000000 | 36 |
| F-P | vless | G2 | 0.000000 | 4 |
| F-P | vless | G2 | 0.000000 | 0 |
| F-P | vless | G2 | 0.000000 | 0 |
| F-P | vless | G2 | 0.000000 | 0 |
| F-P | vless | G2 | 0.000000 | 0 |
| F-P | vless | G2 | 1.000000 | 6 |
| F-P | vless | G2 | 1.000000 | 23 |
| F-P | vless | G2 | 1.000000 | 0 |
| F-P | vless | G2 | 1.000000 | 11 |
| F-P | vless | G2 | 1.000000 | 0 |
| F-P | vless | G2 | 1.000000 | 0 |
| F-P | vless | G2 | 2.000000 | 0 |
| F-P | vless | G2 | 2.000000 | 0 |
| F-P | vless | G2 | 2.000000 | 34 |
| F-P | vless | G2 | 2.000000 | 0 |
| F-P | vless | G2 | 2.000000 | 2 |
| F-P | vless | G2 | 2.000000 | 4 |
| F-P | vless | G2 | 3.000000 | 0 |
| F-P | vless | G2 | 3.000000 | 4 |
| F-P | vless | G2 | 3.000000 | 0 |
| F-P | vless | G2 | 3.000000 | 31 |
| F-P | vless | G2 | 3.000000 | 5 |
| F-P | vless | G2 | 3.000000 | 0 |
| F-P | vless | G2 | 4.000000 | 0 |
| F-P | vless | G2 | 4.000000 | 0 |
| F-P | vless | G2 | 4.000000 | 0 |
| F-P | vless | G2 | 4.000000 | 1 |
| F-P | vless | G2 | 4.000000 | 38 |
| F-P | vless | G2 | 4.000000 | 1 |
| F-P | vless | G2 | 5.000000 | 3 |
| F-P | vless | G2 | 5.000000 | 0 |
| F-P | vless | G2 | 5.000000 | 0 |
| F-P | vless | G2 | 5.000000 | 0 |
| F-P | vless | G2 | 5.000000 | 8 |
| F-P | vless | G2 | 5.000000 | 29 |
| F-RR | vless | G2 | 0.000000 | 37 |
| F-RR | vless | G2 | 0.000000 | 1 |
| F-RR | vless | G2 | 0.000000 | 0 |
| F-RR | vless | G2 | 0.000000 | 1 |
| F-RR | vless | G2 | 0.000000 | 1 |
| F-RR | vless | G2 | 0.000000 | 0 |
| F-RR | vless | G2 | 1.000000 | 7 |
| F-RR | vless | G2 | 1.000000 | 17 |
| F-RR | vless | G2 | 1.000000 | 0 |
| F-RR | vless | G2 | 1.000000 | 16 |
| F-RR | vless | G2 | 1.000000 | 0 |
| F-RR | vless | G2 | 1.000000 | 0 |
| F-RR | vless | G2 | 2.000000 | 0 |
| F-RR | vless | G2 | 2.000000 | 0 |
| F-RR | vless | G2 | 2.000000 | 34 |
| F-RR | vless | G2 | 2.000000 | 0 |
| F-RR | vless | G2 | 2.000000 | 2 |
| F-RR | vless | G2 | 2.000000 | 4 |
| F-RR | vless | G2 | 3.000000 | 0 |
| F-RR | vless | G2 | 3.000000 | 2 |
| F-RR | vless | G2 | 3.000000 | 0 |
| F-RR | vless | G2 | 3.000000 | 33 |
| F-RR | vless | G2 | 3.000000 | 5 |
| F-RR | vless | G2 | 3.000000 | 0 |
| F-RR | vless | G2 | 4.000000 | 2 |
| F-RR | vless | G2 | 4.000000 | 0 |
| F-RR | vless | G2 | 4.000000 | 0 |
| F-RR | vless | G2 | 4.000000 | 1 |
| F-RR | vless | G2 | 4.000000 | 36 |
| F-RR | vless | G2 | 4.000000 | 1 |
| F-RR | vless | G2 | 5.000000 | 2 |
| F-RR | vless | G2 | 5.000000 | 0 |
| F-RR | vless | G2 | 5.000000 | 0 |
| F-RR | vless | G2 | 5.000000 | 1 |
| F-RR | vless | G2 | 5.000000 | 7 |
| F-RR | vless | G2 | 5.000000 | 30 |
| S | vless | G2 | 0.000000 | 37 |
| S | vless | G2 | 0.000000 | 2 |
| S | vless | G2 | 0.000000 | 0 |
| S | vless | G2 | 0.000000 | 0 |
| S | vless | G2 | 0.000000 | 1 |
| S | vless | G2 | 0.000000 | 0 |
| S | vless | G2 | 1.000000 | 5 |
| S | vless | G2 | 1.000000 | 21 |
| S | vless | G2 | 1.000000 | 0 |
| S | vless | G2 | 1.000000 | 14 |
| S | vless | G2 | 1.000000 | 0 |
| S | vless | G2 | 1.000000 | 0 |
| S | vless | G2 | 2.000000 | 0 |
| S | vless | G2 | 2.000000 | 0 |
| S | vless | G2 | 2.000000 | 34 |
| S | vless | G2 | 2.000000 | 0 |
| S | vless | G2 | 2.000000 | 2 |
| S | vless | G2 | 2.000000 | 4 |
| S | vless | G2 | 3.000000 | 0 |
| S | vless | G2 | 3.000000 | 3 |
| S | vless | G2 | 3.000000 | 0 |
| S | vless | G2 | 3.000000 | 32 |
| S | vless | G2 | 3.000000 | 5 |
| S | vless | G2 | 3.000000 | 0 |
| S | vless | G2 | 4.000000 | 1 |
| S | vless | G2 | 4.000000 | 0 |
| S | vless | G2 | 4.000000 | 0 |
| S | vless | G2 | 4.000000 | 3 |
| S | vless | G2 | 4.000000 | 35 |
| S | vless | G2 | 4.000000 | 1 |
| S | vless | G2 | 5.000000 | 0 |
| S | vless | G2 | 5.000000 | 0 |
| S | vless | G2 | 5.000000 | 0 |
| S | vless | G2 | 5.000000 | 0 |
| S | vless | G2 | 5.000000 | 4 |
| S | vless | G2 | 5.000000 | 36 |
| T-G | vless | G2 | 0.000000 | 32 |
| T-G | vless | G2 | 0.000000 | 6 |
| T-G | vless | G2 | 0.000000 | 0 |
| T-G | vless | G2 | 0.000000 | 0 |
| T-G | vless | G2 | 0.000000 | 1 |
| T-G | vless | G2 | 0.000000 | 1 |
| T-G | vless | G2 | 1.000000 | 7 |
| T-G | vless | G2 | 1.000000 | 26 |
| T-G | vless | G2 | 1.000000 | 0 |
| T-G | vless | G2 | 1.000000 | 7 |
| T-G | vless | G2 | 1.000000 | 0 |
| T-G | vless | G2 | 1.000000 | 0 |
| T-G | vless | G2 | 2.000000 | 0 |
| T-G | vless | G2 | 2.000000 | 1 |
| T-G | vless | G2 | 2.000000 | 33 |
| T-G | vless | G2 | 2.000000 | 0 |
| T-G | vless | G2 | 2.000000 | 1 |
| T-G | vless | G2 | 2.000000 | 5 |
| T-G | vless | G2 | 3.000000 | 0 |
| T-G | vless | G2 | 3.000000 | 7 |
| T-G | vless | G2 | 3.000000 | 0 |
| T-G | vless | G2 | 3.000000 | 29 |
| T-G | vless | G2 | 3.000000 | 4 |
| T-G | vless | G2 | 3.000000 | 0 |
| T-G | vless | G2 | 4.000000 | 0 |
| T-G | vless | G2 | 4.000000 | 0 |
| T-G | vless | G2 | 4.000000 | 2 |
| T-G | vless | G2 | 4.000000 | 3 |
| T-G | vless | G2 | 4.000000 | 31 |
| T-G | vless | G2 | 4.000000 | 4 |
| T-G | vless | G2 | 5.000000 | 2 |
| T-G | vless | G2 | 5.000000 | 0 |
| T-G | vless | G2 | 5.000000 | 0 |
| T-G | vless | G2 | 5.000000 | 0 |
| T-G | vless | G2 | 5.000000 | 1 |
| T-G | vless | G2 | 5.000000 | 37 |
| T-P | vless | G2 | 0.000000 | 32 |
| T-P | vless | G2 | 0.000000 | 5 |
| T-P | vless | G2 | 0.000000 | 2 |
| T-P | vless | G2 | 0.000000 | 1 |
| T-P | vless | G2 | 0.000000 | 0 |
| T-P | vless | G2 | 0.000000 | 0 |
| T-P | vless | G2 | 1.000000 | 6 |
| T-P | vless | G2 | 1.000000 | 27 |
| T-P | vless | G2 | 1.000000 | 0 |
| T-P | vless | G2 | 1.000000 | 7 |
| T-P | vless | G2 | 1.000000 | 0 |
| T-P | vless | G2 | 1.000000 | 0 |
| T-P | vless | G2 | 2.000000 | 0 |
| T-P | vless | G2 | 2.000000 | 0 |
| T-P | vless | G2 | 2.000000 | 33 |
| T-P | vless | G2 | 2.000000 | 0 |
| T-P | vless | G2 | 2.000000 | 2 |
| T-P | vless | G2 | 2.000000 | 5 |
| T-P | vless | G2 | 3.000000 | 0 |
| T-P | vless | G2 | 3.000000 | 6 |
| T-P | vless | G2 | 3.000000 | 0 |
| T-P | vless | G2 | 3.000000 | 29 |
| T-P | vless | G2 | 3.000000 | 5 |
| T-P | vless | G2 | 3.000000 | 0 |
| T-P | vless | G2 | 4.000000 | 0 |
| T-P | vless | G2 | 4.000000 | 0 |
| T-P | vless | G2 | 4.000000 | 3 |
| T-P | vless | G2 | 4.000000 | 2 |
| T-P | vless | G2 | 4.000000 | 32 |
| T-P | vless | G2 | 4.000000 | 3 |
| T-P | vless | G2 | 5.000000 | 3 |
| T-P | vless | G2 | 5.000000 | 0 |
| T-P | vless | G2 | 5.000000 | 0 |
| T-P | vless | G2 | 5.000000 | 0 |
| T-P | vless | G2 | 5.000000 | 3 |
| T-P | vless | G2 | 5.000000 | 34 |
| T-RR | vless | G2 | 0.000000 | 36 |
| T-RR | vless | G2 | 0.000000 | 2 |
| T-RR | vless | G2 | 0.000000 | 1 |
| T-RR | vless | G2 | 0.000000 | 1 |
| T-RR | vless | G2 | 0.000000 | 0 |
| T-RR | vless | G2 | 0.000000 | 0 |
| T-RR | vless | G2 | 1.000000 | 7 |
| T-RR | vless | G2 | 1.000000 | 24 |
| T-RR | vless | G2 | 1.000000 | 0 |
| T-RR | vless | G2 | 1.000000 | 9 |
| T-RR | vless | G2 | 1.000000 | 0 |
| T-RR | vless | G2 | 1.000000 | 0 |
| T-RR | vless | G2 | 2.000000 | 0 |
| T-RR | vless | G2 | 2.000000 | 0 |
| T-RR | vless | G2 | 2.000000 | 34 |
| T-RR | vless | G2 | 2.000000 | 0 |
| T-RR | vless | G2 | 2.000000 | 2 |
| T-RR | vless | G2 | 2.000000 | 4 |
| T-RR | vless | G2 | 3.000000 | 0 |
| T-RR | vless | G2 | 3.000000 | 6 |
| T-RR | vless | G2 | 3.000000 | 0 |
| T-RR | vless | G2 | 3.000000 | 29 |
| T-RR | vless | G2 | 3.000000 | 5 |
| T-RR | vless | G2 | 3.000000 | 0 |
| T-RR | vless | G2 | 4.000000 | 1 |
| T-RR | vless | G2 | 4.000000 | 0 |
| T-RR | vless | G2 | 4.000000 | 2 |
| T-RR | vless | G2 | 4.000000 | 1 |
| T-RR | vless | G2 | 4.000000 | 34 |
| T-RR | vless | G2 | 4.000000 | 2 |
| T-RR | vless | G2 | 5.000000 | 0 |
| T-RR | vless | G2 | 5.000000 | 0 |
| T-RR | vless | G2 | 5.000000 | 0 |
| T-RR | vless | G2 | 5.000000 | 0 |
| T-RR | vless | G2 | 5.000000 | 2 |
| T-RR | vless | G2 | 5.000000 | 38 |
| F-G | vmess | G0 | 0.000000 | 29 |
| F-G | vmess | G0 | 0.000000 | 6 |
| F-G | vmess | G0 | 0.000000 | 2 |
| F-G | vmess | G0 | 0.000000 | 0 |
| F-G | vmess | G0 | 0.000000 | 2 |
| F-G | vmess | G0 | 0.000000 | 1 |
| F-G | vmess | G0 | 1.000000 | 0 |
| F-G | vmess | G0 | 1.000000 | 28 |
| F-G | vmess | G0 | 1.000000 | 0 |
| F-G | vmess | G0 | 1.000000 | 12 |
| F-G | vmess | G0 | 1.000000 | 0 |
| F-G | vmess | G0 | 1.000000 | 0 |
| F-G | vmess | G0 | 2.000000 | 0 |
| F-G | vmess | G0 | 2.000000 | 1 |
| F-G | vmess | G0 | 2.000000 | 37 |
| F-G | vmess | G0 | 2.000000 | 0 |
| F-G | vmess | G0 | 2.000000 | 0 |
| F-G | vmess | G0 | 2.000000 | 2 |
| F-G | vmess | G0 | 3.000000 | 0 |
| F-G | vmess | G0 | 3.000000 | 5 |
| F-G | vmess | G0 | 3.000000 | 0 |
| F-G | vmess | G0 | 3.000000 | 35 |
| F-G | vmess | G0 | 3.000000 | 0 |
| F-G | vmess | G0 | 3.000000 | 0 |
| F-G | vmess | G0 | 4.000000 | 0 |
| F-G | vmess | G0 | 4.000000 | 0 |
| F-G | vmess | G0 | 4.000000 | 0 |
| F-G | vmess | G0 | 4.000000 | 0 |
| F-G | vmess | G0 | 4.000000 | 35 |
| F-G | vmess | G0 | 4.000000 | 5 |
| F-G | vmess | G0 | 5.000000 | 0 |
| F-G | vmess | G0 | 5.000000 | 0 |
| F-G | vmess | G0 | 5.000000 | 0 |
| F-G | vmess | G0 | 5.000000 | 0 |
| F-G | vmess | G0 | 5.000000 | 0 |
| F-G | vmess | G0 | 5.000000 | 40 |
| F-P | vmess | G0 | 0.000000 | 28 |
| F-P | vmess | G0 | 0.000000 | 5 |
| F-P | vmess | G0 | 0.000000 | 3 |
| F-P | vmess | G0 | 0.000000 | 0 |
| F-P | vmess | G0 | 0.000000 | 2 |
| F-P | vmess | G0 | 0.000000 | 2 |
| F-P | vmess | G0 | 1.000000 | 0 |
| F-P | vmess | G0 | 1.000000 | 29 |
| F-P | vmess | G0 | 1.000000 | 0 |
| F-P | vmess | G0 | 1.000000 | 11 |
| F-P | vmess | G0 | 1.000000 | 0 |
| F-P | vmess | G0 | 1.000000 | 0 |
| F-P | vmess | G0 | 2.000000 | 0 |
| F-P | vmess | G0 | 2.000000 | 1 |
| F-P | vmess | G0 | 2.000000 | 37 |
| F-P | vmess | G0 | 2.000000 | 0 |
| F-P | vmess | G0 | 2.000000 | 0 |
| F-P | vmess | G0 | 2.000000 | 2 |
| F-P | vmess | G0 | 3.000000 | 0 |
| F-P | vmess | G0 | 3.000000 | 5 |
| F-P | vmess | G0 | 3.000000 | 0 |
| F-P | vmess | G0 | 3.000000 | 35 |
| F-P | vmess | G0 | 3.000000 | 0 |
| F-P | vmess | G0 | 3.000000 | 0 |
| F-P | vmess | G0 | 4.000000 | 0 |
| F-P | vmess | G0 | 4.000000 | 0 |
| F-P | vmess | G0 | 4.000000 | 0 |
| F-P | vmess | G0 | 4.000000 | 0 |
| F-P | vmess | G0 | 4.000000 | 38 |
| F-P | vmess | G0 | 4.000000 | 2 |
| F-P | vmess | G0 | 5.000000 | 0 |
| F-P | vmess | G0 | 5.000000 | 0 |
| F-P | vmess | G0 | 5.000000 | 0 |
| F-P | vmess | G0 | 5.000000 | 0 |
| F-P | vmess | G0 | 5.000000 | 0 |
| F-P | vmess | G0 | 5.000000 | 40 |
| F-RR | vmess | G0 | 0.000000 | 29 |
| F-RR | vmess | G0 | 0.000000 | 5 |
| F-RR | vmess | G0 | 0.000000 | 3 |
| F-RR | vmess | G0 | 0.000000 | 0 |
| F-RR | vmess | G0 | 0.000000 | 2 |
| F-RR | vmess | G0 | 0.000000 | 1 |
| F-RR | vmess | G0 | 1.000000 | 0 |
| F-RR | vmess | G0 | 1.000000 | 30 |
| F-RR | vmess | G0 | 1.000000 | 0 |
| F-RR | vmess | G0 | 1.000000 | 10 |
| F-RR | vmess | G0 | 1.000000 | 0 |
| F-RR | vmess | G0 | 1.000000 | 0 |
| F-RR | vmess | G0 | 2.000000 | 0 |
| F-RR | vmess | G0 | 2.000000 | 1 |
| F-RR | vmess | G0 | 2.000000 | 37 |
| F-RR | vmess | G0 | 2.000000 | 0 |
| F-RR | vmess | G0 | 2.000000 | 0 |
| F-RR | vmess | G0 | 2.000000 | 2 |
| F-RR | vmess | G0 | 3.000000 | 0 |
| F-RR | vmess | G0 | 3.000000 | 5 |
| F-RR | vmess | G0 | 3.000000 | 0 |
| F-RR | vmess | G0 | 3.000000 | 35 |
| F-RR | vmess | G0 | 3.000000 | 0 |
| F-RR | vmess | G0 | 3.000000 | 0 |
| F-RR | vmess | G0 | 4.000000 | 1 |
| F-RR | vmess | G0 | 4.000000 | 0 |
| F-RR | vmess | G0 | 4.000000 | 0 |
| F-RR | vmess | G0 | 4.000000 | 0 |
| F-RR | vmess | G0 | 4.000000 | 35 |
| F-RR | vmess | G0 | 4.000000 | 4 |
| F-RR | vmess | G0 | 5.000000 | 0 |
| F-RR | vmess | G0 | 5.000000 | 0 |
| F-RR | vmess | G0 | 5.000000 | 0 |
| F-RR | vmess | G0 | 5.000000 | 0 |
| F-RR | vmess | G0 | 5.000000 | 0 |
| F-RR | vmess | G0 | 5.000000 | 40 |
| S | vmess | G0 | 0.000000 | 29 |
| S | vmess | G0 | 0.000000 | 5 |
| S | vmess | G0 | 0.000000 | 3 |
| S | vmess | G0 | 0.000000 | 0 |
| S | vmess | G0 | 0.000000 | 2 |
| S | vmess | G0 | 0.000000 | 1 |
| S | vmess | G0 | 1.000000 | 0 |
| S | vmess | G0 | 1.000000 | 30 |
| S | vmess | G0 | 1.000000 | 0 |
| S | vmess | G0 | 1.000000 | 10 |
| S | vmess | G0 | 1.000000 | 0 |
| S | vmess | G0 | 1.000000 | 0 |
| S | vmess | G0 | 2.000000 | 0 |
| S | vmess | G0 | 2.000000 | 1 |
| S | vmess | G0 | 2.000000 | 37 |
| S | vmess | G0 | 2.000000 | 0 |
| S | vmess | G0 | 2.000000 | 0 |
| S | vmess | G0 | 2.000000 | 2 |
| S | vmess | G0 | 3.000000 | 0 |
| S | vmess | G0 | 3.000000 | 6 |
| S | vmess | G0 | 3.000000 | 0 |
| S | vmess | G0 | 3.000000 | 34 |
| S | vmess | G0 | 3.000000 | 0 |
| S | vmess | G0 | 3.000000 | 0 |
| S | vmess | G0 | 4.000000 | 1 |
| S | vmess | G0 | 4.000000 | 0 |
| S | vmess | G0 | 4.000000 | 0 |
| S | vmess | G0 | 4.000000 | 0 |
| S | vmess | G0 | 4.000000 | 35 |
| S | vmess | G0 | 4.000000 | 4 |
| S | vmess | G0 | 5.000000 | 0 |
| S | vmess | G0 | 5.000000 | 0 |
| S | vmess | G0 | 5.000000 | 0 |
| S | vmess | G0 | 5.000000 | 0 |
| S | vmess | G0 | 5.000000 | 0 |
| S | vmess | G0 | 5.000000 | 40 |
| T-G | vmess | G0 | 0.000000 | 28 |
| T-G | vmess | G0 | 0.000000 | 3 |
| T-G | vmess | G0 | 0.000000 | 3 |
| T-G | vmess | G0 | 0.000000 | 3 |
| T-G | vmess | G0 | 0.000000 | 2 |
| T-G | vmess | G0 | 0.000000 | 1 |
| T-G | vmess | G0 | 1.000000 | 0 |
| T-G | vmess | G0 | 1.000000 | 27 |
| T-G | vmess | G0 | 1.000000 | 0 |
| T-G | vmess | G0 | 1.000000 | 13 |
| T-G | vmess | G0 | 1.000000 | 0 |
| T-G | vmess | G0 | 1.000000 | 0 |
| T-G | vmess | G0 | 2.000000 | 0 |
| T-G | vmess | G0 | 2.000000 | 1 |
| T-G | vmess | G0 | 2.000000 | 38 |
| T-G | vmess | G0 | 2.000000 | 0 |
| T-G | vmess | G0 | 2.000000 | 1 |
| T-G | vmess | G0 | 2.000000 | 0 |
| T-G | vmess | G0 | 3.000000 | 1 |
| T-G | vmess | G0 | 3.000000 | 5 |
| T-G | vmess | G0 | 3.000000 | 0 |
| T-G | vmess | G0 | 3.000000 | 33 |
| T-G | vmess | G0 | 3.000000 | 1 |
| T-G | vmess | G0 | 3.000000 | 0 |
| T-G | vmess | G0 | 4.000000 | 0 |
| T-G | vmess | G0 | 4.000000 | 0 |
| T-G | vmess | G0 | 4.000000 | 0 |
| T-G | vmess | G0 | 4.000000 | 0 |
| T-G | vmess | G0 | 4.000000 | 37 |
| T-G | vmess | G0 | 4.000000 | 3 |
| T-G | vmess | G0 | 5.000000 | 0 |
| T-G | vmess | G0 | 5.000000 | 0 |
| T-G | vmess | G0 | 5.000000 | 0 |
| T-G | vmess | G0 | 5.000000 | 0 |
| T-G | vmess | G0 | 5.000000 | 0 |
| T-G | vmess | G0 | 5.000000 | 40 |
| T-P | vmess | G0 | 0.000000 | 28 |
| T-P | vmess | G0 | 0.000000 | 3 |
| T-P | vmess | G0 | 0.000000 | 3 |
| T-P | vmess | G0 | 0.000000 | 3 |
| T-P | vmess | G0 | 0.000000 | 2 |
| T-P | vmess | G0 | 0.000000 | 1 |
| T-P | vmess | G0 | 1.000000 | 0 |
| T-P | vmess | G0 | 1.000000 | 29 |
| T-P | vmess | G0 | 1.000000 | 0 |
| T-P | vmess | G0 | 1.000000 | 11 |
| T-P | vmess | G0 | 1.000000 | 0 |
| T-P | vmess | G0 | 1.000000 | 0 |
| T-P | vmess | G0 | 2.000000 | 1 |
| T-P | vmess | G0 | 2.000000 | 1 |
| T-P | vmess | G0 | 2.000000 | 36 |
| T-P | vmess | G0 | 2.000000 | 1 |
| T-P | vmess | G0 | 2.000000 | 1 |
| T-P | vmess | G0 | 2.000000 | 0 |
| T-P | vmess | G0 | 3.000000 | 1 |
| T-P | vmess | G0 | 3.000000 | 5 |
| T-P | vmess | G0 | 3.000000 | 0 |
| T-P | vmess | G0 | 3.000000 | 32 |
| T-P | vmess | G0 | 3.000000 | 2 |
| T-P | vmess | G0 | 3.000000 | 0 |
| T-P | vmess | G0 | 4.000000 | 0 |
| T-P | vmess | G0 | 4.000000 | 0 |
| T-P | vmess | G0 | 4.000000 | 0 |
| T-P | vmess | G0 | 4.000000 | 0 |
| T-P | vmess | G0 | 4.000000 | 40 |
| T-P | vmess | G0 | 4.000000 | 0 |
| T-P | vmess | G0 | 5.000000 | 0 |
| T-P | vmess | G0 | 5.000000 | 0 |
| T-P | vmess | G0 | 5.000000 | 0 |
| T-P | vmess | G0 | 5.000000 | 0 |
| T-P | vmess | G0 | 5.000000 | 0 |
| T-P | vmess | G0 | 5.000000 | 40 |
| T-RR | vmess | G0 | 0.000000 | 28 |
| T-RR | vmess | G0 | 0.000000 | 3 |
| T-RR | vmess | G0 | 0.000000 | 3 |
| T-RR | vmess | G0 | 0.000000 | 3 |
| T-RR | vmess | G0 | 0.000000 | 2 |
| T-RR | vmess | G0 | 0.000000 | 1 |
| T-RR | vmess | G0 | 1.000000 | 0 |
| T-RR | vmess | G0 | 1.000000 | 28 |
| T-RR | vmess | G0 | 1.000000 | 0 |
| T-RR | vmess | G0 | 1.000000 | 12 |
| T-RR | vmess | G0 | 1.000000 | 0 |
| T-RR | vmess | G0 | 1.000000 | 0 |
| T-RR | vmess | G0 | 2.000000 | 1 |
| T-RR | vmess | G0 | 2.000000 | 1 |
| T-RR | vmess | G0 | 2.000000 | 37 |
| T-RR | vmess | G0 | 2.000000 | 0 |
| T-RR | vmess | G0 | 2.000000 | 1 |
| T-RR | vmess | G0 | 2.000000 | 0 |
| T-RR | vmess | G0 | 3.000000 | 1 |
| T-RR | vmess | G0 | 3.000000 | 10 |
| T-RR | vmess | G0 | 3.000000 | 0 |
| T-RR | vmess | G0 | 3.000000 | 28 |
| T-RR | vmess | G0 | 3.000000 | 1 |
| T-RR | vmess | G0 | 3.000000 | 0 |
| T-RR | vmess | G0 | 4.000000 | 1 |
| T-RR | vmess | G0 | 4.000000 | 0 |
| T-RR | vmess | G0 | 4.000000 | 0 |
| T-RR | vmess | G0 | 4.000000 | 0 |
| T-RR | vmess | G0 | 4.000000 | 38 |
| T-RR | vmess | G0 | 4.000000 | 1 |
| T-RR | vmess | G0 | 5.000000 | 0 |
| T-RR | vmess | G0 | 5.000000 | 0 |
| T-RR | vmess | G0 | 5.000000 | 0 |
| T-RR | vmess | G0 | 5.000000 | 0 |
| T-RR | vmess | G0 | 5.000000 | 0 |
| T-RR | vmess | G0 | 5.000000 | 40 |
| F-G | vmess | G1 | 0.000000 | 27 |
| F-G | vmess | G1 | 0.000000 | 7 |
| F-G | vmess | G1 | 0.000000 | 0 |
| F-G | vmess | G1 | 0.000000 | 4 |
| F-G | vmess | G1 | 0.000000 | 2 |
| F-G | vmess | G1 | 0.000000 | 0 |
| F-G | vmess | G1 | 1.000000 | 0 |
| F-G | vmess | G1 | 1.000000 | 35 |
| F-G | vmess | G1 | 1.000000 | 0 |
| F-G | vmess | G1 | 1.000000 | 5 |
| F-G | vmess | G1 | 1.000000 | 0 |
| F-G | vmess | G1 | 1.000000 | 0 |
| F-G | vmess | G1 | 2.000000 | 0 |
| F-G | vmess | G1 | 2.000000 | 1 |
| F-G | vmess | G1 | 2.000000 | 39 |
| F-G | vmess | G1 | 2.000000 | 0 |
| F-G | vmess | G1 | 2.000000 | 0 |
| F-G | vmess | G1 | 2.000000 | 0 |
| F-G | vmess | G1 | 3.000000 | 0 |
| F-G | vmess | G1 | 3.000000 | 11 |
| F-G | vmess | G1 | 3.000000 | 0 |
| F-G | vmess | G1 | 3.000000 | 29 |
| F-G | vmess | G1 | 3.000000 | 0 |
| F-G | vmess | G1 | 3.000000 | 0 |
| F-G | vmess | G1 | 4.000000 | 0 |
| F-G | vmess | G1 | 4.000000 | 0 |
| F-G | vmess | G1 | 4.000000 | 0 |
| F-G | vmess | G1 | 4.000000 | 0 |
| F-G | vmess | G1 | 4.000000 | 40 |
| F-G | vmess | G1 | 4.000000 | 0 |
| F-G | vmess | G1 | 5.000000 | 0 |
| F-G | vmess | G1 | 5.000000 | 0 |
| F-G | vmess | G1 | 5.000000 | 0 |
| F-G | vmess | G1 | 5.000000 | 0 |
| F-G | vmess | G1 | 5.000000 | 1 |
| F-G | vmess | G1 | 5.000000 | 39 |
| F-P | vmess | G1 | 0.000000 | 27 |
| F-P | vmess | G1 | 0.000000 | 8 |
| F-P | vmess | G1 | 0.000000 | 0 |
| F-P | vmess | G1 | 0.000000 | 3 |
| F-P | vmess | G1 | 0.000000 | 2 |
| F-P | vmess | G1 | 0.000000 | 0 |
| F-P | vmess | G1 | 1.000000 | 0 |
| F-P | vmess | G1 | 1.000000 | 31 |
| F-P | vmess | G1 | 1.000000 | 2 |
| F-P | vmess | G1 | 1.000000 | 7 |
| F-P | vmess | G1 | 1.000000 | 0 |
| F-P | vmess | G1 | 1.000000 | 0 |
| F-P | vmess | G1 | 2.000000 | 0 |
| F-P | vmess | G1 | 2.000000 | 1 |
| F-P | vmess | G1 | 2.000000 | 39 |
| F-P | vmess | G1 | 2.000000 | 0 |
| F-P | vmess | G1 | 2.000000 | 0 |
| F-P | vmess | G1 | 2.000000 | 0 |
| F-P | vmess | G1 | 3.000000 | 0 |
| F-P | vmess | G1 | 3.000000 | 10 |
| F-P | vmess | G1 | 3.000000 | 0 |
| F-P | vmess | G1 | 3.000000 | 30 |
| F-P | vmess | G1 | 3.000000 | 0 |
| F-P | vmess | G1 | 3.000000 | 0 |
| F-P | vmess | G1 | 4.000000 | 0 |
| F-P | vmess | G1 | 4.000000 | 0 |
| F-P | vmess | G1 | 4.000000 | 0 |
| F-P | vmess | G1 | 4.000000 | 0 |
| F-P | vmess | G1 | 4.000000 | 40 |
| F-P | vmess | G1 | 4.000000 | 0 |
| F-P | vmess | G1 | 5.000000 | 0 |
| F-P | vmess | G1 | 5.000000 | 0 |
| F-P | vmess | G1 | 5.000000 | 0 |
| F-P | vmess | G1 | 5.000000 | 0 |
| F-P | vmess | G1 | 5.000000 | 1 |
| F-P | vmess | G1 | 5.000000 | 39 |
| F-RR | vmess | G1 | 0.000000 | 22 |
| F-RR | vmess | G1 | 0.000000 | 9 |
| F-RR | vmess | G1 | 0.000000 | 5 |
| F-RR | vmess | G1 | 0.000000 | 2 |
| F-RR | vmess | G1 | 0.000000 | 2 |
| F-RR | vmess | G1 | 0.000000 | 0 |
| F-RR | vmess | G1 | 1.000000 | 0 |
| F-RR | vmess | G1 | 1.000000 | 34 |
| F-RR | vmess | G1 | 1.000000 | 0 |
| F-RR | vmess | G1 | 1.000000 | 6 |
| F-RR | vmess | G1 | 1.000000 | 0 |
| F-RR | vmess | G1 | 1.000000 | 0 |
| F-RR | vmess | G1 | 2.000000 | 0 |
| F-RR | vmess | G1 | 2.000000 | 1 |
| F-RR | vmess | G1 | 2.000000 | 39 |
| F-RR | vmess | G1 | 2.000000 | 0 |
| F-RR | vmess | G1 | 2.000000 | 0 |
| F-RR | vmess | G1 | 2.000000 | 0 |
| F-RR | vmess | G1 | 3.000000 | 0 |
| F-RR | vmess | G1 | 3.000000 | 11 |
| F-RR | vmess | G1 | 3.000000 | 0 |
| F-RR | vmess | G1 | 3.000000 | 29 |
| F-RR | vmess | G1 | 3.000000 | 0 |
| F-RR | vmess | G1 | 3.000000 | 0 |
| F-RR | vmess | G1 | 4.000000 | 0 |
| F-RR | vmess | G1 | 4.000000 | 0 |
| F-RR | vmess | G1 | 4.000000 | 0 |
| F-RR | vmess | G1 | 4.000000 | 0 |
| F-RR | vmess | G1 | 4.000000 | 40 |
| F-RR | vmess | G1 | 4.000000 | 0 |
| F-RR | vmess | G1 | 5.000000 | 0 |
| F-RR | vmess | G1 | 5.000000 | 0 |
| F-RR | vmess | G1 | 5.000000 | 0 |
| F-RR | vmess | G1 | 5.000000 | 0 |
| F-RR | vmess | G1 | 5.000000 | 0 |
| F-RR | vmess | G1 | 5.000000 | 40 |
| S | vmess | G1 | 0.000000 | 22 |
| S | vmess | G1 | 0.000000 | 9 |
| S | vmess | G1 | 0.000000 | 5 |
| S | vmess | G1 | 0.000000 | 2 |
| S | vmess | G1 | 0.000000 | 2 |
| S | vmess | G1 | 0.000000 | 0 |
| S | vmess | G1 | 1.000000 | 0 |
| S | vmess | G1 | 1.000000 | 37 |
| S | vmess | G1 | 1.000000 | 0 |
| S | vmess | G1 | 1.000000 | 3 |
| S | vmess | G1 | 1.000000 | 0 |
| S | vmess | G1 | 1.000000 | 0 |
| S | vmess | G1 | 2.000000 | 0 |
| S | vmess | G1 | 2.000000 | 0 |
| S | vmess | G1 | 2.000000 | 40 |
| S | vmess | G1 | 2.000000 | 0 |
| S | vmess | G1 | 2.000000 | 0 |
| S | vmess | G1 | 2.000000 | 0 |
| S | vmess | G1 | 3.000000 | 0 |
| S | vmess | G1 | 3.000000 | 15 |
| S | vmess | G1 | 3.000000 | 0 |
| S | vmess | G1 | 3.000000 | 25 |
| S | vmess | G1 | 3.000000 | 0 |
| S | vmess | G1 | 3.000000 | 0 |
| S | vmess | G1 | 4.000000 | 0 |
| S | vmess | G1 | 4.000000 | 0 |
| S | vmess | G1 | 4.000000 | 0 |
| S | vmess | G1 | 4.000000 | 0 |
| S | vmess | G1 | 4.000000 | 40 |
| S | vmess | G1 | 4.000000 | 0 |
| S | vmess | G1 | 5.000000 | 0 |
| S | vmess | G1 | 5.000000 | 0 |
| S | vmess | G1 | 5.000000 | 0 |
| S | vmess | G1 | 5.000000 | 0 |
| S | vmess | G1 | 5.000000 | 0 |
| S | vmess | G1 | 5.000000 | 40 |
| T-G | vmess | G1 | 0.000000 | 27 |
| T-G | vmess | G1 | 0.000000 | 7 |
| T-G | vmess | G1 | 0.000000 | 0 |
| T-G | vmess | G1 | 0.000000 | 4 |
| T-G | vmess | G1 | 0.000000 | 2 |
| T-G | vmess | G1 | 0.000000 | 0 |
| T-G | vmess | G1 | 1.000000 | 0 |
| T-G | vmess | G1 | 1.000000 | 33 |
| T-G | vmess | G1 | 1.000000 | 0 |
| T-G | vmess | G1 | 1.000000 | 7 |
| T-G | vmess | G1 | 1.000000 | 0 |
| T-G | vmess | G1 | 1.000000 | 0 |
| T-G | vmess | G1 | 2.000000 | 0 |
| T-G | vmess | G1 | 2.000000 | 2 |
| T-G | vmess | G1 | 2.000000 | 38 |
| T-G | vmess | G1 | 2.000000 | 0 |
| T-G | vmess | G1 | 2.000000 | 0 |
| T-G | vmess | G1 | 2.000000 | 0 |
| T-G | vmess | G1 | 3.000000 | 0 |
| T-G | vmess | G1 | 3.000000 | 10 |
| T-G | vmess | G1 | 3.000000 | 0 |
| T-G | vmess | G1 | 3.000000 | 30 |
| T-G | vmess | G1 | 3.000000 | 0 |
| T-G | vmess | G1 | 3.000000 | 0 |
| T-G | vmess | G1 | 4.000000 | 0 |
| T-G | vmess | G1 | 4.000000 | 0 |
| T-G | vmess | G1 | 4.000000 | 0 |
| T-G | vmess | G1 | 4.000000 | 0 |
| T-G | vmess | G1 | 4.000000 | 40 |
| T-G | vmess | G1 | 4.000000 | 0 |
| T-G | vmess | G1 | 5.000000 | 0 |
| T-G | vmess | G1 | 5.000000 | 0 |
| T-G | vmess | G1 | 5.000000 | 0 |
| T-G | vmess | G1 | 5.000000 | 0 |
| T-G | vmess | G1 | 5.000000 | 2 |
| T-G | vmess | G1 | 5.000000 | 38 |
| T-P | vmess | G1 | 0.000000 | 28 |
| T-P | vmess | G1 | 0.000000 | 8 |
| T-P | vmess | G1 | 0.000000 | 0 |
| T-P | vmess | G1 | 0.000000 | 2 |
| T-P | vmess | G1 | 0.000000 | 2 |
| T-P | vmess | G1 | 0.000000 | 0 |
| T-P | vmess | G1 | 1.000000 | 0 |
| T-P | vmess | G1 | 1.000000 | 30 |
| T-P | vmess | G1 | 1.000000 | 0 |
| T-P | vmess | G1 | 1.000000 | 10 |
| T-P | vmess | G1 | 1.000000 | 0 |
| T-P | vmess | G1 | 1.000000 | 0 |
| T-P | vmess | G1 | 2.000000 | 0 |
| T-P | vmess | G1 | 2.000000 | 2 |
| T-P | vmess | G1 | 2.000000 | 38 |
| T-P | vmess | G1 | 2.000000 | 0 |
| T-P | vmess | G1 | 2.000000 | 0 |
| T-P | vmess | G1 | 2.000000 | 0 |
| T-P | vmess | G1 | 3.000000 | 0 |
| T-P | vmess | G1 | 3.000000 | 11 |
| T-P | vmess | G1 | 3.000000 | 0 |
| T-P | vmess | G1 | 3.000000 | 29 |
| T-P | vmess | G1 | 3.000000 | 0 |
| T-P | vmess | G1 | 3.000000 | 0 |
| T-P | vmess | G1 | 4.000000 | 0 |
| T-P | vmess | G1 | 4.000000 | 0 |
| T-P | vmess | G1 | 4.000000 | 0 |
| T-P | vmess | G1 | 4.000000 | 0 |
| T-P | vmess | G1 | 4.000000 | 40 |
| T-P | vmess | G1 | 4.000000 | 0 |
| T-P | vmess | G1 | 5.000000 | 0 |
| T-P | vmess | G1 | 5.000000 | 0 |
| T-P | vmess | G1 | 5.000000 | 0 |
| T-P | vmess | G1 | 5.000000 | 0 |
| T-P | vmess | G1 | 5.000000 | 2 |
| T-P | vmess | G1 | 5.000000 | 38 |
| T-RR | vmess | G1 | 0.000000 | 22 |
| T-RR | vmess | G1 | 0.000000 | 10 |
| T-RR | vmess | G1 | 0.000000 | 3 |
| T-RR | vmess | G1 | 0.000000 | 3 |
| T-RR | vmess | G1 | 0.000000 | 2 |
| T-RR | vmess | G1 | 0.000000 | 0 |
| T-RR | vmess | G1 | 1.000000 | 0 |
| T-RR | vmess | G1 | 1.000000 | 32 |
| T-RR | vmess | G1 | 1.000000 | 0 |
| T-RR | vmess | G1 | 1.000000 | 8 |
| T-RR | vmess | G1 | 1.000000 | 0 |
| T-RR | vmess | G1 | 1.000000 | 0 |
| T-RR | vmess | G1 | 2.000000 | 0 |
| T-RR | vmess | G1 | 2.000000 | 0 |
| T-RR | vmess | G1 | 2.000000 | 39 |
| T-RR | vmess | G1 | 2.000000 | 0 |
| T-RR | vmess | G1 | 2.000000 | 1 |
| T-RR | vmess | G1 | 2.000000 | 0 |
| T-RR | vmess | G1 | 3.000000 | 0 |
| T-RR | vmess | G1 | 3.000000 | 14 |
| T-RR | vmess | G1 | 3.000000 | 0 |
| T-RR | vmess | G1 | 3.000000 | 26 |
| T-RR | vmess | G1 | 3.000000 | 0 |
| T-RR | vmess | G1 | 3.000000 | 0 |
| T-RR | vmess | G1 | 4.000000 | 0 |
| T-RR | vmess | G1 | 4.000000 | 0 |
| T-RR | vmess | G1 | 4.000000 | 0 |
| T-RR | vmess | G1 | 4.000000 | 0 |
| T-RR | vmess | G1 | 4.000000 | 40 |
| T-RR | vmess | G1 | 4.000000 | 0 |
| T-RR | vmess | G1 | 5.000000 | 0 |
| T-RR | vmess | G1 | 5.000000 | 0 |
| T-RR | vmess | G1 | 5.000000 | 0 |
| T-RR | vmess | G1 | 5.000000 | 0 |
| T-RR | vmess | G1 | 5.000000 | 1 |
| T-RR | vmess | G1 | 5.000000 | 39 |
| F-G | vmess | G2 | 0.000000 | 27 |
| F-G | vmess | G2 | 0.000000 | 4 |
| F-G | vmess | G2 | 0.000000 | 4 |
| F-G | vmess | G2 | 0.000000 | 3 |
| F-G | vmess | G2 | 0.000000 | 2 |
| F-G | vmess | G2 | 0.000000 | 0 |
| F-G | vmess | G2 | 1.000000 | 0 |
| F-G | vmess | G2 | 1.000000 | 23 |
| F-G | vmess | G2 | 1.000000 | 0 |
| F-G | vmess | G2 | 1.000000 | 17 |
| F-G | vmess | G2 | 1.000000 | 0 |
| F-G | vmess | G2 | 1.000000 | 0 |
| F-G | vmess | G2 | 2.000000 | 0 |
| F-G | vmess | G2 | 2.000000 | 1 |
| F-G | vmess | G2 | 2.000000 | 38 |
| F-G | vmess | G2 | 2.000000 | 0 |
| F-G | vmess | G2 | 2.000000 | 1 |
| F-G | vmess | G2 | 2.000000 | 0 |
| F-G | vmess | G2 | 3.000000 | 0 |
| F-G | vmess | G2 | 3.000000 | 6 |
| F-G | vmess | G2 | 3.000000 | 0 |
| F-G | vmess | G2 | 3.000000 | 34 |
| F-G | vmess | G2 | 3.000000 | 0 |
| F-G | vmess | G2 | 3.000000 | 0 |
| F-G | vmess | G2 | 4.000000 | 0 |
| F-G | vmess | G2 | 4.000000 | 0 |
| F-G | vmess | G2 | 4.000000 | 0 |
| F-G | vmess | G2 | 4.000000 | 0 |
| F-G | vmess | G2 | 4.000000 | 39 |
| F-G | vmess | G2 | 4.000000 | 1 |
| F-G | vmess | G2 | 5.000000 | 0 |
| F-G | vmess | G2 | 5.000000 | 0 |
| F-G | vmess | G2 | 5.000000 | 0 |
| F-G | vmess | G2 | 5.000000 | 0 |
| F-G | vmess | G2 | 5.000000 | 2 |
| F-G | vmess | G2 | 5.000000 | 38 |
| F-P | vmess | G2 | 0.000000 | 29 |
| F-P | vmess | G2 | 0.000000 | 4 |
| F-P | vmess | G2 | 0.000000 | 5 |
| F-P | vmess | G2 | 0.000000 | 0 |
| F-P | vmess | G2 | 0.000000 | 2 |
| F-P | vmess | G2 | 0.000000 | 0 |
| F-P | vmess | G2 | 1.000000 | 0 |
| F-P | vmess | G2 | 1.000000 | 15 |
| F-P | vmess | G2 | 1.000000 | 0 |
| F-P | vmess | G2 | 1.000000 | 25 |
| F-P | vmess | G2 | 1.000000 | 0 |
| F-P | vmess | G2 | 1.000000 | 0 |
| F-P | vmess | G2 | 2.000000 | 0 |
| F-P | vmess | G2 | 2.000000 | 0 |
| F-P | vmess | G2 | 2.000000 | 40 |
| F-P | vmess | G2 | 2.000000 | 0 |
| F-P | vmess | G2 | 2.000000 | 0 |
| F-P | vmess | G2 | 2.000000 | 0 |
| F-P | vmess | G2 | 3.000000 | 0 |
| F-P | vmess | G2 | 3.000000 | 2 |
| F-P | vmess | G2 | 3.000000 | 0 |
| F-P | vmess | G2 | 3.000000 | 38 |
| F-P | vmess | G2 | 3.000000 | 0 |
| F-P | vmess | G2 | 3.000000 | 0 |
| F-P | vmess | G2 | 4.000000 | 0 |
| F-P | vmess | G2 | 4.000000 | 0 |
| F-P | vmess | G2 | 4.000000 | 0 |
| F-P | vmess | G2 | 4.000000 | 0 |
| F-P | vmess | G2 | 4.000000 | 36 |
| F-P | vmess | G2 | 4.000000 | 4 |
| F-P | vmess | G2 | 5.000000 | 0 |
| F-P | vmess | G2 | 5.000000 | 0 |
| F-P | vmess | G2 | 5.000000 | 0 |
| F-P | vmess | G2 | 5.000000 | 0 |
| F-P | vmess | G2 | 5.000000 | 2 |
| F-P | vmess | G2 | 5.000000 | 38 |
| F-RR | vmess | G2 | 0.000000 | 28 |
| F-RR | vmess | G2 | 0.000000 | 4 |
| F-RR | vmess | G2 | 0.000000 | 5 |
| F-RR | vmess | G2 | 0.000000 | 1 |
| F-RR | vmess | G2 | 0.000000 | 2 |
| F-RR | vmess | G2 | 0.000000 | 0 |
| F-RR | vmess | G2 | 1.000000 | 0 |
| F-RR | vmess | G2 | 1.000000 | 17 |
| F-RR | vmess | G2 | 1.000000 | 1 |
| F-RR | vmess | G2 | 1.000000 | 22 |
| F-RR | vmess | G2 | 1.000000 | 0 |
| F-RR | vmess | G2 | 1.000000 | 0 |
| F-RR | vmess | G2 | 2.000000 | 0 |
| F-RR | vmess | G2 | 2.000000 | 0 |
| F-RR | vmess | G2 | 2.000000 | 40 |
| F-RR | vmess | G2 | 2.000000 | 0 |
| F-RR | vmess | G2 | 2.000000 | 0 |
| F-RR | vmess | G2 | 2.000000 | 0 |
| F-RR | vmess | G2 | 3.000000 | 0 |
| F-RR | vmess | G2 | 3.000000 | 4 |
| F-RR | vmess | G2 | 3.000000 | 0 |
| F-RR | vmess | G2 | 3.000000 | 36 |
| F-RR | vmess | G2 | 3.000000 | 0 |
| F-RR | vmess | G2 | 3.000000 | 0 |
| F-RR | vmess | G2 | 4.000000 | 0 |
| F-RR | vmess | G2 | 4.000000 | 0 |
| F-RR | vmess | G2 | 4.000000 | 0 |
| F-RR | vmess | G2 | 4.000000 | 0 |
| F-RR | vmess | G2 | 4.000000 | 40 |
| F-RR | vmess | G2 | 4.000000 | 0 |
| F-RR | vmess | G2 | 5.000000 | 0 |
| F-RR | vmess | G2 | 5.000000 | 0 |
| F-RR | vmess | G2 | 5.000000 | 0 |
| F-RR | vmess | G2 | 5.000000 | 0 |
| F-RR | vmess | G2 | 5.000000 | 2 |
| F-RR | vmess | G2 | 5.000000 | 38 |
| S | vmess | G2 | 0.000000 | 27 |
| S | vmess | G2 | 0.000000 | 5 |
| S | vmess | G2 | 0.000000 | 5 |
| S | vmess | G2 | 0.000000 | 1 |
| S | vmess | G2 | 0.000000 | 2 |
| S | vmess | G2 | 0.000000 | 0 |
| S | vmess | G2 | 1.000000 | 0 |
| S | vmess | G2 | 1.000000 | 15 |
| S | vmess | G2 | 1.000000 | 1 |
| S | vmess | G2 | 1.000000 | 24 |
| S | vmess | G2 | 1.000000 | 0 |
| S | vmess | G2 | 1.000000 | 0 |
| S | vmess | G2 | 2.000000 | 0 |
| S | vmess | G2 | 2.000000 | 0 |
| S | vmess | G2 | 2.000000 | 39 |
| S | vmess | G2 | 2.000000 | 0 |
| S | vmess | G2 | 2.000000 | 0 |
| S | vmess | G2 | 2.000000 | 1 |
| S | vmess | G2 | 3.000000 | 0 |
| S | vmess | G2 | 3.000000 | 4 |
| S | vmess | G2 | 3.000000 | 0 |
| S | vmess | G2 | 3.000000 | 36 |
| S | vmess | G2 | 3.000000 | 0 |
| S | vmess | G2 | 3.000000 | 0 |
| S | vmess | G2 | 4.000000 | 0 |
| S | vmess | G2 | 4.000000 | 0 |
| S | vmess | G2 | 4.000000 | 0 |
| S | vmess | G2 | 4.000000 | 0 |
| S | vmess | G2 | 4.000000 | 40 |
| S | vmess | G2 | 4.000000 | 0 |
| S | vmess | G2 | 5.000000 | 0 |
| S | vmess | G2 | 5.000000 | 0 |
| S | vmess | G2 | 5.000000 | 0 |
| S | vmess | G2 | 5.000000 | 0 |
| S | vmess | G2 | 5.000000 | 1 |
| S | vmess | G2 | 5.000000 | 39 |
| T-G | vmess | G2 | 0.000000 | 21 |
| T-G | vmess | G2 | 0.000000 | 5 |
| T-G | vmess | G2 | 0.000000 | 5 |
| T-G | vmess | G2 | 0.000000 | 6 |
| T-G | vmess | G2 | 0.000000 | 3 |
| T-G | vmess | G2 | 0.000000 | 0 |
| T-G | vmess | G2 | 1.000000 | 0 |
| T-G | vmess | G2 | 1.000000 | 27 |
| T-G | vmess | G2 | 1.000000 | 0 |
| T-G | vmess | G2 | 1.000000 | 13 |
| T-G | vmess | G2 | 1.000000 | 0 |
| T-G | vmess | G2 | 1.000000 | 0 |
| T-G | vmess | G2 | 2.000000 | 0 |
| T-G | vmess | G2 | 2.000000 | 1 |
| T-G | vmess | G2 | 2.000000 | 37 |
| T-G | vmess | G2 | 2.000000 | 0 |
| T-G | vmess | G2 | 2.000000 | 2 |
| T-G | vmess | G2 | 2.000000 | 0 |
| T-G | vmess | G2 | 3.000000 | 2 |
| T-G | vmess | G2 | 3.000000 | 8 |
| T-G | vmess | G2 | 3.000000 | 0 |
| T-G | vmess | G2 | 3.000000 | 30 |
| T-G | vmess | G2 | 3.000000 | 0 |
| T-G | vmess | G2 | 3.000000 | 0 |
| T-G | vmess | G2 | 4.000000 | 0 |
| T-G | vmess | G2 | 4.000000 | 0 |
| T-G | vmess | G2 | 4.000000 | 0 |
| T-G | vmess | G2 | 4.000000 | 0 |
| T-G | vmess | G2 | 4.000000 | 38 |
| T-G | vmess | G2 | 4.000000 | 2 |
| T-G | vmess | G2 | 5.000000 | 0 |
| T-G | vmess | G2 | 5.000000 | 0 |
| T-G | vmess | G2 | 5.000000 | 0 |
| T-G | vmess | G2 | 5.000000 | 0 |
| T-G | vmess | G2 | 5.000000 | 2 |
| T-G | vmess | G2 | 5.000000 | 38 |
| T-P | vmess | G2 | 0.000000 | 23 |
| T-P | vmess | G2 | 0.000000 | 5 |
| T-P | vmess | G2 | 0.000000 | 6 |
| T-P | vmess | G2 | 0.000000 | 3 |
| T-P | vmess | G2 | 0.000000 | 3 |
| T-P | vmess | G2 | 0.000000 | 0 |
| T-P | vmess | G2 | 1.000000 | 0 |
| T-P | vmess | G2 | 1.000000 | 19 |
| T-P | vmess | G2 | 1.000000 | 0 |
| T-P | vmess | G2 | 1.000000 | 21 |
| T-P | vmess | G2 | 1.000000 | 0 |
| T-P | vmess | G2 | 1.000000 | 0 |
| T-P | vmess | G2 | 2.000000 | 0 |
| T-P | vmess | G2 | 2.000000 | 0 |
| T-P | vmess | G2 | 2.000000 | 39 |
| T-P | vmess | G2 | 2.000000 | 0 |
| T-P | vmess | G2 | 2.000000 | 0 |
| T-P | vmess | G2 | 2.000000 | 1 |
| T-P | vmess | G2 | 3.000000 | 1 |
| T-P | vmess | G2 | 3.000000 | 4 |
| T-P | vmess | G2 | 3.000000 | 0 |
| T-P | vmess | G2 | 3.000000 | 35 |
| T-P | vmess | G2 | 3.000000 | 0 |
| T-P | vmess | G2 | 3.000000 | 0 |
| T-P | vmess | G2 | 4.000000 | 0 |
| T-P | vmess | G2 | 4.000000 | 0 |
| T-P | vmess | G2 | 4.000000 | 0 |
| T-P | vmess | G2 | 4.000000 | 0 |
| T-P | vmess | G2 | 4.000000 | 36 |
| T-P | vmess | G2 | 4.000000 | 4 |
| T-P | vmess | G2 | 5.000000 | 0 |
| T-P | vmess | G2 | 5.000000 | 0 |
| T-P | vmess | G2 | 5.000000 | 0 |
| T-P | vmess | G2 | 5.000000 | 0 |
| T-P | vmess | G2 | 5.000000 | 2 |
| T-P | vmess | G2 | 5.000000 | 38 |
| T-RR | vmess | G2 | 0.000000 | 25 |
| T-RR | vmess | G2 | 0.000000 | 4 |
| T-RR | vmess | G2 | 0.000000 | 6 |
| T-RR | vmess | G2 | 0.000000 | 3 |
| T-RR | vmess | G2 | 0.000000 | 2 |
| T-RR | vmess | G2 | 0.000000 | 0 |
| T-RR | vmess | G2 | 1.000000 | 0 |
| T-RR | vmess | G2 | 1.000000 | 20 |
| T-RR | vmess | G2 | 1.000000 | 1 |
| T-RR | vmess | G2 | 1.000000 | 19 |
| T-RR | vmess | G2 | 1.000000 | 0 |
| T-RR | vmess | G2 | 1.000000 | 0 |
| T-RR | vmess | G2 | 2.000000 | 0 |
| T-RR | vmess | G2 | 2.000000 | 0 |
| T-RR | vmess | G2 | 2.000000 | 39 |
| T-RR | vmess | G2 | 2.000000 | 0 |
| T-RR | vmess | G2 | 2.000000 | 1 |
| T-RR | vmess | G2 | 2.000000 | 0 |
| T-RR | vmess | G2 | 3.000000 | 0 |
| T-RR | vmess | G2 | 3.000000 | 5 |
| T-RR | vmess | G2 | 3.000000 | 0 |
| T-RR | vmess | G2 | 3.000000 | 35 |
| T-RR | vmess | G2 | 3.000000 | 0 |
| T-RR | vmess | G2 | 3.000000 | 0 |
| T-RR | vmess | G2 | 4.000000 | 0 |
| T-RR | vmess | G2 | 4.000000 | 0 |
| T-RR | vmess | G2 | 4.000000 | 0 |
| T-RR | vmess | G2 | 4.000000 | 0 |
| T-RR | vmess | G2 | 4.000000 | 40 |
| T-RR | vmess | G2 | 4.000000 | 0 |
| T-RR | vmess | G2 | 5.000000 | 0 |
| T-RR | vmess | G2 | 5.000000 | 0 |
| T-RR | vmess | G2 | 5.000000 | 0 |
| T-RR | vmess | G2 | 5.000000 | 0 |
| T-RR | vmess | G2 | 5.000000 | 3 |
| T-RR | vmess | G2 | 5.000000 | 37 |

## 9. 错误翻转、竞争与概率诊断

| 比较 | 候选 | 参照 | U业务 | 修复错误 | 新增错误 | 类别改变 | new_U_to_C | repaired_U_to_C | new_C_to_U | repaired_C_to_U |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| F-P-vs-F-G | F-P | F-G | False | 51.000000 | 3.100e+01 | 92.000000 | 0.000000 | 0.000000 | 17.000000 | 30.000000 |
| F-P-vs-F-G | F-P | F-G | True | 43.000000 | 4.400e+01 | 98.000000 | 42.000000 | 40.000000 | 0.000000 | 0.000000 |
| F-P-vs-F-RR | F-P | F-RR | False | 35.000000 | 2.800e+01 | 76.000000 | 0.000000 | 0.000000 | 18.000000 | 16.000000 |
| F-P-vs-F-RR | F-P | F-RR | True | 63.000000 | 2.200e+01 | 91.000000 | 21.000000 | 60.000000 | 0.000000 | 0.000000 |
| F-P-vs-S | F-P | S | False | 41.000000 | 3.600e+01 | 91.000000 | 0.000000 | 0.000000 | 25.000000 | 23.000000 |
| F-P-vs-S | F-P | S | True | 70.000000 | 3.500e+01 | 113.000000 | 33.000000 | 67.000000 | 0.000000 | 0.000000 |
| F-P-vs-T-G | F-P | T-G | False | 177.000000 | 3.300e+01 | 232.000000 | 0.000000 | 0.000000 | 12.000000 | 74.000000 |
| F-P-vs-T-G | F-P | T-G | True | 38.000000 | 6.700e+01 | 120.000000 | 65.000000 | 33.000000 | 0.000000 | 0.000000 |
| F-P-vs-T-P | F-P | T-P | False | 145.000000 | 2.300e+01 | 184.000000 | 0.000000 | 0.000000 | 2.000000 | 54.000000 |
| F-P-vs-T-P | F-P | T-P | True | 24.000000 | 4.700e+01 | 83.000000 | 46.000000 | 22.000000 | 0.000000 | 0.000000 |
| F-P-vs-T-RR | F-P | T-RR | False | 149.000000 | 4.000e+01 | 208.000000 | 0.000000 | 0.000000 | 16.000000 | 53.000000 |
| F-P-vs-T-RR | F-P | T-RR | True | 55.000000 | 5.100e+01 | 126.000000 | 50.000000 | 50.000000 | 0.000000 | 0.000000 |

这是F-P对六个其他方法的修复／新增错误描述，包含U↔C及组内错误。其中预登记的五项统计家族不因增加描述性翻转分项而改变。

### 9.1 部署内错误翻转

| 比较 | 候选 | 参照 | 实际query部署 | U业务 | 修复错误 | 新增错误 | 类别改变 | new_U_to_C | new_C_to_U |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| F-P-vs-F-G | F-P | F-G | shadowsocks | False | 13.000000 | 1.000e+01 | 25.000000 | 0.000000 | 4.000000 |
| F-P-vs-F-G | F-P | F-G | shadowsocks | True | 18.000000 | 1.300e+01 | 34.000000 | 13.000000 | 0.000000 |
| F-P-vs-F-G | F-P | F-G | trojan | False | 15.000000 | 7.000e+00 | 25.000000 | 0.000000 | 2.000000 |
| F-P-vs-F-G | F-P | F-G | trojan | True | 12.000000 | 9.000e+00 | 24.000000 | 9.000000 | 0.000000 |
| F-P-vs-F-G | F-P | F-G | vless | False | 12.000000 | 4.000e+00 | 18.000000 | 0.000000 | 2.000000 |
| F-P-vs-F-G | F-P | F-G | vless | True | 8.000000 | 1.300e+01 | 25.000000 | 12.000000 | 0.000000 |
| F-P-vs-F-G | F-P | F-G | vmess | False | 11.000000 | 1.000e+01 | 24.000000 | 0.000000 | 9.000000 |
| F-P-vs-F-G | F-P | F-G | vmess | True | 5.000000 | 9.000e+00 | 15.000000 | 8.000000 | 0.000000 |
| F-P-vs-F-RR | F-P | F-RR | shadowsocks | False | 15.000000 | 2.000e+00 | 21.000000 | 0.000000 | 2.000000 |
| F-P-vs-F-RR | F-P | F-RR | shadowsocks | True | 18.000000 | 5.000e+00 | 27.000000 | 5.000000 | 0.000000 |
| F-P-vs-F-RR | F-P | F-RR | trojan | False | 7.000000 | 9.000e+00 | 19.000000 | 0.000000 | 4.000000 |
| F-P-vs-F-RR | F-P | F-RR | trojan | True | 15.000000 | 4.000e+00 | 21.000000 | 4.000000 | 0.000000 |
| F-P-vs-F-RR | F-P | F-RR | vless | False | 9.000000 | 6.000e+00 | 19.000000 | 0.000000 | 6.000000 |
| F-P-vs-F-RR | F-P | F-RR | vless | True | 17.000000 | 7.000e+00 | 24.000000 | 7.000000 | 0.000000 |
| F-P-vs-F-RR | F-P | F-RR | vmess | False | 4.000000 | 1.100e+01 | 17.000000 | 0.000000 | 6.000000 |
| F-P-vs-F-RR | F-P | F-RR | vmess | True | 13.000000 | 6.000e+00 | 19.000000 | 5.000000 | 0.000000 |
| F-P-vs-S | F-P | S | shadowsocks | False | 13.000000 | 4.000e+00 | 20.000000 | 0.000000 | 4.000000 |
| F-P-vs-S | F-P | S | shadowsocks | True | 26.000000 | 4.000e+00 | 34.000000 | 4.000000 | 0.000000 |
| F-P-vs-S | F-P | S | trojan | False | 4.000000 | 1.100e+01 | 18.000000 | 0.000000 | 5.000000 |
| F-P-vs-S | F-P | S | trojan | True | 16.000000 | 9.000e+00 | 27.000000 | 9.000000 | 0.000000 |
| F-P-vs-S | F-P | S | vless | False | 17.000000 | 6.000e+00 | 28.000000 | 0.000000 | 6.000000 |
| F-P-vs-S | F-P | S | vless | True | 10.000000 | 1.600e+01 | 28.000000 | 15.000000 | 0.000000 |
| F-P-vs-S | F-P | S | vmess | False | 7.000000 | 1.500e+01 | 25.000000 | 0.000000 | 10.000000 |
| F-P-vs-S | F-P | S | vmess | True | 18.000000 | 6.000e+00 | 24.000000 | 5.000000 | 0.000000 |
| F-P-vs-T-G | F-P | T-G | shadowsocks | False | 60.000000 | 6.000e+00 | 72.000000 | 0.000000 | 2.000000 |
| F-P-vs-T-G | F-P | T-G | shadowsocks | True | 15.000000 | 2.000e+01 | 39.000000 | 20.000000 | 0.000000 |
| F-P-vs-T-G | F-P | T-G | trojan | False | 38.000000 | 7.000e+00 | 50.000000 | 0.000000 | 1.000000 |
| F-P-vs-T-G | F-P | T-G | trojan | True | 17.000000 | 1.300e+01 | 33.000000 | 13.000000 | 0.000000 |
| F-P-vs-T-G | F-P | T-G | vless | False | 44.000000 | 6.000e+00 | 55.000000 | 0.000000 | 2.000000 |
| F-P-vs-T-G | F-P | T-G | vless | True | 3.000000 | 1.900e+01 | 28.000000 | 18.000000 | 0.000000 |
| F-P-vs-T-G | F-P | T-G | vmess | False | 35.000000 | 1.400e+01 | 55.000000 | 0.000000 | 7.000000 |
| F-P-vs-T-G | F-P | T-G | vmess | True | 3.000000 | 1.500e+01 | 20.000000 | 14.000000 | 0.000000 |
| F-P-vs-T-P | F-P | T-P | shadowsocks | False | 50.000000 | 7.000e+00 | 59.000000 | 0.000000 | 1.000000 |
| F-P-vs-T-P | F-P | T-P | shadowsocks | True | 12.000000 | 1.300e+01 | 29.000000 | 13.000000 | 0.000000 |
| F-P-vs-T-P | F-P | T-P | trojan | False | 27.000000 | 4.000e+00 | 36.000000 | 0.000000 | 0.000000 |
| F-P-vs-T-P | F-P | T-P | trojan | True | 8.000000 | 9.000e+00 | 19.000000 | 9.000000 | 0.000000 |
| F-P-vs-T-P | F-P | T-P | vless | False | 42.000000 | 2.000e+00 | 48.000000 | 0.000000 | 0.000000 |
| F-P-vs-T-P | F-P | T-P | vless | True | 2.000000 | 1.800e+01 | 24.000000 | 18.000000 | 0.000000 |
| F-P-vs-T-P | F-P | T-P | vmess | False | 26.000000 | 1.000e+01 | 41.000000 | 0.000000 | 1.000000 |
| F-P-vs-T-P | F-P | T-P | vmess | True | 2.000000 | 7.000e+00 | 11.000000 | 6.000000 | 0.000000 |
| F-P-vs-T-RR | F-P | T-RR | shadowsocks | False | 59.000000 | 6.000e+00 | 69.000000 | 0.000000 | 2.000000 |
| F-P-vs-T-RR | F-P | T-RR | shadowsocks | True | 24.000000 | 1.400e+01 | 45.000000 | 14.000000 | 0.000000 |
| F-P-vs-T-RR | F-P | T-RR | trojan | False | 26.000000 | 7.000e+00 | 40.000000 | 0.000000 | 2.000000 |
| F-P-vs-T-RR | F-P | T-RR | trojan | True | 11.000000 | 1.100e+01 | 28.000000 | 11.000000 | 0.000000 |
| F-P-vs-T-RR | F-P | T-RR | vless | False | 36.000000 | 1.000e+01 | 50.000000 | 0.000000 | 5.000000 |
| F-P-vs-T-RR | F-P | T-RR | vless | True | 5.000000 | 1.600e+01 | 26.000000 | 16.000000 | 0.000000 |
| F-P-vs-T-RR | F-P | T-RR | vmess | False | 28.000000 | 1.700e+01 | 49.000000 | 0.000000 | 7.000000 |
| F-P-vs-T-RR | F-P | T-RR | vmess | True | 15.000000 | 1.000e+01 | 27.000000 | 9.000000 | 0.000000 |

### 9.2 正确与错误预测的概率和margin

| 方法 | 范围 | 预测状态 | CE | Brier | 最大类概率 | 真类概率 | 真类margin | total_RMS |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| F-G | U | all | 0.741440 | 0.373126 | 0.827324 | 0.690424 | 2.135915 | 3.784769 |
| F-G | U | correct | 0.173375 | 0.075784 | 0.857965 | 0.857965 | 3.555728 | 3.787204 |
| F-G | U | wrong | 2.436205 | 1.260217 | 0.735912 | 0.190583 | -2.099959 | 3.777504 |
| F-G | C | all | 0.423874 | 0.192398 | 0.881587 | 0.815273 | 2.894380 | 3.518155 |
| F-G | C | correct | 0.117410 | 0.044732 | 0.900851 | 0.900851 | 3.600442 | 3.514778 |
| F-G | C | wrong | 2.709528 | 1.293709 | 0.737919 | 0.177023 | -2.371533 | 3.543342 |
| F-G | all | all | 0.529729 | 0.252640 | 0.863500 | 0.773657 | 2.641559 | 3.607026 |
| F-G | all | correct | 0.134093 | 0.053988 | 0.888067 | 0.888067 | 3.587113 | 3.595986 |
| F-G | all | wrong | 2.568778 | 1.276462 | 0.736885 | 0.184006 | -2.231684 | 3.663926 |
| F-P | U | all | 0.845998 | 0.385280 | 0.824236 | 0.682407 | 1.649956 | 3.597972 |
| F-P | U | correct | 0.182660 | 0.079914 | 0.851562 | 0.851562 | 3.043403 | 3.557501 |
| F-P | U | wrong | 2.814084 | 1.291285 | 0.743160 | 0.180533 | -2.484324 | 3.718047 |
| F-P | C | all | 0.394043 | 0.173171 | 0.890377 | 0.831438 | 3.226498 | 3.674962 |
| F-P | C | correct | 0.107105 | 0.039897 | 0.909628 | 0.909628 | 3.908944 | 3.686626 |
| F-P | C | wrong | 2.768561 | 1.276060 | 0.731076 | 0.184390 | -2.420989 | 3.578437 |
| F-P | all | all | 0.544695 | 0.243874 | 0.868330 | 0.781761 | 2.700984 | 3.649299 |
| F-P | all | correct | 0.129420 | 0.051716 | 0.892478 | 0.892478 | 3.653305 | 3.648489 |
| F-P | all | wrong | 2.793097 | 1.284266 | 0.737589 | 0.182311 | -2.455125 | 3.653684 |
| F-RR | U | all | 0.993276 | 0.444020 | 0.819400 | 0.650598 | 1.412061 | 3.454935 |
| F-RR | U | correct | 0.178852 | 0.079070 | 0.854342 | 0.854342 | 3.088127 | 3.446963 |
| F-RR | U | wrong | 2.941563 | 1.317063 | 0.735811 | 0.163195 | -2.597465 | 3.474006 |
| F-RR | C | all | 0.394528 | 0.176031 | 0.894633 | 0.833324 | 3.399796 | 3.595767 |
| F-RR | C | correct | 0.100041 | 0.037466 | 0.915107 | 0.915107 | 4.126421 | 3.604244 |
| F-RR | C | wrong | 2.742166 | 1.280663 | 0.731414 | 0.181348 | -2.392829 | 3.528187 |
| F-RR | all | all | 0.594111 | 0.265361 | 0.869555 | 0.772415 | 2.737218 | 3.548823 |
| F-RR | all | correct | 0.122431 | 0.049286 | 0.897844 | 0.897844 | 3.831446 | 3.559561 |
| F-RR | all | wrong | 2.855706 | 1.301390 | 0.733917 | 0.171011 | -2.509353 | 3.497335 |
| S | U | all | 0.920352 | 0.430066 | 0.829921 | 0.664095 | 1.619202 | 3.464327 |
| S | U | correct | 0.160779 | 0.068796 | 0.867790 | 0.867790 | 3.269371 | 3.506019 |
| S | U | wrong | 2.793234 | 1.320851 | 0.736549 | 0.161846 | -2.449629 | 3.361528 |
| S | C | all | 0.396259 | 0.176505 | 0.897470 | 0.835442 | 3.464801 | 3.609931 |
| S | C | correct | 0.098469 | 0.037464 | 0.916887 | 0.916887 | 4.200381 | 3.622842 |
| S | C | wrong | 2.795437 | 1.296699 | 0.741033 | 0.179278 | -2.461477 | 3.505911 |
| S | all | all | 0.570957 | 0.261025 | 0.874953 | 0.778327 | 2.849601 | 3.561396 |
| S | all | correct | 0.116268 | 0.046415 | 0.902862 | 0.902862 | 3.934434 | 3.589471 |
| S | all | wrong | 2.794189 | 1.310380 | 0.738493 | 0.169403 | -2.454766 | 3.424123 |
| T-G | U | all | 0.670659 | 0.331248 | 0.849664 | 0.726625 | 2.495877 | 3.718166 |
| T-G | U | correct | 0.147361 | 0.062904 | 0.878255 | 0.878255 | 3.831483 | 3.674505 |
| T-G | U | wrong | 2.505889 | 1.272339 | 0.749397 | 0.194855 | -2.188149 | 3.871286 |
| T-G | C | all | 0.584516 | 0.279356 | 0.852940 | 0.753381 | 2.346566 | 3.378434 |
| T-G | C | correct | 0.141474 | 0.057229 | 0.882934 | 0.882934 | 3.363550 | 3.394703 |
| T-G | C | wrong | 2.564947 | 1.272285 | 0.718863 | 0.174268 | -2.199439 | 3.305708 |
| T-G | all | all | 0.613230 | 0.296654 | 0.851848 | 0.744462 | 2.396336 | 3.491678 |
| T-G | all | correct | 0.143373 | 0.059060 | 0.881425 | 0.881425 | 3.514476 | 3.484950 |
| T-G | all | wrong | 2.542643 | 1.272305 | 0.730395 | 0.182043 | -2.195175 | 3.519304 |
| T-P | U | all | 0.771373 | 0.342184 | 0.853258 | 0.721538 | 2.064058 | 3.529867 |
| T-P | U | correct | 0.141314 | 0.056563 | 0.881357 | 0.881357 | 3.441326 | 3.474545 |
| T-P | U | wrong | 2.903217 | 1.308601 | 0.758184 | 0.180782 | -2.596015 | 3.717055 |
| T-P | C | all | 0.534475 | 0.254194 | 0.864284 | 0.773652 | 2.667283 | 3.497308 |
| T-P | C | correct | 0.125173 | 0.049053 | 0.895566 | 0.895566 | 3.661209 | 3.514625 |
| T-P | C | wrong | 2.513807 | 1.246227 | 0.713010 | 0.184093 | -2.139211 | 3.413562 |
| T-P | all | all | 0.613441 | 0.283524 | 0.860609 | 0.756281 | 2.466208 | 3.508161 |
| T-P | all | correct | 0.130302 | 0.051439 | 0.891051 | 0.891051 | 3.591341 | 3.501889 |
| T-P | all | wrong | 2.669429 | 1.271154 | 0.731063 | 0.182770 | -2.321766 | 3.534849 |
| T-RR | U | all | 0.884085 | 0.385312 | 0.849076 | 0.698836 | 1.905937 | 3.403489 |
| T-RR | U | correct | 0.141995 | 0.058105 | 0.881673 | 0.881673 | 3.499025 | 3.375936 |
| T-RR | U | wrong | 3.037957 | 1.335010 | 0.754466 | 0.168162 | -2.717906 | 3.483460 |
| T-RR | C | all | 0.536154 | 0.245173 | 0.870095 | 0.782252 | 2.800071 | 3.396206 |
| T-RR | C | correct | 0.118874 | 0.046346 | 0.900326 | 0.900326 | 3.801942 | 3.421779 |
| T-RR | C | wrong | 2.654245 | 1.254411 | 0.716641 | 0.182914 | -2.285376 | 3.266399 |
| T-RR | all | all | 0.652131 | 0.291886 | 0.863089 | 0.754447 | 2.502026 | 3.398634 |
| T-RR | all | correct | 0.125996 | 0.049968 | 0.894580 | 0.894580 | 3.708636 | 3.407658 |
| T-RR | all | wrong | 2.822205 | 1.289691 | 0.733198 | 0.176457 | -2.474704 | 3.361411 |

### 9.3 原始角色事件总数

| 方法 | prediction_events | distinct_visits | correct_U_total | errors_U_total | correct_C_total | errors_C_total | C_to_U_total | U_to_C_total |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| F-G | 2880 | 288.000000 | 719.000000 | 241.000000 | 1693.000000 | 227.000000 | 86.000000 | 231.000000 |
| F-P | 2880 | 288.000000 | 718.000000 | 242.000000 | 1713.000000 | 207.000000 | 71.000000 | 236.000000 |
| F-RR | 2880 | 288.000000 | 677.000000 | 283.000000 | 1706.000000 | 214.000000 | 66.000000 | 275.000000 |
| S | 2880 | 288.000000 | 683.000000 | 277.000000 | 1708.000000 | 212.000000 | 70.000000 | 269.000000 |
| T-G | 2880 | 288.000000 | 747.000000 | 213.000000 | 1569.000000 | 351.000000 | 137.000000 | 197.000000 |
| T-P | 2880 | 288.000000 | 741.000000 | 219.000000 | 1591.000000 | 329.000000 | 124.000000 | 209.000000 |
| T-RR | 2880 | 288.000000 | 714.000000 | 246.000000 | 1604.000000 | 316.000000 | 107.000000 | 232.000000 |

overall中correct/errors等计数列沿用12个部署×mask单元的均值；本节global-event-counts与错误翻转是全部角色事件总数。两者不直接比较为同一个分母。

## 10. C业务代价与实践筛查

| 候选 | 参照 | 范围 | 实际query部署 | C F1变化（百分点） | 允许代价（百分点） | 通过 | 主要实践筛查 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| F-P | S | overall | all | 0.9071 | 1.0000 | 是 | 是 |
| F-P | S | deployment | shadowsocks | 2.9794 | 2.0000 | 是 | 是 |
| F-P | S | deployment | vless | 1.3874 | 2.0000 | 是 | 是 |
| F-P | S | deployment | trojan | -0.5403 | 2.0000 | 是 | 是 |
| F-P | S | deployment | vmess | -0.1980 | 2.0000 | 是 | 是 |
| F-P | F-RR | overall | all | 1.2314 | 1.0000 | 是 | 否 |
| F-P | F-RR | deployment | shadowsocks | 2.8725 | 2.0000 | 是 | 否 |
| F-P | F-RR | deployment | vless | 1.8132 | 2.0000 | 是 | 否 |
| F-P | F-RR | deployment | trojan | 0.6596 | 2.0000 | 是 | 否 |
| F-P | F-RR | deployment | vmess | -0.4199 | 2.0000 | 是 | 否 |
| F-P | T-P | overall | all | 4.4843 | 1.0000 | 是 | 否 |
| F-P | T-P | deployment | shadowsocks | 7.5314 | 2.0000 | 是 | 否 |
| F-P | T-P | deployment | vless | 5.0928 | 2.0000 | 是 | 否 |
| F-P | T-P | deployment | trojan | 3.1819 | 2.0000 | 是 | 否 |
| F-P | T-P | deployment | vmess | 2.1309 | 2.0000 | 是 | 否 |

主实践参照为S：总体C F1代价不超过1个百分点、每实际部署不超过2个百分点。相对F-RR和T-P作为附加代价表，不把它们替代原强post参照。这是完整120任务结果筛查，不是每个角色单独回退的规则。

C代价通过情况：S=是；F-RR=是；T-P=是。

## 11. 训练材料、C类位置与目标风险账本

### 11.1 材料行数与质量验收

| 方法 | 单元数 | 行数 | total_mass_error | class_mass_error |
| --- | --- | --- | --- | --- |
| F-G | 120 | 672 | 0.000e+00 | 2.776e-17 |
| F-P | 120 | 672 | 0.000e+00 | 2.776e-17 |
| F-RR | 120 | 288 | 0.000e+00 | 2.776e-17 |
| S | 120 | 336 | 0.000e+00 | 2.776e-17 |
| T-G | 120 | 480 | 0.000e+00 | 2.776e-17 |
| T-P | 120 | 480 | 0.000e+00 | 2.776e-17 |
| T-RR | 120 | 96 | 0.000e+00 | 5.551e-17 |

### 11.2 C类别均值移动

| 类号 | 单元数 | Full−Thin中心RMS | Full−Thin中心范数 | 中心恒等式误差 |
| --- | --- | --- | --- | --- |
| 0 | 80 | 0.245408 | 3.171376 | 4.441e-16 |
| 1 | 80 | 0.230809 | 2.982714 | 6.661e-16 |
| 2 | 80 | 0.242014 | 3.127516 | 6.661e-16 |
| 3 | 80 | 0.240985 | 3.114217 | 6.661e-16 |
| 4 | 80 | 0.241969 | 3.126931 | 4.441e-16 |
| 5 | 80 | 0.226439 | 2.926231 | 4.441e-16 |

以下按合法C业务／任务单元汇总已有诊断标量；RMS/范数取单元均值，恒等式误差取最大值。完整167维向量保留在每任务材料审计中，报告不把向量的范数误称为类别决策损害。

| 类号 | C来源 | 单元数 | 行数 | class_mass | 类内归一化质量 | 相对目标C中心RMS | 相对目标C中心范数 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | source-CORAL | 80 | 24 | 0.041667 | 0.250000 | 0.177778 | 2.297392 |
| 0 | source-raw | 80 | 24 | 0.041667 | 0.250000 | 0.908840 | 11.744796 |
| 0 | target-C | 80 | 12 | 0.083333 | 0.500000 | 0.000000 | 0.000000 |
| 1 | source-CORAL | 80 | 24 | 0.041667 | 0.250000 | 0.134994 | 1.744502 |
| 1 | source-raw | 80 | 24 | 0.041667 | 0.250000 | 0.887336 | 11.466910 |
| 1 | target-C | 80 | 12 | 0.083333 | 0.500000 | 0.000000 | 0.000000 |
| 2 | source-CORAL | 80 | 24 | 0.041667 | 0.250000 | 0.187954 | 2.428904 |
| 2 | source-raw | 80 | 24 | 0.041667 | 0.250000 | 0.902862 | 11.667548 |
| 2 | target-C | 80 | 12 | 0.083333 | 0.500000 | 0.000000 | 0.000000 |
| 3 | source-CORAL | 80 | 24 | 0.041667 | 0.250000 | 0.165667 | 2.140893 |
| 3 | source-raw | 80 | 24 | 0.041667 | 0.250000 | 0.907032 | 11.721431 |
| 3 | target-C | 80 | 12 | 0.083333 | 0.500000 | 0.000000 | 0.000000 |
| 4 | source-CORAL | 80 | 24 | 0.041667 | 0.250000 | 0.177685 | 2.296202 |
| 4 | source-raw | 80 | 24 | 0.041667 | 0.250000 | 0.893505 | 11.546633 |
| 4 | target-C | 80 | 12 | 0.083333 | 0.500000 | 0.000000 | 0.000000 |
| 5 | source-CORAL | 80 | 24 | 0.041667 | 0.250000 | 0.160669 | 2.076298 |
| 5 | source-raw | 80 | 24 | 0.041667 | 0.250000 | 0.863028 | 11.152783 |
| 5 | target-C | 80 | 12 | 0.083333 | 0.500000 | 0.000000 | 0.000000 |

### 11.3 U类别位置保持

| kind | 类号 | 单元数 | 生成与RR中心误差 | 混合与RR中心误差 |
| --- | --- | --- | --- | --- |
| G | 0 | 40 | 4.130e-14 | 2.054e-14 |
| G | 1 | 40 | 6.201e-14 | 3.092e-14 |
| G | 2 | 40 | 1.579e-14 | 8.243e-15 |
| G | 3 | 40 | 3.691e-14 | 1.849e-14 |
| G | 4 | 40 | 2.720e-14 | 1.354e-14 |
| G | 5 | 40 | 4.641e-14 | 2.354e-14 |
| P | 0 | 40 | 2.431e-14 | 1.277e-14 |
| P | 1 | 40 | 2.254e-14 | 1.144e-14 |
| P | 2 | 40 | 2.220e-14 | 1.105e-14 |
| P | 3 | 40 | 2.642e-14 | 1.332e-14 |
| P | 4 | 40 | 2.243e-14 | 1.121e-14 |
| P | 5 | 40 | 2.634e-14 | 1.285e-14 |

### 11.4 分槽训练CE

| 方法 | 训练槽 | 单元数 | 行数 | 质量 | 带质量CE | 槽内条件CE |
| --- | --- | --- | --- | --- | --- | --- |
| F-G | C-CORAL | 120 | 96 | 0.166667 | 0.018837 | 0.113021 |
| F-G | C-source | 120 | 96 | 0.166667 | 0.005568 | 0.033408 |
| F-G | C-target | 120 | 48 | 0.333333 | 0.015872 | 0.047616 |
| F-G | U-RR | 120 | 48 | 0.166667 | 0.006652 | 0.039913 |
| F-G | U-generated | 120 | 384 | 0.166667 | 0.014588 | 0.087525 |
| F-P | C-CORAL | 120 | 96 | 0.166667 | 0.015770 | 0.094622 |
| F-P | C-source | 120 | 96 | 0.166667 | 0.004922 | 0.029531 |
| F-P | C-target | 120 | 48 | 0.333333 | 0.012838 | 0.038513 |
| F-P | U-RR | 120 | 48 | 0.166667 | 0.006052 | 0.036312 |
| F-P | U-generated | 120 | 384 | 0.166667 | 0.008355 | 0.050133 |
| F-RR | C-CORAL | 120 | 96 | 0.166667 | 0.012684 | 0.076106 |
| F-RR | C-source | 120 | 96 | 0.166667 | 0.004375 | 0.026247 |
| F-RR | C-target | 120 | 48 | 0.333333 | 0.010687 | 0.032061 |
| F-RR | U-RR | 120 | 48 | 0.333333 | 0.009092 | 0.027275 |
| S | C-target | 120 | 48 | 0.333333 | 0.010111 | 0.030333 |
| S | CORAL-all-business | 120 | 144 | 0.333333 | 0.018022 | 0.054066 |
| S | source-all-business | 120 | 144 | 0.333333 | 0.011804 | 0.035412 |
| T-G | C-target | 120 | 48 | 0.666667 | 0.021404 | 0.032106 |
| T-G | U-RR | 120 | 48 | 0.166667 | 0.005847 | 0.035083 |
| T-G | U-generated | 120 | 384 | 0.166667 | 0.011727 | 0.070365 |
| T-P | C-target | 120 | 48 | 0.666667 | 0.017043 | 0.025565 |
| T-P | U-RR | 120 | 48 | 0.166667 | 0.005316 | 0.031896 |
| T-P | U-generated | 120 | 384 | 0.166667 | 0.006486 | 0.038917 |
| T-RR | C-target | 120 | 48 | 0.666667 | 0.014008 | 0.021013 |
| T-RR | U-RR | 120 | 48 | 0.333333 | 0.007731 | 0.023194 |

weighted CE是实际原目标中的质量加权贡献；conditional CE是槽内归一化平均。Full与Thin的目标C质量不同，不能只比较加权贡献就声称某类更好恢复。各槽只分解数据CE，整个分类器的L2项只计一次。

### 11.5 分类权重分块范数

| 方法 | 特征块 | 单元数 | 权重平方范数 |
| --- | --- | --- | --- |
| F-G | H96 | 120 | 12.358691 |
| F-G | Q60-POS | 120 | 9.868919 |
| F-G | T11 | 120 | 4.027238 |
| F-P | H96 | 120 | 11.626977 |
| F-P | Q60-POS | 120 | 8.264074 |
| F-P | T11 | 120 | 3.671417 |
| F-RR | H96 | 120 | 11.972527 |
| F-RR | Q60-POS | 120 | 6.939849 |
| F-RR | T11 | 120 | 2.849180 |
| S | H96 | 120 | 12.358380 |
| S | Q60-POS | 120 | 7.612386 |
| S | T11 | 120 | 2.959873 |
| T-G | H96 | 120 | 10.556918 |
| T-G | Q60-POS | 120 | 8.103180 |
| T-G | T11 | 120 | 3.286316 |
| T-P | H96 | 120 | 9.562901 |
| T-P | Q60-POS | 120 | 6.455598 |
| T-P | T11 | 120 | 3.008227 |
| T-RR | H96 | 120 | 9.645146 |
| T-RR | Q60-POS | 120 | 5.330716 |
| T-RR | T11 | 120 | 2.323351 |

H96/T11/Q60-POS权重范数和训练CE为已拟合模型的描述性账本，不是互信息或独立因果贡献。若这些诊断没有作为封存结果提供，报告标注缺失，不临时加载模型补算。

## 12. 历史端点重放、数值与恢复记录

| 方法 | expected_F1_U | observed_F1_U | absolute_error | matches_at_1e12 | diagnostic_only_not_model_selection |
| --- | --- | --- | --- | --- | --- |
| T-RR | 0.785287 | 0.785287 | 0.000e+00 | 是 | 是 |
| T-P | 0.798434 | 0.798434 | 0.000e+00 | 是 | 是 |
| S | 0.780415 | 0.780415 | 0.000e+00 | 是 | 是 |

T-RR、T-P、S分别复用原RR、原SPB1 MIX-P及StrongPost。原风险指纹、参数／sidecar SHA及梯度先独立验收；上表旧成绩一致性只作端到端诊断，不用于选方法。

| 通过 | draws | count_cube_exact | multiplicities_exact | bootstrap_max_error | family_interval_max_error | point_summary_max_error |
| --- | --- | --- | --- | --- | --- | --- |
| 是 | 10000.000000 | 是 | 是 | 1.110e-16 | 2.209e-16 | 2.220e-16 |

先导对历史SPB1 MIX-P sidecar的认证曾需适配：其内部没有参数sha256字段，但父全局模型回执直接认证参数和sidecar的SHA。仅对这一已注册格式，以完整任务、原指纹／数学上下文及原风险资格核验；内部SHA若存在却错误始终拒绝。该接口修订没有补白名单或改变模型／损失／权限／数值门，旧记录及快照保留。

本项未出现在传入汇总或已封存派生表中；报告不据原始预测临时重算。

## 13. 运行时间、CUDA与预算

| 项目 | 数值 |
| --- | --- |
| 报告时累计活动 | 2371.583秒（0小时39分31.58秒） |
| 继承先导活动 | 1029.731秒（0小时17分09.73秒） |
| 累计硬上限 | 7200.000秒（2小时00分00.00秒） |
| 保守预计门 | 5760.000秒（1小时36分00.00秒） |
| GPU平均利用率 | 27.834646% |
| GPU峰值利用率 | 63.000000% |
| Torch峰值allocated | 5281.037109 MiB |
| Torch峰值reserved | 5450.000000 MiB |
| 设备显存采样峰值 | 7267.000000 MiB |

累计上限2小时、预计门1.6小时包含已经发生的1029.731秒先导活动，本轮不额外注入300秒预估活动。真正发生的恢复、认证、求解、推理和收尾才计入活动。保守预计中的预留是预计项，不等于已经消耗的时间。最终精确累计见预算及完成回执。

| task_id | prepare_seconds | old_audit_seconds | four_fit_wall_seconds | reuse_verification_seconds | total_seconds | new_fits | old_reused |
| --- | --- | --- | --- | --- | --- | --- | --- |
| source/f0/shadowsocks/G0/i0/vless | NA | NA | NA | 0.557948 | NA | 0.000000 | 3.000000 |
| source/f0/shadowsocks/G1/i0/vless | NA | NA | NA | 0.449702 | NA | 0.000000 | 3.000000 |
| source/f0/shadowsocks/G2/i0/vless | NA | NA | NA | 0.436274 | NA | 0.000000 | 3.000000 |
| source/f0/vless/G0/i0/trojan | NA | NA | NA | 0.438551 | NA | 0.000000 | 3.000000 |
| source/f0/vless/G1/i0/trojan | NA | NA | NA | 0.432619 | NA | 0.000000 | 3.000000 |
| source/f0/vless/G2/i0/trojan | NA | NA | NA | 0.430086 | NA | 0.000000 | 3.000000 |
| source/f0/trojan/G0/i0/vmess | NA | NA | NA | 0.418725 | NA | 0.000000 | 3.000000 |
| source/f0/trojan/G1/i0/vmess | NA | NA | NA | 0.421277 | NA | 0.000000 | 3.000000 |
| source/f0/trojan/G2/i0/vmess | NA | NA | NA | 0.430697 | NA | 0.000000 | 3.000000 |
| source/f0/vmess/G0/i0/shadowsocks | NA | NA | NA | 0.430524 | NA | 0.000000 | 3.000000 |
| source/f0/vmess/G1/i0/shadowsocks | NA | NA | NA | 0.484397 | NA | 0.000000 | 3.000000 |
| source/f0/vmess/G2/i0/shadowsocks | NA | NA | NA | 0.501460 | NA | 0.000000 | 3.000000 |
| source/f0/shadowsocks/G0/i1/vless | 0.160439 | 0.115641 | 7.227053 | NA | 7.503144 | 4.000000 | 3.000000 |
| source/f0/shadowsocks/G1/i1/vless | 0.148341 | 0.107268 | 4.441540 | NA | 4.697159 | 4.000000 | 3.000000 |
| source/f0/shadowsocks/G2/i1/vless | 0.143775 | 0.105731 | 4.772104 | NA | 5.021618 | 4.000000 | 3.000000 |
| source/f0/vless/G0/i1/trojan | 0.152915 | 0.107668 | 5.774134 | NA | 6.034725 | 4.000000 | 3.000000 |
| source/f0/vless/G1/i1/trojan | 0.156711 | 0.113937 | 2.602415 | NA | 2.873072 | 4.000000 | 3.000000 |
| source/f0/vless/G2/i1/trojan | 0.142780 | 0.102641 | 2.254562 | NA | 2.499991 | 4.000000 | 3.000000 |
| source/f0/trojan/G0/i1/vmess | 0.146427 | 0.106327 | 2.726050 | NA | 2.978812 | 4.000000 | 3.000000 |
| source/f0/trojan/G1/i1/vmess | 0.143751 | 0.104140 | 2.743718 | NA | 2.991618 | 4.000000 | 3.000000 |
| source/f0/trojan/G2/i1/vmess | 0.141736 | 0.104014 | 2.665801 | NA | 2.911559 | 4.000000 | 3.000000 |
| source/f0/vmess/G0/i1/shadowsocks | 0.147507 | 0.097092 | 3.310770 | NA | 3.555377 | 4.000000 | 3.000000 |
| source/f0/vmess/G1/i1/shadowsocks | 0.148608 | 0.095634 | 4.025513 | NA | 4.269765 | 4.000000 | 3.000000 |
| source/f0/vmess/G2/i1/shadowsocks | 0.146860 | 0.101832 | 4.304164 | NA | 4.552864 | 4.000000 | 3.000000 |
| source/f1/shadowsocks/G0/i0/vless | 0.142479 | 0.098063 | 3.400840 | NA | 3.641390 | 4.000000 | 3.000000 |
| source/f1/shadowsocks/G0/i1/vless | 0.142567 | 0.109674 | 4.559741 | NA | 4.811991 | 4.000000 | 3.000000 |
| source/f1/shadowsocks/G1/i0/vless | 0.153664 | 0.102228 | 4.122792 | NA | 4.378692 | 4.000000 | 3.000000 |
| source/f1/shadowsocks/G1/i1/vless | 0.164416 | 0.100908 | 4.398409 | NA | 4.663741 | 4.000000 | 3.000000 |
| source/f1/shadowsocks/G2/i0/vless | 0.148135 | 0.105342 | 3.993442 | NA | 4.246927 | 4.000000 | 3.000000 |
| source/f1/shadowsocks/G2/i1/vless | 0.146130 | 0.100675 | 4.126908 | NA | 4.373723 | 4.000000 | 3.000000 |
| source/f1/vless/G0/i0/trojan | 0.163322 | 0.101535 | 2.214298 | NA | 2.479165 | 4.000000 | 3.000000 |
| source/f1/vless/G0/i1/trojan | 0.144295 | 0.105999 | 3.576216 | NA | 3.826519 | 4.000000 | 3.000000 |
| source/f1/vless/G1/i0/trojan | 0.143801 | 0.103393 | 3.665947 | NA | 3.913150 | 4.000000 | 3.000000 |
| source/f1/vless/G1/i1/trojan | 0.144937 | 0.101507 | 1.911761 | NA | 2.158214 | 4.000000 | 3.000000 |
| source/f1/vless/G2/i0/trojan | 0.141237 | 0.105820 | 2.351363 | NA | 2.598429 | 4.000000 | 3.000000 |
| source/f1/vless/G2/i1/trojan | 0.146361 | 0.102197 | 3.128936 | NA | 3.377502 | 4.000000 | 3.000000 |
| source/f1/trojan/G0/i0/vmess | 0.139564 | 0.095954 | 2.958085 | NA | 3.193611 | 4.000000 | 3.000000 |
| source/f1/trojan/G0/i1/vmess | 0.144233 | 0.097445 | 4.738491 | NA | 4.980178 | 4.000000 | 3.000000 |
| source/f1/trojan/G1/i0/vmess | 0.140708 | 0.102786 | 2.779668 | NA | 3.023171 | 4.000000 | 3.000000 |
| source/f1/trojan/G1/i1/vmess | 0.145679 | 0.103434 | 2.000541 | NA | 2.249664 | 4.000000 | 3.000000 |
| source/f1/trojan/G2/i0/vmess | 0.142874 | 0.102572 | 2.539181 | NA | 2.784637 | 4.000000 | 3.000000 |
| source/f1/trojan/G2/i1/vmess | 0.150531 | 0.105967 | 3.895752 | NA | 4.152259 | 4.000000 | 3.000000 |
| source/f1/vmess/G0/i0/shadowsocks | 0.150649 | 0.106534 | 3.826336 | NA | 4.083528 | 4.000000 | 3.000000 |
| source/f1/vmess/G0/i1/shadowsocks | 0.142742 | 0.103206 | 3.863157 | NA | 4.109113 | 4.000000 | 3.000000 |
| source/f1/vmess/G1/i0/shadowsocks | 0.156420 | 0.104432 | 3.881674 | NA | 4.142534 | 4.000000 | 3.000000 |
| source/f1/vmess/G1/i1/shadowsocks | 0.143802 | 0.105563 | 2.876174 | NA | 3.125549 | 4.000000 | 3.000000 |
| source/f1/vmess/G2/i0/shadowsocks | 0.150003 | 0.107039 | 4.933323 | NA | 5.190374 | 4.000000 | 3.000000 |
| source/f1/vmess/G2/i1/shadowsocks | 0.142564 | 0.100722 | 2.686258 | NA | 2.929553 | 4.000000 | 3.000000 |
| source/f2/shadowsocks/G0/i0/vless | 0.144175 | 0.101003 | 4.208316 | NA | 4.453504 | 4.000000 | 3.000000 |
| source/f2/shadowsocks/G0/i1/vless | 0.146822 | 0.103187 | 2.374615 | NA | 2.624634 | 4.000000 | 3.000000 |
| source/f2/shadowsocks/G1/i0/vless | 0.143408 | 0.104450 | 3.198833 | NA | 3.446700 | 4.000000 | 3.000000 |
| source/f2/shadowsocks/G1/i1/vless | 0.141228 | 0.103897 | 4.114376 | NA | 4.359511 | 4.000000 | 3.000000 |
| source/f2/shadowsocks/G2/i0/vless | 0.150072 | 0.104558 | 2.739420 | NA | 2.994057 | 4.000000 | 3.000000 |
| source/f2/shadowsocks/G2/i1/vless | 0.145161 | 0.105974 | 4.286999 | NA | 4.538143 | 4.000000 | 3.000000 |
| source/f2/vless/G0/i0/trojan | 0.146669 | 0.107117 | 3.292186 | NA | 3.545980 | 4.000000 | 3.000000 |
| source/f2/vless/G0/i1/trojan | 0.144350 | 0.102555 | 1.966880 | NA | 2.213794 | 4.000000 | 3.000000 |
| source/f2/vless/G1/i0/trojan | 0.138784 | 0.105311 | 3.153614 | NA | 3.397719 | 4.000000 | 3.000000 |
| source/f2/vless/G1/i1/trojan | 0.150746 | 0.108287 | 3.203912 | NA | 3.462958 | 4.000000 | 3.000000 |
| source/f2/vless/G2/i0/trojan | 0.147260 | 0.102897 | 2.617203 | NA | 2.867368 | 4.000000 | 3.000000 |
| source/f2/vless/G2/i1/trojan | 0.143113 | 0.105208 | 2.546530 | NA | 2.794859 | 4.000000 | 3.000000 |
| source/f2/trojan/G0/i0/vmess | 0.148008 | 0.104424 | 4.219687 | NA | 4.472127 | 4.000000 | 3.000000 |
| source/f2/trojan/G0/i1/vmess | 0.148246 | 0.106832 | 3.588864 | NA | 3.843951 | 4.000000 | 3.000000 |
| source/f2/trojan/G1/i0/vmess | 0.145463 | 0.103994 | 1.702004 | NA | 1.951471 | 4.000000 | 3.000000 |
| source/f2/trojan/G1/i1/vmess | 0.128303 | 0.104810 | 2.745119 | NA | 2.978241 | 4.000000 | 3.000000 |
| source/f2/trojan/G2/i0/vmess | 0.157431 | 0.103349 | 2.503480 | NA | 2.764268 | 4.000000 | 3.000000 |
| source/f2/trojan/G2/i1/vmess | 0.144940 | 0.104166 | 4.074650 | NA | 4.323764 | 4.000000 | 3.000000 |
| source/f2/vmess/G0/i0/shadowsocks | 0.147085 | 0.100812 | 2.577116 | NA | 2.825022 | 4.000000 | 3.000000 |
| source/f2/vmess/G0/i1/shadowsocks | 0.146780 | 0.110631 | 4.544694 | NA | 4.802115 | 4.000000 | 3.000000 |
| source/f2/vmess/G1/i0/shadowsocks | 0.147411 | 0.104980 | 4.267800 | NA | 4.520200 | 4.000000 | 3.000000 |
| source/f2/vmess/G1/i1/shadowsocks | 0.146846 | 0.104874 | 2.742494 | NA | 2.994223 | 4.000000 | 3.000000 |
| source/f2/vmess/G2/i0/shadowsocks | 0.143304 | 0.106582 | 4.128885 | NA | 4.378780 | 4.000000 | 3.000000 |
| source/f2/vmess/G2/i1/shadowsocks | 0.150748 | 0.106080 | 3.917629 | NA | 4.174471 | 4.000000 | 3.000000 |
| source/f3/shadowsocks/G0/i0/vless | 0.145643 | 0.106790 | 3.580400 | NA | 3.832843 | 4.000000 | 3.000000 |
| source/f3/shadowsocks/G0/i1/vless | 0.145742 | 0.103754 | 3.714955 | NA | 3.964460 | 4.000000 | 3.000000 |
| source/f3/shadowsocks/G1/i0/vless | 0.146006 | 0.100740 | 4.608392 | NA | 4.855149 | 4.000000 | 3.000000 |
| source/f3/shadowsocks/G1/i1/vless | 0.142408 | 0.101726 | 3.731656 | NA | 3.975799 | 4.000000 | 3.000000 |
| source/f3/shadowsocks/G2/i0/vless | 0.146401 | 0.098444 | 5.447433 | NA | 5.692287 | 4.000000 | 3.000000 |
| source/f3/shadowsocks/G2/i1/vless | 0.153133 | 0.127116 | 4.801881 | NA | 5.082139 | 4.000000 | 3.000000 |
| source/f3/vless/G0/i0/trojan | 0.154387 | 0.100694 | 2.974039 | NA | 3.229128 | 4.000000 | 3.000000 |
| source/f3/vless/G0/i1/trojan | 0.142423 | 0.110202 | 2.980266 | NA | 3.232899 | 4.000000 | 3.000000 |
| source/f3/vless/G1/i0/trojan | 0.151830 | 0.105255 | 4.223613 | NA | 4.480706 | 4.000000 | 3.000000 |
| source/f3/vless/G1/i1/trojan | 0.143937 | 0.107779 | 2.292984 | NA | 2.544709 | 4.000000 | 3.000000 |
| source/f3/vless/G2/i0/trojan | 0.147763 | 0.107949 | 3.305047 | NA | 3.560768 | 4.000000 | 3.000000 |
| source/f3/vless/G2/i1/trojan | 0.147602 | 0.102396 | 3.410347 | NA | 3.660354 | 4.000000 | 3.000000 |
| source/f3/trojan/G0/i0/vmess | 0.144578 | 0.106345 | 2.334985 | NA | 2.585921 | 4.000000 | 3.000000 |
| source/f3/trojan/G0/i1/vmess | 0.145421 | 0.102350 | 4.617914 | NA | 4.865695 | 4.000000 | 3.000000 |
| source/f3/trojan/G1/i0/vmess | 0.148950 | 0.100762 | 2.970584 | NA | 3.220305 | 4.000000 | 3.000000 |
| source/f3/trojan/G1/i1/vmess | 0.150888 | 0.099587 | 2.127947 | NA | 2.378431 | 4.000000 | 3.000000 |
| source/f3/trojan/G2/i0/vmess | 0.142081 | 0.104590 | 3.029274 | NA | 3.275953 | 4.000000 | 3.000000 |
| source/f3/trojan/G2/i1/vmess | 0.143917 | 0.107762 | 3.673244 | NA | 3.924931 | 4.000000 | 3.000000 |
| source/f3/vmess/G0/i0/shadowsocks | 0.141556 | 0.101046 | 1.978494 | NA | 2.221106 | 4.000000 | 3.000000 |
| source/f3/vmess/G0/i1/shadowsocks | 0.142741 | 0.101841 | 2.981743 | NA | 3.226334 | 4.000000 | 3.000000 |
| source/f3/vmess/G1/i0/shadowsocks | 0.146074 | 0.100062 | 3.091938 | NA | 3.338082 | 4.000000 | 3.000000 |
| source/f3/vmess/G1/i1/shadowsocks | 0.154722 | 0.106317 | 4.106798 | NA | 4.367846 | 4.000000 | 3.000000 |
| source/f3/vmess/G2/i0/shadowsocks | 0.153635 | 0.111849 | 4.219614 | NA | 4.485107 | 4.000000 | 3.000000 |
| source/f3/vmess/G2/i1/shadowsocks | 0.148988 | 0.110200 | 2.769757 | NA | 3.028953 | 4.000000 | 3.000000 |
| source/f4/shadowsocks/G0/i0/vless | 0.146064 | 0.102087 | 4.263601 | NA | 4.511761 | 4.000000 | 3.000000 |
| source/f4/shadowsocks/G0/i1/vless | 0.144599 | 0.103572 | 3.720821 | NA | 3.969006 | 4.000000 | 3.000000 |
| source/f4/shadowsocks/G1/i0/vless | 0.143533 | 0.105784 | 4.305140 | NA | 4.554466 | 4.000000 | 3.000000 |
| source/f4/shadowsocks/G1/i1/vless | 0.145727 | 0.107692 | 2.697169 | NA | 2.950601 | 4.000000 | 3.000000 |
| source/f4/shadowsocks/G2/i0/vless | 0.147851 | 0.103159 | 3.838690 | NA | 4.089713 | 4.000000 | 3.000000 |
| source/f4/shadowsocks/G2/i1/vless | 0.253234 | 0.125189 | 3.904053 | NA | 4.282487 | 4.000000 | 3.000000 |
| source/f4/vless/G0/i0/trojan | 0.154489 | 0.105012 | 2.971212 | NA | 3.230722 | 4.000000 | 3.000000 |
| source/f4/vless/G0/i1/trojan | 0.145422 | 0.104406 | 2.427894 | NA | 2.677730 | 4.000000 | 3.000000 |
| source/f4/vless/G1/i0/trojan | 0.149037 | 0.102976 | 3.651919 | NA | 3.903940 | 4.000000 | 3.000000 |
| source/f4/vless/G1/i1/trojan | 0.141449 | 0.105236 | 2.086276 | NA | 2.332970 | 4.000000 | 3.000000 |
| source/f4/vless/G2/i0/trojan | 0.142935 | 0.102375 | 3.296187 | NA | 3.541506 | 4.000000 | 3.000000 |
| source/f4/vless/G2/i1/trojan | 0.143283 | 0.101867 | 1.994054 | NA | 2.239213 | 4.000000 | 3.000000 |
| source/f4/trojan/G0/i0/vmess | 0.152524 | 0.099402 | 2.657235 | NA | 2.909171 | 4.000000 | 3.000000 |
| source/f4/trojan/G0/i1/vmess | 0.141081 | 0.100457 | 3.958928 | NA | 4.200475 | 4.000000 | 3.000000 |
| source/f4/trojan/G1/i0/vmess | 0.162779 | 0.110198 | 2.905197 | NA | 3.178183 | 4.000000 | 3.000000 |
| source/f4/trojan/G1/i1/vmess | 0.145944 | 0.098896 | 2.071662 | NA | 2.316510 | 4.000000 | 3.000000 |
| source/f4/trojan/G2/i0/vmess | 0.148032 | 0.101151 | 3.694744 | NA | 3.943937 | 4.000000 | 3.000000 |
| source/f4/trojan/G2/i1/vmess | 0.149246 | 0.100341 | 2.835769 | NA | 3.085365 | 4.000000 | 3.000000 |
| source/f4/vmess/G0/i0/shadowsocks | 0.148754 | 0.100224 | 3.661852 | NA | 3.910837 | 4.000000 | 3.000000 |
| source/f4/vmess/G0/i1/shadowsocks | 0.143845 | 0.099994 | 3.363470 | NA | 3.607316 | 4.000000 | 3.000000 |
| source/f4/vmess/G1/i0/shadowsocks | 0.142907 | 0.104348 | 3.746026 | NA | 3.993291 | 4.000000 | 3.000000 |
| source/f4/vmess/G1/i1/shadowsocks | 0.153505 | 0.106165 | 2.727488 | NA | 2.987168 | 4.000000 | 3.000000 |
| source/f4/vmess/G2/i0/shadowsocks | 0.143979 | 0.111506 | 4.691447 | NA | 4.946946 | 4.000000 | 3.000000 |
| source/f4/vmess/G2/i1/shadowsocks | 0.150780 | 0.113412 | 3.518521 | NA | 3.782723 | 4.000000 | 3.000000 |

GPU利用率包含认证／IO时段；原风险、求解和前向均使用CUDA64，不能以全进程平均占用低推断模型在CPU训练，也不为提高占用改变模型或数值轨迹。

## 14. 最终判断及结论边界

- Full-C下P增广相对RR：家族区间整体为正。
- 相对StrongPost：家族区间整体为正。
- Full-C下P相对G：区间包含或接触零，尚未建立可靠正增量。
- 相同P混合下Full-C相对Thin-C：区间包含或接触零，尚未建立可靠正增量。
- P相对RR的增量是否随C风险政策增强：家族区间整体为正。

未可靠超过F-G时，精确目标C对应相对组级生成控制的新增贡献仍未建立。

若同时满足上述整体效力与C实践范围，可保留固定F-P作为后续实际H独立合同候选；这仍不是已完成H验证。

本轮将C风险政策与U增广材料分开。F-P相对F-RR回答匹配C背景中的P增量，相对S回答整体强post用途，相对F-G回答配对生成监督差异。F-P相对T-P及四项交互分别回答C政策的总作用与它是否特别改变P相对RR的增量；不能互相替代。

完整源内评价仍基于同批、反复研究的18个query内容，区间条件于固定模型；它不是实际H新结果、外部盲测、跨日期或未见代理配置验证，也不覆盖Hy2／AnyTLS。不根据结果继续增大网络、beta搜索、改变U原始资源或增删已登记比较。

## 15. 完整产物入口

- [MPB1预登记实施计划](F:/Program/VSCode/MyGit/ProxyAnalysis/plan/MPB1-full-C-mean-aligned-mixture-implementation-plan-20261029.md)
- [完整恢复合同](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/mean-aligned-mixture-mpb1/run-01/full/contract.json)
- [840端点全局模型封存](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/mean-aligned-mixture-mpb1/run-01/full/models-complete.json)
- [20160预测及标签后置屏障](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/mean-aligned-mixture-mpb1/run-01/full/predictions-complete.json)
- [派生统计及来源SHA](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/mean-aligned-mixture-mpb1/run-01/full/statistics/complete.json)
- [五项确认性比较](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/mean-aligned-mixture-mpb1/run-01/full/statistics/primary-family.json)
- [F-P错误修复与新增](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/mean-aligned-mixture-mpb1/run-01/full/statistics/error-flip-summary.csv)
- [C业务代价](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/mean-aligned-mixture-mpb1/run-01/full/statistics/C-cost.csv)

本报告只读取传入汇总与已封存派生JSON／CSV，未重新推理、评分、重采样或训练。

### 本报告消费的封存派生来源

| path | sha256 |
| --- | --- |
| outputs/mean-aligned-mixture-mpb1/run-01/full/statistics/deployment-metrics.csv | dce43e4b371adcd4cf444ae0652c0c2f0246c8b5133c37fabf7546bfae0601d9 |
| outputs/mean-aligned-mixture-mpb1/run-01/full/statistics/business-metrics.csv | 22e0671533c169dc6dd201deb6c913741bff745357e3cb687e37aaf4196328d9 |
| outputs/mean-aligned-mixture-mpb1/run-01/full/statistics/mask-metrics.csv | 75d8d3aa11a5603a55fdd4d7032cb9e458c33bdff785680b0ccf2f2e1881ba53 |
| outputs/mean-aligned-mixture-mpb1/run-01/full/statistics/confusion-matrices.csv | 86065e54e478a9a0077402f645e85e43adad37f3aa268dc98409a82da60ca2a6 |
| outputs/mean-aligned-mixture-mpb1/run-01/full/statistics/error-flip-summary.csv | 4a64f057bfab24a8e4abebf31896cd45b4255dad5ac8dc773ba404a28232d7eb |
| outputs/mean-aligned-mixture-mpb1/run-01/full/statistics/error-flip-deployment.csv | f29530d8080e4b96ff6475a62305b67b08b0c2bb607132914b853c353f6dc841 |
| outputs/mean-aligned-mixture-mpb1/run-01/full/statistics/confidence-and-branches-summary.csv | d1d414443f1c5391a5adac04c93bee80aaed46dca93c76ab2d64d2d4d18c4fcb |
| outputs/mean-aligned-mixture-mpb1/run-01/full/statistics/C-cost.csv | 3305b917530202cbd828cbb6f59af63712033eb51d37052bf9e624b67d39c7ed |
| outputs/mean-aligned-mixture-mpb1/run-01/full/statistics/global-event-counts.csv | 535f8311c18fb5365236cf65de228e19eeab6c3da6c24fc0be60c4bf6fdee263 |
