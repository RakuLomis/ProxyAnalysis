# PCV1 P0/P1 工程、计时与预算先导报告

日期：2026-10-26。

本轮授权为独立累计1小时的P0/P1：固定f0/G0四目标部署，九种材料×四角色＝36个完整LR与8个合法C诊断scope。**没有新的H-F1；完整轮预算仍待用户确认。**

## 当前完成状态

| field | value |
| --- | --- |
| status | engineering_complete |
| engineering_passed | True |
| accepted_LR | 36 |
| accepted_diagnostic_scopes | 8 |
| expected_LR | 36 |
| expected_diagnostic_scopes | 8 |
| full_experiment_started | False |
| full_authorization_required | True |

完整工程验收需要36个封存合格LR、8个封存诊断和权限/来源/数值门全部通过。partial或未运行表示实施范围未完成，不表示方法无收益；诊断误差或CF的优劣不作为工程放行门。

## 固定设计与不变量

从认证旧PP的datasets[P].x直接复制，保留其旧共同平移；在标准化坐标加alpha=1的冻结头父修正，并在源U业务内按原父质量中心化。保持832行、64个C行、768个源U视图、每类质量1/6、总质量1、原mu/scale/t及成员顺序。类别均值、父内八视图差、C行和质量须通过原阈值；CONST及alpha=0精确重放PP。

固定seed20261026的业务×源部署内单环映射由LIN/LOCAL4/FOURIER8共用；本轮不拟合新kernel、中心Ridge或g，不生成新M8，不添加LIN-PGT。LR继承原风险和NR2，CUDA float64，原梯度∞≤1e-5、目标/梯度重放误差<1e-10。

| item | value |
| --- | --- |
| 充分重拟合臂 | ["PP", "PC-LIN", "PC-LOCAL4", "PC-FOURIER8", "PC-LIN-PERM", "PC-LOCAL4-PERM", "PC-FOURIER8-PERM", "PC-LOCAL4-GT", "PC-FOURIER8-GT"] |
| 认证旧端点 | ["RR", "S", "L-P"] |
| 正式注册 | 12臂；九项主要比较；本先导不评价H |
| 完整轮规模 | 540新LR＋180旧端点＝720；17,280角色化预测 |
| 冻结头复用 | 300正式＋2,400诊断；新增核/Ridge/g/M8为0 |

## 工程验收（封存JSON）

| field | value |
| --- | --- |
| CMB1_original_stops_preserved | True |
| H_post_reads | 0 |
| H_pre_reads | 0 |
| H_reads | 0 |
| activity_seconds_before_report | 235.83996 |
| diagnostic_scopes | 8 |
| engineering_passed | True |
| final_LR | 36 |
| forecast.LR_maximum_seconds | 10.30425 |
| forecast.already_activity_seconds | 235.83954 |
| forecast.completed_LR | 36 |
| forecast.completed_diagnostics | 8 |
| forecast.components.inventory_H_statistics_report_closeout | 900.00000 |
| forecast.components.remaining_LR | 5193.34291 |
| forecast.components.remaining_diagnostics | 661.46094 |
| forecast.components.remaining_formal_preparation | 61.84351 |
| forecast.components.remaining_material | 27.22447 |
| forecast.conservative_remaining_seconds | 8554.83978 |
| forecast.conservative_total_seconds | 8790.67932 |
| forecast.full_diagnostics | 480 |
| forecast.full_new_LR | 540 |
| forecast.new_M8_generation | 0 |
| forecast.new_head_fits | 0 |
| forecast.new_kernels | 0 |
| forecast.recommended_full_cumulative_budget_seconds | 11700.00000 |
| forecast.recommended_gate_seconds | 9360.00000 |
| forecast.remaining_LR | 504 |
| forecast.safety_multiplier | 1.25000 |
| forecast.scope | Estimate only; full run not authorized |
| forecast.source_cache_compatible | True |
| frozen_CMB1_unchanged | True |
| frozen_heads_replayed | 60 |
| full_authorization_required | True |
| full_experiment_started | False |
| max_LR_original_gradient | 0.00001 |
| max_head_original_gradient | 0.00000 |
| maximum_centered_correction_error | 0.00000 |
| maximum_material_mean_error | 0.00000 |
| maximum_parent_view_error | 0.00000 |
| new_M8_generation | 0 |
| new_center_Ridge | 0 |
| new_complete_kernels | 0 |
| new_head_fits | 0 |
| numeric_passed | True |
| passed | True |
| peak_allocated_bytes | 110503936 |
| peak_reserved_bytes | 115343360 |
| permissions_passed | True |
| roles | 4 |
| source_handoff_gap_retained | True |
| target_U_training_numeric_reads | 0 |

## 已封存LR日志

| role_id | arm | accepted | objective | max_gradient | objective_replay_error | gradient_replay_error | seconds | json_sha256 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| main/f0/shadowsocks/G0/outer | PC-FOURIER8-GT | True | 0.07055 | 0.00001 | 0.00000 | 0.00000 | 0.87687 | 190877cef2b868705cd61e32905e37aee8b1cd994988b070440752ec0c22864d |
| main/f0/shadowsocks/G0/outer | PC-FOURIER8-PERM | True | 0.07207 | 0.00001 | 0.00000 | 0.00000 | 0.77687 | a9a5f20ef880f5b1e9f8c0f0a2501af6a995bf33dce0f32c5f310737565004a6 |
| main/f0/shadowsocks/G0/outer | PC-FOURIER8 | True | 0.07114 | 0.00001 | 0.00000 | 0.00000 | 0.81864 | 4df2cec96fa84f0869a75fab30e813b061426ddd6be9dfed5a7ab1fcbf520fe2 |
| main/f0/shadowsocks/G0/outer | PC-LIN-PERM | True | 0.07217 | 0.00001 | 0.00000 | 0.00000 | 0.78184 | 237633e3abd8079cff55fe140973e61e13ab9cd060e520e0354f3ba101e65452 |
| main/f0/shadowsocks/G0/outer | PC-LIN | True | 0.07102 | 0.00001 | 0.00000 | 0.00000 | 3.45104 | 102ae478e951e05a2b9182724735f25412a8d73eee0261dc2a02ca9a2449eebc |
| main/f0/shadowsocks/G0/outer | PC-LOCAL4-GT | True | 0.07035 | 0.00001 | 0.00000 | 0.00000 | 0.83144 | f8e1797dc3fdda38a9e0f0d510731603eaffcd6650879242283524d27c2b4331 |
| main/f0/shadowsocks/G0/outer | PC-LOCAL4-PERM | True | 0.07215 | 0.00001 | 0.00000 | 0.00000 | 0.77571 | 24c45da456ce262193e832167737cdc5fe7fd44ed3ae84f7f907494b3268b703 |
| main/f0/shadowsocks/G0/outer | PC-LOCAL4 | True | 0.07104 | 0.00001 | 0.00000 | 0.00000 | 0.80819 | 54625c0f63f0c0b37d7fbc4990c7c74fc2409dd4f5c2989a7bb2dc12d86683e1 |
| main/f0/shadowsocks/G0/outer | PP | True | 0.07171 | 0.00001 | 0.00000 | 0.00000 | 10.30425 | bb4bc0f7e53e6b8a094071dab457d1c133fffe95cf39e8437b85dca253a1b5fb |
| main/f0/trojan/G0/outer | PC-FOURIER8-GT | True | 0.09012 | 0.00001 | 0.00000 | 0.00000 | 0.73961 | 421d3381045e0ffe9de1bfdfed050c264277a9f7a4714aeec0a5da10a612366e |
| main/f0/trojan/G0/outer | PC-FOURIER8-PERM | True | 0.09342 | 0.00001 | 0.00000 | 0.00000 | 0.78174 | 4fee578c74137650e0e889199903d5f98e14c1ff43565964e99af4b65afc90a5 |
| main/f0/trojan/G0/outer | PC-FOURIER8 | True | 0.09132 | 0.00001 | 0.00000 | 0.00000 | 0.74377 | 76c0018397cdadfb1f4eda6c8eb37150b3726f1ed80781508898827fd478cc8d |
| main/f0/trojan/G0/outer | PC-LIN-PERM | True | 0.09370 | 0.00001 | 0.00000 | 0.00000 | 0.75075 | 97d04eddcf5d8715c0126731351be2a77c746f54fa98f2bfdadfc4ce6e1446da |
| main/f0/trojan/G0/outer | PC-LIN | True | 0.09151 | 0.00001 | 0.00000 | 0.00000 | 0.74378 | 19ffdbc330938c1a8f89687febb6edf59b75768c8608a17be7a8358422346ad4 |
| main/f0/trojan/G0/outer | PC-LOCAL4-GT | True | 0.09034 | 0.00001 | 0.00000 | 0.00000 | 0.66174 | fef2ffc67f23e3820963a024301264c286098b5da319f48956258cc23f1393bc |
| main/f0/trojan/G0/outer | PC-LOCAL4-PERM | True | 0.09367 | 0.00001 | 0.00000 | 0.00000 | 0.79620 | 6ffc05b078c9d55c8c42c0b4871c81eb043c6eaedb752efb4e1e78849d4c011c |
| main/f0/trojan/G0/outer | PC-LOCAL4 | True | 0.09148 | 0.00001 | 0.00000 | 0.00000 | 0.71496 | 9469425caa55a56d345c2f6568ccd4392ac0505f9e5ba7fabac2141e5ba395af |
| main/f0/trojan/G0/outer | PP | True | 0.09021 | 0.00001 | 0.00000 | 0.00000 | 0.80712 | decd7d0bab9c716773a5f146b4b179a80709012ef0949a4fe6a153af2d5c85c3 |
| main/f0/vless/G0/outer | PC-FOURIER8-GT | True | 0.10295 | 0.00001 | 0.00000 | 0.00000 | 0.65750 | b9708f7d2d41538b086e06bffba1d6d8a6994b5b1b2449314951784e3606ac19 |
| main/f0/vless/G0/outer | PC-FOURIER8-PERM | True | 0.09946 | 0.00001 | 0.00000 | 0.00000 | 0.77732 | e4ea78b8ac055fdae918c54d83c1bd91fbbc740240233f5d597414a2320f7997 |
| main/f0/vless/G0/outer | PC-FOURIER8 | True | 0.10226 | 0.00001 | 0.00000 | 0.00000 | 0.69436 | cbdfcb41c23c743c2ff0a763553b9ca6f3365da212a32331b911a0c53adfbc34 |
| main/f0/vless/G0/outer | PC-LIN-PERM | True | 0.09985 | 0.00001 | 0.00000 | 0.00000 | 0.77582 | 87d341517c6d1f65ae323315dc56ba59c51c2745828bb0743843ade71e63e465 |
| main/f0/vless/G0/outer | PC-LIN | True | 0.10279 | 0.00001 | 0.00000 | 0.00000 | 0.75861 | 611d0476a8c3e483ca46491a361c1fc6eabcde4efb8fd7b0b6ede96b9ba63474 |
| main/f0/vless/G0/outer | PC-LOCAL4-GT | True | 0.10383 | 0.00001 | 0.00000 | 0.00000 | 0.63848 | 4416a5e5f6ddb061f0530f53cba200402088fb4735061944fdd6abf9fbbee9b2 |
| main/f0/vless/G0/outer | PC-LOCAL4-PERM | True | 0.09983 | 0.00001 | 0.00000 | 0.00000 | 0.78158 | 4c10f43f6db110ee0cd62685c69a9dc9ead95ea3cc27e28adfe4f7229313b57e |
| main/f0/vless/G0/outer | PC-LOCAL4 | True | 0.10275 | 0.00001 | 0.00000 | 0.00000 | 0.73843 | 050fe9f44e9cab481406b64a47b7f4560179920aec1a93677790811a5444a82b |
| main/f0/vless/G0/outer | PP | True | 0.09837 | 0.00001 | 0.00000 | 0.00000 | 0.82898 | e65e5ee7143a7d7b7221da6a9ebf43854ca2969c7c0c59360e71c396cb5ec283 |
| main/f0/vmess/G0/outer | PC-FOURIER8-GT | True | 0.13070 | 0.00001 | 0.00000 | 0.00000 | 0.80671 | 1c3ca25cfc6d70a2cfd7a348f2ab2f53b8a3ee107103ccf5552c488a1ce4b70c |
| main/f0/vmess/G0/outer | PC-FOURIER8-PERM | True | 0.13679 | 0.00000 | 0.00000 | 0.00000 | 0.78200 | 62a93645783395765260fae9b6e516dc671a0b04da42109ab5a43ddf9cedf143 |
| main/f0/vmess/G0/outer | PC-FOURIER8 | True | 0.13105 | 0.00001 | 0.00000 | 0.00000 | 0.70210 | 5d6d0290d6a50ff61eb0bc7b07a2166af960fcb94ef35fa04c83ee746ec63968 |
| main/f0/vmess/G0/outer | PC-LIN-PERM | True | 0.13760 | 0.00001 | 0.00000 | 0.00000 | 0.76790 | 3cd222f15a2ae987d07a9feb48a8543a62ca5945963378f37726c42a48640afa |
| main/f0/vmess/G0/outer | PC-LIN | True | 0.13128 | 0.00001 | 0.00000 | 0.00000 | 0.66049 | df23137762faadc85cf6686b46ecbc0f87d89dc62c32eef923ae1903eeb05f82 |
| main/f0/vmess/G0/outer | PC-LOCAL4-GT | True | 0.13123 | 0.00001 | 0.00000 | 0.00000 | 0.72799 | 1d6d96ead18d0221ec4cd32ea0cbd1de131b3faea3bb9561184437b06153e480 |
| main/f0/vmess/G0/outer | PC-LOCAL4-PERM | True | 0.13755 | 0.00001 | 0.00000 | 0.00000 | 0.74027 | 663a20e68d56796706294719d5bf0ad536ec02d26ba6aac45968887a99d37cfe |
| main/f0/vmess/G0/outer | PC-LOCAL4 | True | 0.13129 | 0.00001 | 0.00000 | 0.00000 | 0.61750 | 979bdb9133d65ee12ea26113855f7ba1880ede8d67e4bbf9373e620460287a44 |
| main/f0/vmess/G0/outer | PP | True | 0.13127 | 0.00001 | 0.00000 | 0.00000 | 0.82416 | 695d3a22334a7407c91db713696b8c661e202e39acd081f0b57f13149ba91291 |

## 已封存合法C诊断

| passed | role_id | scope_id | scope_kind | target | heads | parent_error_rows | finite_cf_rows | distribution_rows | true_class_margin_available | business_true_margin | seconds | json_sha256 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| True | main/f0/shadowsocks/G0/outer | main/f0/shadowsocks/G0/outer/business-0 | business | shadowsocks | 5 | 6 | 12 | 12 | False | NA | 0.56661 | 3e9c88b6cc67778c0e83fccf2aebea90c67ce88a658ee1c6e165ef5b4e91199a |
| True | main/f0/shadowsocks/G0/outer | main/f0/shadowsocks/G0/outer/content-0 | content | shadowsocks | 5 | 24 | 48 | 48 | False | NA | 0.69093 | aad02345ffde31a230ef12f658af13707870e1f5160af3c6e72866bf0b6ff5eb |
| True | main/f0/trojan/G0/outer | main/f0/trojan/G0/outer/business-0 | business | trojan | 5 | 6 | 12 | 12 | False | NA | 0.44264 | 0288f4fc144c3119668fd61b6f43eaefcb93821e94e09fb64e945edb5f088782 |
| True | main/f0/trojan/G0/outer | main/f0/trojan/G0/outer/content-0 | content | trojan | 5 | 24 | 48 | 48 | False | NA | 0.72019 | 206456a3f0de983d11e002161413cfb9206f3d7e660237cdf420735856f15526 |
| True | main/f0/vless/G0/outer | main/f0/vless/G0/outer/business-0 | business | vless | 5 | 6 | 12 | 12 | False | NA | 0.43462 | 965fedb6ac821d1233d11f96d55193bdc3e7a5d643d8b2ff99e6c6f9fd9ee152 |
| True | main/f0/vless/G0/outer | main/f0/vless/G0/outer/content-0 | content | vless | 5 | 24 | 48 | 48 | False | NA | 0.66746 | e235778e5a9fcb27f27df614df2ebb1670d3061c1b6304760943ec1205be6271 |
| True | main/f0/vmess/G0/outer | main/f0/vmess/G0/outer/business-0 | business | vmess | 5 | 6 | 12 | 12 | False | NA | 0.44640 | 220591e57e7034fbc19bc0ce00ae5e049172f71726e293646e4caf17b1e52c86 |
| True | main/f0/vmess/G0/outer | main/f0/vmess/G0/outer/content-0 | content | vmess | 5 | 24 | 48 | 48 | False | NA | 0.69175 | cc4751148a4c208b2a6a103713fcac0face3fab5bd8f8e505404128320ddfe66 |

这里只展示新的逐父中心化误差诊断的工程摘要；held-pre自身中心化属于离线形状诊断。业务外真类margin为NA；源S路径没有逐父真值，不能制造同父恢复误差。

## 连续活动与分项计时

截至该台账快照累计活动234.537秒（3.909分钟）；累计硬上限3600秒，收尾预留150秒。报告、GPU监测和进程退出继续计入同一活动账，最终累计值以关闭后的cost-ledger.json为准。

| cost_kind | evidence | seconds | stage | status | unix | phase |
| --- | --- | --- | --- | --- | --- | --- |
| conservative_debit_not_exact_wall_time | Latest direct test 6.641s; first session >=10.002s, failed conda startup .528s; total conservatively debited 30s | 30.000 | Prelaunch_metadata_synthetic_conservative_debit | complete | None | None |
| None | None | 0.135 | Source_freeze_launch | complete | 1792998222.625 | None |
| None | None | 143.160 | PCV1_continuous_activity_1792998228134903500 | stopped | 1792998228.135 | P1_fixed_pilot |
| None | None | 0.137 | Source_freeze_launch | complete | 1792998525.183 | None |
| None | None | 61.105 | PCV1_continuous_activity_1792998530701381200 | running | 1792998530.701 | P1_independent_risk_replay |

| kind | count | component_sum_seconds | mean_seconds | median_seconds | maximum_seconds |
| --- | --- | --- | --- | --- | --- |
| diagnostic_scope | 8 | 9.2986 | 1.1623 | 1.2085 | 1.4014 |
| final_LR | 36 | 39.4916 | 1.0970 | 0.7766 | 10.3051 |
| final_material | 37 | 1.2026 | 0.0325 | 0.0326 | 0.0540 |
| formal_preparation | 5 | 5.0623 | 1.0125 | 1.0344 | 1.1043 |
| formal_role | 5 | 49.6971 | 9.9394 | 9.0961 | 11.4703 |

分项计时可嵌套，component_sum不能再次加入连续活动总账。没有为提高GPU利用率改变精度、生成算法、优化门或审计范围。

## CUDA观测

| field | value |
| --- | --- |
| max_utilization | 53.000 |
| mean_utilization | 33.647 |
| path | outputs/parent-conditional-variation-20261026/run-01/engineering/GPU-sampling-1792998586368009400.parquet |
| peak_memory_MiB | 1281.000 |
| samples | 51 |
| sha256 | 1fcf815fbcb8321f12ca49bfe1302c74df19a6c2af018939e95626b5966e7f22 |

## 完整预算建议

| field | value |
| --- | --- |
| LR_maximum_seconds | 10.304 |
| already_activity_seconds | 235.840 |
| completed_LR | 36 |
| completed_diagnostics | 8 |
| components.inventory_H_statistics_report_closeout | 900.000 |
| components.remaining_LR | 5193.343 |
| components.remaining_diagnostics | 661.461 |
| components.remaining_formal_preparation | 61.844 |
| components.remaining_material | 27.224 |
| conservative_remaining_seconds | 8554.840 |
| conservative_total_seconds | 8790.679 |
| full_diagnostics | 480 |
| full_new_LR | 540 |
| new_M8_generation | 0 |
| new_head_fits | 0 |
| new_kernels | 0 |
| recommended_full_cumulative_budget_seconds | 11700.000 |
| recommended_gate_seconds | 9360.000 |
| remaining_LR | 504 |
| safety_multiplier | 1.250 |
| scope | Estimate only; full run not authorized |
| source_cache_compatible | True |

完整轮应按先导分项最大成本、剩余LR/诊断/材料及认证数量、固定收尾额和1.25安全系数估计，将已消耗活动纳入累计B，并满足预计≤0.8B。完整B仍需用户确认；旧CMB1的19.5小时额度不自动继承。已通过合同认证的先导端点可计入全轮。

## 停止记录与历史边界

| path | activity_seconds | error | old_results_preserved | stage | type | full_experiment_started |
| --- | --- | --- | --- | --- | --- | --- |
| outputs/parent-conditional-variation-20261026/run-01/stops/P1_fixed_pilot-1792998354214816400.json | 173.160 | dict() got multiple values for keyword argument 'arm' | True | P1_fixed_pilot | TypeError | None |
| outputs/parent-conditional-variation-20261026/run-01/stops/process-1792998365746754800.json | 173.188 | dict() got multiple values for keyword argument 'arm' | True | None | TypeError | False |

CMB1的科学模型、预测、评分和统计已完成，但P7在整数键格式化处停止，行政completion缺失；原停止、源码交接审计缺口（source-handoff gap）及失败成本全部保留。PCV1依据封存科学链认证输入，不伪造旧completion，不重启CMB1。

本先导没有实际H读取或目标U训练数值读取路径，也没有H业务分类结果。类别均值保持不保证分类改善；非零修正/CF变化只说明材料发生变化。完整H评价与九项新家族统计属于后续授权范围。
