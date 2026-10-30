# PAD1 P0/P1工程、权限与预算先导

日期：2026-10-26。

先导工程通过；完整实验未启动，完整预算待用户确认。

## 冻结实验与权限

四TCP部署、六业务、30内容480访问、五折60角色；PAD1正式43规则、新LR2160、复用420、总端点2580、预测61920行。当前只执行f0的SS/G0、VLESS/G1、Trojan/G2、VMess/G0四固定角色：三头各REP1/MIX01/MARG，36个新LR。未读取实际H、H-pre或目标U训练数值，未做H分类评分。

原PP均值、共同平移、M8、尺度/t、每类质量1/6及原NR2风险/门限保持。MARG12352行是固定供体经验边际，不是平均概率模型。合法C诊断以未平移M8为基线；PP绝对误差、排名、CE缺项记NA，不重建scope平移或子核。原240个probe优先认证复用，预处理仅为原风险审计确定性重放，不安装新尺度、不拟合新probe。

## 工程结果

| item | value |
| --- | --- |
| passed | True |
| engineering_passed | True |
| roles | 4 |
| new_LR | 36 |
| standard_LR | 24 |
| MARG_LR | 12 |
| reused_ID_PP_risk_replays | 16 |
| diagnostic_scopes | 8 |
| content_probes_reused | 4 |
| new_probes | 0 |
| max_original_gradient | 9.9885837e-06 |
| maximum_objective_replay_error | 8.3266727e-17 |
| maximum_gradient_replay_error | 1.2799007e-16 |
| conservative_total_seconds | 13328.544 |
| safety_multiplier | 1.25 |
| recommended_full_cumulative_seconds | 17100 |
| recommended_gate_seconds | 13680 |
| candidate_11700_9360_admissible | False |
| full_authorized | False |
| full_experiment_started | False |
| full_new_LR | 2160 |
| remaining_new_LR | 2124 |
| reused_endpoints | 420 |
| formal_endpoints | 2580 |
| prediction_rows | 61920 |
| H_reads | 0 |
| H_pre_reads | 0 |
| target_U_training_numeric_reads | 0 |
| new_heads | 0 |
| new_kernel | 0 |
| new_M8_generation | 0 |
| diagnostic_baseline | unshifted_M8 |
| scope_PP_shift_missing | True |
| old_results_preserved | True |
| activity_seconds_before_report | 251.79331 |
| peak_allocated_bytes | 251213312 |
| peak_reserved_bytes | 262144000 |

## 分类计时

| kind | maximum_seconds |
| --- | --- |
| standard_LR | 4.284475 |
| MARG_LR | 1.2289865 |
| standard_material | 0.0953122 |
| MARG_material | 0.186257 |
| MARG_risk_verification | 0.1028027 |
| formal_preparation | 1.1389104 |
| diagnostic_content | 1.4558502 |
| diagnostic_business | 1.4074034 |

## 全轮保守预计

| component | seconds |
| --- | --- |
| remaining_standard_LR | 8380.4331 |
| remaining_MARG_LR | 206.46973 |
| remaining_standard_material | 186.43066 |
| remaining_MARG_material | 31.291176 |
| remaining_MARG_verification | 17.270854 |
| formal_preparation | 63.778982 |
| remaining_content_diagnostics | 343.58065 |
| remaining_business_diagnostics | 332.1472 |
| authentication_H_statistics_reporting_closeout | 900 |

预计＝已发生先导＋1.25×剩余分项；普通和MARG分别使用先导最大单位成本，未事后剔除冷启动最大值。候选11700秒硬上限/9360秒预计门只作对照，不是完整轮授权。完整轮需用户明确预算。

## 全36端点与八个诊断

| role_id | arm | seconds | objective | max_gradient | lbfgs_updates | newton_updates | function_evaluations |
| --- | --- | --- | --- | --- | --- | --- | --- |
| main/f0/shadowsocks/G0/outer | REP1-LIN | 4.2835752 | 0.072180115 | 9.6192677e-06 | 77 | 0 | 79 |
| main/f0/shadowsocks/G0/outer | MIX01-LIN | 1.0424696 | 0.072315746 | 9.5288337e-06 | 74 | 0 | 78 |
| main/f0/shadowsocks/G0/outer | MARG-LIN | 1.2249648 | 0.07266879 | 8.7699697e-06 | 79 | 0 | 84 |
| main/f0/shadowsocks/G0/outer | REP1-LOCAL4 | 0.8866076 | 0.072161492 | 9.7060357e-06 | 77 | 0 | 79 |
| main/f0/shadowsocks/G0/outer | MIX01-LOCAL4 | 0.8659152 | 0.072300328 | 8.7381523e-06 | 74 | 0 | 78 |
| main/f0/shadowsocks/G0/outer | MARG-LOCAL4 | 1.134971 | 0.0726356 | 7.3525362e-06 | 79 | 0 | 83 |
| main/f0/shadowsocks/G0/outer | REP1-FOURIER8 | 0.8520684 | 0.072110348 | 6.2846765e-06 | 79 | 0 | 82 |
| main/f0/shadowsocks/G0/outer | MIX01-FOURIER8 | 0.9554196 | 0.072243471 | 9.6056387e-06 | 74 | 0 | 77 |
| main/f0/shadowsocks/G0/outer | MARG-FOURIER8 | 1.0319089 | 0.072508946 | 9.8123264e-06 | 76 | 0 | 81 |
| main/f0/vless/G1/outer | REP1-LIN | 1.272418 | 0.07774798 | 9.6088746e-06 | 82 | 0 | 85 |
| main/f0/vless/G1/outer | MIX01-LIN | 1.1057634 | 0.079656911 | 9.8507314e-06 | 77 | 0 | 85 |
| main/f0/vless/G1/outer | MARG-LIN | 0.9723589 | 0.0797723 | 9.593385e-06 | 77 | 0 | 81 |
| main/f0/vless/G1/outer | REP1-LOCAL4 | 0.7984686 | 0.077745724 | 9.3803371e-06 | 82 | 0 | 84 |
| main/f0/vless/G1/outer | MIX01-LOCAL4 | 0.9127603 | 0.07965734 | 9.432432e-06 | 78 | 0 | 83 |
| main/f0/vless/G1/outer | MARG-LOCAL4 | 0.8225662 | 0.079770488 | 9.7697003e-06 | 77 | 0 | 79 |
| main/f0/vless/G1/outer | REP1-FOURIER8 | 0.713576 | 0.077684314 | 9.9885837e-06 | 80 | 0 | 83 |
| main/f0/vless/G1/outer | MIX01-FOURIER8 | 0.8259962 | 0.079551076 | 9.4973843e-06 | 76 | 0 | 81 |
| main/f0/vless/G1/outer | MARG-FOURIER8 | 0.8178792 | 0.079654063 | 9.0628276e-06 | 77 | 0 | 80 |
| main/f0/trojan/G2/outer | REP1-LIN | 0.9177396 | 0.080848563 | 8.6146564e-06 | 68 | 0 | 71 |
| main/f0/trojan/G2/outer | MIX01-LIN | 0.8812124 | 0.079859935 | 9.2722221e-06 | 68 | 0 | 72 |
| main/f0/trojan/G2/outer | MARG-LIN | 0.6032275 | 0.083392401 | 9.2569857e-06 | 65 | 0 | 67 |
| main/f0/trojan/G2/outer | REP1-LOCAL4 | 0.5335308 | 0.080778476 | 8.3007657e-06 | 67 | 0 | 72 |
| main/f0/trojan/G2/outer | MIX01-LOCAL4 | 0.5802818 | 0.079792695 | 8.1832687e-06 | 69 | 0 | 74 |
| main/f0/trojan/G2/outer | MARG-LOCAL4 | 0.6120341 | 0.083278814 | 8.0023637e-06 | 65 | 0 | 68 |
| main/f0/trojan/G2/outer | REP1-FOURIER8 | 0.5123641 | 0.080216444 | 9.0657487e-06 | 67 | 0 | 70 |
| main/f0/trojan/G2/outer | MIX01-FOURIER8 | 0.5263342 | 0.079429708 | 8.0471549e-06 | 67 | 0 | 69 |
| main/f0/trojan/G2/outer | MARG-FOURIER8 | 0.6339028 | 0.082434027 | 8.7905724e-06 | 65 | 0 | 68 |
| main/f0/vmess/G0/outer | REP1-LIN | 1.0923859 | 0.13796084 | 9.7373001e-06 | 76 | 0 | 80 |
| main/f0/vmess/G0/outer | MIX01-LIN | 1.0157794 | 0.1398293 | 9.1030703e-06 | 75 | 0 | 78 |
| main/f0/vmess/G0/outer | MARG-LIN | 0.72301 | 0.13992887 | 9.7469996e-06 | 66 | 0 | 68 |
| main/f0/vmess/G0/outer | REP1-LOCAL4 | 0.6858001 | 0.13795021 | 8.5745333e-06 | 76 | 0 | 80 |
| main/f0/vmess/G0/outer | MIX01-LOCAL4 | 0.6815705 | 0.13983965 | 8.94659e-06 | 74 | 0 | 78 |
| main/f0/vmess/G0/outer | MARG-LOCAL4 | 0.6339867 | 0.13991613 | 6.5827589e-06 | 66 | 0 | 69 |
| main/f0/vmess/G0/outer | REP1-FOURIER8 | 0.6593159 | 0.13721773 | 8.5838587e-06 | 76 | 0 | 79 |
| main/f0/vmess/G0/outer | MIX01-FOURIER8 | 0.5903364 | 0.1392753 | 9.766595e-06 | 68 | 0 | 74 |
| main/f0/vmess/G0/outer | MARG-FOURIER8 | 0.6979916 | 0.13915967 | 8.7235756e-06 | 69 | 0 | 72 |

| H_post_reads | H_pre_reads | PP_absolute_status | S_parent_correspondence | baseline_kind | business_task_status | full_C_delta_used | heads | margin_rows | new_generation | new_head_fits | new_probe_fits | original_probe_risk_recomputed | outputs | paired_path | parent_cost_rows | parent_rows | passed | probe_reused | role_id | scope_id | scope_kind | seconds | source_distribution_rows | target | target_U_training_numeric_reads | task_cost_rows | true_post_parents | version |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | 0 | NA_no_scope_PP_shift | False | unshifted_M8 | available | False | 3 | 960 | 0 | 0 | 0 | True | {"head-activity": "outputs/parent-assignment-alignment-20261026/run-01/diagnostics/main/f0/shadowsocks/G0/outer/content-3e33dde662414510fb52/head-activity.parquet", "source-distribution-diagnostics": "outputs/parent-assignment-alignment-20261026/run-01/diagnostics/main/f0/shadowsocks/G0/outer/content-3e33dde662414510fb52/source-distribution-diagnostics.parquet", "target-parent-costs": "outputs/parent-assignment-alignment-20261026/run-01/diagnostics/main/f0/shadowsocks/G0/outer/content-3e33dde662414510fb52/target-parent-costs.parquet", "target-parent-summary": "outputs/parent-assignment-alignment-20261026/run-01/diagnostics/main/f0/shadowsocks/G0/outer/content-3e33dde662414510fb52/target-parent-summary.parquet", "target-task-costs": "outputs/parent-assignment-alignment-20261026/run-01/diagnostics/main/f0/shadowsocks/G0/outer/content-3e33dde662414510fb52/target-task-costs.parquet", "target-task-margins": "outputs/parent-assignment-alignment-20261026/run-01/diagnostics/main/f0/shadowsocks/G0/outer/content-3e33dde662414510fb52/target-task-margins.parquet", "target-task-parent-summary": "outputs/parent-assignment-alignment-20261026/run-01/diagnostics/main/f0/shadowsocks/G0/outer/content-3e33dde662414510fb52/target-task-parent-summary.parquet"} | P/T | 192 | 48 | True | True | main/f0/shadowsocks/G0/outer | main/f0/shadowsocks/G0/outer/content-0 | content | 1.1801002 | 16 | shadowsocks | 0 | 192 | 16 | PAD1-frozen-legal-C-diagnostics-v1 |
| 0 | 0 | NA_no_scope_PP_shift | False | unshifted_M8 | NA | False | 3 | 0 | 0 | 0 | 0 | False | {"head-activity": "outputs/parent-assignment-alignment-20261026/run-01/diagnostics/main/f0/shadowsocks/G0/outer/business-3c41aa47a7c12a50ef11/head-activity.parquet", "source-distribution-diagnostics": "outputs/parent-assignment-alignment-20261026/run-01/diagnostics/main/f0/shadowsocks/G0/outer/business-3c41aa47a7c12a50ef11/source-distribution-diagnostics.parquet", "target-parent-costs": "outputs/parent-assignment-alignment-20261026/run-01/diagnostics/main/f0/shadowsocks/G0/outer/business-3c41aa47a7c12a50ef11/target-parent-costs.parquet", "target-parent-summary": "outputs/parent-assignment-alignment-20261026/run-01/diagnostics/main/f0/shadowsocks/G0/outer/business-3c41aa47a7c12a50ef11/target-parent-summary.parquet"} | P/T | 768 | 48 | True | False | main/f0/shadowsocks/G0/outer | main/f0/shadowsocks/G0/outer/business-0 | business | 1.1406885 | 4 | shadowsocks | 0 | 0 | 16 | PAD1-frozen-legal-C-diagnostics-v1 |
| 0 | 0 | NA_no_scope_PP_shift | False | unshifted_M8 | available | False | 3 | 960 | 0 | 0 | 0 | True | {"head-activity": "outputs/parent-assignment-alignment-20261026/run-01/diagnostics/main/f0/vless/G1/outer/content-82f122f23f1692b80b48/head-activity.parquet", "source-distribution-diagnostics": "outputs/parent-assignment-alignment-20261026/run-01/diagnostics/main/f0/vless/G1/outer/content-82f122f23f1692b80b48/source-distribution-diagnostics.parquet", "target-parent-costs": "outputs/parent-assignment-alignment-20261026/run-01/diagnostics/main/f0/vless/G1/outer/content-82f122f23f1692b80b48/target-parent-costs.parquet", "target-parent-summary": "outputs/parent-assignment-alignment-20261026/run-01/diagnostics/main/f0/vless/G1/outer/content-82f122f23f1692b80b48/target-parent-summary.parquet", "target-task-costs": "outputs/parent-assignment-alignment-20261026/run-01/diagnostics/main/f0/vless/G1/outer/content-82f122f23f1692b80b48/target-task-costs.parquet", "target-task-margins": "outputs/parent-assignment-alignment-20261026/run-01/diagnostics/main/f0/vless/G1/outer/content-82f122f23f1692b80b48/target-task-margins.parquet", "target-task-parent-summary": "outputs/parent-assignment-alignment-20261026/run-01/diagnostics/main/f0/vless/G1/outer/content-82f122f23f1692b80b48/target-task-parent-summary.parquet"} | P/T | 192 | 48 | True | True | main/f0/vless/G1/outer | main/f0/vless/G1/outer/content-0 | content | 1.0022998 | 16 | vless | 0 | 192 | 16 | PAD1-frozen-legal-C-diagnostics-v1 |
| 0 | 0 | NA_no_scope_PP_shift | False | unshifted_M8 | NA | False | 3 | 0 | 0 | 0 | 0 | False | {"head-activity": "outputs/parent-assignment-alignment-20261026/run-01/diagnostics/main/f0/vless/G1/outer/business-64c6472f64b03c13db30/head-activity.parquet", "source-distribution-diagnostics": "outputs/parent-assignment-alignment-20261026/run-01/diagnostics/main/f0/vless/G1/outer/business-64c6472f64b03c13db30/source-distribution-diagnostics.parquet", "target-parent-costs": "outputs/parent-assignment-alignment-20261026/run-01/diagnostics/main/f0/vless/G1/outer/business-64c6472f64b03c13db30/target-parent-costs.parquet", "target-parent-summary": "outputs/parent-assignment-alignment-20261026/run-01/diagnostics/main/f0/vless/G1/outer/business-64c6472f64b03c13db30/target-parent-summary.parquet"} | P/T | 768 | 48 | True | False | main/f0/vless/G1/outer | main/f0/vless/G1/outer/business-1 | business | 1.1508775 | 4 | vless | 0 | 0 | 16 | PAD1-frozen-legal-C-diagnostics-v1 |
| 0 | 0 | NA_no_scope_PP_shift | False | unshifted_M8 | available | False | 3 | 960 | 0 | 0 | 0 | True | {"head-activity": "outputs/parent-assignment-alignment-20261026/run-01/diagnostics/main/f0/trojan/G2/outer/content-b061ebed6ae17af7ddf5/head-activity.parquet", "source-distribution-diagnostics": "outputs/parent-assignment-alignment-20261026/run-01/diagnostics/main/f0/trojan/G2/outer/content-b061ebed6ae17af7ddf5/source-distribution-diagnostics.parquet", "target-parent-costs": "outputs/parent-assignment-alignment-20261026/run-01/diagnostics/main/f0/trojan/G2/outer/content-b061ebed6ae17af7ddf5/target-parent-costs.parquet", "target-parent-summary": "outputs/parent-assignment-alignment-20261026/run-01/diagnostics/main/f0/trojan/G2/outer/content-b061ebed6ae17af7ddf5/target-parent-summary.parquet", "target-task-costs": "outputs/parent-assignment-alignment-20261026/run-01/diagnostics/main/f0/trojan/G2/outer/content-b061ebed6ae17af7ddf5/target-task-costs.parquet", "target-task-margins": "outputs/parent-assignment-alignment-20261026/run-01/diagnostics/main/f0/trojan/G2/outer/content-b061ebed6ae17af7ddf5/target-task-margins.parquet", "target-task-parent-summary": "outputs/parent-assignment-alignment-20261026/run-01/diagnostics/main/f0/trojan/G2/outer/content-b061ebed6ae17af7ddf5/target-task-parent-summary.parquet"} | P/T | 192 | 48 | True | True | main/f0/trojan/G2/outer | main/f0/trojan/G2/outer/content-0 | content | 0.9531736 | 16 | trojan | 0 | 192 | 16 | PAD1-frozen-legal-C-diagnostics-v1 |
| 0 | 0 | NA_no_scope_PP_shift | False | unshifted_M8 | NA | False | 3 | 0 | 0 | 0 | 0 | False | {"head-activity": "outputs/parent-assignment-alignment-20261026/run-01/diagnostics/main/f0/trojan/G2/outer/business-24f3d518e39c4ba985f4/head-activity.parquet", "source-distribution-diagnostics": "outputs/parent-assignment-alignment-20261026/run-01/diagnostics/main/f0/trojan/G2/outer/business-24f3d518e39c4ba985f4/source-distribution-diagnostics.parquet", "target-parent-costs": "outputs/parent-assignment-alignment-20261026/run-01/diagnostics/main/f0/trojan/G2/outer/business-24f3d518e39c4ba985f4/target-parent-costs.parquet", "target-parent-summary": "outputs/parent-assignment-alignment-20261026/run-01/diagnostics/main/f0/trojan/G2/outer/business-24f3d518e39c4ba985f4/target-parent-summary.parquet"} | P/T | 768 | 48 | True | False | main/f0/trojan/G2/outer | main/f0/trojan/G2/outer/business-0 | business | 1.1659549 | 4 | trojan | 0 | 0 | 16 | PAD1-frozen-legal-C-diagnostics-v1 |
| 0 | 0 | NA_no_scope_PP_shift | False | unshifted_M8 | available | False | 3 | 960 | 0 | 0 | 0 | True | {"head-activity": "outputs/parent-assignment-alignment-20261026/run-01/diagnostics/main/f0/vmess/G0/outer/content-45b8af5139ad3b57cd9c/head-activity.parquet", "source-distribution-diagnostics": "outputs/parent-assignment-alignment-20261026/run-01/diagnostics/main/f0/vmess/G0/outer/content-45b8af5139ad3b57cd9c/source-distribution-diagnostics.parquet", "target-parent-costs": "outputs/parent-assignment-alignment-20261026/run-01/diagnostics/main/f0/vmess/G0/outer/content-45b8af5139ad3b57cd9c/target-parent-costs.parquet", "target-parent-summary": "outputs/parent-assignment-alignment-20261026/run-01/diagnostics/main/f0/vmess/G0/outer/content-45b8af5139ad3b57cd9c/target-parent-summary.parquet", "target-task-costs": "outputs/parent-assignment-alignment-20261026/run-01/diagnostics/main/f0/vmess/G0/outer/content-45b8af5139ad3b57cd9c/target-task-costs.parquet", "target-task-margins": "outputs/parent-assignment-alignment-20261026/run-01/diagnostics/main/f0/vmess/G0/outer/content-45b8af5139ad3b57cd9c/target-task-margins.parquet", "target-task-parent-summary": "outputs/parent-assignment-alignment-20261026/run-01/diagnostics/main/f0/vmess/G0/outer/content-45b8af5139ad3b57cd9c/target-task-parent-summary.parquet"} | P/T | 192 | 48 | True | True | main/f0/vmess/G0/outer | main/f0/vmess/G0/outer/content-0 | content | 0.9658109 | 16 | vmess | 0 | 192 | 16 | PAD1-frozen-legal-C-diagnostics-v1 |
| 0 | 0 | NA_no_scope_PP_shift | False | unshifted_M8 | NA | False | 3 | 0 | 0 | 0 | 0 | False | {"head-activity": "outputs/parent-assignment-alignment-20261026/run-01/diagnostics/main/f0/vmess/G0/outer/business-ea71bd9e7292a672645d/head-activity.parquet", "source-distribution-diagnostics": "outputs/parent-assignment-alignment-20261026/run-01/diagnostics/main/f0/vmess/G0/outer/business-ea71bd9e7292a672645d/source-distribution-diagnostics.parquet", "target-parent-costs": "outputs/parent-assignment-alignment-20261026/run-01/diagnostics/main/f0/vmess/G0/outer/business-ea71bd9e7292a672645d/target-parent-costs.parquet", "target-parent-summary": "outputs/parent-assignment-alignment-20261026/run-01/diagnostics/main/f0/vmess/G0/outer/business-ea71bd9e7292a672645d/target-parent-summary.parquet"} | P/T | 768 | 48 | True | False | main/f0/vmess/G0/outer | main/f0/vmess/G0/outer/business-0 | business | 1.1173449 | 4 | vmess | 0 | 0 | 16 | PAD1-frozen-legal-C-diagnostics-v1 |

局部恢复、CF、probe和f0业务效果不构成放行门，本报告不发布实际H成绩。完整科学结论等待后续固定矩阵。

## 计账与来源

当前报告活动快照：251.22558820003178秒。最终退出成本以pilot-completion和cost-ledger为准。

源码作者编写时间不计为实验执行活动；启动、P0认证、实际测试/拟合、数据处理、监测、报告和退出由worker连续实测记账。旧PCV成本不重收，旧停止与来源边界保留。
