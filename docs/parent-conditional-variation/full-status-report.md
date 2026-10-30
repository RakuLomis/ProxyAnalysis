# PCV1 父条件变化：完整轮状态报告

日期：2026-10-26。

**完整实验尚未通过全部封存及独立验收门；当前为partial。**未运行角色/scope为not_run，不记作阴性、精确基线回退或完成的业务检验。

待补证据：frozen-heads-complete；diagnostics-complete；models-complete；predictions-complete；scoring-input-complete；statistics-complete；frozen heads receipt roles；frozen heads receipt scopes；frozen heads receipt frozen_heads_replayed；frozen heads receipt new_head_fits；diagnostics receipt roles；diagnostics receipt scopes；diagnostics receipt content；diagnostics receipt business；models receipt trained_classifiers；models receipt reused；models receipt arms；models receipt endpoints；predictions receipt rows；predictions receipt new_rows；predictions receipt historical_rows；predictions receipt endpoints；predictions receipt roles；predictions receipt arms；predictions receipt H_labels_read；predictions-complete binding models_complete_sha256；scoring-input-complete binding predictions_complete_sha256；statistics-complete binding scoring_input_sha256；statistics/complete.json；绑定评分封存的独立NumPy统计重放；独立重放九家族及132项两两错误翻转；统计输入评分屏障SHA；statistics receipt rows；statistics receipt roles；statistics receipt arms；statistics receipt logical_endpoints；statistics receipt different_visits；statistics receipt contents；statistics receipt primary_comparisons；统计输出 pooled；统计输出 deployment；统计输出 summary；统计输出 classes；统计输出 business；统计输出 business_U；统计输出 deployment_business；统计输出 content；统计输出 confusion；统计输出 crossings；统计输出 flips；统计输出 flip_summary；统计输出 content_errors；完整12臂合并成绩；唯一九项主要比较家族；10000次共同内容簇抽样；统计seed20261026；99.444444%双侧家族区间；相对S的C代价；240内容外＋240业务外合法C逐父诊断及其预测屏障。

运行状态：stopped。

| barrier | exists | passed | receipt |
| --- | --- | --- | --- |
| frozen-heads-complete | False | False | outputs/parent-conditional-variation-20261026/run-01/full/frozen-heads-complete.json |
| diagnostics-complete | False | False | outputs/parent-conditional-variation-20261026/run-01/full/diagnostics-complete.json |
| models-complete | False | False | outputs/parent-conditional-variation-20261026/run-01/full/models-complete.json |
| predictions-complete | False | False | outputs/parent-conditional-variation-20261026/run-01/full/predictions-complete.json |
| scoring-input-complete | False | False | outputs/parent-conditional-variation-20261026/run-01/full/scoring-input-complete.json |
| statistics-complete | False | False | outputs/parent-conditional-variation-20261026/run-01/full/statistics-complete.json |

尚无封存记录；未运行项目不记作阴性结果。

尚无封存记录；未运行项目不记作阴性结果。

尚无封存记录；未运行项目不记作阴性结果。

尚无封存记录；未运行项目不记作阴性结果。

尚无封存记录；未运行项目不记作阴性结果。

尚无封存记录；未运行项目不记作阴性结果。

## 实验设计与实施步骤

SS、VLESS、Trojan、VMess四TCP部署，六业务、30全局内容、每内容每部署四重复，共480次不同访问。五内容外折×四目标部署×三C/U遮蔽＝60角色；同内容全部部署、重复、两侧与连接整体同折。每角色三源24内容/288访问；目标C四业务16内容/64访问；目标U两业务8内容/32训练访问的两侧数值禁用。H为六内容24访问；全部720端点封存后才读H-post推理，全部17,280预测封存后才读标签评分。每臂1,440条角色化预测仍只对应480次访问，角色、重复和八视图不增加独立内容数。

| item | value |
| --- | --- |
| 固定矩阵 | ["PP", "PC-LIN", "PC-LOCAL4", "PC-FOURIER8", "PC-LIN-PERM", "PC-LOCAL4-PERM", "PC-FOURIER8-PERM", "PC-LOCAL4-GT", "PC-FOURIER8-GT", "RR", "S", "L-P"] |
| 本轮LR | PP及八新材料×60＝540，含认证复用36个先导LR |
| 历史参照 | RR/S/L-P各60，共180逻辑端点；继承各自原风险 |
| 冻结头 | 正式300＋诊断2400＝2700逻辑复用；新核/中心Ridge/回归头/M8生成均为0 |
| 材料 | 从认证旧PP datasets[P].x直接复制，保留旧共同平移；标准坐标加alpha=1的父中心化修正 |
| 父修正 | d_i=g(q_i)−sum_j omega_j g(q_j)，按源U业务中心化；由原八行质量求父质量 |
| 质量与不变量 | 832行＝C64＋源U96父×8；每类1/6，总1；C/质量/标签/顺序/类别均值/父内视图差保持 |
| 冻结上下文 | 原始pre q3进入冻结训练C尺度/LOCAL门控/Fourier基；标签/父token/部署不作g输入 |
| 固定环控制 | 角色×U业务×源部署16父内单环，seed20261026；三种PERM共用映射，整条167维修正移动 |
| 充分LR | sum(mass CE)+0.0005(1+t_r)\|\|W\|\|²；bias不惩罚，不额外除832；完整W/b重训 |
| 数值门 | CUDA float64，原NR2；原梯度∞≤1e-5，目标/梯度重放差<1e-10；材料relative≤1e-10 |
| 不新增分支 | CONST/alpha0为精确PP代数核验；无LIN-PGT或PGT-PERM，无新probe，无T侧置换 |

P0冻结计划、权限、有限库存与来源；P1固定f0/G0四部署完成36LR和8诊断；完整轮P2补齐540LR、180历史端点与480合法C外scope；P3依次通过模型、预测、标签评分屏障；P4进行独立NumPy重放、报告与关闭。未封存工作不可复用，不按H、诊断RMSE或CF中途删臂。

材料保持类别中心而允许父间协方差/距离变化，不裁负、不重归一、不回投物理可行域。LOCAL/Fourier自带线性块且收缩分配不同，内部非线性块不能解释为该模型减独立LIN。PGT只替换冻结头回归目标，基础P核/尺度/设计/lambda/质量共同，不能称为全管线无配对。

## 累计预算、计时、CUDA及来源

本轮累计硬上限11,700秒（3.25小时），保守预计门9,360秒（2.6小时）。继承已发生先导237.12240570003632秒，后续导入、修复、认证、模型、诊断、报告、监测及退出持续累计。其中30秒为**已计保守项，历史细节未独立证实**；该保守项和总账可核验，不能写成精确实测墙钟。见[先导计费来源说明](pilot-provenance-note.md)。

报告快照累计活动 **262.740216秒**；最终累计以关闭后的cost-ledger.json为准。

| field | value |
| --- | --- |
| activity_seconds | 262.7402 |
| full_seconds | 25.6178 |
| pilot_seconds | 237.1224 |

| cost_kind | evidence | seconds | stage | status | unix | phase | continuous_handoff_tick | last_unix |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| conservative_debit_not_exact_wall_time | Latest direct test 6.641s; first session >=10.002s, failed conda startup .528s; total conservatively debited 30s | 30.0000 | Prelaunch_metadata_synthetic_conservative_debit | complete | NA | NA | NA | NA |
| NA | NA | 0.1349 | Source_freeze_launch | complete | 1792998222.6250 | NA | NA | NA |
| NA | NA | 143.1602 | PCV1_continuous_activity_1792998228134903500 | stopped | 1792998228.1349 | P1_fixed_pilot | NA | NA |
| NA | NA | 0.1368 | Source_freeze_launch | complete | 1792998525.1834 | NA | NA | NA |
| NA | NA | 63.6905 | PCV1_continuous_activity_1792998530701381200 | complete | 1792998530.7014 | P1_engineering_closeout | NA | NA |
| conservative_debit_not_exact_wall_time | Read-only reviewer reported about 5.3s; conservatively charged 6s; not independently reconstructed | 6.0000 | Full_prelaunch_metadata_conservative_debit | complete | NA | NA | NA | NA |
| NA | NA | 0.3068 | Full_source_freeze_launch | complete | 1793000217.8281 | NA | 623440.8982 | NA |
| NA | NA | 19.3110 | PCV1_full_continuous_activity_1793000223621578600 | running | 1793000223.6216 | Full_R2_engineering | NA | 1793000237.1392 |

尚无封存记录；未运行项目不记作阴性结果。

尚无封存记录；未运行项目不记作阴性结果。

### CUDA观测

| field | value |
| --- | --- |
| max_utilization | 53.0000 |
| mean_utilization | 33.1887 |
| path | outputs/parent-conditional-variation-20261026/run-01/engineering/GPU-sampling-1792998588929223400.parquet |
| peak_memory_MiB | 1281.0000 |
| samples | 53 |
| sha256 | 887819fe67e2040502e600cecb0abb62aa89147426e5b488cb11e8ae7a249057 |

连续活动为并发墙钟，嵌套component_sum只定位成本，不能重复加入总额。小型LR、哈希、I/O及评分可有低GPU利用率；不因此改变精度、优化门、生成器或审计范围。只有记录及独立验收支持的并发路径才能称为启用，不预设32并发或CUDA Graph。

### 旧停止、交接缺口与本轮停止

CMB1科学模型、预测、评分及统计完成链可作为认证来源；旧P7整数键格式化停止、行政completion缺失、source-handoff gap和既有失败成本继续保留。本轮不伪造旧completion，不把交接缺口回写为从无缺口，不为旧行政收尾重跑科学实验。报表递归规范化整数键，新的来源以封存SHA及独立重放为准。

| path | stage | type | reason | activity_seconds |
| --- | --- | --- | --- | --- |
| outputs/parent-conditional-variation-20261026/run-01/stops/full-process-1793000237149717600.json | NA | PermissionError | [WinError 5] 拒绝访问。: 'C:\\Users\\Windows\\AppData\\Local\\Packages\\sandbox.{220e40ea-c707-4ad4-a831-5cffcd9a7bc5}\\AC\\Temp\\tmp96uejei2' | 262.7513 |
| outputs/parent-conditional-variation-20261026/run-01/stops/Full_R2_engineering-1793000230183392800.json | Full_R2_engineering | PermissionError | [WinError 5] 拒绝访问。: 'C:\\Users\\Windows\\AppData\\Local\\Packages\\sandbox.{220e40ea-c707-4ad4-a831-5cffcd9a7bc5}\\AC\\Temp\\tmp96uejei2' | 262.7238 |
| outputs/parent-conditional-variation-20261026/run-01/stops/P1_fixed_pilot-1792998354214816400.json | P1_fixed_pilot | TypeError | dict() got multiple values for keyword argument 'arm' | 173.1602 |
| outputs/parent-conditional-variation-20261026/run-01/stops/process-1792998365746754800.json | NA | TypeError | dict() got multiple values for keyword argument 'arm' | 173.1878 |

## 业务结果与统计

全部封存、独立统计重放及480诊断齐备前，不发布部分H-F1、CE/Brier或比较区间来决定其余角色是否继续。

当前合法诊断scope：8/480，角色：4/60。

## 结论范围与停止边界

PC-LIN优于PP而LOCAL/Fourier未优于LIN时，只支持简单父条件化，非线性增量未建立。候选优于对应PERM支持业务×源部署内条件分配的用途，但单固定环不构成置换检验，也不排除部署层机制。优于PGT仅支持新增回归目标中逐访问身份的用途；不能解释为全管线配对的独立贡献。修正/CF非零而H无增量表示结构进入材料但当前读出未获益。仅从旧CMB1回升、未优于PP，不能称相对PP的增量；优于PP但未优于S/L-P时，原强业务目标仍未闭合。F1、概率质量及C代价的取舍全部保留。

本轮只评价固定q3、冻结门控/频率/头、alpha=1及当前LR程序；不声称合法协议会话、完整分布恢复、真实LTI传递或信息论可逆性。pre是代理入口，30内容已有多轮历史研究，bootstrap不消除长期选择，不证明外部日期、未见配置或在线无索引泛化。来源、权限、数值或预算失败保留停止及实际成本；未完成不作科学负结果，不放宽门或借H改alpha、seed、频率、专家数、lambda与生成器。
