# MPB1-H1：固定Full-C与均值对齐混合材料的完整外层H实验报告

生成日期：2026-10-30。执行状态：**complete**。

**本报告区分上一轮源内证据与本轮实际H结果。**主候选固定F-P，F表示Full-C，不表示傅里叶模型；七臂均为167维、六类线性LR。

## 1. 研究问题与固定方法

检验已在源内冻结的Full-C＋半RR／半P训练风险，能否在60个正式外层角色上提高真实留出post业务分类，并保持C业务代价范围。生成器、M8、表示、历史尺度及CORAL保持不变，不搜索β、视图数、网络或正则。

本轮0.5/0.5是训练风险质量混合，保留96条RR-U及768条生成U行；不是逐父向量插值，也没有新增逐父桥接或LOCAL修正。

## 2. 晋级依据：上一轮MPB1源内结果

以下是已封存的120个源内任务结果，独立支持为18个query内容、288次不同访问，**不是本轮H结果**。源内F-P的F1_U为80.6743%、F1_C为85.8471%。

| 源内比较 | F1_U差值（pp） | 原五比较家族99%区间（pp） |
| --- | ---: | --- |
| F-P − F-RR | +2.8345 | [+0.9485,+4.7861] |
| F-P − S | +2.6328 | [+0.8016,+4.7570] |
| F-P − F-G | +1.0570 | [−0.1710,+2.4097] |
| F-P − T-P | +0.8309 | [−0.3176,+2.0881] |
| C政策×P增广交互 | +1.5198 | [+0.0451,+2.9808] |

源内支持进入外层，但没有可靠建立P优于Group。本轮没有Thin臂，不重做或迁移源内交互显著性。

## 3. 数据、标签和外层划分

| 项目 | 本轮定义 |
| --- | --- |
| 部署 | SS、VLESS、Trojan、VMess四个现有TCP部署 |
| 任务 | 5全局内容折×4目标部署×3 C/U mask＝60角色 |
| 每角色源训练 | 三源、24内容、288访问；每类48个源访问 |
| 每角色目标C | 四业务、16内容、64访问；每类16访问 |
| 目标U训练 | 两业务、8内容、32访问，两侧训练数值均不使用 |
| 每角色H | 6内容、24访问；H-U8、H-C16 |
| 每臂评价事件 | 1440角色访问事件，U480、C960 |
| 实际独立观测支持 | 30全局内容、480不同访问 |

| 类号 | 标签 |
| ---: | --- |
| 0 | bing.com::search_results_view |
| 1 | developer.mozilla.org::document_view |
| 2 | github.com::repository_view |
| 3 | wikipedia.org::article_view |
| 4 | youtube.com::search_results_view |
| 5 | youtube.com::video_playback |

G0的U={2,4}，G1的U={0,3}，G2的U={1,5}。每个全局内容及其全部部署、重复、两侧、capture和内部flow整体随折划分。同一访问跨三个mask重复出现，一次为U、两次为C；角色、生成视图和别名均不增加独立内容数量。

## 4. 七臂、历史t与模型配置

| 臂 | 风险行数 | 作用 | 正则 |
| --- | ---: | --- | --- |
| F-P | 1312 | Full-C448＋RR-U96／P-U768各半质量 | 固定t4、λ=.0025 |
| F-RR | 544 | 相同Full-C448＋RR-U96 | 固定t4、λ=.0025 |
| F-G | 1312 | 相同Full-C448＋RR-U96／Group-U768各半质量 | 固定t4、λ=.0025 |
| S-4 | 640 | 完整强post匹配控制 | 固定t4 |
| L-P-4 | 2944 | 完整small配对匹配控制 | 固定t4 |
| S-legacy | 640 | 原历史强post管线 | 原生逐角色t |
| L-P-legacy | 2944 | 原历史P-small管线 | 原生逐角色t |

t是正则政策参数，λ=.0005(1+t)，不是温度。历史60角色中56个t4、4个t1；后者λ=.001。S-4/L-P-4在56个原生t4角色精确别名旧参数，四个t1角色各补一个t4模型，原legacy参数及分数保留。

| 历史t1角色 |
| --- |
| main/f1/vless/G2/outer |
| main/f3/vless/G1/outer |
| main/f3/vless/G2/outer |
| main/f4/vless/G2/outer |

原S完整H参照约84.156323% F1_U，原L-P约85.8950%；这些历史值不是本轮重新标记的S-4/L-P-4成绩。

## 5. 训练材料、质量与坐标

认证旧MGD的RP/RG/RR：RP/G以业务类常量平移到RR中心，不改变M8中心化行和父内差；不使用PSD的LOCAL修正材料。Full-C直接取原S对应行，RR-U保留原CORAL＋Post_delta。

| 槽 | 行数 | 单行质量 | 总质量 |
| --- | ---: | --- | --- |
| 源C原post | 192 | 1/1152 | 1/6 |
| 源C CORAL | 192 | 1/1152 | 1/6 |
| 真实目标C | 64 | 1/192 | 1/3 |
| F-RR的RR-U | 96 | 1/288 | 1/3 |
| F-P/F-G的RR-U | 96 | 1/576 | 1/6 |
| F-P/F-G的M8-U | 768 | 1/4608 | 1/6 |

每臂总质量1、六类各1/6；Full-C每个C业务内部仍为.25原source＋.25 CORAL＋.5目标C。共同真实post支持为352访问；1312计算行、96个U生成父及768生成行分别记账，不当成新增独立采集。

L-P完整风险为2944行＝原source288＋原CORAL288＋全六类P-M8 2304＋目标C64。main和C质量保留，aux质量的.9留给CORAL、.1分给对应M8；对U而言生成占完整类别质量5%。不能用832行U-only材料代替。

表示固定Z167-POS＝H96＋T11＋Q60-POS。各角色沿用原352条真实训练post拟合的mu/scale；总体标准差、常数维处理和CORAL的n−1协方差＋单位阵政策不变。不按混合行重估尺度，不在H上重新标准化，不重新生成M8。

$$J(W,b)=\sum_i w_i CE(Wx_i+b,y_i)+0.0025\|W\|_F^2.$$

不再除行数、访问数或类别数；bias不正则。NR2采用最多1024次LBFGS＋32次Newton，max_iter4000、max_eval20000；原坐标最大梯度≤1e−5，独立目标及梯度重放各<1e−10。原生t1模型只读重放其.001目标。数值均为CUDA float64、标签long，沿用Pytorch312和最多四streams。

## 6. 执行步骤及完整性

1. P0认证60角色、MGD/GBD/PSD/CC1来源、native-t与共同坐标，冻结源码和权限。
2. P1仅用f0的12角色及4个t1角色完成工程验收；最多56个新拟合、32个legacy唯一模型和24个别名，共112逻辑端点，不读取H。
3. 完整预算确认后核验并复用先导；补44角色最多132个主模型，封存全部420逻辑端点。
4. 全部模型屏障后读取H-post，以冻结坐标统一推理；别名可共用物理前向，仍保留逐臂预测来源。
5. 全部10080逻辑预测封存后开放H标签，再进行六类混淆矩阵、概率评分及共享内容bootstrap。
6. 数值统计与独立CPU重放封存后生成本报告，先封存日志再发送完成通知。

### 本轮实际运行汇总

| field | value |
| --- | --- |
| status | complete |
| passed | 是 |
| error | NA |
| roles_completed | 60.000000 |
| models | 420.000000 |
| new_scientific_models | 188.000000 |
| historical_unique_parameters | 120.000000 |
| exact_aliases | 112.000000 |
| unique_parameter_models | 308.000000 |
| full_stage_actual_new_fits | 132.000000 |
| accepted_pilot_new_models | 56.000000 |
| predictions | 10080.000000 |
| activity_seconds | 1705.654275 |
| inherited_activity_seconds | 895.614727 |
| hard_seconds | 7200.000000 |
| gate_seconds | 5760.000000 |
| actual_H_post_reads | 60.000000 |
| actual_H_label_reads | 60.000000 |
| actual_H_pre_reads | 0.000000 |
| target_U_training_numeric_reads | 0.000000 |
| execution_source_manifest | outputs/mean-aligned-mixture-mpb1-h1/run-01/full/source-manifests/9dbf1eb694cac957fb8325379dc3364beed68d7d90918147bb0493a4cdfd8e72.json |
| execution_source_manifest_sha256 | 72bd0561c30ab8a58ca2175ba5d98bd385da75076122f58b6b52a8092ab75647 |
| old_results_and_stops_preserved | 是 |
| dependencies_changed | 否 |
| generator_changed | 否 |

### 数值验收

| field | value |
| --- | --- |
| passed | 是 |
| max_gradient | 0.000010 |
| objective_replay_error | 5.55112e-17 |
| gradient_replay_error | 3.12250e-17 |
| new_model_max_lbfgs | 84.000000 |
| new_model_max_evaluations | 92.000000 |
| new_model_max_newton | 0.000000 |

完整科学规模为180个新主模型＋8个匹配模型上限、120份历史唯一参数及112精确别名：420逻辑端点、最多308份不同参数、10080逻辑预测。本会话新拟合与已验收先导复用分别见上表，不能把逻辑端点数称为新训练次数。

## 7. 完整H结果

**以下才是本轮正式外层H的点估计。**部署×mask等权汇总，F1使用完整六类竞争；U并未变成独立二分类。

| 方法 | U F1（%） | C F1（%） | 全六类F1（%） | U准确率（%） | C准确率（%） | 全类准确率（%） | U CE | C CE | 全类CE | U Brier | C Brier | 全类Brier |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| F-P | 84.9771 | 87.9344 | 86.9487 | 81.6667 | 89.6875 | 87.0139 | 0.593883 | 0.323994 | 0.413957 | 0.274194 | 0.158852 | 0.197299 |
| F-RR | 83.9893 | 87.2619 | 86.1711 | 79.5833 | 89.6875 | 86.3194 | 0.659916 | 0.315528 | 0.430324 | 0.309035 | 0.154642 | 0.206106 |
| F-G | 84.5523 | 88.0897 | 86.9106 | 81.8750 | 89.4792 | 86.9444 | 0.519495 | 0.346557 | 0.404203 | 0.257324 | 0.168901 | 0.198375 |
| S-4 | 84.1563 | 87.5558 | 86.4226 | 79.3750 | 90.2083 | 86.5972 | 0.628471 | 0.312404 | 0.417760 | 0.307927 | 0.152431 | 0.204263 |
| L-P-4 | 85.8950 | 88.7361 | 87.7890 | 81.8750 | 90.8333 | 87.8472 | 0.556403 | 0.290111 | 0.378875 | 0.273571 | 0.141251 | 0.185357 |
| S-legacy | 84.1563 | 87.5558 | 86.4226 | 79.3750 | 90.2083 | 86.5972 | 0.633359 | 0.316365 | 0.422030 | 0.309596 | 0.152428 | 0.204817 |
| L-P-legacy | 85.8950 | 88.7361 | 87.7890 | 81.8750 | 90.8333 | 87.8472 | 0.557460 | 0.291448 | 0.380119 | 0.273992 | 0.140613 | 0.185072 |

### 7.1 六项主比较与家族区间

六项组成同一家族；Bonferroni双侧覆盖率99.1666667%，尾概率.0041666667。固定seed2026103001、10000次按业务分层的共享30内容簇bootstrap。同一内容在全部部署、重复、mask和方法使用共同抽样倍数；先合并五折得到部署×mask完整6×6矩阵，再平均对应U类，最后四部署×三mask等权。

| 比较 | 候选 | 参照 | 差值（pp） | 区间下界（pp） | 区间上界（pp） | 覆盖率 | 区间严格正 | 区间严格负 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| H1-F-P-vs-F-RR | F-P | F-RR | 0.9878 | -1.8331 | 3.9266 | 0.991667 | 否 | 否 |
| H2-F-P-vs-F-G | F-P | F-G | 0.4248 | -1.5061 | 2.3056 | 0.991667 | 否 | 否 |
| H3-F-P-vs-S-4 | F-P | S-4 | 0.8208 | -1.4289 | 3.1774 | 0.991667 | 否 | 否 |
| H4-F-P-vs-L-P-4 | F-P | L-P-4 | -0.9179 | -2.7769 | 0.9102 | 0.991667 | 否 | 否 |
| H5-F-P-vs-S-legacy | F-P | S-legacy | 0.8208 | -1.4289 | 3.1774 | 0.991667 | 否 | 否 |
| H6-F-P-vs-L-P-legacy | F-P | L-P-legacy | -0.9179 | -2.7769 | 0.9102 | 0.991667 | 否 | 否 |

区间条件于本轮已拟合模型，不包含模型重新拟合变异；历史H被反复研究的事实不因本轮重新封存而消失。

### 7.2 固定方法的结论

- 相对相同Full-C背景的RR：区间包含或接触零，尚未建立可靠增量。
- 相对Group监督生成控制：区间包含或接触零，尚未建立可靠增量。
- 相对同正则强post：区间包含或接触零，尚未建立可靠增量。
- 相对同正则P-small：区间包含或接触零，尚未建立可靠增量。
- 相对历史强post完整管线：区间包含或接触零，尚未建立可靠增量。
- 相对历史P-small完整管线：区间包含或接触零，尚未建立可靠增量。

C实践主筛查（相对S-legacy）：通过。

不能据此声称已可靠超过历史P-small；相对S或RR的正结果应独立保留。

精确实例监督相对Group的新增贡献尚未建立，不能由P恢复误差或某个部署点差替代这一对照。

本轮固定矩阵完成即结项，不依据H继续搜索β、视图数、正则或更容易的业务。

## 8. 部署、业务、mask与最差部署

### 8.1 四个实际目标部署

| 方法 | 目标部署 | U F1（%） | C F1（%） | 全六类F1（%） | U准确率（%） | U CE | U Brier |
| --- | --- | --- | --- | --- | --- | --- | --- |
| F-G | shadowsocks | 78.5722 | 84.5401 | 82.5508 | 73.3333 | 0.741330 | 0.394425 |
| F-G | trojan | 87.6895 | 91.2859 | 90.0871 | 86.6667 | 0.342404 | 0.181267 |
| F-G | vless | 85.8234 | 85.8470 | 85.8391 | 83.3333 | 0.532007 | 0.236638 |
| F-G | vmess | 86.1242 | 90.6860 | 89.1654 | 84.1667 | 0.462239 | 0.216968 |
| F-P | shadowsocks | 79.1208 | 84.5878 | 82.7655 | 74.1667 | 0.772115 | 0.406543 |
| F-P | trojan | 88.8116 | 91.0459 | 90.3011 | 86.6667 | 0.371603 | 0.174777 |
| F-P | vless | 84.2958 | 86.2942 | 85.6280 | 80.0000 | 0.649667 | 0.292012 |
| F-P | vmess | 87.6802 | 89.8099 | 89.1000 | 85.8333 | 0.582146 | 0.223446 |
| F-RR | shadowsocks | 75.9978 | 83.5193 | 81.0122 | 68.3333 | 0.908328 | 0.458680 |
| F-RR | trojan | 92.2150 | 90.9394 | 91.3646 | 90.0000 | 0.379271 | 0.173337 |
| F-RR | vless | 81.1109 | 84.8351 | 83.5937 | 75.8333 | 0.720879 | 0.336388 |
| F-RR | vmess | 86.6337 | 89.7539 | 88.7138 | 84.1667 | 0.631187 | 0.267736 |
| L-P-4 | shadowsocks | 81.1422 | 85.5728 | 84.0960 | 75.0000 | 0.721107 | 0.384127 |
| L-P-4 | trojan | 91.9165 | 91.4889 | 91.6314 | 90.8333 | 0.330483 | 0.143705 |
| L-P-4 | vless | 83.9153 | 86.7680 | 85.8171 | 79.1667 | 0.670218 | 0.309229 |
| L-P-4 | vmess | 86.6059 | 91.1145 | 89.6116 | 82.5000 | 0.503806 | 0.257221 |
| L-P-legacy | shadowsocks | 81.1422 | 85.5728 | 84.0960 | 75.0000 | 0.721107 | 0.384127 |
| L-P-legacy | trojan | 91.9165 | 91.4889 | 91.6314 | 90.8333 | 0.330483 | 0.143705 |
| L-P-legacy | vless | 83.9153 | 86.7680 | 85.8171 | 79.1667 | 0.674444 | 0.310916 |
| L-P-legacy | vmess | 86.6059 | 91.1145 | 89.6116 | 82.5000 | 0.503806 | 0.257221 |
| S-4 | shadowsocks | 74.7764 | 83.2171 | 80.4035 | 66.6667 | 0.945754 | 0.492166 |
| S-4 | trojan | 92.6873 | 91.5135 | 91.9048 | 90.8333 | 0.314413 | 0.151016 |
| S-4 | vless | 83.5817 | 85.7309 | 85.0145 | 79.1667 | 0.712714 | 0.318531 |
| S-4 | vmess | 85.5799 | 89.7616 | 88.3677 | 80.8333 | 0.541005 | 0.269994 |
| S-legacy | shadowsocks | 74.7764 | 83.2171 | 80.4035 | 66.6667 | 0.945754 | 0.492166 |
| S-legacy | trojan | 92.6873 | 91.5135 | 91.9048 | 90.8333 | 0.314413 | 0.151016 |
| S-legacy | vless | 83.5817 | 85.7309 | 85.0145 | 79.1667 | 0.732264 | 0.325207 |
| S-legacy | vmess | 85.5799 | 89.7616 | 88.3677 | 80.8333 | 0.541005 | 0.269994 |

### 8.2 最差部署（从已封存部署点表选出，不重评分）

| 方法 | 目标部署 | U F1（%） | C F1（%） | U CE | U Brier |
| --- | --- | --- | --- | --- | --- |
| F-P | shadowsocks | 79.1208 | 84.5878 | 0.772115 | 0.406543 |
| F-RR | shadowsocks | 75.9978 | 83.5193 | 0.908328 | 0.458680 |
| F-G | shadowsocks | 78.5722 | 84.5401 | 0.741330 | 0.394425 |
| S-4 | shadowsocks | 74.7764 | 83.2171 | 0.945754 | 0.492166 |
| L-P-4 | shadowsocks | 81.1422 | 85.5728 | 0.721107 | 0.384127 |
| S-legacy | shadowsocks | 74.7764 | 83.2171 | 0.945754 | 0.492166 |
| L-P-legacy | shadowsocks | 81.1422 | 85.5728 | 0.721107 | 0.384127 |

### 8.3 六业务

| 方法 | 范围 | 业务 | 类号 | F1（%） | 准确率（%） | CE | Brier | 正确 | 错误 | 角色访问事件 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| F-G | C | bing.com::search_results_view | 0 | 84.8790 | 81.8750 | 0.563944 | 0.266059 | 16.375000 | 3.625000 | 20 |
| F-G | U | bing.com::search_results_view | 0 | 85.6731 | 82.5000 | 0.700478 | 0.297395 | 16.500000 | 3.500000 | 20 |
| F-G | C | developer.mozilla.org::document_view | 1 | 80.7584 | 88.1250 | 0.368645 | 0.202011 | 17.625000 | 2.375000 | 20 |
| F-G | U | developer.mozilla.org::document_view | 1 | 76.1601 | 76.2500 | 0.514476 | 0.303814 | 15.250000 | 4.750000 | 20 |
| F-G | C | github.com::repository_view | 2 | 95.5605 | 95.0000 | 0.173729 | 0.081739 | 19 | 1 | 20 |
| F-G | U | github.com::repository_view | 2 | 92.2350 | 90.0000 | 0.253935 | 0.115420 | 18 | 2 | 20 |
| F-G | C | wikipedia.org::article_view | 3 | 83.7456 | 83.7500 | 0.500799 | 0.254863 | 16.750000 | 3.250000 | 20 |
| F-G | U | wikipedia.org::article_view | 3 | 76.1058 | 70.0000 | 0.860707 | 0.433663 | 14 | 6 | 20 |
| F-G | C | youtube.com::search_results_view | 4 | 90.5025 | 92.5000 | 0.238503 | 0.120807 | 18.500000 | 1.500000 | 20 |
| F-G | U | youtube.com::search_results_view | 4 | 90.4734 | 88.7500 | 0.326648 | 0.162919 | 17.750000 | 2.250000 | 20 |
| F-G | C | youtube.com::video_playback | 5 | 93.0924 | 95.6250 | 0.233724 | 0.087925 | 19.125000 | 0.875000 | 20 |
| F-G | U | youtube.com::video_playback | 5 | 86.6667 | 83.7500 | 0.460726 | 0.230735 | 16.750000 | 3.250000 | 20 |
| F-P | C | bing.com::search_results_view | 0 | 86.3972 | 85.0000 | 0.510402 | 0.237545 | 17 | 3 | 20 |
| F-P | U | bing.com::search_results_view | 0 | 89.9247 | 85.0000 | 0.650994 | 0.249065 | 17 | 3 | 20 |
| F-P | C | developer.mozilla.org::document_view | 1 | 80.9718 | 88.1250 | 0.345970 | 0.191278 | 17.625000 | 2.375000 | 20 |
| F-P | U | developer.mozilla.org::document_view | 1 | 75.1695 | 73.7500 | 0.796679 | 0.361689 | 14.750000 | 5.250000 | 20 |
| F-P | C | github.com::repository_view | 2 | 94.8360 | 93.1250 | 0.209360 | 0.097387 | 18.625000 | 1.375000 | 20 |
| F-P | U | github.com::repository_view | 2 | 91.5851 | 90.0000 | 0.310586 | 0.151180 | 18 | 2 | 20 |
| F-P | C | wikipedia.org::article_view | 3 | 83.4642 | 83.1250 | 0.442470 | 0.225884 | 16.625000 | 3.375000 | 20 |
| F-P | U | wikipedia.org::article_view | 3 | 79.3303 | 73.7500 | 0.885775 | 0.423878 | 14.750000 | 5.250000 | 20 |
| F-P | C | youtube.com::search_results_view | 4 | 89.3402 | 93.7500 | 0.258706 | 0.117923 | 18.750000 | 1.250000 | 20 |
| F-P | U | youtube.com::search_results_view | 4 | 89.0326 | 87.5000 | 0.364953 | 0.173025 | 17.500000 | 2.500000 | 20 |
| F-P | C | youtube.com::video_playback | 5 | 92.5972 | 95.0000 | 0.177055 | 0.083095 | 19 | 1 | 20 |
| F-P | U | youtube.com::video_playback | 5 | 84.8203 | 80.0000 | 0.554310 | 0.286330 | 16 | 4 | 20 |
| F-RR | C | bing.com::search_results_view | 0 | 84.5359 | 83.1250 | 0.529148 | 0.257713 | 16.625000 | 3.375000 | 20 |
| F-RR | U | bing.com::search_results_view | 0 | 85.9424 | 81.2500 | 0.785143 | 0.301786 | 16.250000 | 3.750000 | 20 |
| F-RR | C | developer.mozilla.org::document_view | 1 | 82.3550 | 89.3750 | 0.329211 | 0.175422 | 17.875000 | 2.125000 | 20 |
| F-RR | U | developer.mozilla.org::document_view | 1 | 72.1659 | 66.2500 | 0.942240 | 0.473852 | 13.250000 | 6.750000 | 20 |
| F-RR | C | github.com::repository_view | 2 | 95.2842 | 95.6250 | 0.187540 | 0.081243 | 19.125000 | 0.875000 | 20 |
| F-RR | U | github.com::repository_view | 2 | 92.2015 | 91.2500 | 0.269978 | 0.134226 | 18.250000 | 1.750000 | 20 |
| F-RR | C | wikipedia.org::article_view | 3 | 81.5654 | 83.7500 | 0.437603 | 0.215406 | 16.750000 | 3.250000 | 20 |
| F-RR | U | wikipedia.org::article_view | 3 | 80.0407 | 75.0000 | 0.887104 | 0.418834 | 15 | 5 | 20 |
| F-RR | C | youtube.com::search_results_view | 4 | 88.4148 | 92.5000 | 0.235785 | 0.109543 | 18.500000 | 1.500000 | 20 |
| F-RR | U | youtube.com::search_results_view | 4 | 90.5650 | 86.2500 | 0.441869 | 0.203901 | 17.250000 | 2.750000 | 20 |
| F-RR | C | youtube.com::video_playback | 5 | 91.4165 | 93.7500 | 0.173879 | 0.088522 | 18.750000 | 1.250000 | 20 |
| F-RR | U | youtube.com::video_playback | 5 | 83.0205 | 77.5000 | 0.633165 | 0.321612 | 15.500000 | 4.500000 | 20 |
| L-P-4 | C | bing.com::search_results_view | 0 | 87.1109 | 84.3750 | 0.479676 | 0.224878 | 16.875000 | 3.125000 | 20 |
| L-P-4 | U | bing.com::search_results_view | 0 | 86.6847 | 82.5000 | 0.745454 | 0.291364 | 16.500000 | 3.500000 | 20 |
| L-P-4 | C | developer.mozilla.org::document_view | 1 | 84.2514 | 92.5000 | 0.283990 | 0.150563 | 18.500000 | 1.500000 | 20 |
| L-P-4 | U | developer.mozilla.org::document_view | 1 | 76.1625 | 72.5000 | 0.648453 | 0.372206 | 14.500000 | 5.500000 | 20 |
| L-P-4 | C | github.com::repository_view | 2 | 94.6555 | 94.3750 | 0.179873 | 0.083507 | 18.875000 | 1.125000 | 20 |
| L-P-4 | U | github.com::repository_view | 2 | 91.9841 | 88.7500 | 0.296692 | 0.145891 | 17.750000 | 2.250000 | 20 |
| L-P-4 | C | wikipedia.org::article_view | 3 | 85.4147 | 87.5000 | 0.390097 | 0.187869 | 17.500000 | 2.500000 | 20 |
| L-P-4 | U | wikipedia.org::article_view | 3 | 84.7977 | 78.7500 | 0.762629 | 0.375679 | 15.750000 | 4.250000 | 20 |
| L-P-4 | C | youtube.com::search_results_view | 4 | 89.4141 | 92.5000 | 0.246380 | 0.111245 | 18.500000 | 1.500000 | 20 |
| L-P-4 | U | youtube.com::search_results_view | 4 | 88.5311 | 86.2500 | 0.447083 | 0.202839 | 17.250000 | 2.750000 | 20 |
| L-P-4 | C | youtube.com::video_playback | 5 | 91.5696 | 93.7500 | 0.160647 | 0.089442 | 18.750000 | 1.250000 | 20 |
| L-P-4 | U | youtube.com::video_playback | 5 | 87.2099 | 82.5000 | 0.438109 | 0.253445 | 16.500000 | 3.500000 | 20 |
| L-P-legacy | C | bing.com::search_results_view | 0 | 87.1109 | 84.3750 | 0.482093 | 0.223133 | 16.875000 | 3.125000 | 20 |
| L-P-legacy | U | bing.com::search_results_view | 0 | 86.6847 | 82.5000 | 0.746871 | 0.292215 | 16.500000 | 3.500000 | 20 |
| L-P-legacy | C | developer.mozilla.org::document_view | 1 | 84.2514 | 92.5000 | 0.283575 | 0.150320 | 18.500000 | 1.500000 | 20 |
| L-P-legacy | U | developer.mozilla.org::document_view | 1 | 76.1625 | 72.5000 | 0.650835 | 0.373103 | 14.500000 | 5.500000 | 20 |
| L-P-legacy | C | github.com::repository_view | 2 | 94.6555 | 94.3750 | 0.185815 | 0.083875 | 18.875000 | 1.125000 | 20 |
| L-P-legacy | U | github.com::repository_view | 2 | 91.9841 | 88.7500 | 0.296692 | 0.145891 | 17.750000 | 2.250000 | 20 |
| L-P-legacy | C | wikipedia.org::article_view | 3 | 85.4147 | 87.5000 | 0.392105 | 0.186169 | 17.500000 | 2.500000 | 20 |
| L-P-legacy | U | wikipedia.org::article_view | 3 | 84.7977 | 78.7500 | 0.768241 | 0.377124 | 15.750000 | 4.250000 | 20 |
| L-P-legacy | C | youtube.com::search_results_view | 4 | 89.4141 | 92.5000 | 0.244632 | 0.110747 | 18.500000 | 1.500000 | 20 |
| L-P-legacy | U | youtube.com::search_results_view | 4 | 88.5311 | 86.2500 | 0.447083 | 0.202839 | 17.250000 | 2.750000 | 20 |
| L-P-legacy | C | youtube.com::video_playback | 5 | 91.5696 | 93.7500 | 0.160468 | 0.089433 | 18.750000 | 1.250000 | 20 |
| L-P-legacy | U | youtube.com::video_playback | 5 | 87.2099 | 82.5000 | 0.435037 | 0.252781 | 16.500000 | 3.500000 | 20 |
| S-4 | C | bing.com::search_results_view | 0 | 84.8627 | 83.7500 | 0.527725 | 0.249498 | 16.750000 | 3.250000 | 20 |
| S-4 | U | bing.com::search_results_view | 0 | 85.3689 | 81.2500 | 0.775965 | 0.302810 | 16.250000 | 3.750000 | 20 |
| S-4 | C | developer.mozilla.org::document_view | 1 | 82.8750 | 91.2500 | 0.307228 | 0.165978 | 18.250000 | 1.750000 | 20 |
| S-4 | U | developer.mozilla.org::document_view | 1 | 72.2271 | 66.2500 | 0.777677 | 0.455686 | 13.250000 | 6.750000 | 20 |
| S-4 | C | github.com::repository_view | 2 | 94.9805 | 95.6250 | 0.196110 | 0.084477 | 19.125000 | 0.875000 | 20 |
| S-4 | U | github.com::repository_view | 2 | 92.7705 | 91.2500 | 0.319458 | 0.144604 | 18.250000 | 1.750000 | 20 |
| S-4 | C | wikipedia.org::article_view | 3 | 82.4869 | 84.3750 | 0.420851 | 0.206250 | 16.875000 | 3.125000 | 20 |
| S-4 | U | wikipedia.org::article_view | 3 | 82.1155 | 75.0000 | 0.867301 | 0.415960 | 15 | 5 | 20 |
| S-4 | C | youtube.com::search_results_view | 4 | 88.5791 | 93.1250 | 0.237806 | 0.112397 | 18.625000 | 1.375000 | 20 |
| S-4 | U | youtube.com::search_results_view | 4 | 89.4354 | 85.0000 | 0.432578 | 0.202326 | 17 | 3 | 20 |
| S-4 | C | youtube.com::video_playback | 5 | 91.5505 | 93.1250 | 0.184707 | 0.095988 | 18.625000 | 1.375000 | 20 |
| S-4 | U | youtube.com::video_playback | 5 | 83.0205 | 77.5000 | 0.597850 | 0.326176 | 15.500000 | 4.500000 | 20 |
| S-legacy | C | bing.com::search_results_view | 0 | 84.8627 | 83.7500 | 0.543452 | 0.250902 | 16.750000 | 3.250000 | 20 |
| S-legacy | U | bing.com::search_results_view | 0 | 85.3689 | 81.2500 | 0.783045 | 0.308348 | 16.250000 | 3.750000 | 20 |
| S-legacy | C | developer.mozilla.org::document_view | 1 | 82.8750 | 91.2500 | 0.306716 | 0.165730 | 18.250000 | 1.750000 | 20 |
| S-legacy | U | developer.mozilla.org::document_view | 1 | 72.2271 | 66.2500 | 0.791799 | 0.459412 | 13.250000 | 6.750000 | 20 |
| S-legacy | C | github.com::repository_view | 2 | 94.9805 | 95.6250 | 0.204671 | 0.084668 | 19.125000 | 0.875000 | 20 |
| S-legacy | U | github.com::repository_view | 2 | 92.7705 | 91.2500 | 0.319458 | 0.144604 | 18.250000 | 1.750000 | 20 |
| S-legacy | C | wikipedia.org::article_view | 3 | 82.4869 | 84.3750 | 0.422400 | 0.205247 | 16.875000 | 3.125000 | 20 |
| S-legacy | U | wikipedia.org::article_view | 3 | 82.1155 | 75.0000 | 0.877894 | 0.417138 | 15 | 5 | 20 |
| S-legacy | C | youtube.com::search_results_view | 4 | 88.5791 | 93.1250 | 0.236368 | 0.112040 | 18.625000 | 1.375000 | 20 |
| S-legacy | U | youtube.com::search_results_view | 4 | 89.4354 | 85.0000 | 0.432578 | 0.202326 | 17 | 3 | 20 |
| S-legacy | C | youtube.com::video_playback | 5 | 91.5505 | 93.1250 | 0.184582 | 0.095983 | 18.625000 | 1.375000 | 20 |
| S-legacy | U | youtube.com::video_playback | 5 | 83.0205 | 77.5000 | 0.595380 | 0.325746 | 15.500000 | 4.500000 | 20 |

### 8.4 三组C/U遮蔽

| 方法 | mask | U F1（%） | C F1（%） | U准确率（%） | U CE | U Brier |
| --- | --- | --- | --- | --- | --- | --- |
| F-G | G0 | 91.3542 | 88.0694 | 89.3750 | 0.290291 | 0.139170 |
| F-G | G1 | 80.8894 | 89.5042 | 76.2500 | 0.780593 | 0.365529 |
| F-G | G2 | 81.4134 | 86.6955 | 80.0000 | 0.487601 | 0.267274 |
| F-P | G0 | 90.3089 | 87.0533 | 88.7500 | 0.337769 | 0.162103 |
| F-P | G1 | 84.6275 | 89.8203 | 79.3750 | 0.768385 | 0.336471 |
| F-P | G2 | 79.9949 | 86.9297 | 76.8750 | 0.675495 | 0.324009 |
| F-RR | G0 | 91.3833 | 85.8781 | 88.7500 | 0.355923 | 0.169064 |
| F-RR | G1 | 82.9916 | 89.9770 | 78.1250 | 0.836123 | 0.360310 |
| F-RR | G2 | 77.5932 | 85.9307 | 71.8750 | 0.787703 | 0.397732 |
| L-P-4 | G0 | 90.2576 | 87.4026 | 87.5000 | 0.371887 | 0.174365 |
| L-P-4 | G1 | 85.7412 | 90.3046 | 80.6250 | 0.754041 | 0.333521 |
| L-P-4 | G2 | 81.6862 | 88.5010 | 77.5000 | 0.543281 | 0.312826 |
| L-P-legacy | G0 | 90.2576 | 87.4026 | 87.5000 | 0.371887 | 0.174365 |
| L-P-legacy | G1 | 85.7412 | 90.3046 | 80.6250 | 0.757556 | 0.334670 |
| L-P-legacy | G2 | 81.6862 | 88.5010 | 77.5000 | 0.542936 | 0.312942 |
| S-4 | G0 | 91.1030 | 86.0387 | 88.1250 | 0.376018 | 0.173465 |
| S-4 | G1 | 83.7422 | 89.8634 | 78.1250 | 0.821633 | 0.359385 |
| S-4 | G2 | 77.6238 | 86.7652 | 71.8750 | 0.687764 | 0.390931 |
| S-legacy | G0 | 91.1030 | 86.0387 | 88.1250 | 0.376018 | 0.173465 |
| S-legacy | G1 | 83.7422 | 89.8634 | 78.1250 | 0.830469 | 0.362743 |
| S-legacy | G2 | 77.6238 | 86.7652 | 71.8750 | 0.693590 | 0.392579 |

## 9. C业务实践代价

正式实践参照是S-legacy：总体C F1损失≤1个百分点，每部署≤2个百分点。S-4同步作同范围描述性筛查；其他参照的C变化保留，但不替换主判定。它是全60角色结果筛查，不是逐角色回退规则。

| 参照 | 范围 | 目标部署 | C F1变化（pp） | 允许损失（pp） | 通过 | 主要实践筛查 |
| --- | --- | --- | --- | --- | --- | --- |
| S-legacy | overall | all | 0.3787 | 1.0000 | 是 | 是 |
| S-legacy | deployment | shadowsocks | 1.3707 | 2.0000 | 是 | 是 |
| S-legacy | deployment | vless | 0.5633 | 2.0000 | 是 | 是 |
| S-legacy | deployment | trojan | -0.4676 | 2.0000 | 是 | 是 |
| S-legacy | deployment | vmess | 0.0483 | 2.0000 | 是 | 是 |
| S-4 | overall | all | 0.3787 | 1.0000 | 是 | 否 |
| S-4 | deployment | shadowsocks | 1.3707 | 2.0000 | 是 | 否 |
| S-4 | deployment | vless | 0.5633 | 2.0000 | 是 | 否 |
| S-4 | deployment | trojan | -0.4676 | 2.0000 | 是 | 否 |
| S-4 | deployment | vmess | 0.0483 | 2.0000 | 是 | 否 |
| F-RR | overall | all | 0.6725 | 1.0000 | 是 | 否 |
| F-RR | deployment | shadowsocks | 1.0685 | 2.0000 | 是 | 否 |
| F-RR | deployment | vless | 1.4590 | 2.0000 | 是 | 否 |
| F-RR | deployment | trojan | 0.1064 | 2.0000 | 是 | 否 |
| F-RR | deployment | vmess | 0.0561 | 2.0000 | 是 | 否 |
| L-P-legacy | overall | all | -0.8016 | 1.0000 | 是 | 否 |
| L-P-legacy | deployment | shadowsocks | -0.9850 | 2.0000 | 是 | 否 |
| L-P-legacy | deployment | vless | -0.4738 | 2.0000 | 是 | 否 |
| L-P-legacy | deployment | trojan | -0.4431 | 2.0000 | 是 | 否 |
| L-P-legacy | deployment | vmess | -1.3045 | 2.0000 | 是 | 否 |
| L-P-4 | overall | all | -0.8016 | 1.0000 | 是 | 否 |
| L-P-4 | deployment | shadowsocks | -0.9850 | 2.0000 | 是 | 否 |
| L-P-4 | deployment | vless | -0.4738 | 2.0000 | 是 | 否 |
| L-P-4 | deployment | trojan | -0.4431 | 2.0000 | 是 | 否 |
| L-P-4 | deployment | vmess | -1.3045 | 2.0000 | 是 | 否 |

正式S-legacy实践门：**是**；S-4描述性实践门：**是**。

## 10. 完整六类混淆矩阵

下列矩阵仅对已封存CM整数计数按方法合并，行是真实业务、列是预测业务；每臂含1440角色事件。各部署×mask的全部原始计数见[完整混淆矩阵长表](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/mean-aligned-mixture-mpb1-h1/run-01/full/statistics/confusion-matrices.csv)。

### F-P

| 真实／预测 | Bing搜索 | MDN文档 | GitHub仓库 | Wikipedia文章 | YouTube搜索 | YouTube播放 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Bing搜索 | 204 | 25 | 4 | 2 | 4 | 1 |
| MDN文档 | 8 | 200 | 1 | 29 | 2 | 0 |
| GitHub仓库 | 3 | 4 | 221 | 0 | 5 | 7 |
| Wikipedia文章 | 5 | 36 | 0 | 192 | 6 | 1 |
| YouTube搜索 | 3 | 0 | 1 | 3 | 220 | 13 |
| YouTube播放 | 3 | 0 | 4 | 0 | 17 | 216 |

合并角色事件数：1440；同一真实访问在三个mask重复出现，矩阵不是1440份独立样本。

### F-RR

| 真实／预测 | Bing搜索 | MDN文档 | GitHub仓库 | Wikipedia文章 | YouTube搜索 | YouTube播放 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Bing搜索 | 198 | 26 | 7 | 4 | 3 | 2 |
| MDN文档 | 9 | 196 | 0 | 32 | 3 | 0 |
| GitHub仓库 | 4 | 0 | 226 | 0 | 3 | 7 |
| Wikipedia文章 | 7 | 32 | 0 | 194 | 5 | 2 |
| YouTube搜索 | 3 | 0 | 1 | 7 | 217 | 12 |
| YouTube播放 | 5 | 0 | 5 | 1 | 17 | 212 |

合并角色事件数：1440；同一真实访问在三个mask重复出现，矩阵不是1440份独立样本。

### F-G

| 真实／预测 | Bing搜索 | MDN文档 | GitHub仓库 | Wikipedia文章 | YouTube搜索 | YouTube播放 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Bing搜索 | 197 | 29 | 6 | 3 | 4 | 1 |
| MDN文档 | 7 | 202 | 0 | 29 | 2 | 0 |
| GitHub仓库 | 3 | 2 | 224 | 0 | 5 | 6 |
| Wikipedia文章 | 9 | 37 | 0 | 190 | 2 | 2 |
| YouTube搜索 | 3 | 0 | 1 | 4 | 219 | 13 |
| YouTube播放 | 4 | 0 | 3 | 0 | 13 | 220 |

合并角色事件数：1440；同一真实访问在三个mask重复出现，矩阵不是1440份独立样本。

### S-4

| 真实／预测 | Bing搜索 | MDN文档 | GitHub仓库 | Wikipedia文章 | YouTube搜索 | YouTube播放 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Bing搜索 | 199 | 27 | 7 | 2 | 3 | 2 |
| MDN文档 | 8 | 199 | 0 | 28 | 5 | 0 |
| GitHub仓库 | 4 | 0 | 226 | 0 | 3 | 7 |
| Wikipedia文章 | 6 | 32 | 0 | 195 | 5 | 2 |
| YouTube搜索 | 5 | 0 | 1 | 7 | 217 | 10 |
| YouTube播放 | 6 | 0 | 5 | 1 | 17 | 211 |

合并角色事件数：1440；同一真实访问在三个mask重复出现，矩阵不是1440份独立样本。

### L-P-4

| 真实／预测 | Bing搜索 | MDN文档 | GitHub仓库 | Wikipedia文章 | YouTube搜索 | YouTube播放 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Bing搜索 | 201 | 26 | 4 | 3 | 4 | 2 |
| MDN文档 | 5 | 206 | 2 | 25 | 2 | 0 |
| GitHub仓库 | 4 | 2 | 222 | 1 | 5 | 6 |
| Wikipedia文章 | 2 | 29 | 0 | 203 | 6 | 0 |
| YouTube搜索 | 4 | 0 | 1 | 4 | 217 | 14 |
| YouTube播放 | 6 | 0 | 4 | 0 | 14 | 216 |

合并角色事件数：1440；同一真实访问在三个mask重复出现，矩阵不是1440份独立样本。

### S-legacy

| 真实／预测 | Bing搜索 | MDN文档 | GitHub仓库 | Wikipedia文章 | YouTube搜索 | YouTube播放 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Bing搜索 | 199 | 27 | 7 | 2 | 3 | 2 |
| MDN文档 | 8 | 199 | 0 | 28 | 5 | 0 |
| GitHub仓库 | 4 | 0 | 226 | 0 | 3 | 7 |
| Wikipedia文章 | 6 | 32 | 0 | 195 | 5 | 2 |
| YouTube搜索 | 5 | 0 | 1 | 7 | 217 | 10 |
| YouTube播放 | 6 | 0 | 5 | 1 | 17 | 211 |

合并角色事件数：1440；同一真实访问在三个mask重复出现，矩阵不是1440份独立样本。

### L-P-legacy

| 真实／预测 | Bing搜索 | MDN文档 | GitHub仓库 | Wikipedia文章 | YouTube搜索 | YouTube播放 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Bing搜索 | 201 | 26 | 4 | 3 | 4 | 2 |
| MDN文档 | 5 | 206 | 2 | 25 | 2 | 0 |
| GitHub仓库 | 4 | 2 | 222 | 1 | 5 | 6 |
| Wikipedia文章 | 2 | 29 | 0 | 203 | 6 | 0 |
| YouTube搜索 | 4 | 0 | 1 | 4 | 217 | 14 |
| YouTube播放 | 6 | 0 | 4 | 0 | 14 | 216 |

合并角色事件数：1440；同一真实访问在三个mask重复出现，矩阵不是1440份独立样本。


## 11. 修复、新增错误与概率代价

| comparison | 候选 | 参照 | 属于U | 修复错误 | 新增错误 | 预测改变 | wrong_to_wrong_changed | new_U_to_C | repaired_U_to_C | new_C_to_U | repaired_C_to_U |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| F-P-vs-F-G | F-P | F-G | 否 | 20 | 1.80000e+01 | 41 | 3.000000 | 0.000000 | 0.000000 | 11.000000 | 14.000000 |
| F-P-vs-F-G | F-P | F-G | 是 | 15 | 1.60000e+01 | 35 | 4.000000 | 16.000000 | 13.000000 | 0.000000 | 0.000000 |
| F-P-vs-F-RR | F-P | F-RR | 否 | 18 | 1.80000e+01 | 41 | 5.000000 | 0.000000 | 0.000000 | 15.000000 | 9.000000 |
| F-P-vs-F-RR | F-P | F-RR | 是 | 19 | 9.00000e+00 | 29 | 1.000000 | 8.000000 | 16.000000 | 0.000000 | 0.000000 |
| F-P-vs-L-P-4 | F-P | L-P-4 | 否 | 11 | 2.20000e+01 | 39 | 6.000000 | 0.000000 | 0.000000 | 14.000000 | 6.000000 |
| F-P-vs-L-P-4 | F-P | L-P-4 | 是 | 14 | 1.50000e+01 | 32 | 3.000000 | 15.000000 | 13.000000 | 0.000000 | 0.000000 |
| F-P-vs-L-P-legacy | F-P | L-P-legacy | 否 | 11 | 2.20000e+01 | 39 | 6.000000 | 0.000000 | 0.000000 | 14.000000 | 6.000000 |
| F-P-vs-L-P-legacy | F-P | L-P-legacy | 是 | 14 | 1.50000e+01 | 32 | 3.000000 | 15.000000 | 13.000000 | 0.000000 | 0.000000 |
| F-P-vs-S-4 | F-P | S-4 | 否 | 15 | 2.00000e+01 | 41 | 6.000000 | 0.000000 | 0.000000 | 16.000000 | 7.000000 |
| F-P-vs-S-4 | F-P | S-4 | 是 | 26 | 1.50000e+01 | 42 | 1.000000 | 14.000000 | 25.000000 | 0.000000 | 0.000000 |
| F-P-vs-S-legacy | F-P | S-legacy | 否 | 15 | 2.00000e+01 | 41 | 6.000000 | 0.000000 | 0.000000 | 16.000000 | 7.000000 |
| F-P-vs-S-legacy | F-P | S-legacy | 是 | 26 | 1.50000e+01 | 42 | 1.000000 | 14.000000 | 25.000000 | 0.000000 | 0.000000 |

### 11.1 部署内错误翻转

| comparison | 候选 | 参照 | 目标部署 | 属于U | 修复错误 | 新增错误 | new_U_to_C | new_C_to_U |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| F-P-vs-F-G | F-P | F-G | shadowsocks | 否 | 4 | 4.00000e+00 | 0.000000 | 3.000000 |
| F-P-vs-F-G | F-P | F-G | shadowsocks | 是 | 7 | 6.00000e+00 | 6.000000 | 0.000000 |
| F-P-vs-F-G | F-P | F-G | trojan | 否 | 4 | 3.00000e+00 | 0.000000 | 2.000000 |
| F-P-vs-F-G | F-P | F-G | trojan | 是 | 3 | 3.00000e+00 | 3.000000 | 0.000000 |
| F-P-vs-F-G | F-P | F-G | vless | 否 | 8 | 5.00000e+00 | 0.000000 | 3.000000 |
| F-P-vs-F-G | F-P | F-G | vless | 是 | 0 | 4.00000e+00 | 4.000000 | 0.000000 |
| F-P-vs-F-G | F-P | F-G | vmess | 否 | 4 | 6.00000e+00 | 0.000000 | 3.000000 |
| F-P-vs-F-G | F-P | F-G | vmess | 是 | 5 | 3.00000e+00 | 3.000000 | 0.000000 |
| F-P-vs-F-RR | F-P | F-RR | shadowsocks | 否 | 4 | 5.00000e+00 | 0.000000 | 5.000000 |
| F-P-vs-F-RR | F-P | F-RR | shadowsocks | 是 | 9 | 2.00000e+00 | 2.000000 | 0.000000 |
| F-P-vs-F-RR | F-P | F-RR | trojan | 否 | 4 | 4.00000e+00 | 0.000000 | 4.000000 |
| F-P-vs-F-RR | F-P | F-RR | trojan | 是 | 0 | 4.00000e+00 | 3.000000 | 0.000000 |
| F-P-vs-F-RR | F-P | F-RR | vless | 否 | 5 | 3.00000e+00 | 0.000000 | 2.000000 |
| F-P-vs-F-RR | F-P | F-RR | vless | 是 | 6 | 1.00000e+00 | 1.000000 | 0.000000 |
| F-P-vs-F-RR | F-P | F-RR | vmess | 否 | 5 | 6.00000e+00 | 0.000000 | 4.000000 |
| F-P-vs-F-RR | F-P | F-RR | vmess | 是 | 4 | 2.00000e+00 | 2.000000 | 0.000000 |
| F-P-vs-L-P-4 | F-P | L-P-4 | shadowsocks | 否 | 2 | 5.00000e+00 | 0.000000 | 3.000000 |
| F-P-vs-L-P-4 | F-P | L-P-4 | shadowsocks | 是 | 6 | 7.00000e+00 | 7.000000 | 0.000000 |
| F-P-vs-L-P-4 | F-P | L-P-4 | trojan | 否 | 3 | 3.00000e+00 | 0.000000 | 2.000000 |
| F-P-vs-L-P-4 | F-P | L-P-4 | trojan | 是 | 0 | 5.00000e+00 | 5.000000 | 0.000000 |
| F-P-vs-L-P-4 | F-P | L-P-4 | vless | 否 | 4 | 6.00000e+00 | 0.000000 | 4.000000 |
| F-P-vs-L-P-4 | F-P | L-P-4 | vless | 是 | 4 | 3.00000e+00 | 3.000000 | 0.000000 |
| F-P-vs-L-P-4 | F-P | L-P-4 | vmess | 否 | 2 | 8.00000e+00 | 0.000000 | 5.000000 |
| F-P-vs-L-P-4 | F-P | L-P-4 | vmess | 是 | 4 | 0.00000e+00 | 0.000000 | 0.000000 |
| F-P-vs-L-P-legacy | F-P | L-P-legacy | shadowsocks | 否 | 2 | 5.00000e+00 | 0.000000 | 3.000000 |
| F-P-vs-L-P-legacy | F-P | L-P-legacy | shadowsocks | 是 | 6 | 7.00000e+00 | 7.000000 | 0.000000 |
| F-P-vs-L-P-legacy | F-P | L-P-legacy | trojan | 否 | 3 | 3.00000e+00 | 0.000000 | 2.000000 |
| F-P-vs-L-P-legacy | F-P | L-P-legacy | trojan | 是 | 0 | 5.00000e+00 | 5.000000 | 0.000000 |
| F-P-vs-L-P-legacy | F-P | L-P-legacy | vless | 否 | 4 | 6.00000e+00 | 0.000000 | 4.000000 |
| F-P-vs-L-P-legacy | F-P | L-P-legacy | vless | 是 | 4 | 3.00000e+00 | 3.000000 | 0.000000 |
| F-P-vs-L-P-legacy | F-P | L-P-legacy | vmess | 否 | 2 | 8.00000e+00 | 0.000000 | 5.000000 |
| F-P-vs-L-P-legacy | F-P | L-P-legacy | vmess | 是 | 4 | 0.00000e+00 | 0.000000 | 0.000000 |
| F-P-vs-S-4 | F-P | S-4 | shadowsocks | 否 | 3 | 4.00000e+00 | 0.000000 | 4.000000 |
| F-P-vs-S-4 | F-P | S-4 | shadowsocks | 是 | 14 | 5.00000e+00 | 5.000000 | 0.000000 |
| F-P-vs-S-4 | F-P | S-4 | trojan | 否 | 4 | 5.00000e+00 | 0.000000 | 4.000000 |
| F-P-vs-S-4 | F-P | S-4 | trojan | 是 | 1 | 6.00000e+00 | 5.000000 | 0.000000 |
| F-P-vs-S-4 | F-P | S-4 | vless | 否 | 4 | 3.00000e+00 | 0.000000 | 2.000000 |
| F-P-vs-S-4 | F-P | S-4 | vless | 是 | 4 | 3.00000e+00 | 3.000000 | 0.000000 |
| F-P-vs-S-4 | F-P | S-4 | vmess | 否 | 4 | 8.00000e+00 | 0.000000 | 6.000000 |
| F-P-vs-S-4 | F-P | S-4 | vmess | 是 | 7 | 1.00000e+00 | 1.000000 | 0.000000 |
| F-P-vs-S-legacy | F-P | S-legacy | shadowsocks | 否 | 3 | 4.00000e+00 | 0.000000 | 4.000000 |
| F-P-vs-S-legacy | F-P | S-legacy | shadowsocks | 是 | 14 | 5.00000e+00 | 5.000000 | 0.000000 |
| F-P-vs-S-legacy | F-P | S-legacy | trojan | 否 | 4 | 5.00000e+00 | 0.000000 | 4.000000 |
| F-P-vs-S-legacy | F-P | S-legacy | trojan | 是 | 1 | 6.00000e+00 | 5.000000 | 0.000000 |
| F-P-vs-S-legacy | F-P | S-legacy | vless | 否 | 4 | 3.00000e+00 | 0.000000 | 2.000000 |
| F-P-vs-S-legacy | F-P | S-legacy | vless | 是 | 4 | 3.00000e+00 | 3.000000 | 0.000000 |
| F-P-vs-S-legacy | F-P | S-legacy | vmess | 否 | 4 | 8.00000e+00 | 0.000000 | 6.000000 |
| F-P-vs-S-legacy | F-P | S-legacy | vmess | 是 | 7 | 1.00000e+00 | 1.000000 | 0.000000 |

### 11.2 业务内错误翻转

| comparison | 候选 | 参照 | 业务 | 属于U | 修复错误 | 新增错误 | 预测改变 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| F-P-vs-F-G | F-P | F-G | bing.com::search_results_view | 否 | 6 | 1.00000e+00 | 7 |
| F-P-vs-F-G | F-P | F-G | bing.com::search_results_view | 是 | 4 | 2.00000e+00 | 6 |
| F-P-vs-F-G | F-P | F-G | developer.mozilla.org::document_view | 否 | 3 | 3.00000e+00 | 6 |
| F-P-vs-F-G | F-P | F-G | developer.mozilla.org::document_view | 是 | 3 | 5.00000e+00 | 8 |
| F-P-vs-F-G | F-P | F-G | github.com::repository_view | 否 | 2 | 5.00000e+00 | 7 |
| F-P-vs-F-G | F-P | F-G | github.com::repository_view | 是 | 2 | 2.00000e+00 | 4 |
| F-P-vs-F-G | F-P | F-G | wikipedia.org::article_view | 否 | 4 | 5.00000e+00 | 12 |
| F-P-vs-F-G | F-P | F-G | wikipedia.org::article_view | 是 | 4 | 1.00000e+00 | 8 |
| F-P-vs-F-G | F-P | F-G | youtube.com::search_results_view | 否 | 4 | 2.00000e+00 | 6 |
| F-P-vs-F-G | F-P | F-G | youtube.com::search_results_view | 是 | 1 | 2.00000e+00 | 4 |
| F-P-vs-F-G | F-P | F-G | youtube.com::video_playback | 否 | 1 | 2.00000e+00 | 3 |
| F-P-vs-F-G | F-P | F-G | youtube.com::video_playback | 是 | 1 | 4.00000e+00 | 5 |
| F-P-vs-F-RR | F-P | F-RR | bing.com::search_results_view | 否 | 3 | 0.00000e+00 | 5 |
| F-P-vs-F-RR | F-P | F-RR | bing.com::search_results_view | 是 | 4 | 1.00000e+00 | 5 |
| F-P-vs-F-RR | F-P | F-RR | developer.mozilla.org::document_view | 否 | 3 | 5.00000e+00 | 8 |
| F-P-vs-F-RR | F-P | F-RR | developer.mozilla.org::document_view | 是 | 7 | 1.00000e+00 | 8 |
| F-P-vs-F-RR | F-P | F-RR | github.com::repository_view | 否 | 1 | 5.00000e+00 | 6 |
| F-P-vs-F-RR | F-P | F-RR | github.com::repository_view | 是 | 0 | 1.00000e+00 | 2 |
| F-P-vs-F-RR | F-P | F-RR | wikipedia.org::article_view | 否 | 4 | 5.00000e+00 | 9 |
| F-P-vs-F-RR | F-P | F-RR | wikipedia.org::article_view | 是 | 4 | 5.00000e+00 | 9 |
| F-P-vs-F-RR | F-P | F-RR | youtube.com::search_results_view | 否 | 4 | 2.00000e+00 | 8 |
| F-P-vs-F-RR | F-P | F-RR | youtube.com::search_results_view | 是 | 2 | 1.00000e+00 | 3 |
| F-P-vs-F-RR | F-P | F-RR | youtube.com::video_playback | 否 | 3 | 1.00000e+00 | 5 |
| F-P-vs-F-RR | F-P | F-RR | youtube.com::video_playback | 是 | 2 | 0.00000e+00 | 2 |
| F-P-vs-L-P-4 | F-P | L-P-4 | bing.com::search_results_view | 否 | 3 | 2.00000e+00 | 6 |
| F-P-vs-L-P-4 | F-P | L-P-4 | bing.com::search_results_view | 是 | 3 | 1.00000e+00 | 4 |
| F-P-vs-L-P-4 | F-P | L-P-4 | developer.mozilla.org::document_view | 否 | 0 | 7.00000e+00 | 7 |
| F-P-vs-L-P-4 | F-P | L-P-4 | developer.mozilla.org::document_view | 是 | 3 | 2.00000e+00 | 6 |
| F-P-vs-L-P-4 | F-P | L-P-4 | github.com::repository_view | 否 | 1 | 3.00000e+00 | 4 |
| F-P-vs-L-P-4 | F-P | L-P-4 | github.com::repository_view | 是 | 2 | 1.00000e+00 | 3 |
| F-P-vs-L-P-4 | F-P | L-P-4 | wikipedia.org::article_view | 否 | 0 | 7.00000e+00 | 9 |
| F-P-vs-L-P-4 | F-P | L-P-4 | wikipedia.org::article_view | 是 | 3 | 7.00000e+00 | 11 |
| F-P-vs-L-P-4 | F-P | L-P-4 | youtube.com::search_results_view | 否 | 4 | 2.00000e+00 | 8 |
| F-P-vs-L-P-4 | F-P | L-P-4 | youtube.com::search_results_view | 是 | 3 | 2.00000e+00 | 6 |
| F-P-vs-L-P-4 | F-P | L-P-4 | youtube.com::video_playback | 否 | 3 | 1.00000e+00 | 5 |
| F-P-vs-L-P-4 | F-P | L-P-4 | youtube.com::video_playback | 是 | 0 | 2.00000e+00 | 2 |
| F-P-vs-L-P-legacy | F-P | L-P-legacy | bing.com::search_results_view | 否 | 3 | 2.00000e+00 | 6 |
| F-P-vs-L-P-legacy | F-P | L-P-legacy | bing.com::search_results_view | 是 | 3 | 1.00000e+00 | 4 |
| F-P-vs-L-P-legacy | F-P | L-P-legacy | developer.mozilla.org::document_view | 否 | 0 | 7.00000e+00 | 7 |
| F-P-vs-L-P-legacy | F-P | L-P-legacy | developer.mozilla.org::document_view | 是 | 3 | 2.00000e+00 | 6 |
| F-P-vs-L-P-legacy | F-P | L-P-legacy | github.com::repository_view | 否 | 1 | 3.00000e+00 | 4 |
| F-P-vs-L-P-legacy | F-P | L-P-legacy | github.com::repository_view | 是 | 2 | 1.00000e+00 | 3 |
| F-P-vs-L-P-legacy | F-P | L-P-legacy | wikipedia.org::article_view | 否 | 0 | 7.00000e+00 | 9 |
| F-P-vs-L-P-legacy | F-P | L-P-legacy | wikipedia.org::article_view | 是 | 3 | 7.00000e+00 | 11 |
| F-P-vs-L-P-legacy | F-P | L-P-legacy | youtube.com::search_results_view | 否 | 4 | 2.00000e+00 | 8 |
| F-P-vs-L-P-legacy | F-P | L-P-legacy | youtube.com::search_results_view | 是 | 3 | 2.00000e+00 | 6 |
| F-P-vs-L-P-legacy | F-P | L-P-legacy | youtube.com::video_playback | 否 | 3 | 1.00000e+00 | 5 |
| F-P-vs-L-P-legacy | F-P | L-P-legacy | youtube.com::video_playback | 是 | 0 | 2.00000e+00 | 2 |
| F-P-vs-S-4 | F-P | S-4 | bing.com::search_results_view | 否 | 2 | 0.00000e+00 | 4 |
| F-P-vs-S-4 | F-P | S-4 | bing.com::search_results_view | 是 | 4 | 1.00000e+00 | 5 |
| F-P-vs-S-4 | F-P | S-4 | developer.mozilla.org::document_view | 否 | 1 | 6.00000e+00 | 8 |
| F-P-vs-S-4 | F-P | S-4 | developer.mozilla.org::document_view | 是 | 8 | 2.00000e+00 | 10 |
| F-P-vs-S-4 | F-P | S-4 | github.com::repository_view | 否 | 1 | 5.00000e+00 | 6 |
| F-P-vs-S-4 | F-P | S-4 | github.com::repository_view | 是 | 1 | 2.00000e+00 | 4 |
| F-P-vs-S-4 | F-P | S-4 | wikipedia.org::article_view | 否 | 3 | 5.00000e+00 | 8 |
| F-P-vs-S-4 | F-P | S-4 | wikipedia.org::article_view | 是 | 4 | 5.00000e+00 | 9 |
| F-P-vs-S-4 | F-P | S-4 | youtube.com::search_results_view | 否 | 4 | 3.00000e+00 | 9 |
| F-P-vs-S-4 | F-P | S-4 | youtube.com::search_results_view | 是 | 5 | 3.00000e+00 | 8 |
| F-P-vs-S-4 | F-P | S-4 | youtube.com::video_playback | 否 | 4 | 1.00000e+00 | 6 |
| F-P-vs-S-4 | F-P | S-4 | youtube.com::video_playback | 是 | 4 | 2.00000e+00 | 6 |
| F-P-vs-S-legacy | F-P | S-legacy | bing.com::search_results_view | 否 | 2 | 0.00000e+00 | 4 |
| F-P-vs-S-legacy | F-P | S-legacy | bing.com::search_results_view | 是 | 4 | 1.00000e+00 | 5 |
| F-P-vs-S-legacy | F-P | S-legacy | developer.mozilla.org::document_view | 否 | 1 | 6.00000e+00 | 8 |
| F-P-vs-S-legacy | F-P | S-legacy | developer.mozilla.org::document_view | 是 | 8 | 2.00000e+00 | 10 |
| F-P-vs-S-legacy | F-P | S-legacy | github.com::repository_view | 否 | 1 | 5.00000e+00 | 6 |
| F-P-vs-S-legacy | F-P | S-legacy | github.com::repository_view | 是 | 1 | 2.00000e+00 | 4 |
| F-P-vs-S-legacy | F-P | S-legacy | wikipedia.org::article_view | 否 | 3 | 5.00000e+00 | 8 |
| F-P-vs-S-legacy | F-P | S-legacy | wikipedia.org::article_view | 是 | 4 | 5.00000e+00 | 9 |
| F-P-vs-S-legacy | F-P | S-legacy | youtube.com::search_results_view | 否 | 4 | 3.00000e+00 | 9 |
| F-P-vs-S-legacy | F-P | S-legacy | youtube.com::search_results_view | 是 | 5 | 3.00000e+00 | 8 |
| F-P-vs-S-legacy | F-P | S-legacy | youtube.com::video_playback | 否 | 4 | 1.00000e+00 | 6 |
| F-P-vs-S-legacy | F-P | S-legacy | youtube.com::video_playback | 是 | 4 | 2.00000e+00 | 6 |

### 11.3 正确／错误预测的置信度、真类概率和margin

| 方法 | 范围 | 预测状态 | 角色访问事件 | 最大预测概率 | 真类概率 | 真类margin | CE | Brier | confidence_ge_09 | confidence_ge_099 | CE_gt_5 | CE_gt_10 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| F-G | U | all | 480 | 0.861297 | 0.770299 | 2.942578 | 0.519495 | 0.257324 | 277.000000 | 111.000000 | 7.000000 | 0.000000 |
| F-G | U | correct | 393 | 0.894638 | 0.894638 | 4.021595 | 0.124832 | 0.048617 | 256.000000 | 109.000000 | 0.000000 | 0.000000 |
| F-G | U | wrong | 87 | 0.710686 | 0.208632 | -1.931602 | 2.302283 | 1.200105 | 21.000000 | 2.000000 | 7.000000 | 0.000000 |
| F-G | C | all | 960 | 0.876015 | 0.823052 | 2.928404 | 0.346557 | 0.168901 | 586.000000 | 181.000000 | 7.000000 | 1.000000 |
| F-G | C | correct | 859 | 0.896397 | 0.896397 | 3.492197 | 0.122278 | 0.047013 | 567.000000 | 177.000000 | 0.000000 | 0.000000 |
| F-G | C | wrong | 101 | 0.702670 | 0.199258 | -1.866620 | 2.254044 | 1.205553 | 19.000000 | 4.000000 | 7.000000 | 1.000000 |
| F-G | all | all | 1440 | 0.871109 | 0.805468 | 2.933129 | 0.404203 | 0.198375 | 863.000000 | 292.000000 | 14.000000 | 1.000000 |
| F-G | all | correct | 1252 | 0.895845 | 0.895845 | 3.658374 | 0.123079 | 0.047516 | 823.000000 | 286.000000 | 0.000000 | 0.000000 |
| F-G | all | wrong | 188 | 0.706380 | 0.203596 | -1.896691 | 2.276367 | 1.203032 | 40.000000 | 6.000000 | 14.000000 | 1.000000 |
| F-P | U | all | 480 | 0.865292 | 0.762430 | 2.503953 | 0.593883 | 0.274194 | 263.000000 | 100.000000 | 10.000000 | 1.000000 |
| F-P | U | correct | 392 | 0.893032 | 0.893032 | 3.594425 | 0.125724 | 0.047334 | 245.000000 | 96.000000 | 0.000000 | 0.000000 |
| F-P | U | wrong | 88 | 0.741720 | 0.180654 | -2.353605 | 2.679316 | 1.284754 | 18.000000 | 4.000000 | 10.000000 | 1.000000 |
| F-P | C | all | 960 | 0.887876 | 0.836875 | 3.242409 | 0.323994 | 0.158852 | 628.000000 | 249.000000 | 10.000000 | 0.000000 |
| F-P | C | correct | 861 | 0.909790 | 0.909790 | 3.825599 | 0.105793 | 0.040288 | 610.000000 | 244.000000 | 0.000000 | 0.000000 |
| F-P | C | wrong | 99 | 0.697297 | 0.202737 | -1.829583 | 2.221680 | 1.189997 | 18.000000 | 5.000000 | 10.000000 | 0.000000 |
| F-P | all | all | 1440 | 0.880348 | 0.812060 | 2.996257 | 0.413957 | 0.197299 | 891.000000 | 349.000000 | 20.000000 | 1.000000 |
| F-P | all | correct | 1253 | 0.904547 | 0.904547 | 3.753277 | 0.112029 | 0.042493 | 855.000000 | 340.000000 | 0.000000 | 0.000000 |
| F-P | all | wrong | 187 | 0.718202 | 0.192345 | -2.076182 | 2.437038 | 1.234588 | 36.000000 | 9.000000 | 20.000000 | 1.000000 |
| F-RR | U | all | 480 | 0.860146 | 0.742818 | 2.319070 | 0.659916 | 0.309035 | 276.000000 | 104.000000 | 12.000000 | 1.000000 |
| F-RR | U | correct | 382 | 0.889580 | 0.889580 | 3.528195 | 0.132429 | 0.053362 | 251.000000 | 99.000000 | 0.000000 | 0.000000 |
| F-RR | U | wrong | 98 | 0.745414 | 0.170745 | -2.394052 | 2.716042 | 1.305639 | 25.000000 | 5.000000 | 12.000000 | 1.000000 |
| F-RR | C | all | 960 | 0.898495 | 0.846840 | 3.536846 | 0.315528 | 0.154642 | 667.000000 | 290.000000 | 9.000000 | 0.000000 |
| F-RR | C | correct | 861 | 0.920496 | 0.920496 | 4.158955 | 0.092969 | 0.034603 | 647.000000 | 286.000000 | 0.000000 | 0.000000 |
| F-RR | C | wrong | 99 | 0.707151 | 0.206254 | -1.873618 | 2.251117 | 1.198610 | 20.000000 | 4.000000 | 9.000000 | 0.000000 |
| F-RR | all | all | 1440 | 0.885712 | 0.812166 | 3.130920 | 0.430324 | 0.206106 | 943.000000 | 394.000000 | 21.000000 | 1.000000 |
| F-RR | all | correct | 1243 | 0.910995 | 0.910995 | 3.965109 | 0.105096 | 0.040368 | 898.000000 | 385.000000 | 0.000000 | 0.000000 |
| F-RR | all | wrong | 197 | 0.726186 | 0.188590 | -2.132514 | 2.482399 | 1.251853 | 45.000000 | 9.000000 | 21.000000 | 1.000000 |
| L-P-4 | U | all | 480 | 0.852926 | 0.756352 | 2.338332 | 0.556403 | 0.273571 | 262.000000 | 80.000000 | 8.000000 | 0.000000 |
| L-P-4 | U | correct | 393 | 0.881600 | 0.881600 | 3.315127 | 0.142255 | 0.058300 | 244.000000 | 78.000000 | 0.000000 | 0.000000 |
| L-P-4 | U | wrong | 87 | 0.723399 | 0.190580 | -2.074086 | 2.427209 | 1.246001 | 18.000000 | 2.000000 | 8.000000 | 0.000000 |
| L-P-4 | C | all | 960 | 0.894837 | 0.851488 | 3.411434 | 0.290111 | 0.141251 | 654.000000 | 260.000000 | 8.000000 | 0.000000 |
| L-P-4 | C | correct | 872 | 0.915779 | 0.915779 | 3.934763 | 0.099084 | 0.038267 | 641.000000 | 256.000000 | 0.000000 | 0.000000 |
| L-P-4 | C | wrong | 88 | 0.687318 | 0.214422 | -1.774285 | 2.183014 | 1.161730 | 13.000000 | 4.000000 | 8.000000 | 0.000000 |
| L-P-4 | all | all | 1440 | 0.880866 | 0.819776 | 3.053733 | 0.378875 | 0.185357 | 916.000000 | 340.000000 | 16.000000 | 0.000000 |
| L-P-4 | all | correct | 1265 | 0.905160 | 0.905160 | 3.742259 | 0.112496 | 0.044490 | 885.000000 | 334.000000 | 0.000000 | 0.000000 |
| L-P-4 | all | wrong | 175 | 0.705256 | 0.202569 | -1.923329 | 2.304414 | 1.203625 | 31.000000 | 6.000000 | 16.000000 | 0.000000 |
| L-P-legacy | U | all | 480 | 0.854259 | 0.757286 | 2.364473 | 0.557460 | 0.273992 | 264.000000 | 85.000000 | 8.000000 | 0.000000 |
| L-P-legacy | U | correct | 393 | 0.882872 | 0.882872 | 3.350135 | 0.140829 | 0.057936 | 246.000000 | 83.000000 | 0.000000 | 0.000000 |
| L-P-legacy | U | wrong | 87 | 0.725007 | 0.189988 | -2.088002 | 2.439481 | 1.249971 | 18.000000 | 2.000000 | 8.000000 | 0.000000 |
| L-P-legacy | C | all | 960 | 0.896001 | 0.852793 | 3.447908 | 0.291448 | 0.140613 | 661.000000 | 268.000000 | 9.000000 | 0.000000 |
| L-P-legacy | C | correct | 872 | 0.917068 | 0.917068 | 3.977843 | 0.097634 | 0.037820 | 648.000000 | 263.000000 | 0.000000 | 0.000000 |
| L-P-legacy | C | wrong | 88 | 0.687254 | 0.215891 | -1.803263 | 2.211976 | 1.159191 | 13.000000 | 5.000000 | 9.000000 | 0.000000 |
| L-P-legacy | all | all | 1440 | 0.882087 | 0.820958 | 3.086763 | 0.380119 | 0.185072 | 925.000000 | 353.000000 | 17.000000 | 0.000000 |
| L-P-legacy | all | correct | 1265 | 0.906444 | 0.906444 | 3.782831 | 0.111053 | 0.044070 | 894.000000 | 346.000000 | 0.000000 | 0.000000 |
| L-P-legacy | all | wrong | 175 | 0.706023 | 0.203013 | -1.944819 | 2.325079 | 1.204321 | 31.000000 | 7.000000 | 17.000000 | 0.000000 |
| S-4 | U | all | 480 | 0.857217 | 0.742103 | 2.374856 | 0.628471 | 0.307927 | 269.000000 | 104.000000 | 9.000000 | 0.000000 |
| S-4 | U | correct | 381 | 0.888968 | 0.888968 | 3.562295 | 0.133132 | 0.054171 | 246.000000 | 101.000000 | 0.000000 | 0.000000 |
| S-4 | U | wrong | 99 | 0.735024 | 0.176896 | -2.194986 | 2.534778 | 1.284503 | 23.000000 | 3.000000 | 9.000000 | 0.000000 |
| S-4 | C | all | 960 | 0.901385 | 0.850583 | 3.575181 | 0.312404 | 0.152431 | 682.000000 | 316.000000 | 10.000000 | 0.000000 |
| S-4 | C | correct | 866 | 0.921675 | 0.921675 | 4.177413 | 0.092144 | 0.035672 | 663.000000 | 309.000000 | 0.000000 | 0.000000 |
| S-4 | C | wrong | 94 | 0.714459 | 0.195630 | -1.973045 | 2.341608 | 1.228105 | 19.000000 | 7.000000 | 10.000000 | 0.000000 |
| S-4 | all | all | 1440 | 0.886662 | 0.814423 | 3.175073 | 0.417760 | 0.204263 | 951.000000 | 420.000000 | 19.000000 | 0.000000 |
| S-4 | all | correct | 1247 | 0.911682 | 0.911682 | 3.989474 | 0.104668 | 0.041324 | 909.000000 | 410.000000 | 0.000000 | 0.000000 |
| S-4 | all | wrong | 193 | 0.725008 | 0.186020 | -2.086891 | 2.440695 | 1.257034 | 42.000000 | 10.000000 | 19.000000 | 0.000000 |
| S-legacy | U | all | 480 | 0.858980 | 0.742520 | 2.406855 | 0.633359 | 0.309596 | 271.000000 | 108.000000 | 10.000000 | 0.000000 |
| S-legacy | U | correct | 381 | 0.890186 | 0.890186 | 3.611542 | 0.131689 | 0.053725 | 248.000000 | 105.000000 | 0.000000 | 0.000000 |
| S-legacy | U | wrong | 99 | 0.738883 | 0.174228 | -2.229366 | 2.564030 | 1.294309 | 23.000000 | 3.000000 | 10.000000 | 0.000000 |
| S-legacy | C | all | 960 | 0.902559 | 0.851511 | 3.618597 | 0.316365 | 0.152428 | 687.000000 | 327.000000 | 11.000000 | 0.000000 |
| S-legacy | C | correct | 866 | 0.922847 | 0.922847 | 4.231443 | 0.090835 | 0.035278 | 668.000000 | 320.000000 | 0.000000 | 0.000000 |
| S-legacy | C | wrong | 94 | 0.715647 | 0.194306 | -2.027409 | 2.394117 | 1.231710 | 19.000000 | 7.000000 | 11.000000 | 0.000000 |
| S-legacy | all | all | 1440 | 0.888033 | 0.815180 | 3.214683 | 0.422030 | 0.204817 | 958.000000 | 435.000000 | 21.000000 | 0.000000 |
| S-legacy | all | correct | 1247 | 0.912868 | 0.912868 | 4.042043 | 0.103317 | 0.040914 | 916.000000 | 425.000000 | 0.000000 | 0.000000 |
| S-legacy | all | wrong | 193 | 0.727566 | 0.184007 | -2.131004 | 2.481275 | 1.263820 | 42.000000 | 10.000000 | 21.000000 | 0.000000 |

F1、准确率、CE和Brier度量不同，可能不同向。若F1改善而错误预测更自信，应保留分类增量并明确概率代价；本轮不另选温度或放大终态logits。

### 11.4 角色事件总量

| 方法 | 角色访问事件 | distinct_visits | correct_U_total | errors_U_total | correct_C_total | errors_C_total | correct_all_total | errors_all_total | C_to_U_total | U_to_C_total |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| F-G | 1440 | 480.000000 | 393.000000 | 87.000000 | 859.000000 | 101.000000 | 1252.000000 | 188.000000 | 46.000000 | 80.000000 |
| F-P | 1440 | 480.000000 | 392.000000 | 88.000000 | 861.000000 | 99.000000 | 1253.000000 | 187.000000 | 42.000000 | 85.000000 |
| F-RR | 1440 | 480.000000 | 382.000000 | 98.000000 | 861.000000 | 99.000000 | 1243.000000 | 197.000000 | 36.000000 | 94.000000 |
| L-P-4 | 1440 | 480.000000 | 393.000000 | 87.000000 | 872.000000 | 88.000000 | 1265.000000 | 175.000000 | 35.000000 | 84.000000 |
| L-P-legacy | 1440 | 480.000000 | 393.000000 | 87.000000 | 872.000000 | 88.000000 | 1265.000000 | 175.000000 | 35.000000 | 84.000000 |
| S-4 | 1440 | 480.000000 | 381.000000 | 99.000000 | 866.000000 | 94.000000 | 1247.000000 | 193.000000 | 34.000000 | 97.000000 |
| S-legacy | 1440 | 480.000000 | 381.000000 | 99.000000 | 866.000000 | 94.000000 | 1247.000000 | 193.000000 | 34.000000 | 97.000000 |

事件计数与独立访问数分开。总体点表的计数列若为十二个部署×mask单元均值，应与本节总事件表区分，不将其四舍五入成新的样本量。

## 12. 历史管线重放与独立统计核验

本项尚未出现在传入汇总或已认证派生表中；报告不临时重算。

| field | value |
| --- | --- |
| passed | 是 |
| draws | 10000.000000 |
| count_cube_exact | 是 |
| multiplicities_exact | 是 |
| bootstrap_max_error | 1.11022e-16 |
| family_interval_max_error | 7.63278e-17 |
| point_summary_max_error | 2.22045e-16 |

S-legacy无原producer训练fingerprint时，只能报告本轮对已认证S训练缓存的风险重放，不能倒填历史指纹。L-P必须重建完整2944行并复现含shape/dtype/t的CC1原指纹；S材料指纹不能代替LP指纹。历史停止记录、审计缺口及接口修复均保留。

## 13. 训练侧诊断

下列内容仅消费调用方已经整理的训练诊断汇总；不读取训练张量或H。训练CE是在各臂自己的风险上计算，材料不同，不能把较低训练CE直接解释为共同风险上的泛化提升。

| 方法 | 训练槽 | 计算行数 | 质量 | 带质量CE | 槽内条件CE |
| --- | --- | --- | --- | --- | --- |
| S-legacy | source-all | 288 | 0.333333 | 0.020021 | 0.060064 |
| S-legacy | CORAL-all | 288 | 0.333333 | 0.027962 | 0.083887 |
| S-legacy | C-target | 64 | 0.333333 | 0.017365 | 0.052094 |
| S-4 | source-all | 288 | 0.333333 | 0.020021 | 0.060064 |
| S-4 | CORAL-all | 288 | 0.333333 | 0.027962 | 0.083887 |
| S-4 | C-target | 64 | 0.333333 | 0.017365 | 0.052094 |
| L-P-legacy | source-all | 288 | 0.333333 | 0.021034 | 0.063102 |
| L-P-legacy | CORAL-all | 288 | 0.300000 | 0.027314 | 0.091048 |
| L-P-legacy | generated-all | 2304 | 0.033333 | 0.009701 | 0.291031 |
| L-P-legacy | C-target | 64 | 0.333333 | 0.018986 | 0.056958 |
| L-P-4 | source-all | 288 | 0.333333 | 0.021034 | 0.063102 |
| L-P-4 | CORAL-all | 288 | 0.300000 | 0.027314 | 0.091048 |
| L-P-4 | generated-all | 2304 | 0.033333 | 0.009701 | 0.291031 |
| L-P-4 | C-target | 64 | 0.333333 | 0.018986 | 0.056958 |
| F-P | C-source-post | 192 | 0.166667 | 0.011270 | 0.067621 |
| F-P | C-source-CORAL | 192 | 0.166667 | 0.026055 | 0.156332 |
| F-P | C-target | 64 | 0.333333 | 0.019950 | 0.059850 |
| F-P | U-RR | 96 | 0.166667 | 0.005772 | 0.034632 |
| F-P | U-generated | 768 | 0.166667 | 0.007396 | 0.044378 |
| F-RR | C-source-post | 192 | 0.166667 | 0.010881 | 0.065286 |
| F-RR | C-source-CORAL | 192 | 0.166667 | 0.023504 | 0.141024 |
| F-RR | C-target | 64 | 0.333333 | 0.017822 | 0.053466 |
| F-RR | U-RR | 96 | 0.333333 | 0.009975 | 0.029925 |
| F-G | C-source-post | 192 | 0.166667 | 0.013087 | 0.078520 |
| F-G | C-source-CORAL | 192 | 0.166667 | 0.032599 | 0.195592 |
| F-G | C-target | 64 | 0.333333 | 0.023813 | 0.071440 |
| F-G | U-RR | 96 | 0.166667 | 0.005200 | 0.031197 |
| F-G | U-generated | 768 | 0.166667 | 0.019287 | 0.115723 |
| S-legacy | source-all | 288 | 0.333333 | 0.020231 | 0.060692 |
| S-legacy | CORAL-all | 288 | 0.333333 | 0.032773 | 0.098319 |
| S-legacy | C-target | 64 | 0.333333 | 0.010150 | 0.030449 |
| S-4 | source-all | 288 | 0.333333 | 0.020231 | 0.060692 |
| S-4 | CORAL-all | 288 | 0.333333 | 0.032773 | 0.098319 |
| S-4 | C-target | 64 | 0.333333 | 0.010150 | 0.030449 |
| L-P-legacy | source-all | 288 | 0.333333 | 0.021275 | 0.063826 |
| L-P-legacy | CORAL-all | 288 | 0.300000 | 0.032817 | 0.109391 |
| L-P-legacy | generated-all | 2304 | 0.033333 | 0.009764 | 0.292905 |
| L-P-legacy | C-target | 64 | 0.333333 | 0.011142 | 0.033426 |
| L-P-4 | source-all | 288 | 0.333333 | 0.021275 | 0.063826 |
| L-P-4 | CORAL-all | 288 | 0.300000 | 0.032817 | 0.109391 |
| L-P-4 | generated-all | 2304 | 0.033333 | 0.009764 | 0.292905 |
| L-P-4 | C-target | 64 | 0.333333 | 0.011142 | 0.033426 |
| F-P | C-source-post | 192 | 0.166667 | 0.005351 | 0.032109 |
| F-P | C-source-CORAL | 192 | 0.166667 | 0.024795 | 0.148767 |
| F-P | C-target | 64 | 0.333333 | 0.013533 | 0.040600 |
| F-P | U-RR | 96 | 0.166667 | 0.017042 | 0.102250 |
| F-P | U-generated | 768 | 0.166667 | 0.015782 | 0.094691 |
| F-RR | C-source-post | 192 | 0.166667 | 0.004785 | 0.028711 |
| F-RR | C-source-CORAL | 192 | 0.166667 | 0.020066 | 0.120395 |
| F-RR | C-target | 64 | 0.333333 | 0.011314 | 0.033942 |
| F-RR | U-RR | 96 | 0.333333 | 0.021308 | 0.063925 |
| F-G | C-source-post | 192 | 0.166667 | 0.006706 | 0.040234 |
| F-G | C-source-CORAL | 192 | 0.166667 | 0.032166 | 0.192996 |
| F-G | C-target | 64 | 0.333333 | 0.019353 | 0.058059 |
| F-G | U-RR | 96 | 0.166667 | 0.021820 | 0.130922 |
| F-G | U-generated | 768 | 0.166667 | 0.032031 | 0.192188 |
| S-legacy | source-all | 288 | 0.333333 | 0.021662 | 0.064986 |
| S-legacy | CORAL-all | 288 | 0.333333 | 0.026411 | 0.079233 |
| S-legacy | C-target | 64 | 0.333333 | 0.010911 | 0.032732 |
| S-4 | source-all | 288 | 0.333333 | 0.021662 | 0.064986 |
| S-4 | CORAL-all | 288 | 0.333333 | 0.026411 | 0.079233 |
| S-4 | C-target | 64 | 0.333333 | 0.010911 | 0.032732 |
| L-P-legacy | source-all | 288 | 0.333333 | 0.022884 | 0.068651 |
| L-P-legacy | CORAL-all | 288 | 0.300000 | 0.026417 | 0.088057 |
| L-P-legacy | generated-all | 2304 | 0.033333 | 0.009361 | 0.280837 |
| L-P-legacy | C-target | 64 | 0.333333 | 0.012542 | 0.037627 |
| L-P-4 | source-all | 288 | 0.333333 | 0.022884 | 0.068651 |
| L-P-4 | CORAL-all | 288 | 0.300000 | 0.026417 | 0.088057 |
| L-P-4 | generated-all | 2304 | 0.033333 | 0.009361 | 0.280837 |
| L-P-4 | C-target | 64 | 0.333333 | 0.012542 | 0.037627 |
| F-P | C-source-post | 192 | 0.166667 | 0.007567 | 0.045400 |
| F-P | C-source-CORAL | 192 | 0.166667 | 0.022236 | 0.133418 |
| F-P | C-target | 64 | 0.333333 | 0.016285 | 0.048855 |
| F-P | U-RR | 96 | 0.166667 | 0.008545 | 0.051268 |
| F-P | U-generated | 768 | 0.166667 | 0.010629 | 0.063775 |
| F-RR | C-source-post | 192 | 0.166667 | 0.007283 | 0.043700 |
| F-RR | C-source-CORAL | 192 | 0.166667 | 0.019986 | 0.119914 |
| F-RR | C-target | 64 | 0.333333 | 0.012984 | 0.038952 |
| F-RR | U-RR | 96 | 0.333333 | 0.014355 | 0.043064 |
| F-G | C-source-post | 192 | 0.166667 | 0.010268 | 0.061605 |
| F-G | C-source-CORAL | 192 | 0.166667 | 0.029583 | 0.177496 |
| F-G | C-target | 64 | 0.333333 | 0.023844 | 0.071532 |
| F-G | U-RR | 96 | 0.166667 | 0.008586 | 0.051516 |
| F-G | U-generated | 768 | 0.166667 | 0.024769 | 0.148614 |
| S-legacy | source-all | 288 | 0.333333 | 0.019438 | 0.058315 |
| S-legacy | CORAL-all | 288 | 0.333333 | 0.026426 | 0.079278 |
| S-legacy | C-target | 64 | 0.333333 | 0.016063 | 0.048190 |
| S-4 | source-all | 288 | 0.333333 | 0.019438 | 0.058315 |
| S-4 | CORAL-all | 288 | 0.333333 | 0.026426 | 0.079278 |
| S-4 | C-target | 64 | 0.333333 | 0.016063 | 0.048190 |
| L-P-legacy | source-all | 288 | 0.333333 | 0.023593 | 0.070778 |
| L-P-legacy | CORAL-all | 288 | 0.300000 | 0.028342 | 0.094473 |
| L-P-legacy | generated-all | 2304 | 0.033333 | 0.020814 | 0.624409 |
| L-P-legacy | C-target | 64 | 0.333333 | 0.018508 | 0.055524 |
| L-P-4 | source-all | 288 | 0.333333 | 0.023593 | 0.070778 |
| L-P-4 | CORAL-all | 288 | 0.300000 | 0.028342 | 0.094473 |
| L-P-4 | generated-all | 2304 | 0.033333 | 0.020814 | 0.624409 |
| L-P-4 | C-target | 64 | 0.333333 | 0.018508 | 0.055524 |
| F-P | C-source-post | 192 | 0.166667 | 0.014733 | 0.088398 |
| F-P | C-source-CORAL | 192 | 0.166667 | 0.024561 | 0.147369 |
| F-P | C-target | 64 | 0.333333 | 0.019239 | 0.057716 |
| F-P | U-RR | 96 | 0.166667 | 0.005999 | 0.035994 |
| F-P | U-generated | 768 | 0.166667 | 0.011400 | 0.068399 |
| F-RR | C-source-post | 192 | 0.166667 | 0.013042 | 0.078253 |
| F-RR | C-source-CORAL | 192 | 0.166667 | 0.020847 | 0.125080 |
| F-RR | C-target | 64 | 0.333333 | 0.016723 | 0.050169 |
| F-RR | U-RR | 96 | 0.333333 | 0.009861 | 0.029582 |
| F-G | C-source-post | 192 | 0.166667 | 0.016266 | 0.097599 |
| F-G | C-source-CORAL | 192 | 0.166667 | 0.028767 | 0.172601 |
| F-G | C-target | 64 | 0.333333 | 0.022647 | 0.067941 |
| F-G | U-RR | 96 | 0.166667 | 0.006165 | 0.036991 |
| F-G | U-generated | 768 | 0.166667 | 0.022952 | 0.137714 |
| S-legacy | source-all | 288 | 0.333333 | 0.020939 | 0.062817 |
| S-legacy | CORAL-all | 288 | 0.333333 | 0.029090 | 0.087269 |
| S-legacy | C-target | 64 | 0.333333 | 0.013380 | 0.040141 |
| S-4 | source-all | 288 | 0.333333 | 0.020939 | 0.062817 |
| S-4 | CORAL-all | 288 | 0.333333 | 0.029090 | 0.087269 |
| S-4 | C-target | 64 | 0.333333 | 0.013380 | 0.040141 |
| L-P-legacy | source-all | 288 | 0.333333 | 0.025074 | 0.075221 |
| L-P-legacy | CORAL-all | 288 | 0.300000 | 0.032593 | 0.108643 |
| L-P-legacy | generated-all | 2304 | 0.033333 | 0.020868 | 0.626048 |
| L-P-legacy | C-target | 64 | 0.333333 | 0.015078 | 0.045234 |
| L-P-4 | source-all | 288 | 0.333333 | 0.025074 | 0.075221 |
| L-P-4 | CORAL-all | 288 | 0.300000 | 0.032593 | 0.108643 |
| L-P-4 | generated-all | 2304 | 0.033333 | 0.020868 | 0.626048 |
| L-P-4 | C-target | 64 | 0.333333 | 0.015078 | 0.045234 |
| F-P | C-source-post | 192 | 0.166667 | 0.006093 | 0.036558 |
| F-P | C-source-CORAL | 192 | 0.166667 | 0.022819 | 0.136912 |
| F-P | C-target | 64 | 0.333333 | 0.017027 | 0.051082 |
| F-P | U-RR | 96 | 0.166667 | 0.018632 | 0.111792 |
| F-P | U-generated | 768 | 0.166667 | 0.017808 | 0.106848 |
| F-RR | C-source-post | 192 | 0.166667 | 0.004884 | 0.029303 |
| F-RR | C-source-CORAL | 192 | 0.166667 | 0.016422 | 0.098534 |
| F-RR | C-target | 64 | 0.333333 | 0.014508 | 0.043523 |
| F-RR | U-RR | 96 | 0.333333 | 0.021131 | 0.063393 |
| F-G | C-source-post | 192 | 0.166667 | 0.006851 | 0.041104 |
| F-G | C-source-CORAL | 192 | 0.166667 | 0.027635 | 0.165810 |
| F-G | C-target | 64 | 0.333333 | 0.020549 | 0.061648 |
| F-G | U-RR | 96 | 0.166667 | 0.022638 | 0.135829 |
| F-G | U-generated | 768 | 0.166667 | 0.027807 | 0.166842 |
| S-legacy | source-all | 288 | 0.333333 | 0.022211 | 0.066634 |
| S-legacy | CORAL-all | 288 | 0.333333 | 0.026207 | 0.078622 |
| S-legacy | C-target | 64 | 0.333333 | 0.013812 | 0.041437 |
| S-4 | source-all | 288 | 0.333333 | 0.022211 | 0.066634 |
| S-4 | CORAL-all | 288 | 0.333333 | 0.026207 | 0.078622 |
| S-4 | C-target | 64 | 0.333333 | 0.013812 | 0.041437 |
| L-P-legacy | source-all | 288 | 0.333333 | 0.026180 | 0.078539 |
| L-P-legacy | CORAL-all | 288 | 0.300000 | 0.027817 | 0.092725 |
| L-P-legacy | generated-all | 2304 | 0.033333 | 0.019070 | 0.572102 |
| L-P-legacy | C-target | 64 | 0.333333 | 0.015636 | 0.046907 |
| L-P-4 | source-all | 288 | 0.333333 | 0.026180 | 0.078539 |
| L-P-4 | CORAL-all | 288 | 0.300000 | 0.027817 | 0.092725 |
| L-P-4 | generated-all | 2304 | 0.033333 | 0.019070 | 0.572102 |
| L-P-4 | C-target | 64 | 0.333333 | 0.015636 | 0.046907 |
| F-P | C-source-post | 192 | 0.166667 | 0.008575 | 0.051450 |
| F-P | C-source-CORAL | 192 | 0.166667 | 0.023492 | 0.140954 |
| F-P | C-target | 64 | 0.333333 | 0.018170 | 0.054509 |
| F-P | U-RR | 96 | 0.166667 | 0.009227 | 0.055361 |
| F-P | U-generated | 768 | 0.166667 | 0.014226 | 0.085355 |
| F-RR | C-source-post | 192 | 0.166667 | 0.007207 | 0.043245 |
| F-RR | C-source-CORAL | 192 | 0.166667 | 0.018390 | 0.110343 |
| F-RR | C-target | 64 | 0.333333 | 0.014705 | 0.044115 |
| F-RR | U-RR | 96 | 0.333333 | 0.015373 | 0.046120 |
| F-G | C-source-post | 192 | 0.166667 | 0.010000 | 0.060000 |
| F-G | C-source-CORAL | 192 | 0.166667 | 0.029315 | 0.175892 |
| F-G | C-target | 64 | 0.333333 | 0.024300 | 0.072900 |
| F-G | U-RR | 96 | 0.166667 | 0.009645 | 0.057872 |
| F-G | U-generated | 768 | 0.166667 | 0.026863 | 0.161177 |
| S-legacy | source-all | 288 | 0.333333 | 0.021687 | 0.065062 |
| S-legacy | CORAL-all | 288 | 0.333333 | 0.028301 | 0.084903 |
| S-legacy | C-target | 64 | 0.333333 | 0.014595 | 0.043785 |
| S-4 | source-all | 288 | 0.333333 | 0.021687 | 0.065062 |
| S-4 | CORAL-all | 288 | 0.333333 | 0.028301 | 0.084903 |
| S-4 | C-target | 64 | 0.333333 | 0.014595 | 0.043785 |
| L-P-legacy | source-all | 288 | 0.333333 | 0.025917 | 0.077750 |
| L-P-legacy | CORAL-all | 288 | 0.300000 | 0.030625 | 0.102085 |
| L-P-legacy | generated-all | 2304 | 0.033333 | 0.020818 | 0.624527 |
| L-P-legacy | C-target | 64 | 0.333333 | 0.016657 | 0.049971 |
| L-P-4 | source-all | 288 | 0.333333 | 0.025917 | 0.077750 |
| L-P-4 | CORAL-all | 288 | 0.300000 | 0.030625 | 0.102085 |
| L-P-4 | generated-all | 2304 | 0.033333 | 0.020818 | 0.624527 |
| L-P-4 | C-target | 64 | 0.333333 | 0.016657 | 0.049971 |
| F-P | C-source-post | 192 | 0.166667 | 0.015079 | 0.090473 |
| F-P | C-source-CORAL | 192 | 0.166667 | 0.026191 | 0.157147 |
| F-P | C-target | 64 | 0.333333 | 0.016881 | 0.050642 |
| F-P | U-RR | 96 | 0.166667 | 0.007645 | 0.045871 |
| F-P | U-generated | 768 | 0.166667 | 0.009593 | 0.057557 |
| F-RR | C-source-post | 192 | 0.166667 | 0.013404 | 0.080422 |
| F-RR | C-source-CORAL | 192 | 0.166667 | 0.022161 | 0.132968 |
| F-RR | C-target | 64 | 0.333333 | 0.015228 | 0.045683 |
| F-RR | U-RR | 96 | 0.333333 | 0.011715 | 0.035145 |
| F-G | C-source-post | 192 | 0.166667 | 0.017066 | 0.102397 |
| F-G | C-source-CORAL | 192 | 0.166667 | 0.030677 | 0.184062 |
| F-G | C-target | 64 | 0.333333 | 0.021100 | 0.063299 |
| F-G | U-RR | 96 | 0.166667 | 0.007232 | 0.043390 |
| F-G | U-generated | 768 | 0.166667 | 0.023056 | 0.138334 |
| S-legacy | source-all | 288 | 0.333333 | 0.022767 | 0.068301 |
| S-legacy | CORAL-all | 288 | 0.333333 | 0.031658 | 0.094973 |
| S-legacy | C-target | 64 | 0.333333 | 0.011924 | 0.035771 |
| S-4 | source-all | 288 | 0.333333 | 0.022767 | 0.068301 |
| S-4 | CORAL-all | 288 | 0.333333 | 0.031658 | 0.094973 |
| S-4 | C-target | 64 | 0.333333 | 0.011924 | 0.035771 |
| L-P-legacy | source-all | 288 | 0.333333 | 0.028078 | 0.084234 |
| L-P-legacy | CORAL-all | 288 | 0.300000 | 0.035324 | 0.117747 |
| L-P-legacy | generated-all | 2304 | 0.033333 | 0.023877 | 0.716307 |
| L-P-legacy | C-target | 64 | 0.333333 | 0.014244 | 0.042732 |
| L-P-4 | source-all | 288 | 0.333333 | 0.028078 | 0.084234 |
| L-P-4 | CORAL-all | 288 | 0.300000 | 0.035324 | 0.117747 |
| L-P-4 | generated-all | 2304 | 0.033333 | 0.023877 | 0.716307 |
| L-P-4 | C-target | 64 | 0.333333 | 0.014244 | 0.042732 |
| F-P | C-source-post | 192 | 0.166667 | 0.008187 | 0.049124 |
| F-P | C-source-CORAL | 192 | 0.166667 | 0.023951 | 0.143708 |
| F-P | C-target | 64 | 0.333333 | 0.017059 | 0.051176 |
| F-P | U-RR | 96 | 0.166667 | 0.021738 | 0.130428 |
| F-P | U-generated | 768 | 0.166667 | 0.022039 | 0.132236 |
| F-RR | C-source-post | 192 | 0.166667 | 0.006973 | 0.041839 |
| F-RR | C-source-CORAL | 192 | 0.166667 | 0.017610 | 0.105660 |
| F-RR | C-target | 64 | 0.333333 | 0.012732 | 0.038197 |
| F-RR | U-RR | 96 | 0.333333 | 0.024732 | 0.074197 |
| F-G | C-source-post | 192 | 0.166667 | 0.008770 | 0.052623 |
| F-G | C-source-CORAL | 192 | 0.166667 | 0.027687 | 0.166119 |
| F-G | C-target | 64 | 0.333333 | 0.020567 | 0.061702 |
| F-G | U-RR | 96 | 0.166667 | 0.025221 | 0.151327 |
| F-G | U-generated | 768 | 0.166667 | 0.030719 | 0.184317 |
| S-legacy | source-all | 288 | 0.333333 | 0.023252 | 0.069755 |
| S-legacy | CORAL-all | 288 | 0.333333 | 0.029629 | 0.088888 |
| S-legacy | C-target | 64 | 0.333333 | 0.012081 | 0.036244 |
| S-4 | source-all | 288 | 0.333333 | 0.023252 | 0.069755 |
| S-4 | CORAL-all | 288 | 0.333333 | 0.029629 | 0.088888 |
| S-4 | C-target | 64 | 0.333333 | 0.012081 | 0.036244 |
| L-P-legacy | source-all | 288 | 0.333333 | 0.027393 | 0.082180 |
| L-P-legacy | CORAL-all | 288 | 0.300000 | 0.031259 | 0.104198 |
| L-P-legacy | generated-all | 2304 | 0.033333 | 0.020899 | 0.626961 |
| L-P-legacy | C-target | 64 | 0.333333 | 0.014345 | 0.043035 |
| L-P-4 | source-all | 288 | 0.333333 | 0.027393 | 0.082180 |
| L-P-4 | CORAL-all | 288 | 0.300000 | 0.031259 | 0.104198 |
| L-P-4 | generated-all | 2304 | 0.033333 | 0.020899 | 0.626961 |
| L-P-4 | C-target | 64 | 0.333333 | 0.014345 | 0.043035 |
| F-P | C-source-post | 192 | 0.166667 | 0.009467 | 0.056805 |
| F-P | C-source-CORAL | 192 | 0.166667 | 0.024123 | 0.144740 |
| F-P | C-target | 64 | 0.333333 | 0.016688 | 0.050065 |
| F-P | U-RR | 96 | 0.166667 | 0.010310 | 0.061858 |
| F-P | U-generated | 768 | 0.166667 | 0.014824 | 0.088941 |
| F-RR | C-source-post | 192 | 0.166667 | 0.008025 | 0.048152 |
| F-RR | C-source-CORAL | 192 | 0.166667 | 0.019818 | 0.118908 |
| F-RR | C-target | 64 | 0.333333 | 0.012973 | 0.038920 |
| F-RR | U-RR | 96 | 0.333333 | 0.016374 | 0.049121 |
| F-G | C-source-post | 192 | 0.166667 | 0.012322 | 0.073934 |
| F-G | C-source-CORAL | 192 | 0.166667 | 0.028699 | 0.172195 |
| F-G | C-target | 64 | 0.333333 | 0.024178 | 0.072534 |
| F-G | U-RR | 96 | 0.166667 | 0.010420 | 0.062520 |
| F-G | U-generated | 768 | 0.166667 | 0.029197 | 0.175179 |
| S-legacy | source-all | 288 | 0.333333 | 0.019548 | 0.058644 |
| S-legacy | CORAL-all | 288 | 0.333333 | 0.027793 | 0.083378 |
| S-legacy | C-target | 64 | 0.333333 | 0.019386 | 0.058158 |
| S-4 | source-all | 288 | 0.333333 | 0.019548 | 0.058644 |
| S-4 | CORAL-all | 288 | 0.333333 | 0.027793 | 0.083378 |
| S-4 | C-target | 64 | 0.333333 | 0.019386 | 0.058158 |
| L-P-legacy | source-all | 288 | 0.333333 | 0.025003 | 0.075010 |
| L-P-legacy | CORAL-all | 288 | 0.300000 | 0.032413 | 0.108043 |
| L-P-legacy | generated-all | 2304 | 0.033333 | 0.030717 | 0.921504 |
| L-P-legacy | C-target | 64 | 0.333333 | 0.024666 | 0.073997 |
| L-P-4 | source-all | 288 | 0.333333 | 0.025003 | 0.075010 |
| L-P-4 | CORAL-all | 288 | 0.300000 | 0.032413 | 0.108043 |
| L-P-4 | generated-all | 2304 | 0.033333 | 0.030717 | 0.921504 |
| L-P-4 | C-target | 64 | 0.333333 | 0.024666 | 0.073997 |
| F-P | C-source-post | 192 | 0.166667 | 0.011770 | 0.070620 |
| F-P | C-source-CORAL | 192 | 0.166667 | 0.027361 | 0.164164 |
| F-P | C-target | 64 | 0.333333 | 0.025010 | 0.075031 |
| F-P | U-RR | 96 | 0.166667 | 0.007221 | 0.043325 |
| F-P | U-generated | 768 | 0.166667 | 0.012553 | 0.075317 |
| F-RR | C-source-post | 192 | 0.166667 | 0.010305 | 0.061828 |
| F-RR | C-source-CORAL | 192 | 0.166667 | 0.022132 | 0.132792 |
| F-RR | C-target | 64 | 0.333333 | 0.019878 | 0.059635 |
| F-RR | U-RR | 96 | 0.333333 | 0.010991 | 0.032973 |
| F-G | C-source-post | 192 | 0.166667 | 0.012346 | 0.074076 |
| F-G | C-source-CORAL | 192 | 0.166667 | 0.029353 | 0.176120 |
| F-G | C-target | 64 | 0.333333 | 0.027040 | 0.081121 |
| F-G | U-RR | 96 | 0.166667 | 0.006817 | 0.040901 |
| F-G | U-generated | 768 | 0.166667 | 0.019532 | 0.117194 |
| S-legacy | source-all | 288 | 0.333333 | 0.020528 | 0.061584 |
| S-legacy | CORAL-all | 288 | 0.333333 | 0.029067 | 0.087202 |
| S-legacy | C-target | 64 | 0.333333 | 0.009960 | 0.029879 |
| S-4 | source-all | 288 | 0.333333 | 0.020528 | 0.061584 |
| S-4 | CORAL-all | 288 | 0.333333 | 0.029067 | 0.087202 |
| S-4 | C-target | 64 | 0.333333 | 0.009960 | 0.029879 |
| L-P-legacy | source-all | 288 | 0.333333 | 0.026053 | 0.078158 |
| L-P-legacy | CORAL-all | 288 | 0.300000 | 0.033789 | 0.112630 |
| L-P-legacy | generated-all | 2304 | 0.033333 | 0.032399 | 0.971967 |
| L-P-legacy | C-target | 64 | 0.333333 | 0.012895 | 0.038685 |
| L-P-4 | source-all | 288 | 0.333333 | 0.026053 | 0.078158 |
| L-P-4 | CORAL-all | 288 | 0.300000 | 0.033789 | 0.112630 |
| L-P-4 | generated-all | 2304 | 0.033333 | 0.032399 | 0.971967 |
| L-P-4 | C-target | 64 | 0.333333 | 0.012895 | 0.038685 |
| F-P | C-source-post | 192 | 0.166667 | 0.007006 | 0.042034 |
| F-P | C-source-CORAL | 192 | 0.166667 | 0.023841 | 0.143044 |
| F-P | C-target | 64 | 0.333333 | 0.016596 | 0.049787 |
| F-P | U-RR | 96 | 0.166667 | 0.018288 | 0.109728 |
| F-P | U-generated | 768 | 0.166667 | 0.024105 | 0.144628 |
| F-RR | C-source-post | 192 | 0.166667 | 0.005731 | 0.034385 |
| F-RR | C-source-CORAL | 192 | 0.166667 | 0.017491 | 0.104944 |
| F-RR | C-target | 64 | 0.333333 | 0.011761 | 0.035284 |
| F-RR | U-RR | 96 | 0.333333 | 0.019703 | 0.059110 |
| F-G | C-source-post | 192 | 0.166667 | 0.007318 | 0.043907 |
| F-G | C-source-CORAL | 192 | 0.166667 | 0.026678 | 0.160070 |
| F-G | C-target | 64 | 0.333333 | 0.019976 | 0.059928 |
| F-G | U-RR | 96 | 0.166667 | 0.020612 | 0.123674 |
| F-G | U-generated | 768 | 0.166667 | 0.029498 | 0.176989 |
| S-legacy | source-all | 288 | 0.333333 | 0.020154 | 0.060462 |
| S-legacy | CORAL-all | 288 | 0.333333 | 0.029014 | 0.087042 |
| S-legacy | C-target | 64 | 0.333333 | 0.016402 | 0.049205 |
| S-4 | source-all | 288 | 0.333333 | 0.020154 | 0.060462 |
| S-4 | CORAL-all | 288 | 0.333333 | 0.029014 | 0.087042 |
| S-4 | C-target | 64 | 0.333333 | 0.016402 | 0.049205 |
| L-P-legacy | source-all | 288 | 0.333333 | 0.025077 | 0.075232 |
| L-P-legacy | CORAL-all | 288 | 0.300000 | 0.031833 | 0.106111 |
| L-P-legacy | generated-all | 2304 | 0.033333 | 0.031065 | 0.931957 |
| L-P-legacy | C-target | 64 | 0.333333 | 0.020664 | 0.061992 |
| L-P-4 | source-all | 288 | 0.333333 | 0.025077 | 0.075232 |
| L-P-4 | CORAL-all | 288 | 0.300000 | 0.031833 | 0.106111 |
| L-P-4 | generated-all | 2304 | 0.033333 | 0.031065 | 0.931957 |
| L-P-4 | C-target | 64 | 0.333333 | 0.020664 | 0.061992 |
| F-P | C-source-post | 192 | 0.166667 | 0.006377 | 0.038260 |
| F-P | C-source-CORAL | 192 | 0.166667 | 0.025587 | 0.153523 |
| F-P | C-target | 64 | 0.333333 | 0.025786 | 0.077359 |
| F-P | U-RR | 96 | 0.166667 | 0.009373 | 0.056241 |
| F-P | U-generated | 768 | 0.166667 | 0.020402 | 0.122411 |
| F-RR | C-source-post | 192 | 0.166667 | 0.005431 | 0.032585 |
| F-RR | C-source-CORAL | 192 | 0.166667 | 0.020556 | 0.123336 |
| F-RR | C-target | 64 | 0.333333 | 0.017838 | 0.053513 |
| F-RR | U-RR | 96 | 0.333333 | 0.016042 | 0.048127 |
| F-G | C-source-post | 192 | 0.166667 | 0.007684 | 0.046105 |
| F-G | C-source-CORAL | 192 | 0.166667 | 0.029998 | 0.179986 |
| F-G | C-target | 64 | 0.333333 | 0.033279 | 0.099837 |
| F-G | U-RR | 96 | 0.166667 | 0.009937 | 0.059624 |
| F-G | U-generated | 768 | 0.166667 | 0.031855 | 0.191129 |
| S-legacy | source-all | 288 | 0.333333 | 0.012244 | 0.036733 |
| S-legacy | CORAL-all | 288 | 0.333333 | 0.014542 | 0.043626 |
| S-legacy | C-target | 64 | 0.333333 | 0.006737 | 0.020211 |
| L-P-legacy | source-all | 288 | 0.333333 | 0.015898 | 0.047695 |
| L-P-legacy | CORAL-all | 288 | 0.300000 | 0.017194 | 0.057312 |
| L-P-legacy | generated-all | 2304 | 0.033333 | 0.016560 | 0.496814 |
| L-P-legacy | C-target | 64 | 0.333333 | 0.007751 | 0.023252 |
| F-P | C-source-post | 192 | 0.166667 | 0.007147 | 0.042883 |
| F-P | C-source-CORAL | 192 | 0.166667 | 0.023439 | 0.140632 |
| F-P | C-target | 64 | 0.333333 | 0.017356 | 0.052068 |
| F-P | U-RR | 96 | 0.166667 | 0.012241 | 0.073444 |
| F-P | U-generated | 768 | 0.166667 | 0.016891 | 0.101348 |
| F-RR | C-source-post | 192 | 0.166667 | 0.005974 | 0.035842 |
| F-RR | C-source-CORAL | 192 | 0.166667 | 0.017266 | 0.103595 |
| F-RR | C-target | 64 | 0.333333 | 0.013821 | 0.041463 |
| F-RR | U-RR | 96 | 0.333333 | 0.017742 | 0.053225 |
| F-G | C-source-post | 192 | 0.166667 | 0.008772 | 0.052631 |
| F-G | C-source-CORAL | 192 | 0.166667 | 0.030733 | 0.184397 |
| F-G | C-target | 64 | 0.333333 | 0.025608 | 0.076823 |
| F-G | U-RR | 96 | 0.166667 | 0.012050 | 0.072301 |
| F-G | U-generated | 768 | 0.166667 | 0.036523 | 0.219138 |
| S-4 | source-all | 288 | 0.333333 | 0.022301 | 0.066903 |
| S-4 | CORAL-all | 288 | 0.333333 | 0.025960 | 0.077881 |
| S-4 | C-target | 64 | 0.333333 | 0.012617 | 0.037851 |
| L-P-4 | source-all | 288 | 0.333333 | 0.026325 | 0.078975 |
| L-P-4 | CORAL-all | 288 | 0.300000 | 0.027882 | 0.092940 |
| L-P-4 | generated-all | 2304 | 0.033333 | 0.018900 | 0.567002 |
| L-P-4 | C-target | 64 | 0.333333 | 0.013807 | 0.041422 |
| S-legacy | source-all | 288 | 0.333333 | 0.010526 | 0.031577 |
| S-legacy | CORAL-all | 288 | 0.333333 | 0.014589 | 0.043766 |
| S-legacy | C-target | 64 | 0.333333 | 0.006607 | 0.019820 |
| L-P-legacy | source-all | 288 | 0.333333 | 0.014119 | 0.042358 |
| L-P-legacy | CORAL-all | 288 | 0.300000 | 0.018003 | 0.060009 |
| L-P-legacy | generated-all | 2304 | 0.033333 | 0.017769 | 0.533062 |
| L-P-legacy | C-target | 64 | 0.333333 | 0.008439 | 0.025318 |
| F-P | C-source-post | 192 | 0.166667 | 0.004782 | 0.028695 |
| F-P | C-source-CORAL | 192 | 0.166667 | 0.019842 | 0.119052 |
| F-P | C-target | 64 | 0.333333 | 0.016382 | 0.049147 |
| F-P | U-RR | 96 | 0.166667 | 0.015031 | 0.090183 |
| F-P | U-generated | 768 | 0.166667 | 0.014708 | 0.088249 |
| F-RR | C-source-post | 192 | 0.166667 | 0.003998 | 0.023989 |
| F-RR | C-source-CORAL | 192 | 0.166667 | 0.014975 | 0.089847 |
| F-RR | C-target | 64 | 0.333333 | 0.013555 | 0.040665 |
| F-RR | U-RR | 96 | 0.333333 | 0.019228 | 0.057683 |
| F-G | C-source-post | 192 | 0.166667 | 0.005662 | 0.033970 |
| F-G | C-source-CORAL | 192 | 0.166667 | 0.025147 | 0.150882 |
| F-G | C-target | 64 | 0.333333 | 0.021989 | 0.065966 |
| F-G | U-RR | 96 | 0.166667 | 0.018349 | 0.110091 |
| F-G | U-generated | 768 | 0.166667 | 0.030718 | 0.184305 |
| S-4 | source-all | 288 | 0.333333 | 0.019799 | 0.059396 |
| S-4 | CORAL-all | 288 | 0.333333 | 0.026057 | 0.078170 |
| S-4 | C-target | 64 | 0.333333 | 0.012776 | 0.038327 |
| L-P-4 | source-all | 288 | 0.333333 | 0.024017 | 0.072051 |
| L-P-4 | CORAL-all | 288 | 0.300000 | 0.028842 | 0.096140 |
| L-P-4 | generated-all | 2304 | 0.033333 | 0.020936 | 0.628090 |
| L-P-4 | C-target | 64 | 0.333333 | 0.014988 | 0.044965 |
| S-legacy | source-all | 288 | 0.333333 | 0.010840 | 0.032519 |
| S-legacy | CORAL-all | 288 | 0.333333 | 0.015022 | 0.045066 |
| S-legacy | C-target | 64 | 0.333333 | 0.006907 | 0.020722 |
| L-P-legacy | source-all | 288 | 0.333333 | 0.014875 | 0.044624 |
| L-P-legacy | CORAL-all | 288 | 0.300000 | 0.018671 | 0.062237 |
| L-P-legacy | generated-all | 2304 | 0.033333 | 0.019280 | 0.578410 |
| L-P-legacy | C-target | 64 | 0.333333 | 0.008888 | 0.026664 |
| F-P | C-source-post | 192 | 0.166667 | 0.007681 | 0.046086 |
| F-P | C-source-CORAL | 192 | 0.166667 | 0.025043 | 0.150257 |
| F-P | C-target | 64 | 0.333333 | 0.020487 | 0.061460 |
| F-P | U-RR | 96 | 0.166667 | 0.010408 | 0.062447 |
| F-P | U-generated | 768 | 0.166667 | 0.018805 | 0.112833 |
| F-RR | C-source-post | 192 | 0.166667 | 0.006157 | 0.036940 |
| F-RR | C-source-CORAL | 192 | 0.166667 | 0.018280 | 0.109679 |
| F-RR | C-target | 64 | 0.333333 | 0.014729 | 0.044186 |
| F-RR | U-RR | 96 | 0.333333 | 0.015746 | 0.047238 |
| F-G | C-source-post | 192 | 0.166667 | 0.009012 | 0.054069 |
| F-G | C-source-CORAL | 192 | 0.166667 | 0.029659 | 0.177955 |
| F-G | C-target | 64 | 0.333333 | 0.029193 | 0.087578 |
| F-G | U-RR | 96 | 0.166667 | 0.010922 | 0.065535 |
| F-G | U-generated | 768 | 0.166667 | 0.036166 | 0.216994 |
| S-4 | source-all | 288 | 0.333333 | 0.020194 | 0.060581 |
| S-4 | CORAL-all | 288 | 0.333333 | 0.026270 | 0.078811 |
| S-4 | C-target | 64 | 0.333333 | 0.013509 | 0.040527 |
| L-P-4 | source-all | 288 | 0.333333 | 0.024771 | 0.074312 |
| L-P-4 | CORAL-all | 288 | 0.300000 | 0.029008 | 0.096695 |
| L-P-4 | generated-all | 2304 | 0.033333 | 0.022204 | 0.666121 |
| L-P-4 | C-target | 64 | 0.333333 | 0.016012 | 0.048037 |
| S-legacy | source-all | 288 | 0.333333 | 0.011111 | 0.033334 |
| S-legacy | CORAL-all | 288 | 0.333333 | 0.012159 | 0.036477 |
| S-legacy | C-target | 64 | 0.333333 | 0.006400 | 0.019199 |
| L-P-legacy | source-all | 288 | 0.333333 | 0.014027 | 0.042080 |
| L-P-legacy | CORAL-all | 288 | 0.300000 | 0.014582 | 0.048607 |
| L-P-legacy | generated-all | 2304 | 0.033333 | 0.016051 | 0.481518 |
| L-P-legacy | C-target | 64 | 0.333333 | 0.008114 | 0.024343 |
| F-P | C-source-post | 192 | 0.166667 | 0.006181 | 0.037088 |
| F-P | C-source-CORAL | 192 | 0.166667 | 0.019105 | 0.114628 |
| F-P | C-target | 64 | 0.333333 | 0.017997 | 0.053990 |
| F-P | U-RR | 96 | 0.166667 | 0.008945 | 0.053671 |
| F-P | U-generated | 768 | 0.166667 | 0.014089 | 0.084533 |
| F-RR | C-source-post | 192 | 0.166667 | 0.005093 | 0.030557 |
| F-RR | C-source-CORAL | 192 | 0.166667 | 0.014111 | 0.084666 |
| F-RR | C-target | 64 | 0.333333 | 0.013857 | 0.041572 |
| F-RR | U-RR | 96 | 0.333333 | 0.014271 | 0.042812 |
| F-G | C-source-post | 192 | 0.166667 | 0.008315 | 0.049892 |
| F-G | C-source-CORAL | 192 | 0.166667 | 0.025994 | 0.155964 |
| F-G | C-target | 64 | 0.333333 | 0.025615 | 0.076845 |
| F-G | U-RR | 96 | 0.166667 | 0.007884 | 0.047306 |
| F-G | U-generated | 768 | 0.166667 | 0.032582 | 0.195494 |
| S-4 | source-all | 288 | 0.333333 | 0.019914 | 0.059741 |
| S-4 | CORAL-all | 288 | 0.333333 | 0.021848 | 0.065544 |
| S-4 | C-target | 64 | 0.333333 | 0.013150 | 0.039449 |
| L-P-4 | source-all | 288 | 0.333333 | 0.023270 | 0.069809 |
| L-P-4 | CORAL-all | 288 | 0.300000 | 0.023654 | 0.078846 |
| L-P-4 | generated-all | 2304 | 0.033333 | 0.019056 | 0.571687 |
| L-P-4 | C-target | 64 | 0.333333 | 0.015410 | 0.046229 |
| S-legacy | source-all | 288 | 0.333333 | 0.020897 | 0.062692 |
| S-legacy | CORAL-all | 288 | 0.333333 | 0.029044 | 0.087131 |
| S-legacy | C-target | 64 | 0.333333 | 0.016022 | 0.048067 |
| S-4 | source-all | 288 | 0.333333 | 0.020897 | 0.062692 |
| S-4 | CORAL-all | 288 | 0.333333 | 0.029044 | 0.087131 |
| S-4 | C-target | 64 | 0.333333 | 0.016022 | 0.048067 |
| L-P-legacy | source-all | 288 | 0.333333 | 0.021677 | 0.065032 |
| L-P-legacy | CORAL-all | 288 | 0.300000 | 0.027937 | 0.093122 |
| L-P-legacy | generated-all | 2304 | 0.033333 | 0.009271 | 0.278119 |
| L-P-legacy | C-target | 64 | 0.333333 | 0.017795 | 0.053384 |
| L-P-4 | source-all | 288 | 0.333333 | 0.021677 | 0.065032 |
| L-P-4 | CORAL-all | 288 | 0.300000 | 0.027937 | 0.093122 |
| L-P-4 | generated-all | 2304 | 0.033333 | 0.009271 | 0.278119 |
| L-P-4 | C-target | 64 | 0.333333 | 0.017795 | 0.053384 |
| F-P | C-source-post | 192 | 0.166667 | 0.013617 | 0.081705 |
| F-P | C-source-CORAL | 192 | 0.166667 | 0.026024 | 0.156143 |
| F-P | C-target | 64 | 0.333333 | 0.018253 | 0.054760 |
| F-P | U-RR | 96 | 0.166667 | 0.005255 | 0.031530 |
| F-P | U-generated | 768 | 0.166667 | 0.005583 | 0.033501 |
| F-RR | C-source-post | 192 | 0.166667 | 0.013497 | 0.080981 |
| F-RR | C-source-CORAL | 192 | 0.166667 | 0.025047 | 0.150282 |
| F-RR | C-target | 64 | 0.333333 | 0.016668 | 0.050004 |
| F-RR | U-RR | 96 | 0.333333 | 0.009062 | 0.027186 |
| F-G | C-source-post | 192 | 0.166667 | 0.015922 | 0.095530 |
| F-G | C-source-CORAL | 192 | 0.166667 | 0.032829 | 0.196974 |
| F-G | C-target | 64 | 0.333333 | 0.022222 | 0.066667 |
| F-G | U-RR | 96 | 0.166667 | 0.004490 | 0.026942 |
| F-G | U-generated | 768 | 0.166667 | 0.016407 | 0.098441 |
| S-legacy | source-all | 288 | 0.333333 | 0.021721 | 0.065163 |
| S-legacy | CORAL-all | 288 | 0.333333 | 0.030836 | 0.092508 |
| S-legacy | C-target | 64 | 0.333333 | 0.009998 | 0.029993 |
| S-4 | source-all | 288 | 0.333333 | 0.021721 | 0.065163 |
| S-4 | CORAL-all | 288 | 0.333333 | 0.030836 | 0.092508 |
| S-4 | C-target | 64 | 0.333333 | 0.009998 | 0.029993 |
| L-P-legacy | source-all | 288 | 0.333333 | 0.022884 | 0.068653 |
| L-P-legacy | CORAL-all | 288 | 0.300000 | 0.031204 | 0.104014 |
| L-P-legacy | generated-all | 2304 | 0.033333 | 0.010535 | 0.316036 |
| L-P-legacy | C-target | 64 | 0.333333 | 0.011242 | 0.033725 |
| L-P-4 | source-all | 288 | 0.333333 | 0.022884 | 0.068653 |
| L-P-4 | CORAL-all | 288 | 0.300000 | 0.031204 | 0.104014 |
| L-P-4 | generated-all | 2304 | 0.033333 | 0.010535 | 0.316036 |
| L-P-4 | C-target | 64 | 0.333333 | 0.011242 | 0.033725 |
| F-P | C-source-post | 192 | 0.166667 | 0.004228 | 0.025367 |
| F-P | C-source-CORAL | 192 | 0.166667 | 0.019270 | 0.115618 |
| F-P | C-target | 64 | 0.333333 | 0.012232 | 0.036697 |
| F-P | U-RR | 96 | 0.166667 | 0.013519 | 0.081116 |
| F-P | U-generated | 768 | 0.166667 | 0.013748 | 0.082487 |
| F-RR | C-source-post | 192 | 0.166667 | 0.003869 | 0.023214 |
| F-RR | C-source-CORAL | 192 | 0.166667 | 0.016517 | 0.099104 |
| F-RR | C-target | 64 | 0.333333 | 0.010391 | 0.031174 |
| F-RR | U-RR | 96 | 0.333333 | 0.016408 | 0.049223 |
| F-G | C-source-post | 192 | 0.166667 | 0.005581 | 0.033487 |
| F-G | C-source-CORAL | 192 | 0.166667 | 0.030300 | 0.181799 |
| F-G | C-target | 64 | 0.333333 | 0.017965 | 0.053895 |
| F-G | U-RR | 96 | 0.166667 | 0.021841 | 0.131048 |
| F-G | U-generated | 768 | 0.166667 | 0.033923 | 0.203538 |
| S-legacy | source-all | 288 | 0.333333 | 0.023375 | 0.070126 |
| S-legacy | CORAL-all | 288 | 0.333333 | 0.027870 | 0.083611 |
| S-legacy | C-target | 64 | 0.333333 | 0.010841 | 0.032524 |
| S-4 | source-all | 288 | 0.333333 | 0.023375 | 0.070126 |
| S-4 | CORAL-all | 288 | 0.333333 | 0.027870 | 0.083611 |
| S-4 | C-target | 64 | 0.333333 | 0.010841 | 0.032524 |
| L-P-legacy | source-all | 288 | 0.333333 | 0.024538 | 0.073613 |
| L-P-legacy | CORAL-all | 288 | 0.300000 | 0.028172 | 0.093907 |
| L-P-legacy | generated-all | 2304 | 0.033333 | 0.010878 | 0.326327 |
| L-P-legacy | C-target | 64 | 0.333333 | 0.012919 | 0.038756 |
| L-P-4 | source-all | 288 | 0.333333 | 0.024538 | 0.073613 |
| L-P-4 | CORAL-all | 288 | 0.300000 | 0.028172 | 0.093907 |
| L-P-4 | generated-all | 2304 | 0.033333 | 0.010878 | 0.326327 |
| L-P-4 | C-target | 64 | 0.333333 | 0.012919 | 0.038756 |
| F-P | C-source-post | 192 | 0.166667 | 0.005850 | 0.035102 |
| F-P | C-source-CORAL | 192 | 0.166667 | 0.021655 | 0.129931 |
| F-P | C-target | 64 | 0.333333 | 0.015469 | 0.046406 |
| F-P | U-RR | 96 | 0.166667 | 0.008719 | 0.052316 |
| F-P | U-generated | 768 | 0.166667 | 0.012151 | 0.072909 |
| F-RR | C-source-post | 192 | 0.166667 | 0.005911 | 0.035468 |
| F-RR | C-source-CORAL | 192 | 0.166667 | 0.018976 | 0.113856 |
| F-RR | C-target | 64 | 0.333333 | 0.011602 | 0.034805 |
| F-RR | U-RR | 96 | 0.333333 | 0.014872 | 0.044616 |
| F-G | C-source-post | 192 | 0.166667 | 0.008367 | 0.050205 |
| F-G | C-source-CORAL | 192 | 0.166667 | 0.033884 | 0.203305 |
| F-G | C-target | 64 | 0.333333 | 0.024446 | 0.073337 |
| F-G | U-RR | 96 | 0.166667 | 0.008961 | 0.053764 |
| F-G | U-generated | 768 | 0.166667 | 0.036757 | 0.220540 |
| S-legacy | source-all | 288 | 0.333333 | 0.020518 | 0.061553 |
| S-legacy | CORAL-all | 288 | 0.333333 | 0.027609 | 0.082828 |
| S-legacy | C-target | 64 | 0.333333 | 0.020381 | 0.061144 |
| S-4 | source-all | 288 | 0.333333 | 0.020518 | 0.061553 |
| S-4 | CORAL-all | 288 | 0.333333 | 0.027609 | 0.082828 |
| S-4 | C-target | 64 | 0.333333 | 0.020381 | 0.061144 |
| L-P-legacy | source-all | 288 | 0.333333 | 0.023848 | 0.071544 |
| L-P-legacy | CORAL-all | 288 | 0.300000 | 0.029119 | 0.097064 |
| L-P-legacy | generated-all | 2304 | 0.033333 | 0.019046 | 0.571368 |
| L-P-legacy | C-target | 64 | 0.333333 | 0.022324 | 0.066972 |
| L-P-4 | source-all | 288 | 0.333333 | 0.023848 | 0.071544 |
| L-P-4 | CORAL-all | 288 | 0.300000 | 0.029119 | 0.097064 |
| L-P-4 | generated-all | 2304 | 0.033333 | 0.019046 | 0.571368 |
| L-P-4 | C-target | 64 | 0.333333 | 0.022324 | 0.066972 |
| F-P | C-source-post | 192 | 0.166667 | 0.015349 | 0.092092 |
| F-P | C-source-CORAL | 192 | 0.166667 | 0.026447 | 0.158682 |
| F-P | C-target | 64 | 0.333333 | 0.023444 | 0.070331 |
| F-P | U-RR | 96 | 0.166667 | 0.004255 | 0.025532 |
| F-P | U-generated | 768 | 0.166667 | 0.009784 | 0.058705 |
| F-RR | C-source-post | 192 | 0.166667 | 0.014190 | 0.085138 |
| F-RR | C-source-CORAL | 192 | 0.166667 | 0.022676 | 0.136054 |
| F-RR | C-target | 64 | 0.333333 | 0.020657 | 0.061970 |
| F-RR | U-RR | 96 | 0.333333 | 0.008274 | 0.024823 |
| F-G | C-source-post | 192 | 0.166667 | 0.017194 | 0.103164 |
| F-G | C-source-CORAL | 192 | 0.166667 | 0.029516 | 0.177097 |
| F-G | C-target | 64 | 0.333333 | 0.025504 | 0.076513 |
| F-G | U-RR | 96 | 0.166667 | 0.003586 | 0.021515 |
| F-G | U-generated | 768 | 0.166667 | 0.017039 | 0.102236 |
| S-legacy | source-all | 288 | 0.333333 | 0.022157 | 0.066470 |
| S-legacy | CORAL-all | 288 | 0.333333 | 0.028888 | 0.086665 |
| S-legacy | C-target | 64 | 0.333333 | 0.012928 | 0.038784 |
| S-4 | source-all | 288 | 0.333333 | 0.022157 | 0.066470 |
| S-4 | CORAL-all | 288 | 0.333333 | 0.028888 | 0.086665 |
| S-4 | C-target | 64 | 0.333333 | 0.012928 | 0.038784 |
| L-P-legacy | source-all | 288 | 0.333333 | 0.025672 | 0.077015 |
| L-P-legacy | CORAL-all | 288 | 0.300000 | 0.030864 | 0.102881 |
| L-P-legacy | generated-all | 2304 | 0.033333 | 0.019414 | 0.582420 |
| L-P-legacy | C-target | 64 | 0.333333 | 0.014888 | 0.044663 |
| L-P-4 | source-all | 288 | 0.333333 | 0.025672 | 0.077015 |
| L-P-4 | CORAL-all | 288 | 0.300000 | 0.030864 | 0.102881 |
| L-P-4 | generated-all | 2304 | 0.033333 | 0.019414 | 0.582420 |
| L-P-4 | C-target | 64 | 0.333333 | 0.014888 | 0.044663 |
| F-P | C-source-post | 192 | 0.166667 | 0.005313 | 0.031879 |
| F-P | C-source-CORAL | 192 | 0.166667 | 0.020926 | 0.125554 |
| F-P | C-target | 64 | 0.333333 | 0.017072 | 0.051215 |
| F-P | U-RR | 96 | 0.166667 | 0.015727 | 0.094362 |
| F-P | U-generated | 768 | 0.166667 | 0.015441 | 0.092645 |
| F-RR | C-source-post | 192 | 0.166667 | 0.004407 | 0.026442 |
| F-RR | C-source-CORAL | 192 | 0.166667 | 0.016189 | 0.097133 |
| F-RR | C-target | 64 | 0.333333 | 0.013649 | 0.040946 |
| F-RR | U-RR | 96 | 0.333333 | 0.020995 | 0.062986 |
| F-G | C-source-post | 192 | 0.166667 | 0.006240 | 0.037441 |
| F-G | C-source-CORAL | 192 | 0.166667 | 0.027205 | 0.163228 |
| F-G | C-target | 64 | 0.333333 | 0.022781 | 0.068344 |
| F-G | U-RR | 96 | 0.166667 | 0.020923 | 0.125538 |
| F-G | U-generated | 768 | 0.166667 | 0.031491 | 0.188944 |
| S-legacy | source-all | 288 | 0.333333 | 0.022397 | 0.067192 |
| S-legacy | CORAL-all | 288 | 0.333333 | 0.029914 | 0.089743 |
| S-legacy | C-target | 64 | 0.333333 | 0.016204 | 0.048612 |
| S-4 | source-all | 288 | 0.333333 | 0.022397 | 0.067192 |
| S-4 | CORAL-all | 288 | 0.333333 | 0.029914 | 0.089743 |
| S-4 | C-target | 64 | 0.333333 | 0.016204 | 0.048612 |
| L-P-legacy | source-all | 288 | 0.333333 | 0.025824 | 0.077473 |
| L-P-legacy | CORAL-all | 288 | 0.300000 | 0.031475 | 0.104915 |
| L-P-legacy | generated-all | 2304 | 0.033333 | 0.019552 | 0.586562 |
| L-P-legacy | C-target | 64 | 0.333333 | 0.018143 | 0.054428 |
| L-P-4 | source-all | 288 | 0.333333 | 0.025824 | 0.077473 |
| L-P-4 | CORAL-all | 288 | 0.300000 | 0.031475 | 0.104915 |
| L-P-4 | generated-all | 2304 | 0.033333 | 0.019552 | 0.586562 |
| L-P-4 | C-target | 64 | 0.333333 | 0.018143 | 0.054428 |
| F-P | C-source-post | 192 | 0.166667 | 0.017380 | 0.104279 |
| F-P | C-source-CORAL | 192 | 0.166667 | 0.028142 | 0.168852 |
| F-P | C-target | 64 | 0.333333 | 0.018871 | 0.056614 |
| F-P | U-RR | 96 | 0.166667 | 0.006537 | 0.039220 |
| F-P | U-generated | 768 | 0.166667 | 0.010183 | 0.061100 |
| F-RR | C-source-post | 192 | 0.166667 | 0.015632 | 0.093793 |
| F-RR | C-source-CORAL | 192 | 0.166667 | 0.023854 | 0.143126 |
| F-RR | C-target | 64 | 0.333333 | 0.016785 | 0.050354 |
| F-RR | U-RR | 96 | 0.333333 | 0.010920 | 0.032761 |
| F-G | C-source-post | 192 | 0.166667 | 0.019208 | 0.115246 |
| F-G | C-source-CORAL | 192 | 0.166667 | 0.031915 | 0.191490 |
| F-G | C-target | 64 | 0.333333 | 0.022391 | 0.067173 |
| F-G | U-RR | 96 | 0.166667 | 0.006010 | 0.036058 |
| F-G | U-generated | 768 | 0.166667 | 0.019682 | 0.118090 |
| S-legacy | source-all | 288 | 0.333333 | 0.024929 | 0.074786 |
| S-legacy | CORAL-all | 288 | 0.333333 | 0.034069 | 0.102208 |
| S-legacy | C-target | 64 | 0.333333 | 0.012472 | 0.037416 |
| S-4 | source-all | 288 | 0.333333 | 0.024929 | 0.074786 |
| S-4 | CORAL-all | 288 | 0.333333 | 0.034069 | 0.102208 |
| S-4 | C-target | 64 | 0.333333 | 0.012472 | 0.037416 |
| L-P-legacy | source-all | 288 | 0.333333 | 0.028682 | 0.086047 |
| L-P-legacy | CORAL-all | 288 | 0.300000 | 0.035597 | 0.118656 |
| L-P-legacy | generated-all | 2304 | 0.033333 | 0.020935 | 0.628056 |
| L-P-legacy | C-target | 64 | 0.333333 | 0.014033 | 0.042099 |
| L-P-4 | source-all | 288 | 0.333333 | 0.028682 | 0.086047 |
| L-P-4 | CORAL-all | 288 | 0.300000 | 0.035597 | 0.118656 |
| L-P-4 | generated-all | 2304 | 0.033333 | 0.020935 | 0.628056 |
| L-P-4 | C-target | 64 | 0.333333 | 0.014033 | 0.042099 |
| F-P | C-source-post | 192 | 0.166667 | 0.007221 | 0.043328 |
| F-P | C-source-CORAL | 192 | 0.166667 | 0.023530 | 0.141177 |
| F-P | C-target | 64 | 0.333333 | 0.017072 | 0.051217 |
| F-P | U-RR | 96 | 0.166667 | 0.019333 | 0.115998 |
| F-P | U-generated | 768 | 0.166667 | 0.021497 | 0.128984 |
| F-RR | C-source-post | 192 | 0.166667 | 0.006599 | 0.039592 |
| F-RR | C-source-CORAL | 192 | 0.166667 | 0.018712 | 0.112270 |
| F-RR | C-target | 64 | 0.333333 | 0.013148 | 0.039443 |
| F-RR | U-RR | 96 | 0.333333 | 0.025474 | 0.076423 |
| F-G | C-source-post | 192 | 0.166667 | 0.008057 | 0.048345 |
| F-G | C-source-CORAL | 192 | 0.166667 | 0.028587 | 0.171520 |
| F-G | C-target | 64 | 0.333333 | 0.023072 | 0.069216 |
| F-G | U-RR | 96 | 0.166667 | 0.024930 | 0.149579 |
| F-G | U-generated | 768 | 0.166667 | 0.035227 | 0.211363 |
| S-legacy | source-all | 288 | 0.333333 | 0.025300 | 0.075899 |
| S-legacy | CORAL-all | 288 | 0.333333 | 0.031485 | 0.094454 |
| S-legacy | C-target | 64 | 0.333333 | 0.011785 | 0.035354 |
| S-4 | source-all | 288 | 0.333333 | 0.025300 | 0.075899 |
| S-4 | CORAL-all | 288 | 0.333333 | 0.031485 | 0.094454 |
| S-4 | C-target | 64 | 0.333333 | 0.011785 | 0.035354 |
| L-P-legacy | source-all | 288 | 0.333333 | 0.029003 | 0.087010 |
| L-P-legacy | CORAL-all | 288 | 0.300000 | 0.032444 | 0.108146 |
| L-P-legacy | generated-all | 2304 | 0.033333 | 0.019335 | 0.580040 |
| L-P-legacy | C-target | 64 | 0.333333 | 0.013392 | 0.040176 |
| L-P-4 | source-all | 288 | 0.333333 | 0.029003 | 0.087010 |
| L-P-4 | CORAL-all | 288 | 0.300000 | 0.032444 | 0.108146 |
| L-P-4 | generated-all | 2304 | 0.033333 | 0.019335 | 0.580040 |
| L-P-4 | C-target | 64 | 0.333333 | 0.013392 | 0.040176 |
| F-P | C-source-post | 192 | 0.166667 | 0.007644 | 0.045867 |
| F-P | C-source-CORAL | 192 | 0.166667 | 0.027029 | 0.162173 |
| F-P | C-target | 64 | 0.333333 | 0.016316 | 0.048949 |
| F-P | U-RR | 96 | 0.166667 | 0.012176 | 0.073057 |
| F-P | U-generated | 768 | 0.166667 | 0.018453 | 0.110717 |
| F-RR | C-source-post | 192 | 0.166667 | 0.006281 | 0.037685 |
| F-RR | C-source-CORAL | 192 | 0.166667 | 0.021545 | 0.129273 |
| F-RR | C-target | 64 | 0.333333 | 0.012322 | 0.036965 |
| F-RR | U-RR | 96 | 0.333333 | 0.019071 | 0.057214 |
| F-G | C-source-post | 192 | 0.166667 | 0.009199 | 0.055197 |
| F-G | C-source-CORAL | 192 | 0.166667 | 0.031306 | 0.187833 |
| F-G | C-target | 64 | 0.333333 | 0.023546 | 0.070639 |
| F-G | U-RR | 96 | 0.166667 | 0.013119 | 0.078716 |
| F-G | U-generated | 768 | 0.166667 | 0.034093 | 0.204560 |
| S-legacy | source-all | 288 | 0.333333 | 0.019577 | 0.058732 |
| S-legacy | CORAL-all | 288 | 0.333333 | 0.029072 | 0.087216 |
| S-legacy | C-target | 64 | 0.333333 | 0.023190 | 0.069569 |
| S-4 | source-all | 288 | 0.333333 | 0.019577 | 0.058732 |
| S-4 | CORAL-all | 288 | 0.333333 | 0.029072 | 0.087216 |
| S-4 | C-target | 64 | 0.333333 | 0.023190 | 0.069569 |
| L-P-legacy | source-all | 288 | 0.333333 | 0.024067 | 0.072201 |
| L-P-legacy | CORAL-all | 288 | 0.300000 | 0.031636 | 0.105455 |
| L-P-legacy | generated-all | 2304 | 0.033333 | 0.029149 | 0.874467 |
| L-P-legacy | C-target | 64 | 0.333333 | 0.028130 | 0.084390 |
| L-P-4 | source-all | 288 | 0.333333 | 0.024067 | 0.072201 |
| L-P-4 | CORAL-all | 288 | 0.300000 | 0.031636 | 0.105455 |
| L-P-4 | generated-all | 2304 | 0.033333 | 0.029149 | 0.874467 |
| L-P-4 | C-target | 64 | 0.333333 | 0.028130 | 0.084390 |
| F-P | C-source-post | 192 | 0.166667 | 0.013308 | 0.079848 |
| F-P | C-source-CORAL | 192 | 0.166667 | 0.027717 | 0.166300 |
| F-P | C-target | 64 | 0.333333 | 0.028976 | 0.086929 |
| F-P | U-RR | 96 | 0.166667 | 0.005456 | 0.032737 |
| F-P | U-generated | 768 | 0.166667 | 0.012745 | 0.076473 |
| F-RR | C-source-post | 192 | 0.166667 | 0.011766 | 0.070597 |
| F-RR | C-source-CORAL | 192 | 0.166667 | 0.023417 | 0.140502 |
| F-RR | C-target | 64 | 0.333333 | 0.023639 | 0.070916 |
| F-RR | U-RR | 96 | 0.333333 | 0.009538 | 0.028614 |
| F-G | C-source-post | 192 | 0.166667 | 0.013850 | 0.083099 |
| F-G | C-source-CORAL | 192 | 0.166667 | 0.030466 | 0.182799 |
| F-G | C-target | 64 | 0.333333 | 0.031350 | 0.094051 |
| F-G | U-RR | 96 | 0.166667 | 0.005721 | 0.034326 |
| F-G | U-generated | 768 | 0.166667 | 0.019041 | 0.114249 |
| S-legacy | source-all | 288 | 0.333333 | 0.019968 | 0.059904 |
| S-legacy | CORAL-all | 288 | 0.333333 | 0.028395 | 0.085184 |
| S-legacy | C-target | 64 | 0.333333 | 0.010435 | 0.031305 |
| S-4 | source-all | 288 | 0.333333 | 0.019968 | 0.059904 |
| S-4 | CORAL-all | 288 | 0.333333 | 0.028395 | 0.085184 |
| S-4 | C-target | 64 | 0.333333 | 0.010435 | 0.031305 |
| L-P-legacy | source-all | 288 | 0.333333 | 0.024790 | 0.074371 |
| L-P-legacy | CORAL-all | 288 | 0.300000 | 0.031855 | 0.106184 |
| L-P-legacy | generated-all | 2304 | 0.033333 | 0.029450 | 0.883495 |
| L-P-legacy | C-target | 64 | 0.333333 | 0.013151 | 0.039454 |
| L-P-4 | source-all | 288 | 0.333333 | 0.024790 | 0.074371 |
| L-P-4 | CORAL-all | 288 | 0.300000 | 0.031855 | 0.106184 |
| L-P-4 | generated-all | 2304 | 0.033333 | 0.029450 | 0.883495 |
| L-P-4 | C-target | 64 | 0.333333 | 0.013151 | 0.039454 |
| F-P | C-source-post | 192 | 0.166667 | 0.006221 | 0.037323 |
| F-P | C-source-CORAL | 192 | 0.166667 | 0.023658 | 0.141947 |
| F-P | C-target | 64 | 0.333333 | 0.019027 | 0.057081 |
| F-P | U-RR | 96 | 0.166667 | 0.015045 | 0.090270 |
| F-P | U-generated | 768 | 0.166667 | 0.023513 | 0.141079 |
| F-RR | C-source-post | 192 | 0.166667 | 0.005105 | 0.030632 |
| F-RR | C-source-CORAL | 192 | 0.166667 | 0.017293 | 0.103756 |
| F-RR | C-target | 64 | 0.333333 | 0.012543 | 0.037630 |
| F-RR | U-RR | 96 | 0.333333 | 0.019202 | 0.057605 |
| F-G | C-source-post | 192 | 0.166667 | 0.006945 | 0.041668 |
| F-G | C-source-CORAL | 192 | 0.166667 | 0.027538 | 0.165227 |
| F-G | C-target | 64 | 0.333333 | 0.023798 | 0.071394 |
| F-G | U-RR | 96 | 0.166667 | 0.020260 | 0.121562 |
| F-G | U-generated | 768 | 0.166667 | 0.035903 | 0.215418 |
| S-legacy | source-all | 288 | 0.333333 | 0.020893 | 0.062679 |
| S-legacy | CORAL-all | 288 | 0.333333 | 0.030249 | 0.090747 |
| S-legacy | C-target | 64 | 0.333333 | 0.015315 | 0.045946 |
| S-4 | source-all | 288 | 0.333333 | 0.020893 | 0.062679 |
| S-4 | CORAL-all | 288 | 0.333333 | 0.030249 | 0.090747 |
| S-4 | C-target | 64 | 0.333333 | 0.015315 | 0.045946 |
| L-P-legacy | source-all | 288 | 0.333333 | 0.025544 | 0.076633 |
| L-P-legacy | CORAL-all | 288 | 0.300000 | 0.033140 | 0.110468 |
| L-P-legacy | generated-all | 2304 | 0.033333 | 0.034176 | 1.025285 |
| L-P-legacy | C-target | 64 | 0.333333 | 0.020654 | 0.061961 |
| L-P-4 | source-all | 288 | 0.333333 | 0.025544 | 0.076633 |
| L-P-4 | CORAL-all | 288 | 0.300000 | 0.033140 | 0.110468 |
| L-P-4 | generated-all | 2304 | 0.033333 | 0.034176 | 1.025285 |
| L-P-4 | C-target | 64 | 0.333333 | 0.020654 | 0.061961 |
| F-P | C-source-post | 192 | 0.166667 | 0.004774 | 0.028643 |
| F-P | C-source-CORAL | 192 | 0.166667 | 0.027663 | 0.165976 |
| F-P | C-target | 64 | 0.333333 | 0.023793 | 0.071379 |
| F-P | U-RR | 96 | 0.166667 | 0.010495 | 0.062969 |
| F-P | U-generated | 768 | 0.166667 | 0.021834 | 0.131005 |
| F-RR | C-source-post | 192 | 0.166667 | 0.003853 | 0.023115 |
| F-RR | C-source-CORAL | 192 | 0.166667 | 0.020243 | 0.121456 |
| F-RR | C-target | 64 | 0.333333 | 0.015566 | 0.046698 |
| F-RR | U-RR | 96 | 0.333333 | 0.016981 | 0.050943 |
| F-G | C-source-post | 192 | 0.166667 | 0.006529 | 0.039176 |
| F-G | C-source-CORAL | 192 | 0.166667 | 0.035429 | 0.212571 |
| F-G | C-target | 64 | 0.333333 | 0.035129 | 0.105386 |
| F-G | U-RR | 96 | 0.166667 | 0.012180 | 0.073083 |
| F-G | U-generated | 768 | 0.166667 | 0.040847 | 0.245081 |
| S-legacy | source-all | 288 | 0.333333 | 0.019924 | 0.059772 |
| S-legacy | CORAL-all | 288 | 0.333333 | 0.029069 | 0.087206 |
| S-legacy | C-target | 64 | 0.333333 | 0.015527 | 0.046581 |
| S-4 | source-all | 288 | 0.333333 | 0.019924 | 0.059772 |
| S-4 | CORAL-all | 288 | 0.333333 | 0.029069 | 0.087206 |
| S-4 | C-target | 64 | 0.333333 | 0.015527 | 0.046581 |
| L-P-legacy | source-all | 288 | 0.333333 | 0.021113 | 0.063339 |
| L-P-legacy | CORAL-all | 288 | 0.300000 | 0.028485 | 0.094950 |
| L-P-legacy | generated-all | 2304 | 0.033333 | 0.009562 | 0.286845 |
| L-P-legacy | C-target | 64 | 0.333333 | 0.016551 | 0.049652 |
| L-P-4 | source-all | 288 | 0.333333 | 0.021113 | 0.063339 |
| L-P-4 | CORAL-all | 288 | 0.300000 | 0.028485 | 0.094950 |
| L-P-4 | generated-all | 2304 | 0.033333 | 0.009562 | 0.286845 |
| L-P-4 | C-target | 64 | 0.333333 | 0.016551 | 0.049652 |
| F-P | C-source-post | 192 | 0.166667 | 0.013110 | 0.078662 |
| F-P | C-source-CORAL | 192 | 0.166667 | 0.027079 | 0.162472 |
| F-P | C-target | 64 | 0.333333 | 0.017410 | 0.052231 |
| F-P | U-RR | 96 | 0.166667 | 0.004617 | 0.027701 |
| F-P | U-generated | 768 | 0.166667 | 0.005238 | 0.031428 |
| F-RR | C-source-post | 192 | 0.166667 | 0.012586 | 0.075515 |
| F-RR | C-source-CORAL | 192 | 0.166667 | 0.025243 | 0.151459 |
| F-RR | C-target | 64 | 0.333333 | 0.016052 | 0.048156 |
| F-RR | U-RR | 96 | 0.333333 | 0.008251 | 0.024754 |
| F-G | C-source-post | 192 | 0.166667 | 0.015442 | 0.092653 |
| F-G | C-source-CORAL | 192 | 0.166667 | 0.034293 | 0.205757 |
| F-G | C-target | 64 | 0.333333 | 0.021956 | 0.065869 |
| F-G | U-RR | 96 | 0.166667 | 0.003630 | 0.021781 |
| F-G | U-generated | 768 | 0.166667 | 0.017500 | 0.104998 |
| S-legacy | source-all | 288 | 0.333333 | 0.021163 | 0.063490 |
| S-legacy | CORAL-all | 288 | 0.333333 | 0.033699 | 0.101097 |
| S-legacy | C-target | 64 | 0.333333 | 0.009001 | 0.027003 |
| S-4 | source-all | 288 | 0.333333 | 0.021163 | 0.063490 |
| S-4 | CORAL-all | 288 | 0.333333 | 0.033699 | 0.101097 |
| S-4 | C-target | 64 | 0.333333 | 0.009001 | 0.027003 |
| L-P-legacy | source-all | 288 | 0.333333 | 0.022421 | 0.067264 |
| L-P-legacy | CORAL-all | 288 | 0.300000 | 0.034013 | 0.113377 |
| L-P-legacy | generated-all | 2304 | 0.033333 | 0.010353 | 0.310588 |
| L-P-legacy | C-target | 64 | 0.333333 | 0.010131 | 0.030392 |
| L-P-4 | source-all | 288 | 0.333333 | 0.022421 | 0.067264 |
| L-P-4 | CORAL-all | 288 | 0.300000 | 0.034013 | 0.113377 |
| L-P-4 | generated-all | 2304 | 0.033333 | 0.010353 | 0.310588 |
| L-P-4 | C-target | 64 | 0.333333 | 0.010131 | 0.030392 |
| F-P | C-source-post | 192 | 0.166667 | 0.003454 | 0.020723 |
| F-P | C-source-CORAL | 192 | 0.166667 | 0.020950 | 0.125702 |
| F-P | C-target | 64 | 0.333333 | 0.010760 | 0.032280 |
| F-P | U-RR | 96 | 0.166667 | 0.014887 | 0.089319 |
| F-P | U-generated | 768 | 0.166667 | 0.015544 | 0.093265 |
| F-RR | C-source-post | 192 | 0.166667 | 0.003258 | 0.019546 |
| F-RR | C-source-CORAL | 192 | 0.166667 | 0.017862 | 0.107169 |
| F-RR | C-target | 64 | 0.333333 | 0.009351 | 0.028054 |
| F-RR | U-RR | 96 | 0.333333 | 0.019697 | 0.059090 |
| F-G | C-source-post | 192 | 0.166667 | 0.005306 | 0.031839 |
| F-G | C-source-CORAL | 192 | 0.166667 | 0.034912 | 0.209472 |
| F-G | C-target | 64 | 0.333333 | 0.018218 | 0.054655 |
| F-G | U-RR | 96 | 0.166667 | 0.025393 | 0.152357 |
| F-G | U-generated | 768 | 0.166667 | 0.039933 | 0.239600 |
| S-legacy | source-all | 288 | 0.333333 | 0.021701 | 0.065103 |
| S-legacy | CORAL-all | 288 | 0.333333 | 0.027692 | 0.083075 |
| S-legacy | C-target | 64 | 0.333333 | 0.012518 | 0.037555 |
| S-4 | source-all | 288 | 0.333333 | 0.021701 | 0.065103 |
| S-4 | CORAL-all | 288 | 0.333333 | 0.027692 | 0.083075 |
| S-4 | C-target | 64 | 0.333333 | 0.012518 | 0.037555 |
| L-P-legacy | source-all | 288 | 0.333333 | 0.023466 | 0.070397 |
| L-P-legacy | CORAL-all | 288 | 0.300000 | 0.027450 | 0.091501 |
| L-P-legacy | generated-all | 2304 | 0.033333 | 0.011098 | 0.332955 |
| L-P-legacy | C-target | 64 | 0.333333 | 0.014348 | 0.043043 |
| L-P-4 | source-all | 288 | 0.333333 | 0.023466 | 0.070397 |
| L-P-4 | CORAL-all | 288 | 0.300000 | 0.027450 | 0.091501 |
| L-P-4 | generated-all | 2304 | 0.033333 | 0.011098 | 0.332955 |
| L-P-4 | C-target | 64 | 0.333333 | 0.014348 | 0.043043 |
| F-P | C-source-post | 192 | 0.166667 | 0.007085 | 0.042509 |
| F-P | C-source-CORAL | 192 | 0.166667 | 0.021299 | 0.127791 |
| F-P | C-target | 64 | 0.333333 | 0.015986 | 0.047959 |
| F-P | U-RR | 96 | 0.166667 | 0.007194 | 0.043163 |
| F-P | U-generated | 768 | 0.166667 | 0.010707 | 0.064240 |
| F-RR | C-source-post | 192 | 0.166667 | 0.006564 | 0.039382 |
| F-RR | C-source-CORAL | 192 | 0.166667 | 0.019434 | 0.116602 |
| F-RR | C-target | 64 | 0.333333 | 0.012995 | 0.038984 |
| F-RR | U-RR | 96 | 0.333333 | 0.013131 | 0.039392 |
| F-G | C-source-post | 192 | 0.166667 | 0.009743 | 0.058460 |
| F-G | C-source-CORAL | 192 | 0.166667 | 0.032823 | 0.196937 |
| F-G | C-target | 64 | 0.333333 | 0.027662 | 0.082985 |
| F-G | U-RR | 96 | 0.166667 | 0.007819 | 0.046914 |
| F-G | U-generated | 768 | 0.166667 | 0.034395 | 0.206373 |
| S-legacy | source-all | 288 | 0.333333 | 0.019642 | 0.058925 |
| S-legacy | CORAL-all | 288 | 0.333333 | 0.026392 | 0.079177 |
| S-legacy | C-target | 64 | 0.333333 | 0.018436 | 0.055308 |
| S-4 | source-all | 288 | 0.333333 | 0.019642 | 0.058925 |
| S-4 | CORAL-all | 288 | 0.333333 | 0.026392 | 0.079177 |
| S-4 | C-target | 64 | 0.333333 | 0.018436 | 0.055308 |
| L-P-legacy | source-all | 288 | 0.333333 | 0.024438 | 0.073314 |
| L-P-legacy | CORAL-all | 288 | 0.300000 | 0.029257 | 0.097525 |
| L-P-legacy | generated-all | 2304 | 0.033333 | 0.021613 | 0.648388 |
| L-P-legacy | C-target | 64 | 0.333333 | 0.022129 | 0.066387 |
| L-P-4 | source-all | 288 | 0.333333 | 0.024438 | 0.073314 |
| L-P-4 | CORAL-all | 288 | 0.300000 | 0.029257 | 0.097525 |
| L-P-4 | generated-all | 2304 | 0.033333 | 0.021613 | 0.648388 |
| L-P-4 | C-target | 64 | 0.333333 | 0.022129 | 0.066387 |
| F-P | C-source-post | 192 | 0.166667 | 0.015401 | 0.092407 |
| F-P | C-source-CORAL | 192 | 0.166667 | 0.026541 | 0.159248 |
| F-P | C-target | 64 | 0.333333 | 0.022055 | 0.066166 |
| F-P | U-RR | 96 | 0.166667 | 0.004281 | 0.025688 |
| F-P | U-generated | 768 | 0.166667 | 0.009732 | 0.058393 |
| F-RR | C-source-post | 192 | 0.166667 | 0.013954 | 0.083722 |
| F-RR | C-source-CORAL | 192 | 0.166667 | 0.021970 | 0.131822 |
| F-RR | C-target | 64 | 0.333333 | 0.018882 | 0.056646 |
| F-RR | U-RR | 96 | 0.333333 | 0.007928 | 0.023784 |
| F-G | C-source-post | 192 | 0.166667 | 0.016504 | 0.099024 |
| F-G | C-source-CORAL | 192 | 0.166667 | 0.029435 | 0.176609 |
| F-G | C-target | 64 | 0.333333 | 0.024218 | 0.072653 |
| F-G | U-RR | 96 | 0.166667 | 0.004566 | 0.027394 |
| F-G | U-generated | 768 | 0.166667 | 0.019603 | 0.117616 |
| S-legacy | source-all | 288 | 0.333333 | 0.020023 | 0.060069 |
| S-legacy | CORAL-all | 288 | 0.333333 | 0.026737 | 0.080212 |
| S-legacy | C-target | 64 | 0.333333 | 0.011093 | 0.033279 |
| S-4 | source-all | 288 | 0.333333 | 0.020023 | 0.060069 |
| S-4 | CORAL-all | 288 | 0.333333 | 0.026737 | 0.080212 |
| S-4 | C-target | 64 | 0.333333 | 0.011093 | 0.033279 |
| L-P-legacy | source-all | 288 | 0.333333 | 0.023827 | 0.071482 |
| L-P-legacy | CORAL-all | 288 | 0.300000 | 0.029621 | 0.098738 |
| L-P-legacy | generated-all | 2304 | 0.033333 | 0.021124 | 0.633707 |
| L-P-legacy | C-target | 64 | 0.333333 | 0.013134 | 0.039402 |
| L-P-4 | source-all | 288 | 0.333333 | 0.023827 | 0.071482 |
| L-P-4 | CORAL-all | 288 | 0.300000 | 0.029621 | 0.098738 |
| L-P-4 | generated-all | 2304 | 0.033333 | 0.021124 | 0.633707 |
| L-P-4 | C-target | 64 | 0.333333 | 0.013134 | 0.039402 |
| F-P | C-source-post | 192 | 0.166667 | 0.005110 | 0.030658 |
| F-P | C-source-CORAL | 192 | 0.166667 | 0.021504 | 0.129023 |
| F-P | C-target | 64 | 0.333333 | 0.015276 | 0.045828 |
| F-P | U-RR | 96 | 0.166667 | 0.015237 | 0.091423 |
| F-P | U-generated | 768 | 0.166667 | 0.018235 | 0.109412 |
| F-RR | C-source-post | 192 | 0.166667 | 0.003919 | 0.023512 |
| F-RR | C-source-CORAL | 192 | 0.166667 | 0.015617 | 0.093704 |
| F-RR | C-target | 64 | 0.333333 | 0.012014 | 0.036042 |
| F-RR | U-RR | 96 | 0.333333 | 0.019364 | 0.058091 |
| F-G | C-source-post | 192 | 0.166667 | 0.005968 | 0.035808 |
| F-G | C-source-CORAL | 192 | 0.166667 | 0.026706 | 0.160239 |
| F-G | C-target | 64 | 0.333333 | 0.020534 | 0.061602 |
| F-G | U-RR | 96 | 0.166667 | 0.020748 | 0.124486 |
| F-G | U-generated | 768 | 0.166667 | 0.034703 | 0.208219 |
| S-legacy | source-all | 288 | 0.333333 | 0.020402 | 0.061206 |
| S-legacy | CORAL-all | 288 | 0.333333 | 0.026519 | 0.079557 |
| S-legacy | C-target | 64 | 0.333333 | 0.015121 | 0.045363 |
| S-4 | source-all | 288 | 0.333333 | 0.020402 | 0.061206 |
| S-4 | CORAL-all | 288 | 0.333333 | 0.026519 | 0.079557 |
| S-4 | C-target | 64 | 0.333333 | 0.015121 | 0.045363 |
| L-P-legacy | source-all | 288 | 0.333333 | 0.024893 | 0.074679 |
| L-P-legacy | CORAL-all | 288 | 0.300000 | 0.028895 | 0.096315 |
| L-P-legacy | generated-all | 2304 | 0.033333 | 0.020448 | 0.613450 |
| L-P-legacy | C-target | 64 | 0.333333 | 0.017837 | 0.053512 |
| L-P-4 | source-all | 288 | 0.333333 | 0.024893 | 0.074679 |
| L-P-4 | CORAL-all | 288 | 0.300000 | 0.028895 | 0.096315 |
| L-P-4 | generated-all | 2304 | 0.033333 | 0.020448 | 0.613450 |
| L-P-4 | C-target | 64 | 0.333333 | 0.017837 | 0.053512 |
| F-P | C-source-post | 192 | 0.166667 | 0.008882 | 0.053293 |
| F-P | C-source-CORAL | 192 | 0.166667 | 0.023611 | 0.141667 |
| F-P | C-target | 64 | 0.333333 | 0.021832 | 0.065495 |
| F-P | U-RR | 96 | 0.166667 | 0.009704 | 0.058224 |
| F-P | U-generated | 768 | 0.166667 | 0.017212 | 0.103274 |
| F-RR | C-source-post | 192 | 0.166667 | 0.006986 | 0.041917 |
| F-RR | C-source-CORAL | 192 | 0.166667 | 0.017800 | 0.106799 |
| F-RR | C-target | 64 | 0.333333 | 0.016538 | 0.049615 |
| F-RR | U-RR | 96 | 0.333333 | 0.015995 | 0.047984 |
| F-G | C-source-post | 192 | 0.166667 | 0.011218 | 0.067306 |
| F-G | C-source-CORAL | 192 | 0.166667 | 0.031063 | 0.186380 |
| F-G | C-target | 64 | 0.333333 | 0.030705 | 0.092114 |
| F-G | U-RR | 96 | 0.166667 | 0.009773 | 0.058639 |
| F-G | U-generated | 768 | 0.166667 | 0.036794 | 0.220763 |
| S-legacy | source-all | 288 | 0.333333 | 0.020642 | 0.061926 |
| S-legacy | CORAL-all | 288 | 0.333333 | 0.028626 | 0.085879 |
| S-legacy | C-target | 64 | 0.333333 | 0.015936 | 0.047809 |
| S-4 | source-all | 288 | 0.333333 | 0.020642 | 0.061926 |
| S-4 | CORAL-all | 288 | 0.333333 | 0.028626 | 0.085879 |
| S-4 | C-target | 64 | 0.333333 | 0.015936 | 0.047809 |
| L-P-legacy | source-all | 288 | 0.333333 | 0.025653 | 0.076960 |
| L-P-legacy | CORAL-all | 288 | 0.300000 | 0.031941 | 0.106471 |
| L-P-legacy | generated-all | 2304 | 0.033333 | 0.023208 | 0.696249 |
| L-P-legacy | C-target | 64 | 0.333333 | 0.019777 | 0.059331 |
| L-P-4 | source-all | 288 | 0.333333 | 0.025653 | 0.076960 |
| L-P-4 | CORAL-all | 288 | 0.300000 | 0.031941 | 0.106471 |
| L-P-4 | generated-all | 2304 | 0.033333 | 0.023208 | 0.696249 |
| L-P-4 | C-target | 64 | 0.333333 | 0.019777 | 0.059331 |
| F-P | C-source-post | 192 | 0.166667 | 0.016636 | 0.099817 |
| F-P | C-source-CORAL | 192 | 0.166667 | 0.028586 | 0.171514 |
| F-P | C-target | 64 | 0.333333 | 0.020154 | 0.060462 |
| F-P | U-RR | 96 | 0.166667 | 0.005526 | 0.033158 |
| F-P | U-generated | 768 | 0.166667 | 0.011504 | 0.069023 |
| F-RR | C-source-post | 192 | 0.166667 | 0.014032 | 0.084191 |
| F-RR | C-source-CORAL | 192 | 0.166667 | 0.022927 | 0.137562 |
| F-RR | C-target | 64 | 0.333333 | 0.016392 | 0.049176 |
| F-RR | U-RR | 96 | 0.333333 | 0.009754 | 0.029261 |
| F-G | C-source-post | 192 | 0.166667 | 0.017922 | 0.107533 |
| F-G | C-source-CORAL | 192 | 0.166667 | 0.031571 | 0.189428 |
| F-G | C-target | 64 | 0.333333 | 0.023935 | 0.071806 |
| F-G | U-RR | 96 | 0.166667 | 0.005435 | 0.032607 |
| F-G | U-generated | 768 | 0.166667 | 0.021049 | 0.126293 |
| S-legacy | source-all | 288 | 0.333333 | 0.022102 | 0.066306 |
| S-legacy | CORAL-all | 288 | 0.333333 | 0.032892 | 0.098676 |
| S-legacy | C-target | 64 | 0.333333 | 0.011493 | 0.034479 |
| S-4 | source-all | 288 | 0.333333 | 0.022102 | 0.066306 |
| S-4 | CORAL-all | 288 | 0.333333 | 0.032892 | 0.098676 |
| S-4 | C-target | 64 | 0.333333 | 0.011493 | 0.034479 |
| L-P-legacy | source-all | 288 | 0.333333 | 0.026356 | 0.079068 |
| L-P-legacy | CORAL-all | 288 | 0.300000 | 0.036317 | 0.121055 |
| L-P-legacy | generated-all | 2304 | 0.033333 | 0.023717 | 0.711510 |
| L-P-legacy | C-target | 64 | 0.333333 | 0.014373 | 0.043120 |
| L-P-4 | source-all | 288 | 0.333333 | 0.026356 | 0.079068 |
| L-P-4 | CORAL-all | 288 | 0.300000 | 0.036317 | 0.121055 |
| L-P-4 | generated-all | 2304 | 0.033333 | 0.023717 | 0.711510 |
| L-P-4 | C-target | 64 | 0.333333 | 0.014373 | 0.043120 |
| F-P | C-source-post | 192 | 0.166667 | 0.007426 | 0.044556 |
| F-P | C-source-CORAL | 192 | 0.166667 | 0.022440 | 0.134639 |
| F-P | C-target | 64 | 0.333333 | 0.019131 | 0.057394 |
| F-P | U-RR | 96 | 0.166667 | 0.023537 | 0.141221 |
| F-P | U-generated | 768 | 0.166667 | 0.026285 | 0.157709 |
| F-RR | C-source-post | 192 | 0.166667 | 0.005994 | 0.035966 |
| F-RR | C-source-CORAL | 192 | 0.166667 | 0.017072 | 0.102433 |
| F-RR | C-target | 64 | 0.333333 | 0.013027 | 0.039082 |
| F-RR | U-RR | 96 | 0.333333 | 0.026402 | 0.079206 |
| F-G | C-source-post | 192 | 0.166667 | 0.007313 | 0.043877 |
| F-G | C-source-CORAL | 192 | 0.166667 | 0.025076 | 0.150453 |
| F-G | C-target | 64 | 0.333333 | 0.021494 | 0.064482 |
| F-G | U-RR | 96 | 0.166667 | 0.027990 | 0.167940 |
| F-G | U-generated | 768 | 0.166667 | 0.031990 | 0.191942 |
| S-legacy | source-all | 288 | 0.333333 | 0.023894 | 0.071682 |
| S-legacy | CORAL-all | 288 | 0.333333 | 0.028530 | 0.085590 |
| S-legacy | C-target | 64 | 0.333333 | 0.011725 | 0.035176 |
| S-4 | source-all | 288 | 0.333333 | 0.023894 | 0.071682 |
| S-4 | CORAL-all | 288 | 0.333333 | 0.028530 | 0.085590 |
| S-4 | C-target | 64 | 0.333333 | 0.011725 | 0.035176 |
| L-P-legacy | source-all | 288 | 0.333333 | 0.029788 | 0.089364 |
| L-P-legacy | CORAL-all | 288 | 0.300000 | 0.030345 | 0.101149 |
| L-P-legacy | generated-all | 2304 | 0.033333 | 0.022629 | 0.678883 |
| L-P-legacy | C-target | 64 | 0.333333 | 0.015299 | 0.045896 |
| L-P-4 | source-all | 288 | 0.333333 | 0.029788 | 0.089364 |
| L-P-4 | CORAL-all | 288 | 0.300000 | 0.030345 | 0.101149 |
| L-P-4 | generated-all | 2304 | 0.033333 | 0.022629 | 0.678883 |
| L-P-4 | C-target | 64 | 0.333333 | 0.015299 | 0.045896 |
| F-P | C-source-post | 192 | 0.166667 | 0.009386 | 0.056316 |
| F-P | C-source-CORAL | 192 | 0.166667 | 0.024159 | 0.144954 |
| F-P | C-target | 64 | 0.333333 | 0.016592 | 0.049776 |
| F-P | U-RR | 96 | 0.166667 | 0.008776 | 0.052658 |
| F-P | U-generated | 768 | 0.166667 | 0.014305 | 0.085832 |
| F-RR | C-source-post | 192 | 0.166667 | 0.007327 | 0.043964 |
| F-RR | C-source-CORAL | 192 | 0.166667 | 0.019950 | 0.119699 |
| F-RR | C-target | 64 | 0.333333 | 0.011709 | 0.035126 |
| F-RR | U-RR | 96 | 0.333333 | 0.014669 | 0.044007 |
| F-G | C-source-post | 192 | 0.166667 | 0.011477 | 0.068862 |
| F-G | C-source-CORAL | 192 | 0.166667 | 0.031089 | 0.186533 |
| F-G | C-target | 64 | 0.333333 | 0.022932 | 0.068797 |
| F-G | U-RR | 96 | 0.166667 | 0.008154 | 0.048925 |
| F-G | U-generated | 768 | 0.166667 | 0.028918 | 0.173510 |
| S-legacy | source-all | 288 | 0.333333 | 0.018922 | 0.056767 |
| S-legacy | CORAL-all | 288 | 0.333333 | 0.028325 | 0.084974 |
| S-legacy | C-target | 64 | 0.333333 | 0.020422 | 0.061266 |
| S-4 | source-all | 288 | 0.333333 | 0.018922 | 0.056767 |
| S-4 | CORAL-all | 288 | 0.333333 | 0.028325 | 0.084974 |
| S-4 | C-target | 64 | 0.333333 | 0.020422 | 0.061266 |
| L-P-legacy | source-all | 288 | 0.333333 | 0.025719 | 0.077158 |
| L-P-legacy | CORAL-all | 288 | 0.300000 | 0.035232 | 0.117441 |
| L-P-legacy | generated-all | 2304 | 0.033333 | 0.033462 | 1.003852 |
| L-P-legacy | C-target | 64 | 0.333333 | 0.026432 | 0.079297 |
| L-P-4 | source-all | 288 | 0.333333 | 0.025719 | 0.077158 |
| L-P-4 | CORAL-all | 288 | 0.300000 | 0.035232 | 0.117441 |
| L-P-4 | generated-all | 2304 | 0.033333 | 0.033462 | 1.003852 |
| L-P-4 | C-target | 64 | 0.333333 | 0.026432 | 0.079297 |
| F-P | C-source-post | 192 | 0.166667 | 0.013454 | 0.080727 |
| F-P | C-source-CORAL | 192 | 0.166667 | 0.029836 | 0.179015 |
| F-P | C-target | 64 | 0.333333 | 0.026539 | 0.079616 |
| F-P | U-RR | 96 | 0.166667 | 0.005633 | 0.033799 |
| F-P | U-generated | 768 | 0.166667 | 0.013078 | 0.078465 |
| F-RR | C-source-post | 192 | 0.166667 | 0.011666 | 0.069999 |
| F-RR | C-source-CORAL | 192 | 0.166667 | 0.023272 | 0.139630 |
| F-RR | C-target | 64 | 0.333333 | 0.020903 | 0.062708 |
| F-RR | U-RR | 96 | 0.333333 | 0.008741 | 0.026223 |
| F-G | C-source-post | 192 | 0.166667 | 0.013734 | 0.082406 |
| F-G | C-source-CORAL | 192 | 0.166667 | 0.031148 | 0.186891 |
| F-G | C-target | 64 | 0.333333 | 0.028347 | 0.085040 |
| F-G | U-RR | 96 | 0.166667 | 0.005013 | 0.030077 |
| F-G | U-generated | 768 | 0.166667 | 0.017969 | 0.107812 |
| S-legacy | source-all | 288 | 0.333333 | 0.020645 | 0.061934 |
| S-legacy | CORAL-all | 288 | 0.333333 | 0.033292 | 0.099875 |
| S-legacy | C-target | 64 | 0.333333 | 0.012419 | 0.037258 |
| S-4 | source-all | 288 | 0.333333 | 0.020645 | 0.061934 |
| S-4 | CORAL-all | 288 | 0.333333 | 0.033292 | 0.099875 |
| S-4 | C-target | 64 | 0.333333 | 0.012419 | 0.037258 |
| L-P-legacy | source-all | 288 | 0.333333 | 0.027735 | 0.083204 |
| L-P-legacy | CORAL-all | 288 | 0.300000 | 0.040498 | 0.134994 |
| L-P-legacy | generated-all | 2304 | 0.033333 | 0.033828 | 1.014840 |
| L-P-legacy | C-target | 64 | 0.333333 | 0.015320 | 0.045961 |
| L-P-4 | source-all | 288 | 0.333333 | 0.027735 | 0.083204 |
| L-P-4 | CORAL-all | 288 | 0.300000 | 0.040498 | 0.134994 |
| L-P-4 | generated-all | 2304 | 0.033333 | 0.033828 | 1.014840 |
| L-P-4 | C-target | 64 | 0.333333 | 0.015320 | 0.045961 |
| F-P | C-source-post | 192 | 0.166667 | 0.005596 | 0.033577 |
| F-P | C-source-CORAL | 192 | 0.166667 | 0.028124 | 0.168742 |
| F-P | C-target | 64 | 0.333333 | 0.020336 | 0.061007 |
| F-P | U-RR | 96 | 0.166667 | 0.021113 | 0.126678 |
| F-P | U-generated | 768 | 0.166667 | 0.028174 | 0.169042 |
| F-RR | C-source-post | 192 | 0.166667 | 0.004355 | 0.026132 |
| F-RR | C-source-CORAL | 192 | 0.166667 | 0.018972 | 0.113834 |
| F-RR | C-target | 64 | 0.333333 | 0.014164 | 0.042493 |
| F-RR | U-RR | 96 | 0.333333 | 0.022801 | 0.068404 |
| F-G | C-source-post | 192 | 0.166667 | 0.006158 | 0.036949 |
| F-G | C-source-CORAL | 192 | 0.166667 | 0.030939 | 0.185631 |
| F-G | C-target | 64 | 0.333333 | 0.025468 | 0.076404 |
| F-G | U-RR | 96 | 0.166667 | 0.024149 | 0.144892 |
| F-G | U-generated | 768 | 0.166667 | 0.037869 | 0.227217 |
| S-legacy | source-all | 288 | 0.333333 | 0.019928 | 0.059784 |
| S-legacy | CORAL-all | 288 | 0.333333 | 0.029280 | 0.087841 |
| S-legacy | C-target | 64 | 0.333333 | 0.013399 | 0.040197 |
| S-4 | source-all | 288 | 0.333333 | 0.019928 | 0.059784 |
| S-4 | CORAL-all | 288 | 0.333333 | 0.029280 | 0.087841 |
| S-4 | C-target | 64 | 0.333333 | 0.013399 | 0.040197 |
| L-P-legacy | source-all | 288 | 0.333333 | 0.026710 | 0.080130 |
| L-P-legacy | CORAL-all | 288 | 0.300000 | 0.034027 | 0.113422 |
| L-P-legacy | generated-all | 2304 | 0.033333 | 0.032662 | 0.979847 |
| L-P-legacy | C-target | 64 | 0.333333 | 0.017282 | 0.051845 |
| L-P-4 | source-all | 288 | 0.333333 | 0.026710 | 0.080130 |
| L-P-4 | CORAL-all | 288 | 0.300000 | 0.034027 | 0.113422 |
| L-P-4 | generated-all | 2304 | 0.033333 | 0.032662 | 0.979847 |
| L-P-4 | C-target | 64 | 0.333333 | 0.017282 | 0.051845 |
| F-P | C-source-post | 192 | 0.166667 | 0.007318 | 0.043907 |
| F-P | C-source-CORAL | 192 | 0.166667 | 0.030613 | 0.183677 |
| F-P | C-target | 64 | 0.333333 | 0.021818 | 0.065454 |
| F-P | U-RR | 96 | 0.166667 | 0.009310 | 0.055862 |
| F-P | U-generated | 768 | 0.166667 | 0.022104 | 0.132626 |
| F-RR | C-source-post | 192 | 0.166667 | 0.005323 | 0.031940 |
| F-RR | C-source-CORAL | 192 | 0.166667 | 0.021561 | 0.129365 |
| F-RR | C-target | 64 | 0.333333 | 0.014917 | 0.044750 |
| F-RR | U-RR | 96 | 0.333333 | 0.016048 | 0.048145 |
| F-G | C-source-post | 192 | 0.166667 | 0.009106 | 0.054636 |
| F-G | C-source-CORAL | 192 | 0.166667 | 0.036702 | 0.220213 |
| F-G | C-target | 64 | 0.333333 | 0.027524 | 0.082573 |
| F-G | U-RR | 96 | 0.166667 | 0.009059 | 0.054355 |
| F-G | U-generated | 768 | 0.166667 | 0.033768 | 0.202610 |
| S-legacy | source-all | 288 | 0.333333 | 0.018989 | 0.056966 |
| S-legacy | CORAL-all | 288 | 0.333333 | 0.028935 | 0.086804 |
| S-legacy | C-target | 64 | 0.333333 | 0.016499 | 0.049496 |
| S-4 | source-all | 288 | 0.333333 | 0.018989 | 0.056966 |
| S-4 | CORAL-all | 288 | 0.333333 | 0.028935 | 0.086804 |
| S-4 | C-target | 64 | 0.333333 | 0.016499 | 0.049496 |
| L-P-legacy | source-all | 288 | 0.333333 | 0.020259 | 0.060777 |
| L-P-legacy | CORAL-all | 288 | 0.300000 | 0.028258 | 0.094195 |
| L-P-legacy | generated-all | 2304 | 0.033333 | 0.011203 | 0.336085 |
| L-P-legacy | C-target | 64 | 0.333333 | 0.018398 | 0.055195 |
| L-P-4 | source-all | 288 | 0.333333 | 0.020259 | 0.060777 |
| L-P-4 | CORAL-all | 288 | 0.300000 | 0.028258 | 0.094195 |
| L-P-4 | generated-all | 2304 | 0.033333 | 0.011203 | 0.336085 |
| L-P-4 | C-target | 64 | 0.333333 | 0.018398 | 0.055195 |
| F-P | C-source-post | 192 | 0.166667 | 0.011873 | 0.071238 |
| F-P | C-source-CORAL | 192 | 0.166667 | 0.026906 | 0.161438 |
| F-P | C-target | 64 | 0.333333 | 0.019259 | 0.057777 |
| F-P | U-RR | 96 | 0.166667 | 0.005216 | 0.031298 |
| F-P | U-generated | 768 | 0.166667 | 0.007610 | 0.045661 |
| F-RR | C-source-post | 192 | 0.166667 | 0.011519 | 0.069113 |
| F-RR | C-source-CORAL | 192 | 0.166667 | 0.024701 | 0.148205 |
| F-RR | C-target | 64 | 0.333333 | 0.016915 | 0.050745 |
| F-RR | U-RR | 96 | 0.333333 | 0.009554 | 0.028662 |
| F-G | C-source-post | 192 | 0.166667 | 0.014392 | 0.086354 |
| F-G | C-source-CORAL | 192 | 0.166667 | 0.034496 | 0.206978 |
| F-G | C-target | 64 | 0.333333 | 0.023411 | 0.070234 |
| F-G | U-RR | 96 | 0.166667 | 0.004555 | 0.027329 |
| F-G | U-generated | 768 | 0.166667 | 0.020611 | 0.123665 |
| S-legacy | source-all | 288 | 0.333333 | 0.020508 | 0.061523 |
| S-legacy | CORAL-all | 288 | 0.333333 | 0.031830 | 0.095490 |
| S-legacy | C-target | 64 | 0.333333 | 0.010875 | 0.032624 |
| S-4 | source-all | 288 | 0.333333 | 0.020508 | 0.061523 |
| S-4 | CORAL-all | 288 | 0.333333 | 0.031830 | 0.095490 |
| S-4 | C-target | 64 | 0.333333 | 0.010875 | 0.032624 |
| L-P-legacy | source-all | 288 | 0.333333 | 0.021460 | 0.064381 |
| L-P-legacy | CORAL-all | 288 | 0.300000 | 0.032175 | 0.107251 |
| L-P-legacy | generated-all | 2304 | 0.033333 | 0.010534 | 0.316013 |
| L-P-legacy | C-target | 64 | 0.333333 | 0.012370 | 0.037109 |
| L-P-4 | source-all | 288 | 0.333333 | 0.021460 | 0.064381 |
| L-P-4 | CORAL-all | 288 | 0.300000 | 0.032175 | 0.107251 |
| L-P-4 | generated-all | 2304 | 0.033333 | 0.010534 | 0.316013 |
| L-P-4 | C-target | 64 | 0.333333 | 0.012370 | 0.037109 |
| F-P | C-source-post | 192 | 0.166667 | 0.004108 | 0.024651 |
| F-P | C-source-CORAL | 192 | 0.166667 | 0.020335 | 0.122011 |
| F-P | C-target | 64 | 0.333333 | 0.012469 | 0.037407 |
| F-P | U-RR | 96 | 0.166667 | 0.014175 | 0.085049 |
| F-P | U-generated | 768 | 0.166667 | 0.013079 | 0.078472 |
| F-RR | C-source-post | 192 | 0.166667 | 0.004086 | 0.024516 |
| F-RR | C-source-CORAL | 192 | 0.166667 | 0.016659 | 0.099956 |
| F-RR | C-target | 64 | 0.333333 | 0.011083 | 0.033249 |
| F-RR | U-RR | 96 | 0.333333 | 0.017775 | 0.053324 |
| F-G | C-source-post | 192 | 0.166667 | 0.005298 | 0.031787 |
| F-G | C-source-CORAL | 192 | 0.166667 | 0.032372 | 0.194231 |
| F-G | C-target | 64 | 0.333333 | 0.019753 | 0.059260 |
| F-G | U-RR | 96 | 0.166667 | 0.023445 | 0.140668 |
| F-G | U-generated | 768 | 0.166667 | 0.036334 | 0.218004 |
| S-legacy | source-all | 288 | 0.333333 | 0.020653 | 0.061959 |
| S-legacy | CORAL-all | 288 | 0.333333 | 0.027938 | 0.083813 |
| S-legacy | C-target | 64 | 0.333333 | 0.012331 | 0.036993 |
| S-4 | source-all | 288 | 0.333333 | 0.020653 | 0.061959 |
| S-4 | CORAL-all | 288 | 0.333333 | 0.027938 | 0.083813 |
| S-4 | C-target | 64 | 0.333333 | 0.012331 | 0.036993 |
| L-P-legacy | source-all | 288 | 0.333333 | 0.021945 | 0.065834 |
| L-P-legacy | CORAL-all | 288 | 0.300000 | 0.027410 | 0.091366 |
| L-P-legacy | generated-all | 2304 | 0.033333 | 0.011187 | 0.335611 |
| L-P-legacy | C-target | 64 | 0.333333 | 0.014062 | 0.042187 |
| L-P-4 | source-all | 288 | 0.333333 | 0.021945 | 0.065834 |
| L-P-4 | CORAL-all | 288 | 0.300000 | 0.027410 | 0.091366 |
| L-P-4 | generated-all | 2304 | 0.033333 | 0.011187 | 0.335611 |
| L-P-4 | C-target | 64 | 0.333333 | 0.014062 | 0.042187 |
| F-P | C-source-post | 192 | 0.166667 | 0.007124 | 0.042745 |
| F-P | C-source-CORAL | 192 | 0.166667 | 0.021417 | 0.128500 |
| F-P | C-target | 64 | 0.333333 | 0.015900 | 0.047701 |
| F-P | U-RR | 96 | 0.166667 | 0.007703 | 0.046219 |
| F-P | U-generated | 768 | 0.166667 | 0.011282 | 0.067691 |
| F-RR | C-source-post | 192 | 0.166667 | 0.006753 | 0.040517 |
| F-RR | C-source-CORAL | 192 | 0.166667 | 0.019354 | 0.116121 |
| F-RR | C-target | 64 | 0.333333 | 0.013244 | 0.039733 |
| F-RR | U-RR | 96 | 0.333333 | 0.014400 | 0.043199 |
| F-G | C-source-post | 192 | 0.166667 | 0.009844 | 0.059066 |
| F-G | C-source-CORAL | 192 | 0.166667 | 0.033742 | 0.202449 |
| F-G | C-target | 64 | 0.333333 | 0.025189 | 0.075566 |
| F-G | U-RR | 96 | 0.166667 | 0.010131 | 0.060786 |
| F-G | U-generated | 768 | 0.166667 | 0.030845 | 0.185069 |
| S-legacy | source-all | 288 | 0.333333 | 0.017692 | 0.053076 |
| S-legacy | CORAL-all | 288 | 0.333333 | 0.026226 | 0.078679 |
| S-legacy | C-target | 64 | 0.333333 | 0.019384 | 0.058153 |
| S-4 | source-all | 288 | 0.333333 | 0.017692 | 0.053076 |
| S-4 | CORAL-all | 288 | 0.333333 | 0.026226 | 0.078679 |
| S-4 | C-target | 64 | 0.333333 | 0.019384 | 0.058153 |
| L-P-legacy | source-all | 288 | 0.333333 | 0.022384 | 0.067151 |
| L-P-legacy | CORAL-all | 288 | 0.300000 | 0.028458 | 0.094861 |
| L-P-legacy | generated-all | 2304 | 0.033333 | 0.022463 | 0.673896 |
| L-P-legacy | C-target | 64 | 0.333333 | 0.023261 | 0.069783 |
| L-P-4 | source-all | 288 | 0.333333 | 0.022384 | 0.067151 |
| L-P-4 | CORAL-all | 288 | 0.300000 | 0.028458 | 0.094861 |
| L-P-4 | generated-all | 2304 | 0.033333 | 0.022463 | 0.673896 |
| L-P-4 | C-target | 64 | 0.333333 | 0.023261 | 0.069783 |
| F-P | C-source-post | 192 | 0.166667 | 0.013650 | 0.081900 |
| F-P | C-source-CORAL | 192 | 0.166667 | 0.026652 | 0.159909 |
| F-P | C-target | 64 | 0.333333 | 0.023443 | 0.070328 |
| F-P | U-RR | 96 | 0.166667 | 0.004692 | 0.028152 |
| F-P | U-generated | 768 | 0.166667 | 0.011295 | 0.067771 |
| F-RR | C-source-post | 192 | 0.166667 | 0.011953 | 0.071719 |
| F-RR | C-source-CORAL | 192 | 0.166667 | 0.021537 | 0.129222 |
| F-RR | C-target | 64 | 0.333333 | 0.020063 | 0.060190 |
| F-RR | U-RR | 96 | 0.333333 | 0.008651 | 0.025952 |
| F-G | C-source-post | 192 | 0.166667 | 0.014871 | 0.089226 |
| F-G | C-source-CORAL | 192 | 0.166667 | 0.028650 | 0.171899 |
| F-G | C-target | 64 | 0.333333 | 0.028265 | 0.084796 |
| F-G | U-RR | 96 | 0.166667 | 0.004853 | 0.029118 |
| F-G | U-generated | 768 | 0.166667 | 0.023226 | 0.139354 |
| S-legacy | source-all | 288 | 0.333333 | 0.021114 | 0.063342 |
| S-legacy | CORAL-all | 288 | 0.333333 | 0.029550 | 0.088650 |
| S-legacy | C-target | 64 | 0.333333 | 0.014550 | 0.043650 |
| S-4 | source-all | 288 | 0.333333 | 0.021114 | 0.063342 |
| S-4 | CORAL-all | 288 | 0.333333 | 0.029550 | 0.088650 |
| S-4 | C-target | 64 | 0.333333 | 0.014550 | 0.043650 |
| L-P-legacy | source-all | 288 | 0.333333 | 0.026577 | 0.079732 |
| L-P-legacy | CORAL-all | 288 | 0.300000 | 0.032559 | 0.108530 |
| L-P-legacy | generated-all | 2304 | 0.033333 | 0.023410 | 0.702311 |
| L-P-legacy | C-target | 64 | 0.333333 | 0.017518 | 0.052553 |
| L-P-4 | source-all | 288 | 0.333333 | 0.026577 | 0.079732 |
| L-P-4 | CORAL-all | 288 | 0.300000 | 0.032559 | 0.108530 |
| L-P-4 | generated-all | 2304 | 0.033333 | 0.023410 | 0.702311 |
| L-P-4 | C-target | 64 | 0.333333 | 0.017518 | 0.052553 |
| F-P | C-source-post | 192 | 0.166667 | 0.016215 | 0.097290 |
| F-P | C-source-CORAL | 192 | 0.166667 | 0.029148 | 0.174888 |
| F-P | C-target | 64 | 0.333333 | 0.017593 | 0.052779 |
| F-P | U-RR | 96 | 0.166667 | 0.005993 | 0.035956 |
| F-P | U-generated | 768 | 0.166667 | 0.010670 | 0.064018 |
| F-RR | C-source-post | 192 | 0.166667 | 0.013690 | 0.082139 |
| F-RR | C-source-CORAL | 192 | 0.166667 | 0.023672 | 0.142031 |
| F-RR | C-target | 64 | 0.333333 | 0.014952 | 0.044855 |
| F-RR | U-RR | 96 | 0.333333 | 0.010528 | 0.031585 |
| F-G | C-source-post | 192 | 0.166667 | 0.016612 | 0.099672 |
| F-G | C-source-CORAL | 192 | 0.166667 | 0.031029 | 0.186173 |
| F-G | C-target | 64 | 0.333333 | 0.020739 | 0.062216 |
| F-G | U-RR | 96 | 0.166667 | 0.006276 | 0.037659 |
| F-G | U-generated | 768 | 0.166667 | 0.021322 | 0.127932 |
| S-legacy | source-all | 288 | 0.333333 | 0.023229 | 0.069687 |
| S-legacy | CORAL-all | 288 | 0.333333 | 0.031869 | 0.095607 |
| S-legacy | C-target | 64 | 0.333333 | 0.010730 | 0.032189 |
| S-4 | source-all | 288 | 0.333333 | 0.023229 | 0.069687 |
| S-4 | CORAL-all | 288 | 0.333333 | 0.031869 | 0.095607 |
| S-4 | C-target | 64 | 0.333333 | 0.010730 | 0.032189 |
| L-P-legacy | source-all | 288 | 0.333333 | 0.029039 | 0.087118 |
| L-P-legacy | CORAL-all | 288 | 0.300000 | 0.035974 | 0.119912 |
| L-P-legacy | generated-all | 2304 | 0.033333 | 0.024756 | 0.742683 |
| L-P-legacy | C-target | 64 | 0.333333 | 0.012799 | 0.038398 |
| L-P-4 | source-all | 288 | 0.333333 | 0.029039 | 0.087118 |
| L-P-4 | CORAL-all | 288 | 0.300000 | 0.035974 | 0.119912 |
| L-P-4 | generated-all | 2304 | 0.033333 | 0.024756 | 0.742683 |
| L-P-4 | C-target | 64 | 0.333333 | 0.012799 | 0.038398 |
| F-P | C-source-post | 192 | 0.166667 | 0.008015 | 0.048089 |
| F-P | C-source-CORAL | 192 | 0.166667 | 0.023724 | 0.142343 |
| F-P | C-target | 64 | 0.333333 | 0.016506 | 0.049517 |
| F-P | U-RR | 96 | 0.166667 | 0.022975 | 0.137851 |
| F-P | U-generated | 768 | 0.166667 | 0.022413 | 0.134481 |
| F-RR | C-source-post | 192 | 0.166667 | 0.006960 | 0.041759 |
| F-RR | C-source-CORAL | 192 | 0.166667 | 0.017102 | 0.102612 |
| F-RR | C-target | 64 | 0.333333 | 0.011756 | 0.035267 |
| F-RR | U-RR | 96 | 0.333333 | 0.024125 | 0.072374 |
| F-G | C-source-post | 192 | 0.166667 | 0.009389 | 0.056333 |
| F-G | C-source-CORAL | 192 | 0.166667 | 0.027043 | 0.162259 |
| F-G | C-target | 64 | 0.333333 | 0.020275 | 0.060825 |
| F-G | U-RR | 96 | 0.166667 | 0.026609 | 0.159655 |
| F-G | U-generated | 768 | 0.166667 | 0.030962 | 0.185774 |
| S-legacy | source-all | 288 | 0.333333 | 0.024460 | 0.073380 |
| S-legacy | CORAL-all | 288 | 0.333333 | 0.030558 | 0.091673 |
| S-legacy | C-target | 64 | 0.333333 | 0.010500 | 0.031501 |
| S-4 | source-all | 288 | 0.333333 | 0.024460 | 0.073380 |
| S-4 | CORAL-all | 288 | 0.333333 | 0.030558 | 0.091673 |
| S-4 | C-target | 64 | 0.333333 | 0.010500 | 0.031501 |
| L-P-legacy | source-all | 288 | 0.333333 | 0.030250 | 0.090749 |
| L-P-legacy | CORAL-all | 288 | 0.300000 | 0.032698 | 0.108995 |
| L-P-legacy | generated-all | 2304 | 0.033333 | 0.024746 | 0.742395 |
| L-P-legacy | C-target | 64 | 0.333333 | 0.013555 | 0.040664 |
| L-P-4 | source-all | 288 | 0.333333 | 0.030250 | 0.090749 |
| L-P-4 | CORAL-all | 288 | 0.300000 | 0.032698 | 0.108995 |
| L-P-4 | generated-all | 2304 | 0.033333 | 0.024746 | 0.742395 |
| L-P-4 | C-target | 64 | 0.333333 | 0.013555 | 0.040664 |
| F-P | C-source-post | 192 | 0.166667 | 0.010288 | 0.061729 |
| F-P | C-source-CORAL | 192 | 0.166667 | 0.028575 | 0.171451 |
| F-P | C-target | 64 | 0.333333 | 0.016436 | 0.049307 |
| F-P | U-RR | 96 | 0.166667 | 0.011620 | 0.069721 |
| F-P | U-generated | 768 | 0.166667 | 0.019814 | 0.118884 |
| F-RR | C-source-post | 192 | 0.166667 | 0.007844 | 0.047061 |
| F-RR | C-source-CORAL | 192 | 0.166667 | 0.021987 | 0.131925 |
| F-RR | C-target | 64 | 0.333333 | 0.011418 | 0.034253 |
| F-RR | U-RR | 96 | 0.333333 | 0.017205 | 0.051616 |
| F-G | C-source-post | 192 | 0.166667 | 0.012706 | 0.076238 |
| F-G | C-source-CORAL | 192 | 0.166667 | 0.032488 | 0.194929 |
| F-G | C-target | 64 | 0.333333 | 0.022549 | 0.067647 |
| F-G | U-RR | 96 | 0.166667 | 0.010795 | 0.064772 |
| F-G | U-generated | 768 | 0.166667 | 0.036208 | 0.217249 |
| S-legacy | source-all | 288 | 0.333333 | 0.018999 | 0.056997 |
| S-legacy | CORAL-all | 288 | 0.333333 | 0.029867 | 0.089602 |
| S-legacy | C-target | 64 | 0.333333 | 0.020716 | 0.062148 |
| S-4 | source-all | 288 | 0.333333 | 0.018999 | 0.056997 |
| S-4 | CORAL-all | 288 | 0.333333 | 0.029867 | 0.089602 |
| S-4 | C-target | 64 | 0.333333 | 0.020716 | 0.062148 |
| L-P-legacy | source-all | 288 | 0.333333 | 0.025833 | 0.077499 |
| L-P-legacy | CORAL-all | 288 | 0.300000 | 0.035154 | 0.117179 |
| L-P-legacy | generated-all | 2304 | 0.033333 | 0.033163 | 0.994885 |
| L-P-legacy | C-target | 64 | 0.333333 | 0.026134 | 0.078402 |
| L-P-4 | source-all | 288 | 0.333333 | 0.025833 | 0.077499 |
| L-P-4 | CORAL-all | 288 | 0.300000 | 0.035154 | 0.117179 |
| L-P-4 | generated-all | 2304 | 0.033333 | 0.033163 | 0.994885 |
| L-P-4 | C-target | 64 | 0.333333 | 0.026134 | 0.078402 |
| F-P | C-source-post | 192 | 0.166667 | 0.013277 | 0.079662 |
| F-P | C-source-CORAL | 192 | 0.166667 | 0.029977 | 0.179860 |
| F-P | C-target | 64 | 0.333333 | 0.027387 | 0.082160 |
| F-P | U-RR | 96 | 0.166667 | 0.005987 | 0.035921 |
| F-P | U-generated | 768 | 0.166667 | 0.014553 | 0.087317 |
| F-RR | C-source-post | 192 | 0.166667 | 0.011099 | 0.066596 |
| F-RR | C-source-CORAL | 192 | 0.166667 | 0.023579 | 0.141472 |
| F-RR | C-target | 64 | 0.333333 | 0.021319 | 0.063956 |
| F-RR | U-RR | 96 | 0.333333 | 0.010690 | 0.032069 |
| F-G | C-source-post | 192 | 0.166667 | 0.013818 | 0.082907 |
| F-G | C-source-CORAL | 192 | 0.166667 | 0.031233 | 0.187400 |
| F-G | C-target | 64 | 0.333333 | 0.028492 | 0.085477 |
| F-G | U-RR | 96 | 0.166667 | 0.006320 | 0.037920 |
| F-G | U-generated | 768 | 0.166667 | 0.019365 | 0.116192 |
| S-legacy | source-all | 288 | 0.333333 | 0.018719 | 0.056156 |
| S-legacy | CORAL-all | 288 | 0.333333 | 0.032134 | 0.096402 |
| S-legacy | C-target | 64 | 0.333333 | 0.010692 | 0.032075 |
| S-4 | source-all | 288 | 0.333333 | 0.018719 | 0.056156 |
| S-4 | CORAL-all | 288 | 0.333333 | 0.032134 | 0.096402 |
| S-4 | C-target | 64 | 0.333333 | 0.010692 | 0.032075 |
| L-P-legacy | source-all | 288 | 0.333333 | 0.025914 | 0.077742 |
| L-P-legacy | CORAL-all | 288 | 0.300000 | 0.038986 | 0.129954 |
| L-P-legacy | generated-all | 2304 | 0.033333 | 0.035405 | 1.062136 |
| L-P-legacy | C-target | 64 | 0.333333 | 0.013898 | 0.041693 |
| L-P-4 | source-all | 288 | 0.333333 | 0.025914 | 0.077742 |
| L-P-4 | CORAL-all | 288 | 0.300000 | 0.038986 | 0.129954 |
| L-P-4 | generated-all | 2304 | 0.033333 | 0.035405 | 1.062136 |
| L-P-4 | C-target | 64 | 0.333333 | 0.013898 | 0.041693 |
| F-P | C-source-post | 192 | 0.166667 | 0.005595 | 0.033573 |
| F-P | C-source-CORAL | 192 | 0.166667 | 0.027700 | 0.166200 |
| F-P | C-target | 64 | 0.333333 | 0.018767 | 0.056301 |
| F-P | U-RR | 96 | 0.166667 | 0.022007 | 0.132042 |
| F-P | U-generated | 768 | 0.166667 | 0.028342 | 0.170053 |
| F-RR | C-source-post | 192 | 0.166667 | 0.004572 | 0.027435 |
| F-RR | C-source-CORAL | 192 | 0.166667 | 0.018040 | 0.108242 |
| F-RR | C-target | 64 | 0.333333 | 0.012874 | 0.038622 |
| F-RR | U-RR | 96 | 0.333333 | 0.022393 | 0.067178 |
| F-G | C-source-post | 192 | 0.166667 | 0.006440 | 0.038643 |
| F-G | C-source-CORAL | 192 | 0.166667 | 0.032396 | 0.194374 |
| F-G | C-target | 64 | 0.333333 | 0.024522 | 0.073565 |
| F-G | U-RR | 96 | 0.166667 | 0.026074 | 0.156442 |
| F-G | U-generated | 768 | 0.166667 | 0.043723 | 0.262339 |
| S-legacy | source-all | 288 | 0.333333 | 0.019715 | 0.059146 |
| S-legacy | CORAL-all | 288 | 0.333333 | 0.031684 | 0.095051 |
| S-legacy | C-target | 64 | 0.333333 | 0.016083 | 0.048250 |
| S-4 | source-all | 288 | 0.333333 | 0.019715 | 0.059146 |
| S-4 | CORAL-all | 288 | 0.333333 | 0.031684 | 0.095051 |
| S-4 | C-target | 64 | 0.333333 | 0.016083 | 0.048250 |
| L-P-legacy | source-all | 288 | 0.333333 | 0.027499 | 0.082498 |
| L-P-legacy | CORAL-all | 288 | 0.300000 | 0.037625 | 0.125418 |
| L-P-legacy | generated-all | 2304 | 0.033333 | 0.036150 | 1.084488 |
| L-P-legacy | C-target | 64 | 0.333333 | 0.020343 | 0.061029 |
| L-P-4 | source-all | 288 | 0.333333 | 0.027499 | 0.082498 |
| L-P-4 | CORAL-all | 288 | 0.300000 | 0.037625 | 0.125418 |
| L-P-4 | generated-all | 2304 | 0.033333 | 0.036150 | 1.084488 |
| L-P-4 | C-target | 64 | 0.333333 | 0.020343 | 0.061029 |
| F-P | C-source-post | 192 | 0.166667 | 0.006522 | 0.039131 |
| F-P | C-source-CORAL | 192 | 0.166667 | 0.030006 | 0.180037 |
| F-P | C-target | 64 | 0.333333 | 0.025104 | 0.075313 |
| F-P | U-RR | 96 | 0.166667 | 0.011537 | 0.069224 |
| F-P | U-generated | 768 | 0.166667 | 0.021715 | 0.130287 |
| F-RR | C-source-post | 192 | 0.166667 | 0.004814 | 0.028884 |
| F-RR | C-source-CORAL | 192 | 0.166667 | 0.021803 | 0.130817 |
| F-RR | C-target | 64 | 0.333333 | 0.017314 | 0.051943 |
| F-RR | U-RR | 96 | 0.333333 | 0.017631 | 0.052893 |
| F-G | C-source-post | 192 | 0.166667 | 0.008369 | 0.050215 |
| F-G | C-source-CORAL | 192 | 0.166667 | 0.037052 | 0.222315 |
| F-G | C-target | 64 | 0.333333 | 0.034306 | 0.102918 |
| F-G | U-RR | 96 | 0.166667 | 0.011433 | 0.068595 |
| F-G | U-generated | 768 | 0.166667 | 0.040116 | 0.240696 |
| S-legacy | source-all | 288 | 0.333333 | 0.019728 | 0.059183 |
| S-legacy | CORAL-all | 288 | 0.333333 | 0.028192 | 0.084576 |
| S-legacy | C-target | 64 | 0.333333 | 0.017571 | 0.052713 |
| S-4 | source-all | 288 | 0.333333 | 0.019728 | 0.059183 |
| S-4 | CORAL-all | 288 | 0.333333 | 0.028192 | 0.084576 |
| S-4 | C-target | 64 | 0.333333 | 0.017571 | 0.052713 |
| L-P-legacy | source-all | 288 | 0.333333 | 0.020719 | 0.062158 |
| L-P-legacy | CORAL-all | 288 | 0.300000 | 0.027319 | 0.091064 |
| L-P-legacy | generated-all | 2304 | 0.033333 | 0.009231 | 0.276928 |
| L-P-legacy | C-target | 64 | 0.333333 | 0.018928 | 0.056783 |
| L-P-4 | source-all | 288 | 0.333333 | 0.020719 | 0.062158 |
| L-P-4 | CORAL-all | 288 | 0.300000 | 0.027319 | 0.091064 |
| L-P-4 | generated-all | 2304 | 0.033333 | 0.009231 | 0.276928 |
| L-P-4 | C-target | 64 | 0.333333 | 0.018928 | 0.056783 |
| F-P | C-source-post | 192 | 0.166667 | 0.013235 | 0.079409 |
| F-P | C-source-CORAL | 192 | 0.166667 | 0.025559 | 0.153353 |
| F-P | C-target | 64 | 0.333333 | 0.020335 | 0.061005 |
| F-P | U-RR | 96 | 0.166667 | 0.005143 | 0.030861 |
| F-P | U-generated | 768 | 0.166667 | 0.005878 | 0.035270 |
| F-RR | C-source-post | 192 | 0.166667 | 0.012764 | 0.076585 |
| F-RR | C-source-CORAL | 192 | 0.166667 | 0.024132 | 0.144792 |
| F-RR | C-target | 64 | 0.333333 | 0.018043 | 0.054128 |
| F-RR | U-RR | 96 | 0.333333 | 0.008378 | 0.025135 |
| F-G | C-source-post | 192 | 0.166667 | 0.015398 | 0.092387 |
| F-G | C-source-CORAL | 192 | 0.166667 | 0.033598 | 0.201585 |
| F-G | C-target | 64 | 0.333333 | 0.025127 | 0.075380 |
| F-G | U-RR | 96 | 0.166667 | 0.004596 | 0.027574 |
| F-G | U-generated | 768 | 0.166667 | 0.020298 | 0.121788 |
| S-legacy | source-all | 288 | 0.333333 | 0.020872 | 0.062615 |
| S-legacy | CORAL-all | 288 | 0.333333 | 0.029990 | 0.089970 |
| S-legacy | C-target | 64 | 0.333333 | 0.009238 | 0.027714 |
| S-4 | source-all | 288 | 0.333333 | 0.020872 | 0.062615 |
| S-4 | CORAL-all | 288 | 0.333333 | 0.029990 | 0.089970 |
| S-4 | C-target | 64 | 0.333333 | 0.009238 | 0.027714 |
| L-P-legacy | source-all | 288 | 0.333333 | 0.021856 | 0.065569 |
| L-P-legacy | CORAL-all | 288 | 0.300000 | 0.029682 | 0.098941 |
| L-P-legacy | generated-all | 2304 | 0.033333 | 0.009483 | 0.284495 |
| L-P-legacy | C-target | 64 | 0.333333 | 0.010362 | 0.031085 |
| L-P-4 | source-all | 288 | 0.333333 | 0.021856 | 0.065569 |
| L-P-4 | CORAL-all | 288 | 0.300000 | 0.029682 | 0.098941 |
| L-P-4 | generated-all | 2304 | 0.033333 | 0.009483 | 0.284495 |
| L-P-4 | C-target | 64 | 0.333333 | 0.010362 | 0.031085 |
| F-P | C-source-post | 192 | 0.166667 | 0.004132 | 0.024792 |
| F-P | C-source-CORAL | 192 | 0.166667 | 0.020697 | 0.124182 |
| F-P | C-target | 64 | 0.333333 | 0.012311 | 0.036932 |
| F-P | U-RR | 96 | 0.166667 | 0.012413 | 0.074478 |
| F-P | U-generated | 768 | 0.166667 | 0.016091 | 0.096548 |
| F-RR | C-source-post | 192 | 0.166667 | 0.003806 | 0.022834 |
| F-RR | C-source-CORAL | 192 | 0.166667 | 0.016199 | 0.097192 |
| F-RR | C-target | 64 | 0.333333 | 0.009732 | 0.029195 |
| F-RR | U-RR | 96 | 0.333333 | 0.018104 | 0.054313 |
| F-G | C-source-post | 192 | 0.166667 | 0.006014 | 0.036082 |
| F-G | C-source-CORAL | 192 | 0.166667 | 0.032774 | 0.196645 |
| F-G | C-target | 64 | 0.333333 | 0.020091 | 0.060272 |
| F-G | U-RR | 96 | 0.166667 | 0.022849 | 0.137095 |
| F-G | U-generated | 768 | 0.166667 | 0.035297 | 0.211782 |
| S-legacy | source-all | 288 | 0.333333 | 0.022787 | 0.068361 |
| S-legacy | CORAL-all | 288 | 0.333333 | 0.028486 | 0.085459 |
| S-legacy | C-target | 64 | 0.333333 | 0.012049 | 0.036148 |
| S-4 | source-all | 288 | 0.333333 | 0.022787 | 0.068361 |
| S-4 | CORAL-all | 288 | 0.333333 | 0.028486 | 0.085459 |
| S-4 | C-target | 64 | 0.333333 | 0.012049 | 0.036148 |
| L-P-legacy | source-all | 288 | 0.333333 | 0.024120 | 0.072361 |
| L-P-legacy | CORAL-all | 288 | 0.300000 | 0.028185 | 0.093952 |
| L-P-legacy | generated-all | 2304 | 0.033333 | 0.009974 | 0.299231 |
| L-P-legacy | C-target | 64 | 0.333333 | 0.013624 | 0.040872 |
| L-P-4 | source-all | 288 | 0.333333 | 0.024120 | 0.072361 |
| L-P-4 | CORAL-all | 288 | 0.300000 | 0.028185 | 0.093952 |
| L-P-4 | generated-all | 2304 | 0.033333 | 0.009974 | 0.299231 |
| L-P-4 | C-target | 64 | 0.333333 | 0.013624 | 0.040872 |
| F-P | C-source-post | 192 | 0.166667 | 0.006364 | 0.038182 |
| F-P | C-source-CORAL | 192 | 0.166667 | 0.022268 | 0.133611 |
| F-P | C-target | 64 | 0.333333 | 0.017457 | 0.052370 |
| F-P | U-RR | 96 | 0.166667 | 0.010450 | 0.062702 |
| F-P | U-generated | 768 | 0.166667 | 0.012466 | 0.074794 |
| F-RR | C-source-post | 192 | 0.166667 | 0.005906 | 0.035434 |
| F-RR | C-source-CORAL | 192 | 0.166667 | 0.019178 | 0.115068 |
| F-RR | C-target | 64 | 0.333333 | 0.013987 | 0.041961 |
| F-RR | U-RR | 96 | 0.333333 | 0.017431 | 0.052293 |
| F-G | C-source-post | 192 | 0.166667 | 0.008489 | 0.050936 |
| F-G | C-source-CORAL | 192 | 0.166667 | 0.032836 | 0.197018 |
| F-G | C-target | 64 | 0.333333 | 0.028692 | 0.086075 |
| F-G | U-RR | 96 | 0.166667 | 0.012272 | 0.073630 |
| F-G | U-generated | 768 | 0.166667 | 0.031769 | 0.190613 |
| S-legacy | source-all | 288 | 0.333333 | 0.018199 | 0.054597 |
| S-legacy | CORAL-all | 288 | 0.333333 | 0.024118 | 0.072355 |
| S-legacy | C-target | 64 | 0.333333 | 0.020891 | 0.062674 |
| S-4 | source-all | 288 | 0.333333 | 0.018199 | 0.054597 |
| S-4 | CORAL-all | 288 | 0.333333 | 0.024118 | 0.072355 |
| S-4 | C-target | 64 | 0.333333 | 0.020891 | 0.062674 |
| L-P-legacy | source-all | 288 | 0.333333 | 0.021861 | 0.065583 |
| L-P-legacy | CORAL-all | 288 | 0.300000 | 0.025797 | 0.085989 |
| L-P-legacy | generated-all | 2304 | 0.033333 | 0.019899 | 0.596981 |
| L-P-legacy | C-target | 64 | 0.333333 | 0.023986 | 0.071959 |
| L-P-4 | source-all | 288 | 0.333333 | 0.021861 | 0.065583 |
| L-P-4 | CORAL-all | 288 | 0.300000 | 0.025797 | 0.085989 |
| L-P-4 | generated-all | 2304 | 0.033333 | 0.019899 | 0.596981 |
| L-P-4 | C-target | 64 | 0.333333 | 0.023986 | 0.071959 |
| F-P | C-source-post | 192 | 0.166667 | 0.014973 | 0.089841 |
| F-P | C-source-CORAL | 192 | 0.166667 | 0.023479 | 0.140873 |
| F-P | C-target | 64 | 0.333333 | 0.023691 | 0.071072 |
| F-P | U-RR | 96 | 0.166667 | 0.003277 | 0.019662 |
| F-P | U-generated | 768 | 0.166667 | 0.008965 | 0.053787 |
| F-RR | C-source-post | 192 | 0.166667 | 0.013528 | 0.081165 |
| F-RR | C-source-CORAL | 192 | 0.166667 | 0.020257 | 0.121543 |
| F-RR | C-target | 64 | 0.333333 | 0.021387 | 0.064162 |
| F-RR | U-RR | 96 | 0.333333 | 0.007131 | 0.021393 |
| F-G | C-source-post | 192 | 0.166667 | 0.016284 | 0.097702 |
| F-G | C-source-CORAL | 192 | 0.166667 | 0.026438 | 0.158628 |
| F-G | C-target | 64 | 0.333333 | 0.028240 | 0.084719 |
| F-G | U-RR | 96 | 0.166667 | 0.003428 | 0.020569 |
| F-G | U-generated | 768 | 0.166667 | 0.021580 | 0.129481 |
| S-legacy | source-all | 288 | 0.333333 | 0.020240 | 0.060720 |
| S-legacy | CORAL-all | 288 | 0.333333 | 0.022256 | 0.066769 |
| S-legacy | C-target | 64 | 0.333333 | 0.012369 | 0.037108 |
| S-4 | source-all | 288 | 0.333333 | 0.020240 | 0.060720 |
| S-4 | CORAL-all | 288 | 0.333333 | 0.022256 | 0.066769 |
| S-4 | C-target | 64 | 0.333333 | 0.012369 | 0.037108 |
| L-P-legacy | source-all | 288 | 0.333333 | 0.023770 | 0.071310 |
| L-P-legacy | CORAL-all | 288 | 0.300000 | 0.024631 | 0.082103 |
| L-P-legacy | generated-all | 2304 | 0.033333 | 0.018234 | 0.547011 |
| L-P-legacy | C-target | 64 | 0.333333 | 0.014325 | 0.042975 |
| L-P-4 | source-all | 288 | 0.333333 | 0.023770 | 0.071310 |
| L-P-4 | CORAL-all | 288 | 0.300000 | 0.024631 | 0.082103 |
| L-P-4 | generated-all | 2304 | 0.033333 | 0.018234 | 0.547011 |
| L-P-4 | C-target | 64 | 0.333333 | 0.014325 | 0.042975 |
| F-P | C-source-post | 192 | 0.166667 | 0.004795 | 0.028770 |
| F-P | C-source-CORAL | 192 | 0.166667 | 0.015730 | 0.094382 |
| F-P | C-target | 64 | 0.333333 | 0.015676 | 0.047027 |
| F-P | U-RR | 96 | 0.166667 | 0.012195 | 0.073173 |
| F-P | U-generated | 768 | 0.166667 | 0.015065 | 0.090389 |
| F-RR | C-source-post | 192 | 0.166667 | 0.004042 | 0.024251 |
| F-RR | C-source-CORAL | 192 | 0.166667 | 0.011328 | 0.067967 |
| F-RR | C-target | 64 | 0.333333 | 0.012610 | 0.037830 |
| F-RR | U-RR | 96 | 0.333333 | 0.016635 | 0.049904 |
| F-G | C-source-post | 192 | 0.166667 | 0.006195 | 0.037170 |
| F-G | C-source-CORAL | 192 | 0.166667 | 0.021664 | 0.129981 |
| F-G | C-target | 64 | 0.333333 | 0.021219 | 0.063657 |
| F-G | U-RR | 96 | 0.166667 | 0.017627 | 0.105759 |
| F-G | U-generated | 768 | 0.166667 | 0.032095 | 0.192571 |
| S-legacy | source-all | 288 | 0.333333 | 0.021442 | 0.064325 |
| S-legacy | CORAL-all | 288 | 0.333333 | 0.026222 | 0.078666 |
| S-legacy | C-target | 64 | 0.333333 | 0.014802 | 0.044407 |
| S-4 | source-all | 288 | 0.333333 | 0.021442 | 0.064325 |
| S-4 | CORAL-all | 288 | 0.333333 | 0.026222 | 0.078666 |
| S-4 | C-target | 64 | 0.333333 | 0.014802 | 0.044407 |
| L-P-legacy | source-all | 288 | 0.333333 | 0.025948 | 0.077845 |
| L-P-legacy | CORAL-all | 288 | 0.300000 | 0.028929 | 0.096432 |
| L-P-legacy | generated-all | 2304 | 0.033333 | 0.021273 | 0.638203 |
| L-P-legacy | C-target | 64 | 0.333333 | 0.017211 | 0.051633 |
| L-P-4 | source-all | 288 | 0.333333 | 0.025948 | 0.077845 |
| L-P-4 | CORAL-all | 288 | 0.300000 | 0.028929 | 0.096432 |
| L-P-4 | generated-all | 2304 | 0.033333 | 0.021273 | 0.638203 |
| L-P-4 | C-target | 64 | 0.333333 | 0.017211 | 0.051633 |
| F-P | C-source-post | 192 | 0.166667 | 0.017100 | 0.102598 |
| F-P | C-source-CORAL | 192 | 0.166667 | 0.025936 | 0.155619 |
| F-P | C-target | 64 | 0.333333 | 0.017088 | 0.051263 |
| F-P | U-RR | 96 | 0.166667 | 0.004511 | 0.027066 |
| F-P | U-generated | 768 | 0.166667 | 0.008466 | 0.050798 |
| F-RR | C-source-post | 192 | 0.166667 | 0.014923 | 0.089538 |
| F-RR | C-source-CORAL | 192 | 0.166667 | 0.021976 | 0.131854 |
| F-RR | C-target | 64 | 0.333333 | 0.015078 | 0.045233 |
| F-RR | U-RR | 96 | 0.333333 | 0.008295 | 0.024886 |
| F-G | C-source-post | 192 | 0.166667 | 0.017729 | 0.106374 |
| F-G | C-source-CORAL | 192 | 0.166667 | 0.028827 | 0.172959 |
| F-G | C-target | 64 | 0.333333 | 0.019859 | 0.059577 |
| F-G | U-RR | 96 | 0.166667 | 0.004416 | 0.026497 |
| F-G | U-generated | 768 | 0.166667 | 0.016845 | 0.101068 |
| S-legacy | source-all | 288 | 0.333333 | 0.023768 | 0.071303 |
| S-legacy | CORAL-all | 288 | 0.333333 | 0.028560 | 0.085681 |
| S-legacy | C-target | 64 | 0.333333 | 0.010148 | 0.030444 |
| S-4 | source-all | 288 | 0.333333 | 0.023768 | 0.071303 |
| S-4 | CORAL-all | 288 | 0.333333 | 0.028560 | 0.085681 |
| S-4 | C-target | 64 | 0.333333 | 0.010148 | 0.030444 |
| L-P-legacy | source-all | 288 | 0.333333 | 0.029018 | 0.087053 |
| L-P-legacy | CORAL-all | 288 | 0.300000 | 0.032159 | 0.107196 |
| L-P-legacy | generated-all | 2304 | 0.033333 | 0.024181 | 0.725435 |
| L-P-legacy | C-target | 64 | 0.333333 | 0.012378 | 0.037135 |
| L-P-4 | source-all | 288 | 0.333333 | 0.029018 | 0.087053 |
| L-P-4 | CORAL-all | 288 | 0.300000 | 0.032159 | 0.107196 |
| L-P-4 | generated-all | 2304 | 0.033333 | 0.024181 | 0.725435 |
| L-P-4 | C-target | 64 | 0.333333 | 0.012378 | 0.037135 |
| F-P | C-source-post | 192 | 0.166667 | 0.008015 | 0.048092 |
| F-P | C-source-CORAL | 192 | 0.166667 | 0.021836 | 0.131015 |
| F-P | C-target | 64 | 0.333333 | 0.015935 | 0.047804 |
| F-P | U-RR | 96 | 0.166667 | 0.018696 | 0.112175 |
| F-P | U-generated | 768 | 0.166667 | 0.024997 | 0.149981 |
| F-RR | C-source-post | 192 | 0.166667 | 0.006661 | 0.039969 |
| F-RR | C-source-CORAL | 192 | 0.166667 | 0.014608 | 0.087645 |
| F-RR | C-target | 64 | 0.333333 | 0.010873 | 0.032618 |
| F-RR | U-RR | 96 | 0.333333 | 0.022242 | 0.066726 |
| F-G | C-source-post | 192 | 0.166667 | 0.009055 | 0.054330 |
| F-G | C-source-CORAL | 192 | 0.166667 | 0.024792 | 0.148755 |
| F-G | C-target | 64 | 0.333333 | 0.020137 | 0.060410 |
| F-G | U-RR | 96 | 0.166667 | 0.023676 | 0.142057 |
| F-G | U-generated | 768 | 0.166667 | 0.035964 | 0.215782 |
| S-legacy | source-all | 288 | 0.333333 | 0.023849 | 0.071548 |
| S-legacy | CORAL-all | 288 | 0.333333 | 0.029409 | 0.088228 |
| S-legacy | C-target | 64 | 0.333333 | 0.012460 | 0.037381 |
| S-4 | source-all | 288 | 0.333333 | 0.023849 | 0.071548 |
| S-4 | CORAL-all | 288 | 0.333333 | 0.029409 | 0.088228 |
| S-4 | C-target | 64 | 0.333333 | 0.012460 | 0.037381 |
| L-P-legacy | source-all | 288 | 0.333333 | 0.028957 | 0.086870 |
| L-P-legacy | CORAL-all | 288 | 0.300000 | 0.031448 | 0.104826 |
| L-P-legacy | generated-all | 2304 | 0.033333 | 0.022526 | 0.675782 |
| L-P-legacy | C-target | 64 | 0.333333 | 0.014903 | 0.044708 |
| L-P-4 | source-all | 288 | 0.333333 | 0.028957 | 0.086870 |
| L-P-4 | CORAL-all | 288 | 0.300000 | 0.031448 | 0.104826 |
| L-P-4 | generated-all | 2304 | 0.033333 | 0.022526 | 0.675782 |
| L-P-4 | C-target | 64 | 0.333333 | 0.014903 | 0.044708 |
| F-P | C-source-post | 192 | 0.166667 | 0.009633 | 0.057795 |
| F-P | C-source-CORAL | 192 | 0.166667 | 0.025284 | 0.151704 |
| F-P | C-target | 64 | 0.333333 | 0.017929 | 0.053787 |
| F-P | U-RR | 96 | 0.166667 | 0.013308 | 0.079850 |
| F-P | U-generated | 768 | 0.166667 | 0.017999 | 0.107991 |
| F-RR | C-source-post | 192 | 0.166667 | 0.006826 | 0.040958 |
| F-RR | C-source-CORAL | 192 | 0.166667 | 0.019649 | 0.117896 |
| F-RR | C-target | 64 | 0.333333 | 0.014100 | 0.042300 |
| F-RR | U-RR | 96 | 0.333333 | 0.020181 | 0.060544 |
| F-G | C-source-post | 192 | 0.166667 | 0.011324 | 0.067946 |
| F-G | C-source-CORAL | 192 | 0.166667 | 0.029887 | 0.179325 |
| F-G | C-target | 64 | 0.333333 | 0.026098 | 0.078293 |
| F-G | U-RR | 96 | 0.166667 | 0.013656 | 0.081936 |
| F-G | U-generated | 768 | 0.166667 | 0.031880 | 0.191280 |
| S-legacy | source-all | 288 | 0.333333 | 0.020114 | 0.060342 |
| S-legacy | CORAL-all | 288 | 0.333333 | 0.028354 | 0.085061 |
| S-legacy | C-target | 64 | 0.333333 | 0.019054 | 0.057161 |
| S-4 | source-all | 288 | 0.333333 | 0.020114 | 0.060342 |
| S-4 | CORAL-all | 288 | 0.333333 | 0.028354 | 0.085061 |
| S-4 | C-target | 64 | 0.333333 | 0.019054 | 0.057161 |
| L-P-legacy | source-all | 288 | 0.333333 | 0.026083 | 0.078249 |
| L-P-legacy | CORAL-all | 288 | 0.300000 | 0.032586 | 0.108620 |
| L-P-legacy | generated-all | 2304 | 0.033333 | 0.030402 | 0.912062 |
| L-P-legacy | C-target | 64 | 0.333333 | 0.022482 | 0.067445 |
| L-P-4 | source-all | 288 | 0.333333 | 0.026083 | 0.078249 |
| L-P-4 | CORAL-all | 288 | 0.300000 | 0.032586 | 0.108620 |
| L-P-4 | generated-all | 2304 | 0.033333 | 0.030402 | 0.912062 |
| L-P-4 | C-target | 64 | 0.333333 | 0.022482 | 0.067445 |
| F-P | C-source-post | 192 | 0.166667 | 0.014002 | 0.084009 |
| F-P | C-source-CORAL | 192 | 0.166667 | 0.029813 | 0.178879 |
| F-P | C-target | 64 | 0.333333 | 0.023217 | 0.069651 |
| F-P | U-RR | 96 | 0.166667 | 0.003961 | 0.023767 |
| F-P | U-generated | 768 | 0.166667 | 0.010400 | 0.062399 |
| F-RR | C-source-post | 192 | 0.166667 | 0.012779 | 0.076671 |
| F-RR | C-source-CORAL | 192 | 0.166667 | 0.024619 | 0.147714 |
| F-RR | C-target | 64 | 0.333333 | 0.019567 | 0.058700 |
| F-RR | U-RR | 96 | 0.333333 | 0.007928 | 0.023783 |
| F-G | C-source-post | 192 | 0.166667 | 0.015277 | 0.091661 |
| F-G | C-source-CORAL | 192 | 0.166667 | 0.033070 | 0.198418 |
| F-G | C-target | 64 | 0.333333 | 0.026755 | 0.080264 |
| F-G | U-RR | 96 | 0.166667 | 0.004355 | 0.026129 |
| F-G | U-generated | 768 | 0.166667 | 0.019334 | 0.116003 |
| S-legacy | source-all | 288 | 0.333333 | 0.021650 | 0.064949 |
| S-legacy | CORAL-all | 288 | 0.333333 | 0.030114 | 0.090341 |
| S-legacy | C-target | 64 | 0.333333 | 0.011241 | 0.033724 |
| S-4 | source-all | 288 | 0.333333 | 0.021650 | 0.064949 |
| S-4 | CORAL-all | 288 | 0.333333 | 0.030114 | 0.090341 |
| S-4 | C-target | 64 | 0.333333 | 0.011241 | 0.033724 |
| L-P-legacy | source-all | 288 | 0.333333 | 0.028010 | 0.084029 |
| L-P-legacy | CORAL-all | 288 | 0.300000 | 0.035622 | 0.118741 |
| L-P-legacy | generated-all | 2304 | 0.033333 | 0.030805 | 0.924137 |
| L-P-legacy | C-target | 64 | 0.333333 | 0.013714 | 0.041142 |
| L-P-4 | source-all | 288 | 0.333333 | 0.028010 | 0.084029 |
| L-P-4 | CORAL-all | 288 | 0.300000 | 0.035622 | 0.118741 |
| L-P-4 | generated-all | 2304 | 0.033333 | 0.030805 | 0.924137 |
| L-P-4 | C-target | 64 | 0.333333 | 0.013714 | 0.041142 |
| F-P | C-source-post | 192 | 0.166667 | 0.005973 | 0.035838 |
| F-P | C-source-CORAL | 192 | 0.166667 | 0.025385 | 0.152310 |
| F-P | C-target | 64 | 0.333333 | 0.018214 | 0.054641 |
| F-P | U-RR | 96 | 0.166667 | 0.018832 | 0.112990 |
| F-P | U-generated | 768 | 0.166667 | 0.026521 | 0.159129 |
| F-RR | C-source-post | 192 | 0.166667 | 0.004590 | 0.027541 |
| F-RR | C-source-CORAL | 192 | 0.166667 | 0.015929 | 0.095572 |
| F-RR | C-target | 64 | 0.333333 | 0.013173 | 0.039520 |
| F-RR | U-RR | 96 | 0.333333 | 0.022057 | 0.066170 |
| F-G | C-source-post | 192 | 0.166667 | 0.007001 | 0.042003 |
| F-G | C-source-CORAL | 192 | 0.166667 | 0.030322 | 0.181932 |
| F-G | C-target | 64 | 0.333333 | 0.022690 | 0.068070 |
| F-G | U-RR | 96 | 0.166667 | 0.024134 | 0.144806 |
| F-G | U-generated | 768 | 0.166667 | 0.037694 | 0.226164 |
| S-legacy | source-all | 288 | 0.333333 | 0.021338 | 0.064014 |
| S-legacy | CORAL-all | 288 | 0.333333 | 0.030874 | 0.092623 |
| S-legacy | C-target | 64 | 0.333333 | 0.013209 | 0.039627 |
| S-4 | source-all | 288 | 0.333333 | 0.021338 | 0.064014 |
| S-4 | CORAL-all | 288 | 0.333333 | 0.030874 | 0.092623 |
| S-4 | C-target | 64 | 0.333333 | 0.013209 | 0.039627 |
| L-P-legacy | source-all | 288 | 0.333333 | 0.026770 | 0.080309 |
| L-P-legacy | CORAL-all | 288 | 0.300000 | 0.034531 | 0.115104 |
| L-P-legacy | generated-all | 2304 | 0.033333 | 0.030395 | 0.911855 |
| L-P-legacy | C-target | 64 | 0.333333 | 0.015688 | 0.047064 |
| L-P-4 | source-all | 288 | 0.333333 | 0.026770 | 0.080309 |
| L-P-4 | CORAL-all | 288 | 0.300000 | 0.034531 | 0.115104 |
| L-P-4 | generated-all | 2304 | 0.033333 | 0.030395 | 0.911855 |
| L-P-4 | C-target | 64 | 0.333333 | 0.015688 | 0.047064 |
| F-P | C-source-post | 192 | 0.166667 | 0.006459 | 0.038756 |
| F-P | C-source-CORAL | 192 | 0.166667 | 0.025991 | 0.155946 |
| F-P | C-target | 64 | 0.333333 | 0.021782 | 0.065346 |
| F-P | U-RR | 96 | 0.166667 | 0.011990 | 0.071942 |
| F-P | U-generated | 768 | 0.166667 | 0.020671 | 0.124026 |
| F-RR | C-source-post | 192 | 0.166667 | 0.005073 | 0.030437 |
| F-RR | C-source-CORAL | 192 | 0.166667 | 0.019578 | 0.117467 |
| F-RR | C-target | 64 | 0.333333 | 0.014789 | 0.044366 |
| F-RR | U-RR | 96 | 0.333333 | 0.019173 | 0.057518 |
| F-G | C-source-post | 192 | 0.166667 | 0.007918 | 0.047508 |
| F-G | C-source-CORAL | 192 | 0.166667 | 0.033072 | 0.198431 |
| F-G | C-target | 64 | 0.333333 | 0.027029 | 0.081088 |
| F-G | U-RR | 96 | 0.166667 | 0.013209 | 0.079255 |
| F-G | U-generated | 768 | 0.166667 | 0.035413 | 0.212480 |

| 方法 |
| --- |
| S-legacy |
| S-4 |
| L-P-legacy |
| L-P-4 |
| F-P |
| F-RR |
| F-G |
| S-legacy |
| S-4 |
| L-P-legacy |
| L-P-4 |
| F-P |
| F-RR |
| F-G |
| S-legacy |
| S-4 |
| L-P-legacy |
| L-P-4 |
| F-P |
| F-RR |
| F-G |
| S-legacy |
| S-4 |
| L-P-legacy |
| L-P-4 |
| F-P |
| F-RR |
| F-G |
| S-legacy |
| S-4 |
| L-P-legacy |
| L-P-4 |
| F-P |
| F-RR |
| F-G |
| S-legacy |
| S-4 |
| L-P-legacy |
| L-P-4 |
| F-P |
| F-RR |
| F-G |
| S-legacy |
| S-4 |
| L-P-legacy |
| L-P-4 |
| F-P |
| F-RR |
| F-G |
| S-legacy |
| S-4 |
| L-P-legacy |
| L-P-4 |
| F-P |
| F-RR |
| F-G |
| S-legacy |
| S-4 |
| L-P-legacy |
| L-P-4 |
| F-P |
| F-RR |
| F-G |
| S-legacy |
| S-4 |
| L-P-legacy |
| L-P-4 |
| F-P |
| F-RR |
| F-G |
| S-legacy |
| S-4 |
| L-P-legacy |
| L-P-4 |
| F-P |
| F-RR |
| F-G |
| S-legacy |
| S-4 |
| L-P-legacy |
| L-P-4 |
| F-P |
| F-RR |
| F-G |
| S-legacy |
| L-P-legacy |
| F-P |
| F-RR |
| F-G |
| S-4 |
| L-P-4 |
| S-legacy |
| L-P-legacy |
| F-P |
| F-RR |
| F-G |
| S-4 |
| L-P-4 |
| S-legacy |
| L-P-legacy |
| F-P |
| F-RR |
| F-G |
| S-4 |
| L-P-4 |
| S-legacy |
| L-P-legacy |
| F-P |
| F-RR |
| F-G |
| S-4 |
| L-P-4 |
| S-legacy |
| S-4 |
| L-P-legacy |
| L-P-4 |
| F-P |
| F-RR |
| F-G |
| S-legacy |
| S-4 |
| L-P-legacy |
| L-P-4 |
| F-P |
| F-RR |
| F-G |
| S-legacy |
| S-4 |
| L-P-legacy |
| L-P-4 |
| F-P |
| F-RR |
| F-G |
| S-legacy |
| S-4 |
| L-P-legacy |
| L-P-4 |
| F-P |
| F-RR |
| F-G |
| S-legacy |
| S-4 |
| L-P-legacy |
| L-P-4 |
| F-P |
| F-RR |
| F-G |
| S-legacy |
| S-4 |
| L-P-legacy |
| L-P-4 |
| F-P |
| F-RR |
| F-G |
| S-legacy |
| S-4 |
| L-P-legacy |
| L-P-4 |
| F-P |
| F-RR |
| F-G |
| S-legacy |
| S-4 |
| L-P-legacy |
| L-P-4 |
| F-P |
| F-RR |
| F-G |
| S-legacy |
| S-4 |
| L-P-legacy |
| L-P-4 |
| F-P |
| F-RR |
| F-G |
| S-legacy |
| S-4 |
| L-P-legacy |
| L-P-4 |
| F-P |
| F-RR |
| F-G |
| S-legacy |
| S-4 |
| L-P-legacy |
| L-P-4 |
| F-P |
| F-RR |
| F-G |
| S-legacy |
| S-4 |
| L-P-legacy |
| L-P-4 |
| F-P |
| F-RR |
| F-G |
| S-legacy |
| S-4 |
| L-P-legacy |
| L-P-4 |
| F-P |
| F-RR |
| F-G |
| S-legacy |
| S-4 |
| L-P-legacy |
| L-P-4 |
| F-P |
| F-RR |
| F-G |
| S-legacy |
| S-4 |
| L-P-legacy |
| L-P-4 |
| F-P |
| F-RR |
| F-G |
| S-legacy |
| S-4 |
| L-P-legacy |
| L-P-4 |
| F-P |
| F-RR |
| F-G |
| S-legacy |
| S-4 |
| L-P-legacy |
| L-P-4 |
| F-P |
| F-RR |
| F-G |
| S-legacy |
| S-4 |
| L-P-legacy |
| L-P-4 |
| F-P |
| F-RR |
| F-G |
| S-legacy |
| S-4 |
| L-P-legacy |
| L-P-4 |
| F-P |
| F-RR |
| F-G |
| S-legacy |
| S-4 |
| L-P-legacy |
| L-P-4 |
| F-P |
| F-RR |
| F-G |
| S-legacy |
| S-4 |
| L-P-legacy |
| L-P-4 |
| F-P |
| F-RR |
| F-G |
| S-legacy |
| S-4 |
| L-P-legacy |
| L-P-4 |
| F-P |
| F-RR |
| F-G |
| S-legacy |
| S-4 |
| L-P-legacy |
| L-P-4 |
| F-P |
| F-RR |
| F-G |
| S-legacy |
| S-4 |
| L-P-legacy |
| L-P-4 |
| F-P |
| F-RR |
| F-G |
| S-legacy |
| S-4 |
| L-P-legacy |
| L-P-4 |
| F-P |
| F-RR |
| F-G |
| S-legacy |
| S-4 |
| L-P-legacy |
| L-P-4 |
| F-P |
| F-RR |
| F-G |
| S-legacy |
| S-4 |
| L-P-legacy |
| L-P-4 |
| F-P |
| F-RR |
| F-G |
| S-legacy |
| S-4 |
| L-P-legacy |
| L-P-4 |
| F-P |
| F-RR |
| F-G |
| S-legacy |
| S-4 |
| L-P-legacy |
| L-P-4 |
| F-P |
| F-RR |
| F-G |
| S-legacy |
| S-4 |
| L-P-legacy |
| L-P-4 |
| F-P |
| F-RR |
| F-G |
| S-legacy |
| S-4 |
| L-P-legacy |
| L-P-4 |
| F-P |
| F-RR |
| F-G |
| S-legacy |
| S-4 |
| L-P-legacy |
| L-P-4 |
| F-P |
| F-RR |
| F-G |
| S-legacy |
| S-4 |
| L-P-legacy |
| L-P-4 |
| F-P |
| F-RR |
| F-G |
| S-legacy |
| S-4 |
| L-P-legacy |
| L-P-4 |
| F-P |
| F-RR |
| F-G |
| S-legacy |
| S-4 |
| L-P-legacy |
| L-P-4 |
| F-P |
| F-RR |
| F-G |
| S-legacy |
| S-4 |
| L-P-legacy |
| L-P-4 |
| F-P |
| F-RR |
| F-G |
| S-legacy |
| S-4 |
| L-P-legacy |
| L-P-4 |
| F-P |
| F-RR |
| F-G |
| S-legacy |
| S-4 |
| L-P-legacy |
| L-P-4 |
| F-P |
| F-RR |
| F-G |
| S-legacy |
| S-4 |
| L-P-legacy |
| L-P-4 |
| F-P |
| F-RR |
| F-G |
| S-legacy |
| S-4 |
| L-P-legacy |
| L-P-4 |
| F-P |
| F-RR |
| F-G |
| S-legacy |
| S-4 |
| L-P-legacy |
| L-P-4 |
| F-P |
| F-RR |
| F-G |
| S-legacy |
| S-4 |
| L-P-legacy |
| L-P-4 |
| F-P |
| F-RR |
| F-G |
| S-legacy |
| S-4 |
| L-P-legacy |
| L-P-4 |
| F-P |
| F-RR |
| F-G |
| S-legacy |
| S-4 |
| L-P-legacy |
| L-P-4 |
| F-P |
| F-RR |
| F-G |

本项尚未出现在传入汇总或已认证派生表中；报告不临时重算。

## 14. 计时、预算和CUDA

- 全轮累计活动：1705.654秒（0小时28分25.65秒）。
- 继承全部先导活动：895.615秒（0小时14分55.61秒）；不是从正式运行重新归零。
- 累计硬上限：7200.000秒（2小时00分00.00秒）；保守预计门：5760.000秒（1小时36分00.00秒）。

| field | value |
| --- | --- |
| samples | 77.000000 |
| utilization_mean | 32.155844 |
| utilization_peak | 61.000000 |
| device_memory_peak_MiB | 6954.000000 |
| torch_peak_allocated_MiB | 4441.193359 |
| torch_peak_reserved_MiB | 5298.000000 |
| device | NVIDIA GeForce RTX 4060 Ti |

GPU平均利用率包含冷启动、来源认证、CPU线搜索控制、哈希和文件封存空档。小型凸LR未必持续占满显存；数值使用CUDA64，不能通过增加未登记模型或改变精度来制造更高利用率。

### 14.1 逐角色计时

| role_id | 目标部署 | t_native | new_fits | exact_aliases | legacy_unique_models | material_seconds | legacy_replay_seconds | fit_wall_seconds | total_seconds | H_reads |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| main/f0/shadowsocks/G0/outer | shadowsocks | 4.000000 | 0.000000 | 2.000000 | 2.000000 | 0.831432 | 0.070350 | 0.066389 | 0.968897 | 0.000000 |
| main/f0/shadowsocks/G1/outer | shadowsocks | 4.000000 | 0.000000 | 2.000000 | 2.000000 | 0.795579 | 0.037927 | 0.060333 | 0.894716 | 0.000000 |
| main/f0/shadowsocks/G2/outer | shadowsocks | 4.000000 | 0.000000 | 2.000000 | 2.000000 | 0.722852 | 0.027357 | 0.057407 | 0.808236 | 0.000000 |
| main/f0/vless/G0/outer | vless | 4.000000 | 0.000000 | 2.000000 | 2.000000 | 0.722131 | 0.033184 | 0.057426 | 0.813422 | 0.000000 |
| main/f0/vless/G1/outer | vless | 4.000000 | 0.000000 | 2.000000 | 2.000000 | 0.716087 | 0.028253 | 0.059194 | 0.804122 | 0.000000 |
| main/f0/vless/G2/outer | vless | 4.000000 | 0.000000 | 2.000000 | 2.000000 | 0.713118 | 0.027055 | 0.057173 | 0.797943 | 0.000000 |
| main/f0/trojan/G0/outer | trojan | 4.000000 | 0.000000 | 2.000000 | 2.000000 | 0.774464 | 0.033520 | 0.064679 | 0.873357 | 0.000000 |
| main/f0/trojan/G1/outer | trojan | 4.000000 | 0.000000 | 2.000000 | 2.000000 | 0.710575 | 0.030759 | 0.062613 | 0.804653 | 0.000000 |
| main/f0/trojan/G2/outer | trojan | 4.000000 | 0.000000 | 2.000000 | 2.000000 | 0.782646 | 0.089797 | 0.059279 | 0.932537 | 0.000000 |
| main/f0/vmess/G0/outer | vmess | 4.000000 | 0.000000 | 2.000000 | 2.000000 | 0.721232 | 0.031321 | 0.065886 | 0.819071 | 0.000000 |
| main/f0/vmess/G1/outer | vmess | 4.000000 | 0.000000 | 2.000000 | 2.000000 | 0.714149 | 0.031242 | 0.056391 | 0.802450 | 0.000000 |
| main/f0/vmess/G2/outer | vmess | 4.000000 | 0.000000 | 2.000000 | 2.000000 | 0.839896 | 0.036502 | 0.067619 | 0.944681 | 0.000000 |
| main/f1/vless/G2/outer | vless | 1.000000 | 0.000000 | 0.000000 | 2.000000 | 0.774946 | 0.029286 | 0.098016 | 0.903278 | 0.000000 |
| main/f3/vless/G1/outer | vless | 1.000000 | 0.000000 | 0.000000 | 2.000000 | 0.884812 | 0.062590 | 0.164072 | 1.112347 | 0.000000 |
| main/f3/vless/G2/outer | vless | 1.000000 | 0.000000 | 0.000000 | 2.000000 | 0.816919 | 0.027797 | 0.129885 | 0.975513 | 0.000000 |
| main/f4/vless/G2/outer | vless | 1.000000 | 0.000000 | 0.000000 | 2.000000 | 0.776275 | 0.066352 | 0.168037 | 1.011529 | 0.000000 |
| main/f1/shadowsocks/G0/outer | shadowsocks | 4.000000 | 3.000000 | 2.000000 | 2.000000 | 0.465267 | 0.067090 | 4.382582 | 4.914957 | 0.000000 |
| main/f1/shadowsocks/G1/outer | shadowsocks | 4.000000 | 3.000000 | 2.000000 | 2.000000 | 0.472734 | 0.068879 | 2.015639 | 2.557267 | 0.000000 |
| main/f1/shadowsocks/G2/outer | shadowsocks | 4.000000 | 3.000000 | 2.000000 | 2.000000 | 0.508965 | 0.099218 | 1.697361 | 2.305559 | 0.000000 |
| main/f1/vless/G0/outer | vless | 4.000000 | 3.000000 | 2.000000 | 2.000000 | 0.484553 | 0.068918 | 1.394504 | 1.947990 | 0.000000 |
| main/f1/vless/G1/outer | vless | 4.000000 | 3.000000 | 2.000000 | 2.000000 | 0.477977 | 0.070757 | 1.537649 | 2.086398 | 0.000000 |
| main/f1/trojan/G0/outer | trojan | 4.000000 | 3.000000 | 2.000000 | 2.000000 | 0.466501 | 0.068684 | 1.480552 | 2.015751 | 0.000000 |
| main/f1/trojan/G1/outer | trojan | 4.000000 | 3.000000 | 2.000000 | 2.000000 | 0.468838 | 0.074724 | 1.414954 | 1.958533 | 0.000000 |
| main/f1/trojan/G2/outer | trojan | 4.000000 | 3.000000 | 2.000000 | 2.000000 | 0.460357 | 0.066064 | 1.738161 | 2.264598 | 0.000000 |
| main/f1/vmess/G0/outer | vmess | 4.000000 | 3.000000 | 2.000000 | 2.000000 | 0.475934 | 0.066710 | 2.084755 | 2.627415 | 0.000000 |
| main/f1/vmess/G1/outer | vmess | 4.000000 | 3.000000 | 2.000000 | 2.000000 | 0.476082 | 0.068560 | 1.316065 | 1.860723 | 0.000000 |
| main/f1/vmess/G2/outer | vmess | 4.000000 | 3.000000 | 2.000000 | 2.000000 | 0.464923 | 0.072247 | 2.157435 | 2.694621 | 0.000000 |
| main/f2/shadowsocks/G0/outer | shadowsocks | 4.000000 | 3.000000 | 2.000000 | 2.000000 | 0.456565 | 0.063897 | 1.789838 | 2.310322 | 0.000000 |
| main/f2/shadowsocks/G1/outer | shadowsocks | 4.000000 | 3.000000 | 2.000000 | 2.000000 | 0.472202 | 0.071671 | 2.040311 | 2.584202 | 0.000000 |
| main/f2/shadowsocks/G2/outer | shadowsocks | 4.000000 | 3.000000 | 2.000000 | 2.000000 | 0.477106 | 0.118719 | 1.949022 | 2.544864 | 0.000000 |
| main/f2/vless/G0/outer | vless | 4.000000 | 3.000000 | 2.000000 | 2.000000 | 0.459976 | 0.062675 | 1.529666 | 2.052332 | 0.000000 |
| main/f2/vless/G1/outer | vless | 4.000000 | 3.000000 | 2.000000 | 2.000000 | 0.471445 | 0.067882 | 1.514055 | 2.053401 | 0.000000 |
| main/f2/vless/G2/outer | vless | 4.000000 | 3.000000 | 2.000000 | 2.000000 | 0.474072 | 0.070272 | 1.841865 | 2.386226 | 0.000000 |
| main/f2/trojan/G0/outer | trojan | 4.000000 | 3.000000 | 2.000000 | 2.000000 | 0.480391 | 0.081745 | 1.409780 | 1.971933 | 0.000000 |
| main/f2/trojan/G1/outer | trojan | 4.000000 | 3.000000 | 2.000000 | 2.000000 | 0.474341 | 0.063511 | 1.625948 | 2.163817 | 0.000000 |
| main/f2/trojan/G2/outer | trojan | 4.000000 | 3.000000 | 2.000000 | 2.000000 | 0.476914 | 0.062098 | 1.982556 | 2.521584 | 0.000000 |
| main/f2/vmess/G0/outer | vmess | 4.000000 | 3.000000 | 2.000000 | 2.000000 | 0.478525 | 0.071962 | 2.188526 | 2.739035 | 0.000000 |
| main/f2/vmess/G1/outer | vmess | 4.000000 | 3.000000 | 2.000000 | 2.000000 | 0.475721 | 0.093790 | 1.313457 | 1.882984 | 0.000000 |
| main/f2/vmess/G2/outer | vmess | 4.000000 | 3.000000 | 2.000000 | 2.000000 | 0.467027 | 0.066128 | 2.101296 | 2.634467 | 0.000000 |
| main/f3/shadowsocks/G0/outer | shadowsocks | 4.000000 | 3.000000 | 2.000000 | 2.000000 | 0.481210 | 0.071841 | 1.356885 | 1.909951 | 0.000000 |
| main/f3/shadowsocks/G1/outer | shadowsocks | 4.000000 | 3.000000 | 2.000000 | 2.000000 | 0.467916 | 0.063006 | 2.152610 | 2.683548 | 0.000000 |
| main/f3/shadowsocks/G2/outer | shadowsocks | 4.000000 | 3.000000 | 2.000000 | 2.000000 | 0.469571 | 0.069245 | 1.745176 | 2.284008 | 0.000000 |
| main/f3/vless/G0/outer | vless | 4.000000 | 3.000000 | 2.000000 | 2.000000 | 0.541685 | 0.071808 | 1.390431 | 2.003939 | 0.000000 |
| main/f3/trojan/G0/outer | trojan | 4.000000 | 3.000000 | 2.000000 | 2.000000 | 0.456947 | 0.069607 | 1.597478 | 2.124048 | 0.000000 |
| main/f3/trojan/G1/outer | trojan | 4.000000 | 3.000000 | 2.000000 | 2.000000 | 0.480463 | 0.099884 | 1.534364 | 2.114727 | 0.000000 |
| main/f3/trojan/G2/outer | trojan | 4.000000 | 3.000000 | 2.000000 | 2.000000 | 0.459875 | 0.069547 | 1.646039 | 2.175481 | 0.000000 |
| main/f3/vmess/G0/outer | vmess | 4.000000 | 3.000000 | 2.000000 | 2.000000 | 0.470683 | 0.069457 | 2.071845 | 2.611999 | 0.000000 |
| main/f3/vmess/G1/outer | vmess | 4.000000 | 3.000000 | 2.000000 | 2.000000 | 0.523558 | 0.063942 | 1.301431 | 1.888948 | 0.000000 |
| main/f3/vmess/G2/outer | vmess | 4.000000 | 3.000000 | 2.000000 | 2.000000 | 0.477259 | 0.068258 | 2.007398 | 2.552931 | 0.000000 |
| main/f4/shadowsocks/G0/outer | shadowsocks | 4.000000 | 3.000000 | 2.000000 | 2.000000 | 0.470072 | 0.111372 | 1.656598 | 2.238060 | 0.000000 |
| main/f4/shadowsocks/G1/outer | shadowsocks | 4.000000 | 3.000000 | 2.000000 | 2.000000 | 0.542387 | 0.064078 | 1.934288 | 2.540769 | 0.000000 |
| main/f4/shadowsocks/G2/outer | shadowsocks | 4.000000 | 3.000000 | 2.000000 | 2.000000 | 0.451048 | 0.064390 | 1.669570 | 2.185024 | 0.000000 |
| main/f4/vless/G0/outer | vless | 4.000000 | 3.000000 | 2.000000 | 2.000000 | 0.469189 | 0.064814 | 1.337697 | 1.871715 | 0.000000 |
| main/f4/vless/G1/outer | vless | 4.000000 | 3.000000 | 2.000000 | 2.000000 | 0.460967 | 0.071127 | 1.510026 | 2.042137 | 0.000000 |
| main/f4/trojan/G0/outer | trojan | 4.000000 | 3.000000 | 2.000000 | 2.000000 | 0.456441 | 0.076432 | 1.698475 | 2.231380 | 0.000000 |
| main/f4/trojan/G1/outer | trojan | 4.000000 | 3.000000 | 2.000000 | 2.000000 | 0.469295 | 0.066388 | 1.461436 | 1.997135 | 0.000000 |
| main/f4/trojan/G2/outer | trojan | 4.000000 | 3.000000 | 2.000000 | 2.000000 | 0.458664 | 0.095485 | 1.589180 | 2.143344 | 0.000000 |
| main/f4/vmess/G0/outer | vmess | 4.000000 | 3.000000 | 2.000000 | 2.000000 | 0.472537 | 0.062991 | 1.872373 | 2.407917 | 0.000000 |
| main/f4/vmess/G1/outer | vmess | 4.000000 | 3.000000 | 2.000000 | 2.000000 | 0.466937 | 0.070269 | 1.530867 | 2.068101 | 0.000000 |
| main/f4/vmess/G2/outer | vmess | 4.000000 | 3.000000 | 2.000000 | 2.000000 | 0.477641 | 0.108026 | 2.043330 | 2.629015 | 0.000000 |

### 14.2 阶段计时

| phase | role_id | seconds |
| --- | --- | --- |
| full_runtime_native_imports | NA | 5.152653 |
| full_contract_and_pilot_source_certification | NA | 1.090956 |
| full_synthetic_barriers_inference_statistics | NA | 1.141032 |
| full_readonly_accepted_role_reuse | main/f0/shadowsocks/G0/outer | 0.994417 |
| full_readonly_accepted_role_reuse | main/f0/shadowsocks/G1/outer | 0.919281 |
| full_readonly_accepted_role_reuse | main/f0/shadowsocks/G2/outer | 0.830056 |
| full_readonly_accepted_role_reuse | main/f0/vless/G0/outer | 0.835983 |
| full_readonly_accepted_role_reuse | main/f0/vless/G1/outer | 0.826180 |
| full_readonly_accepted_role_reuse | main/f0/vless/G2/outer | 0.819536 |
| full_readonly_accepted_role_reuse | main/f0/trojan/G0/outer | 0.897336 |
| full_readonly_accepted_role_reuse | main/f0/trojan/G1/outer | 0.828322 |
| full_readonly_accepted_role_reuse | main/f0/trojan/G2/outer | 0.954615 |
| full_readonly_accepted_role_reuse | main/f0/vmess/G0/outer | 0.841749 |
| full_readonly_accepted_role_reuse | main/f0/vmess/G1/outer | 0.826215 |
| full_readonly_accepted_role_reuse | main/f0/vmess/G2/outer | 0.966163 |
| full_readonly_accepted_role_reuse | main/f1/vless/G2/outer | 0.928793 |
| full_readonly_accepted_role_reuse | main/f3/vless/G1/outer | 1.138287 |
| full_readonly_accepted_role_reuse | main/f3/vless/G2/outer | 1.015575 |
| full_readonly_accepted_role_reuse | main/f4/vless/G2/outer | 1.040160 |
| full_remaining_outer_role | main/f1/shadowsocks/G0/outer | 5.028903 |
| full_remaining_outer_role | main/f1/shadowsocks/G1/outer | 2.666709 |
| full_remaining_outer_role | main/f1/shadowsocks/G2/outer | 2.420643 |
| full_remaining_outer_role | main/f1/vless/G0/outer | 2.060904 |
| full_remaining_outer_role | main/f1/vless/G1/outer | 2.201873 |
| full_remaining_outer_role | main/f1/trojan/G0/outer | 2.133003 |
| full_remaining_outer_role | main/f1/trojan/G1/outer | 2.068404 |
| full_remaining_outer_role | main/f1/trojan/G2/outer | 2.379421 |
| full_remaining_outer_role | main/f1/vmess/G0/outer | 2.742986 |
| full_remaining_outer_role | main/f1/vmess/G1/outer | 1.969097 |
| full_remaining_outer_role | main/f1/vmess/G2/outer | 2.814033 |
| full_remaining_outer_role | main/f2/shadowsocks/G0/outer | 2.423983 |
| full_remaining_outer_role | main/f2/shadowsocks/G1/outer | 2.701358 |
| full_remaining_outer_role | main/f2/shadowsocks/G2/outer | 2.658142 |
| full_remaining_outer_role | main/f2/vless/G0/outer | 2.170110 |
| full_remaining_outer_role | main/f2/vless/G1/outer | 2.173926 |
| full_remaining_outer_role | main/f2/vless/G2/outer | 2.500905 |
| full_remaining_outer_role | main/f2/trojan/G0/outer | 2.089729 |
| full_remaining_outer_role | main/f2/trojan/G1/outer | 2.278197 |
| full_remaining_outer_role | main/f2/trojan/G2/outer | 2.633564 |
| full_remaining_outer_role | main/f2/vmess/G0/outer | 2.851971 |
| full_remaining_outer_role | main/f2/vmess/G1/outer | 1.994551 |
| full_remaining_outer_role | main/f2/vmess/G2/outer | 2.746603 |
| full_remaining_outer_role | main/f3/shadowsocks/G0/outer | 2.017219 |
| full_remaining_outer_role | main/f3/shadowsocks/G1/outer | 2.799200 |
| full_remaining_outer_role | main/f3/shadowsocks/G2/outer | 2.404477 |
| full_remaining_outer_role | main/f3/vless/G0/outer | 2.125824 |
| full_remaining_outer_role | main/f3/trojan/G0/outer | 2.235352 |
| full_remaining_outer_role | main/f3/trojan/G1/outer | 2.225958 |
| full_remaining_outer_role | main/f3/trojan/G2/outer | 2.290652 |
| full_remaining_outer_role | main/f3/vmess/G0/outer | 2.723221 |
| full_remaining_outer_role | main/f3/vmess/G1/outer | 2.011080 |
| full_remaining_outer_role | main/f3/vmess/G2/outer | 2.666053 |
| full_remaining_outer_role | main/f4/shadowsocks/G0/outer | 2.357397 |
| full_remaining_outer_role | main/f4/shadowsocks/G1/outer | 2.655667 |
| full_remaining_outer_role | main/f4/shadowsocks/G2/outer | 2.290967 |
| full_remaining_outer_role | main/f4/vless/G0/outer | 1.983300 |
| full_remaining_outer_role | main/f4/vless/G1/outer | 2.156994 |
| full_remaining_outer_role | main/f4/trojan/G0/outer | 2.346197 |
| full_remaining_outer_role | main/f4/trojan/G1/outer | 2.112947 |
| full_remaining_outer_role | main/f4/trojan/G2/outer | 2.258369 |
| full_remaining_outer_role | main/f4/vmess/G0/outer | 2.517583 |
| full_remaining_outer_role | main/f4/vmess/G1/outer | 2.179442 |
| full_remaining_outer_role | main/f4/vmess/G2/outer | 2.746701 |
| full_global_model_seal | NA | 20.612233 |
| full_H_post_predictions | NA | 10.644605 |
| full_H_labels_and_statistics | NA | 5.565597 |

### 14.3 原预计与实测

| field | value |
| --- | --- |
| activity_seconds | 1656.982822 |
| remaining_roles | 5.000000 |
| slowest_role_seconds | 10.994907 |
| conservative_remaining_training_seconds | 68.718167 |
| global_lifecycle_statistics_report_reserve_seconds | 900.000000 |
| conservative_cumulative_seconds | 2625.700989 |
| hard_seconds | 7200.000000 |
| gate_seconds | 5760.000000 |

并行求解的线程耗时不能相加冒充活动墙时；源内MPB1耗时也不能替代本轮预算。

## 15. 结果边界与结项

本轮支持的是现有四TCP部署、六业务、30内容上的访问级post-only分类。推理只执行冻结LR，全部内部flow随父访问和内容整体划分。它没有验证未见配置、外部DIRECT、跨日期、单flow分类或无索引在线分段。

F-P相对F-G衡量本轮共同资源下新增生成监督的实例身份价值；L-P自身也使用配对生成。本轮没有RawPre臂，不能据此完成“优于一切同资源直接pre增强”的归因。完整方法效力、精确身份归因、C代价和概率质量分别按对应结果判断。

源内正结果不预先保证H成功；完整H结果也不追认新的外部验证。若区间允许收益和损害，应报告不确定，而非自动增加β或模型搜索。

## 16. 产物索引

- [固定实施计划](F:/Program/VSCode/MyGit/ProxyAnalysis/plan/MPB1-H1-fixed-mixture-outer-H-implementation-plan-20261030.md).
- [源于16角色的工程先导报告](F:/Program/VSCode/MyGit/ProxyAnalysis/docs/mean-aligned-mixture-mpb1-h1/P0-P1-engineering-and-budget-report.md).
- [420逻辑模型全局封存](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/mean-aligned-mixture-mpb1-h1/run-01/full/models-complete.json).
- [10080逻辑预测封存](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/mean-aligned-mixture-mpb1-h1/run-01/full/predictions-complete.json).
- [统计派生文件与SHA](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/mean-aligned-mixture-mpb1-h1/run-01/full/statistics/complete.json).
- [运行结项状态与预算](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/mean-aligned-mixture-mpb1-h1/run-01/full/completion.json).
- [最终封存回执](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/mean-aligned-mixture-mpb1-h1/run-01/full/complete.json).

### 报告使用的认证派生成员

| path | sha256 |
| --- | --- |
| outputs/mean-aligned-mixture-mpb1-h1/run-01/full/statistics/deployment-metrics.csv | d9019c181a3879b32272e6d634bd100541977c650417049da1c9b24f7a47124c |
| outputs/mean-aligned-mixture-mpb1-h1/run-01/full/statistics/business-metrics.csv | c121163fbffca91eb706007042bc8d3071b1288203c9d770494127a87e591cce |
| outputs/mean-aligned-mixture-mpb1-h1/run-01/full/statistics/mask-metrics.csv | a8194d387def51d6c4134135f424771ff96995687affc3d74a9219828d15b979 |
| outputs/mean-aligned-mixture-mpb1-h1/run-01/full/statistics/confusion-matrices.csv | 3d5b53338f91b66dd1765132c2c42e8dbbd0f4e5ece6c9a3a1455cc41614bad1 |
| outputs/mean-aligned-mixture-mpb1-h1/run-01/full/statistics/error-flip-summary.csv | f45c716b7feae3e8db3cde63aee9a62d5ed6f26f0aa2bd9b77974166e14cdffa |
| outputs/mean-aligned-mixture-mpb1-h1/run-01/full/statistics/error-flip-deployment.csv | 27a84d4731489ff5292d35b248411665c78724e181ae35d31a762f1564b64832 |
| outputs/mean-aligned-mixture-mpb1-h1/run-01/full/statistics/error-flip-business.csv | d7813bfb3d0606dc536b65f6582a383eb3a973dec38afd988fbce2da93a2bbdb |
| outputs/mean-aligned-mixture-mpb1-h1/run-01/full/statistics/confidence-and-branches-summary.csv | 60c5885811a7a762f75ca841d3951625de24a81e5e913a22220783ebe8c89382 |
| outputs/mean-aligned-mixture-mpb1-h1/run-01/full/statistics/C-cost.csv | a99f02811cada0299f624c1841081804295d106fe82d7eb96ad85c0faa31da62 |
| outputs/mean-aligned-mixture-mpb1-h1/run-01/full/statistics/global-event-counts.csv | 84e6a2925cb627a9703406be758e87431e6c099090596297df9f113fc9f10b17 |
