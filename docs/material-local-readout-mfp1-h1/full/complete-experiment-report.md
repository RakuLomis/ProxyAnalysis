# MFP1-H1：固定材料局部读出的完整外层实验报告

本报告记录固定源内选择程序在60个外层角色上的真实post业务评价。训练、预测、标签评分和共享内容簇统计分别封存；本轮不是新增采集或第一次接触历史H的外部盲测。

## 1. 研究问题与主要结果

研究问题是：固定材料与风险权重后，增加同结构局部非线性读出是否改善未校准业务U，以及该增量是否超过同容量post参照和组级材料控制。
六项预登记比较中，区间严格为正：C3；严格为负：无。C实践代价筛查：全部通过。完整点估计和区间如下，不用筛查替代效力检验。

## 2. 数据、隔离与样本单位

- 六类业务：Bing搜索结果、MDN文档、GitHub仓库、Wikipedia文章、YouTube搜索结果和YouTube视频播放。
- 四个TCP部署：SS、VLESS、Trojan、VMess；五个全局内容折，每业务每折留出一个内容。每折同一内容在全部部署及全部重复中整体留出。
- 每个外层角色包含一个目标部署、一组两类U/四类C的遮蔽方案，测试24次访问；总计5折×4部署×3遮蔽=60角色。
- 全部数据只有30个全局内容簇、480次不同目标访问。每方法每seed为1,440个角色访问事件，其中U480、C960；角色、重复、seed不作为新增独立内容。
- 三源库使用288次合法访问的两侧训练观测；目标部署仅64次C访问提供合法配对。实际H-pre、source-query-pre以及目标U训练数值始终禁止。
- 实际H-post仅在全部1,440逻辑模型封存后用于冻结前向；所有34,560条逻辑预测封存后才读取H标签。分类器输入不包含部署身份、标签或内容ID。

## 3. 固定模型与公平比较

输入是冻结原坐标的167维访问表示（H96+T11+正支撑等权Q60）。完整logits为线性项、未惩罚类别偏置与局部基函数项之和：

\[\ell(x)=Wx+b+V\psi(x).\]

OFF/LR的V为空；LOCAL使用同一实际post参考集拟合的局部基函数，三个固定门控seed为2026110101、2026110102、2026110103。基函数、风险、参数与坐标都只由合法训练资料决定；本轮没有新增傅里叶频率。
原W的L2系数为0.0025，LOCAL的V惩罚为0.0025κ；bias不正则。κ及P/G材料权重ψ沿用此前20个源内角色组已封存的选择，不在本轮H上选参。κ=OFF时精确别名至对应LR。

| 风险 | LR参照 | LOCAL候选 | 用途 |
| --- | --- | --- | --- |
| S | S-LR | S-LOCAL | 合法源库与目标C的充分post参照 |
| P0 | P0-LR | P0-LOCAL | 真配生成材料，原均匀风险 |
| PW | PW-LR | PW-LOCAL | 相同真配材料，冻结源内已选重权风险 |
| GW | GW-LR | GW-LOCAL | 相同生成基础、组级目标控制及其冻结重权风险 |

P0/PW风险共享同一P生成材料；GW保持相应匿名组级控制。LOCAL与LR的差异是读出函数族，PW与P0的差异是已选训练风险。C6比较两个完整已选择学习程序的交互，不等同于固定κ下某一独立物理机制。

训练行顺序不变：S为288行X＋288行A＋64行目标C（640行）；P0/PW/GW在相同X/A/T外插入288父访问×8视图的2,304行N，总计2,944行。优化使用加权CE求和，质量总和1、每业务1/6，不能再除以行数。
按每业务内部质量计，S的U为X/A各0.5，C为X/A各0.25、T0.5。含N的风险只将A质量的10%移入N：U为X0.5/A0.45/N0.05，C为X0.25/A0.225/N0.025/T0.5；因此N总CE质量固定为1/30。已选重权只改变原授权父访问分配，不改变业务和槽位总质量。

| 计数 | 定义 |
| --- | --- |
| 441 | 441个选中非OFF LOCAL物理科学定义 |
| 240 | 240个角色×风险的τ=0 LR科学定义 |
| 153 | 153套实际352行真实参考集局部基 |
| 1440 | 1,440个逻辑方法×seed端点（包含精确OFF别名） |
| 34560 | 34,560条逻辑预测；不是34,560个独立样本 |

兼容旧端点经过原风险、坐标、基函数及驻点验收后复用。科学定义数、物理文件数与本轮新增拟合次数分别报告，不将别名或复用当作新训练。

## 4. 执行步骤与数值验收

1. 从已认证先导与历史来源建立完整60角色训练库存，封存20组固定材料权重和局部读出选择。
2. 逐角色重建合法训练材料及权重；核验原风险、训练类别质量、坐标和冻结基函数。仅拟合缺失且已授权的端点。
3. 以CUDA float64充分求解凸头；维持原W/局部V正则、未惩罚bias及共同类别分量处理。原坐标最大梯度≤1e−5，原目标与独立梯度重放误差均<1e−10。
4. 封存全模型及全局逻辑别名表，由独立标准库核验器检查元数据与不透明文件SHA。
5. 开放每角色24次H-post给冻结模型，物理前向去重后扩展逻辑别名；全部logits封存后再读取标签评分。
6. 每seed分别在部署×遮蔽中池化五折完整六类混淆矩阵，计算F1；先等权12格再平均3个seed。
7. 对30个全局内容簇按六业务各5内容分层共同bootstrap 10,000次；CUDA64统计与全部NumPy重放误差≤1e−12，最后封存统计、报告与独立结项。

## 5. 完整效力与概率质量

下表F1和seed范围以百分数表示；CE/Brier保持原单位。U/C F1均从完整六类混淆矩阵取相应类别宏平均，保留C误判成U对U精度的影响。

| 方法 | F1 U % | F1 C % | F1全六类 % | CE U | Brier U | CE C | Brier C | 最差部署 U % | 三seed U范围 % |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| S-LR | 84.16 | 87.56 | 86.42 | 0.6285 | 0.3079 | 0.3124 | 0.1524 | 74.78 | 84.16–84.16 |
| S-LOCAL | 83.94 | 87.57 | 86.36 | 0.6334 | 0.3122 | 0.3200 | 0.1548 | 74.58 | 83.86–83.99 |
| P0-LR | 85.89 | 88.74 | 87.79 | 0.5564 | 0.2736 | 0.2901 | 0.1413 | 81.14 | 85.89–85.89 |
| P0-LOCAL | 85.79 | 88.38 | 87.52 | 0.5644 | 0.2748 | 0.3066 | 0.1489 | 80.21 | 85.63–85.88 |
| PW-LR | 86.27 | 88.66 | 87.87 | 0.5553 | 0.2722 | 0.2907 | 0.1412 | 81.72 | 86.27–86.27 |
| PW-LOCAL | 86.06 | 88.54 | 87.71 | 0.5628 | 0.2734 | 0.3075 | 0.1488 | 81.04 | 85.98–86.19 |
| GW-LR | 84.02 | 89.01 | 87.35 | 0.5843 | 0.3026 | 0.2820 | 0.1327 | 73.95 | 84.02–84.02 |
| GW-LOCAL | 83.86 | 88.30 | 86.82 | 0.6027 | 0.3061 | 0.3219 | 0.1409 | 73.95 | 83.60–84.03 |

## 6. 六项主比较与共同内容簇区间

估计和区间均为F1百分点。六项Bonferroni家族总体95%，每项覆盖率99.1667%；bootstrap种子2026103101，10,000次共享内容抽样。

| 比较 | 定义 | ΔF1 U pp | 99.1667%区间 pp | 区间方向 |
| --- | --- | --- | --- | --- |
| C1 | PW-LOCAL −PW-LR | -0.22 | [-1.59, 1.08] | uncertain |
| C2 | PW-LOCAL −P0-LOCAL | 0.26 | [-0.28, 0.91] | uncertain |
| C3 | PW-LOCAL −S-LOCAL | 2.11 | [0.45, 4.00] | positive |
| C4 | PW-LOCAL −GW-LOCAL | 2.20 | [-0.06, 4.93] | uncertain |
| C5 | PW-LOCAL −P0-LR | 0.16 | [-1.30, 1.59] | uncertain |
| C6 | PW-LOCAL −PW-LR −P0-LOCAL +P0-LR | -0.12 | [-0.40, 0.10] | uncertain |

这些区间条件于已拟合、已选择的冻结模型，不包含重新训练、重新选参或研究者多轮使用历史数据产生的不确定性。它们不构成异批次、未见协议或在线无索引识别验证。

## 7. 部署、业务与seed分项

| 部署 | 方法 | F1 U % | F1 C % | F1全六类 % | CE U | Brier U |
| --- | --- | --- | --- | --- | --- | --- |
| shadowsocks | GW-LOCAL | 73.95 | 83.39 | 80.24 | 0.8976 | 0.5053 |
| shadowsocks | GW-LR | 73.95 | 83.92 | 80.59 | 0.8885 | 0.4996 |
| shadowsocks | P0-LOCAL | 80.21 | 84.87 | 83.31 | 0.7378 | 0.3929 |
| shadowsocks | P0-LR | 81.14 | 85.57 | 84.10 | 0.7211 | 0.3841 |
| shadowsocks | PW-LOCAL | 81.04 | 85.03 | 83.70 | 0.7280 | 0.3859 |
| shadowsocks | PW-LR | 81.72 | 85.72 | 84.39 | 0.7107 | 0.3763 |
| shadowsocks | S-LOCAL | 74.58 | 83.19 | 80.32 | 0.9765 | 0.5040 |
| shadowsocks | S-LR | 74.78 | 83.22 | 80.40 | 0.9458 | 0.4922 |
| trojan | GW-LOCAL | 90.87 | 92.29 | 91.82 | 0.3330 | 0.1733 |
| trojan | GW-LR | 91.83 | 92.57 | 92.32 | 0.3344 | 0.1707 |
| trojan | P0-LOCAL | 92.43 | 92.09 | 92.21 | 0.3434 | 0.1522 |
| trojan | P0-LR | 91.92 | 91.49 | 91.63 | 0.3305 | 0.1437 |
| trojan | PW-LOCAL | 92.67 | 92.67 | 92.67 | 0.3452 | 0.1521 |
| trojan | PW-LR | 92.30 | 91.70 | 91.90 | 0.3314 | 0.1430 |
| trojan | S-LOCAL | 92.36 | 91.71 | 91.93 | 0.3125 | 0.1551 |
| trojan | S-LR | 92.69 | 91.51 | 91.90 | 0.3144 | 0.1510 |
| vless | GW-LOCAL | 84.79 | 87.50 | 86.60 | 0.6532 | 0.2825 |
| vless | GW-LR | 84.15 | 87.93 | 86.67 | 0.5858 | 0.2701 |
| vless | P0-LOCAL | 84.17 | 85.81 | 85.26 | 0.6662 | 0.2964 |
| vless | P0-LR | 83.92 | 86.77 | 85.82 | 0.6702 | 0.3092 |
| vless | PW-LOCAL | 84.40 | 86.14 | 85.56 | 0.6689 | 0.2975 |
| vless | PW-LR | 84.47 | 86.53 | 85.84 | 0.6732 | 0.3109 |
| vless | S-LOCAL | 83.64 | 85.72 | 85.03 | 0.7135 | 0.3174 |
| vless | S-LR | 83.58 | 85.73 | 85.01 | 0.7127 | 0.3185 |
| vmess | GW-LOCAL | 85.83 | 90.00 | 88.61 | 0.5267 | 0.2631 |
| vmess | GW-LR | 86.16 | 91.62 | 89.80 | 0.5285 | 0.2701 |
| vmess | P0-LOCAL | 86.36 | 90.76 | 89.29 | 0.5103 | 0.2577 |
| vmess | P0-LR | 86.61 | 91.11 | 89.61 | 0.5038 | 0.2572 |
| vmess | PW-LOCAL | 86.13 | 90.31 | 88.92 | 0.5089 | 0.2580 |
| vmess | PW-LR | 86.61 | 90.71 | 89.34 | 0.5061 | 0.2588 |
| vmess | S-LOCAL | 85.21 | 89.66 | 88.18 | 0.5313 | 0.2722 |
| vmess | S-LR | 85.58 | 89.76 | 88.37 | 0.5410 | 0.2700 |

| 方法 | seed | F1 U % | F1 C % | CE U | Brier U |
| --- | --- | --- | --- | --- | --- |
| GW-LOCAL | 2026110101 | 83.95 | 88.36 | 0.5997 | 0.3055 |
| GW-LR | 2026110101 | 84.02 | 89.01 | 0.5843 | 0.3026 |
| P0-LOCAL | 2026110101 | 85.63 | 88.22 | 0.5644 | 0.2749 |
| P0-LR | 2026110101 | 85.89 | 88.74 | 0.5564 | 0.2736 |
| PW-LOCAL | 2026110101 | 86.00 | 88.47 | 0.5631 | 0.2737 |
| PW-LR | 2026110101 | 86.27 | 88.66 | 0.5553 | 0.2722 |
| S-LOCAL | 2026110101 | 83.86 | 87.71 | 0.6374 | 0.3133 |
| S-LR | 2026110101 | 84.16 | 87.56 | 0.6285 | 0.3079 |
| GW-LOCAL | 2026110102 | 83.60 | 88.41 | 0.6055 | 0.3066 |
| GW-LR | 2026110102 | 84.02 | 89.01 | 0.5843 | 0.3026 |
| P0-LOCAL | 2026110102 | 85.87 | 88.43 | 0.5643 | 0.2752 |
| P0-LR | 2026110102 | 85.89 | 88.74 | 0.5564 | 0.2736 |
| PW-LOCAL | 2026110102 | 86.19 | 88.50 | 0.5621 | 0.2736 |
| PW-LR | 2026110102 | 86.27 | 88.66 | 0.5553 | 0.2722 |
| S-LOCAL | 2026110102 | 83.99 | 87.47 | 0.6263 | 0.3097 |
| S-LR | 2026110102 | 84.16 | 87.56 | 0.6285 | 0.3079 |
| GW-LOCAL | 2026110103 | 84.03 | 88.12 | 0.6027 | 0.3061 |
| GW-LR | 2026110103 | 84.02 | 89.01 | 0.5843 | 0.3026 |
| P0-LOCAL | 2026110103 | 85.88 | 88.49 | 0.5644 | 0.2743 |
| P0-LR | 2026110103 | 85.89 | 88.74 | 0.5564 | 0.2736 |
| PW-LOCAL | 2026110103 | 85.98 | 88.64 | 0.5630 | 0.2727 |
| PW-LR | 2026110103 | 86.27 | 88.66 | 0.5553 | 0.2722 |
| S-LOCAL | 2026110103 | 83.98 | 87.53 | 0.6367 | 0.3135 |
| S-LR | 2026110103 | 84.16 | 87.56 | 0.6285 | 0.3079 |

逐业务F1/CE/Brier、逐遮蔽、逐seed部署×遮蔽和完整混淆矩阵保存在business_metrics、mask_metrics、cell_metrics及confusion_matrices表。业务作为U与作为C分开，不将两种训练权限混合解释。

| 业务 | 方法 | 作为U F1 % | 作为C F1 % | 作为U CE | 作为U Brier |
| --- | --- | --- | --- | --- | --- |
| bing.com::search_results_view | S-LR | 85.37 | 84.86 | 0.7760 | 0.3028 |
| bing.com::search_results_view | S-LOCAL | 85.59 | 84.49 | 0.7787 | 0.3116 |
| bing.com::search_results_view | P0-LR | 86.68 | 87.11 | 0.7455 | 0.2914 |
| bing.com::search_results_view | P0-LOCAL | 88.03 | 87.17 | 0.7377 | 0.2875 |
| bing.com::search_results_view | PW-LR | 86.68 | 86.81 | 0.7473 | 0.2913 |
| bing.com::search_results_view | PW-LOCAL | 87.75 | 87.05 | 0.7387 | 0.2871 |
| bing.com::search_results_view | GW-LR | 86.70 | 89.38 | 0.7146 | 0.3076 |
| bing.com::search_results_view | GW-LOCAL | 87.63 | 89.44 | 0.7955 | 0.3162 |
| developer.mozilla.org::document_view | S-LR | 72.23 | 82.87 | 0.7777 | 0.4557 |
| developer.mozilla.org::document_view | S-LOCAL | 72.02 | 82.63 | 0.7996 | 0.4640 |
| developer.mozilla.org::document_view | P0-LR | 76.16 | 84.25 | 0.6485 | 0.3722 |
| developer.mozilla.org::document_view | P0-LOCAL | 74.08 | 83.52 | 0.6814 | 0.3930 |
| developer.mozilla.org::document_view | PW-LR | 76.99 | 83.98 | 0.6453 | 0.3677 |
| developer.mozilla.org::document_view | PW-LOCAL | 74.81 | 83.42 | 0.6769 | 0.3879 |
| developer.mozilla.org::document_view | GW-LR | 76.15 | 82.16 | 0.6253 | 0.3698 |
| developer.mozilla.org::document_view | GW-LOCAL | 77.24 | 80.11 | 0.6455 | 0.3750 |
| github.com::repository_view | S-LR | 92.77 | 94.98 | 0.3195 | 0.1446 |
| github.com::repository_view | S-LOCAL | 93.38 | 95.49 | 0.3153 | 0.1436 |
| github.com::repository_view | P0-LR | 91.98 | 94.66 | 0.2967 | 0.1459 |
| github.com::repository_view | P0-LOCAL | 93.77 | 95.75 | 0.2744 | 0.1272 |
| github.com::repository_view | PW-LR | 91.98 | 94.30 | 0.3010 | 0.1478 |
| github.com::repository_view | PW-LOCAL | 93.77 | 95.75 | 0.2755 | 0.1276 |
| github.com::repository_view | GW-LR | 91.16 | 96.49 | 0.3461 | 0.1840 |
| github.com::repository_view | GW-LOCAL | 92.09 | 96.49 | 0.3388 | 0.1759 |
| wikipedia.org::article_view | S-LR | 82.12 | 82.49 | 0.8673 | 0.4160 |
| wikipedia.org::article_view | S-LOCAL | 80.67 | 82.20 | 0.8919 | 0.4255 |
| wikipedia.org::article_view | P0-LR | 84.80 | 85.41 | 0.7626 | 0.3757 |
| wikipedia.org::article_view | P0-LOCAL | 84.17 | 84.03 | 0.7863 | 0.3766 |
| wikipedia.org::article_view | PW-LR | 86.25 | 85.21 | 0.7605 | 0.3749 |
| wikipedia.org::article_view | PW-LOCAL | 85.60 | 84.12 | 0.7831 | 0.3747 |
| wikipedia.org::article_view | GW-LR | 77.81 | 82.59 | 0.8616 | 0.4487 |
| wikipedia.org::article_view | GW-LOCAL | 76.11 | 82.53 | 0.8712 | 0.4461 |
| youtube.com::search_results_view | S-LR | 89.44 | 88.58 | 0.4326 | 0.2023 |
| youtube.com::search_results_view | S-LOCAL | 90.10 | 88.37 | 0.4223 | 0.2003 |
| youtube.com::search_results_view | P0-LR | 88.53 | 89.41 | 0.4471 | 0.2028 |
| youtube.com::search_results_view | P0-LOCAL | 87.53 | 87.78 | 0.4677 | 0.2184 |
| youtube.com::search_results_view | PW-LR | 88.53 | 90.11 | 0.4460 | 0.2028 |
| youtube.com::search_results_view | PW-LOCAL | 86.90 | 88.77 | 0.4695 | 0.2207 |
| youtube.com::search_results_view | GW-LR | 90.98 | 90.30 | 0.4163 | 0.2012 |
| youtube.com::search_results_view | GW-LOCAL | 89.84 | 88.55 | 0.4303 | 0.2137 |
| youtube.com::video_playback | S-LR | 83.02 | 91.55 | 0.5979 | 0.3262 |
| youtube.com::video_playback | S-LOCAL | 81.91 | 92.25 | 0.5929 | 0.3280 |
| youtube.com::video_playback | P0-LR | 87.21 | 91.57 | 0.4381 | 0.2534 |
| youtube.com::video_playback | P0-LOCAL | 87.19 | 92.03 | 0.4389 | 0.2460 |
| youtube.com::video_playback | PW-LR | 87.21 | 91.57 | 0.4321 | 0.2489 |
| youtube.com::video_playback | PW-LOCAL | 87.51 | 92.12 | 0.4328 | 0.2422 |
| youtube.com::video_playback | GW-LR | 81.32 | 93.13 | 0.5420 | 0.3044 |
| youtube.com::video_playback | GW-LOCAL | 80.24 | 92.66 | 0.5346 | 0.3095 |

## 8. C实践代价、错误翻转与输出解释

| 候选 | 参照 | 部署 | ΔF1 C pp | 允许损失 pp | 通过 |
| --- | --- | --- | --- | --- | --- |
| PW-LOCAL | S-LOCAL | all | 0.97 | 1.0 | True |
| PW-LOCAL | S-LOCAL | shadowsocks | 1.84 | 2.0 | True |
| PW-LOCAL | S-LOCAL | vless | 0.42 | 2.0 | True |
| PW-LOCAL | S-LOCAL | trojan | 0.95 | 2.0 | True |
| PW-LOCAL | S-LOCAL | vmess | 0.65 | 2.0 | True |
| PW-LOCAL | P0-LR | all | -0.20 | 1.0 | True |
| PW-LOCAL | P0-LR | shadowsocks | -0.54 | 2.0 | True |
| PW-LOCAL | P0-LR | vless | -0.62 | 2.0 | True |
| PW-LOCAL | P0-LR | trojan | 1.18 | 2.0 | True |
| PW-LOCAL | P0-LR | vmess | -0.80 | 2.0 | True |

C代价是整体筛查（总体≤1pp、各部署≤2pp），不是逐折局部门，也不是统计等效性检验。
error_flip_summary逐seed报告修复错误、新增错误、同时正确、同时错误及U→C/C→U/U内部错；error_flips_business/deployment分解来源，error_changed_events保存改变决策的逐访问配对记录。相同访问跨seed或遮蔽重复出现，只是诊断事件计数。
confidence_by_correctness报告正确/错误预测的CE、Brier、置信度、真实类概率、margin和≥0.9置信错误；不以F1增益替代概率质量。
logit_decomposition_events/summary将LOCAL相对同材料LR的原单位logit变化拆为ΔWx、Δbias与Vψ。三项使用同一LR最强错误竞争类计算margin差，并核验严格相加；删除Vψ只属于冻结输出解释，不能冒充重新训练的OFF参照。
训练侧A/B诊断另见`full/scopes/<scope_id>/training-diagnostics.json`；153套实际352行基函数与9个全OFF角色的NA状态均保留，不把NA当作零效果。

## 9. 工程、预算与CUDA

截至报告生成累计活动 1.327 h，其中继承先导 0.666 h；人工等待不计活动。最终收尾实耗以budget-handoff-complete.json为准。

| 计时/计数 | 合计 |
| --- | --- |
| prepare_seconds | 74.79 s |
| off_seconds | 37.63 s |
| basis_seconds | 11.74 s |
| fit_wall_seconds | 767.53 s |
| total_seconds | 938.05 s |
| optimizer_seconds_sum | 2674.83 s |
| new_LOCAL | 402 |
| new_OFF | 48 |
| pilot_LOCAL_reused | 39 |
| pilot_OFF_reused | 16 |

完整轮活动硬上限 8.000 h，预计门 6.400 h，执行政策 warning_only。预计门仅预警，数值、权限和硬上限维持严格执行。

CUDA监控原记录（训练作用域窗口包含材料准备、OFF、基函数与LOCAL拟合，不能称作纯优化器窗口；设备与Torch内存口径分开）：

```json
{
  "all": {
    "samples": 888,
    "utilization_mean": 33.585585585585584,
    "utilization_max": 87.0,
    "memory_peak_MiB": 2315.0,
    "power_mean_W": 15.320394144144144
  },
  "fit": {
    "samples": 817,
    "utilization_mean": 34.47858017135863,
    "utilization_max": 73.0,
    "memory_peak_MiB": 2313.0,
    "power_mean_W": 15.37812729498164
  },
  "sample_interval_seconds": 1.0,
  "device_level_not_process_exclusive": true,
  "errors": 0,
  "torch_peak_allocated_MiB": 429.68701171875,
  "torch_peak_reserved_MiB": 496.0
}
```

## 10. 结论范围与产物索引

本轮直接裁决固定候选在完整外层历史H上的业务用途。PW-LOCAL相对PW-LR衡量同材料非线性读出增量；相对S-LOCAL控制容量；相对GW-LOCAL约束精确对应的归因；相对P0-LOCAL检查重权的新增作用。
若整体效力正向而个别局部分解不显著，应保留整体结果并收紧机制解释；若区间跨零，不将其改写为成功或无效。C代价和概率质量与效力分开陈述。
所有预测接口仅输入实际post数值。局部特征不是新增真实观测，实验没有使用H-pre恢复验证，也没有证明跨日期、未见代理配置或真实在线分段的泛化。

- `outputs/material-local-readout-mfp1-h1/run-01/full/models-complete.json`：全模型全局屏障。
- `.../predictions-complete.json`、`.../scoring-complete.json`：先预测、后标签屏障。
- `.../statistics/summary.json`、`.../statistics/complete.json`：统计与全部CSV/Parquet/NumPy产物。
- `.../statistics/primary_comparisons.csv`：六项主比较；`.../C_cost.csv`：10项实践检查。
- `.../statistics/confusion_matrices.csv`：逐seed、部署、遮蔽、方法的完整6×6计数。
- `.../statistics/independent-replay.json`：全部10,000次CUDA/NumPy重放。
- `.../science-complete.json`、`.../independent-closeout.json`、`.../verified-complete.json`：科学封存及标准库独立结项。
