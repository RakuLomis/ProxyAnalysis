# CMB1 P0/P1 工程、权限与预算先导报告

日期：2026-10-25。此报告仅覆盖已授权的P0/P1，**没有启动完整60角色实验，也没有实际H业务分数**。

## 1. 当前状态

工程先导验收状态：**通过**。

截至报告前台账累计活动为927.528秒（15.459分钟）；独立先导上限3600秒，包含启动、核验、计算和收尾。完整轮预算尚待用户根据实测确认。报告与最终收尾仍按后续台账记账。

## 2. 实验设计及固定配置

固定四TCP部署、六业务、30全局内容、480不同访问；正式范围仍为5折×4部署×3遮蔽的60角色。本先导只固定f0/G0四目标角色，不以分数选角色。

CC1生成器、M=8、seed20261019、K=8残差池、12维codec及167维汇聚冻结。仅新增目标C内严格LOCO误差回归，比较CONST、LIN、固定LOCAL4与FOURIER8，P/G各四种及两个P-GroupTarget，共十条管线。新修正替换原PTP共同平移，不重复叠加。

正式材料将父访问修正按业务平均为常量平移，类内中心化行向量及父内八视图差保持。逐父修正只用于明确标注的离线诊断，不冒称正式材料干预。

| 项目 | 固定值 |
| --- | --- |
| q3 | log1p(F)、log1p(sum unique bytes)、zero-down fraction；无标签/域名/协议/ID数值输入 |
| 输入尺度 | 当前训练C总体SD；<1e-10置1；与CC1子核自己的context尺度分开 |
| LOCAL4 | 固定seed20261025；最多4中心；单次kmeans++；100步；tol1e-10 |
| FOURIER8 | 固定seed20261025、8个sin/cos频率对；只学输出系数 |
| 回归 | 多输出加权平方风险＋统一设计EDF确定的Ridge；截距不惩罚 |
| 最终LR | sum(w CE)+.0005(1+t)\|\|W\|\|²；继承原t，bias不正则 |
| 训练质量 | C64行各1/96；源U768行各1/2304；每类1/6，总1 |
| 原NR2 | 1024 LBFGS＋最多32 Newton；max_iter4000/max_eval20000 |
| 分类数值门 | 原梯度∞<=1e-5；原目标/梯度重放<1e-10 |
| 设备 | Pytorch312，CUDA float64；文件/元数据/报告可CPU |

## 3. 作用域与封存顺序

每先导角色完成正式16内容LOCO误差包、内容外fold-0及最小C类别业务外诊断。外诊断训练12内容，其误差再由11内容完整核LOCO产生，供体中心进一步排除自身；不能将旧full-C误差表按行切分替代。各LOCO原167输出统一进入父scope尺度。

外验证内容在全部部署拟合中排除。源/目标输入路径与修正预测封存后，才读取held C-post评分。G使用独立组侧数据，只比较内容均值，不恢复逐访问桥。

**业务外真类margin登记NA**：被留出业务在合法拟合中没有训练支持。内容外probe只在训练成员、尺度、t及原风险兼容后复用MGD1，不借full-C探针或实际H补齐。该限制不改变正式六分类。

## 4. 工程/权限/数值验收明细

| field | value |
| --- | --- |
| passed | True |
| engineering_passed | True |
| permissions_passed | True |
| numeric_passed | True |
| roles | 4 |
| final_LR | 40 |
| bias_heads | 120 |
| diagnostic_scopes | 8 |
| new_complete_kernels | 328 |
| new_logical_center_Ridge | 4455 |
| max_LR_original_gradient | 0.00001 |
| max_head_original_gradient | 0.00000 |
| peak_allocated_bytes | 105244672 |
| peak_reserved_bytes | 127926272 |
| H_reads | 0 |
| H_pre_reads | 0 |
| target_U_training_numeric_reads | 0 |
| business_margin | NA |
| generator_unchanged | True |
| old_results_preserved | True |
| full_experiment_started | False |
| full_authorization_required | True |
| forecast.already_activity_seconds | 986.52935 |
| forecast.components.remaining_kernel_11 | 12064.88867 |
| forecast.components.remaining_kernel_12 | 506.93258 |
| forecast.components.remaining_kernel_15 | 2440.92854 |
| forecast.components.remaining_generation | 19652.35991 |
| forecast.components.remaining_final_LR | 5460.46133 |
| forecast.components.remaining_bias_heads | 462.37963 |
| forecast.components.remaining_diagnostic_scoring | 2091.55510 |
| forecast.components.future_inventory_H_statistics_report_closeout_allowance | 1200.00000 |
| forecast.generated_parents_completed | 2304 |
| forecast.full_generated_parents_assuming_new_CMB1_keys | 115200 |
| forecast.planned_cached_summary_rows | 675840 |
| forecast.actual_forecast_summary_rows | 921600 |
| forecast.conservative_total_seconds | 55835.91116 |
| forecast.remaining_conservative_seconds | 54849.38145 |
| forecast.remaining_component_seconds | 43879.50575 |
| forecast.safety_multiplier | 1.25000 |
| forecast.recommended_full_cumulative_budget_seconds | 70200 |
| forecast.recommended_gate_seconds | 56160.00000 |
| forecast.scope | Estimate only; full run not authorized |
| forecast.original_generator_unchanged | True |
| forecast.cache_note | Raw source full M8 and old exact kernels reused; diagnostic new keys are not old draws |

## 5. 详细活动计时

| stage | status | seconds | access_log |
| --- | --- | --- | --- |
| process_startup | complete | 10.996 | NA |
| P0_registration | complete | 60.519 | NA |
| runtime_monitor_closeout | complete | 0.019 | NA |
| process_startup | complete | 5.232 | NA |
| P1_synthetic | stopped | 0.621 | outputs/conditional-mean-bias-20261025/run-01/access-logs/P1_synthetic-1792913026319438200.json |
| runtime_monitor_closeout | complete | 0.014 | NA |
| process_startup | complete | 5.162 | NA |
| P1_synthetic_revision_ce8423041b64 | complete | 0.941 | outputs/conditional-mean-bias-20261025/run-01/access-logs/P1_synthetic_revision_ce8423041b64-1792913096007882900.json |
| P1_synthetic | complete | 0.291 | outputs/conditional-mean-bias-20261025/run-01/access-logs/P1_synthetic-1792913096319138700.json |
| P1_material_replay | stopped | 1.196 | outputs/conditional-mean-bias-20261025/run-01/access-logs/P1_material_replay-1792913097536396400.json |
| runtime_monitor_closeout | complete | 0.013 | NA |
| process_startup | complete | 5.019 | NA |
| P1_synthetic_revision_67a2ce7aee76 | complete | 0.834 | outputs/conditional-mean-bias-20261025/run-01/access-logs/P1_synthetic_revision_67a2ce7aee76-1792913127564004300.json |
| P1_material_replay | complete | 4.643 | outputs/conditional-mean-bias-20261025/run-01/access-logs/P1_material_replay-1792913132227212200.json |
| P1_fixed_pilot | stopped | 0.653 | outputs/conditional-mean-bias-20261025/run-01/access-logs/P1_fixed_pilot-1792913132901873300.json |
| runtime_monitor_closeout | complete | 0.014 | NA |
| process_startup | complete | 5.169 | NA |
| P1_synthetic_revision_19bc6e79d95f | stopped | 0.876 | outputs/conditional-mean-bias-20261025/run-01/access-logs/P1_synthetic_revision_19bc6e79d95f-1792913210070159300.json |
| runtime_monitor_closeout | complete | 0.070 | NA |
| process_startup | complete | 5.135 | NA |
| P1_synthetic_revision_8d21e69c4c09 | complete | 0.867 | outputs/conditional-mean-bias-20261025/run-01/access-logs/P1_synthetic_revision_8d21e69c4c09-1792913405140683400.json |
| P1_fixed_pilot | stopped | 64.464 | outputs/conditional-mean-bias-20261025/run-01/access-logs/P1_fixed_pilot-1792913469624637000.json |
| runtime_monitor_closeout | complete | 0.045 | NA |
| process_startup | complete | 5.350 | NA |
| P1_synthetic_revision_5e305087445f | complete | 0.877 | outputs/conditional-mean-bias-20261025/run-01/access-logs/P1_synthetic_revision_5e305087445f-1792913566343349300.json |
| P1_compatibility_revision_5e305087445f | complete | 7.348 | outputs/conditional-mean-bias-20261025/run-01/access-logs/P1_compatibility_revision_5e305087445f-1792913573717163800.json |
| P1_fixed_pilot | complete | 741.158 | outputs/conditional-mean-bias-20261025/run-01/access-logs/P1_fixed_pilot-1792914314876169900.json |

### 原子操作计时

| kind | relation | count | component_sum_seconds | mean_seconds | median_seconds | maximum_seconds |
| --- | --- | --- | --- | --- | --- | --- |
| bias_head | G | 48 | 1.1254 | 0.0234 | 0.0178 | 0.0862 |
| bias_head | P | 48 | 1.1080 | 0.0231 | 0.0167 | 0.0876 |
| diagnostic_scope | NA | 8 | 489.9430 | 61.2429 | 61.3185 | 62.1186 |
| diagnostic_score | NA | 8 | 28.9396 | 3.6174 | 3.6515 | 4.4313 |
| error_pack | NA | 14 | 570.1973 | 40.7284 | 39.9127 | 64.3331 |
| external_query_generation | G | 16 | 68.9161 | 4.3073 | 4.1072 | 7.0633 |
| external_query_generation | P | 16 | 68.6573 | 4.2911 | 4.1650 | 7.1024 |
| final_LR | NA | 40 | 50.4221 | 1.2606 | 0.9514 | 9.7508 |
| final_material | NA | 40 | 3.9828 | 0.0996 | 0.0962 | 0.1498 |
| formal_role_preparation | NA | 6 | 254.9194 | 42.4866 | 62.7650 | 64.4411 |
| raw_material_replay | NA | 5 | 5.7501 | 1.1500 | 1.1320 | 1.2315 |

分项时间用于定位核、生成/汇聚、读写/哈希与LR成本。嵌套计时可能覆盖父操作，其component_sum不可与活动台账重复相加；累计活动以单一墙钟台账为准。

## 6. CUDA观测

| field | value |
| --- | --- |
| max_utilization | 61.000 |
| mean_utilization | 29.424 |
| path | outputs/conditional-mean-bias-20261025/run-01/engineering/GPU-sampling-1792914314925214100.parquet |
| peak_memory_MiB | 1292.000 |
| samples | 686 |
| sha256 | fbfc8cd89ed762fd7058fcf7335e8f7a08effc0d610887e95863babb17004c22 |

GPU监测覆盖其记录的运行阶段，包含I/O、哈希、评分与报告时可能空闲的采样。没有以显存占满替代吞吐，也没有为提高利用率降精度、放宽数值门或更换生成算法。

## 7. 实际完成的合法C诊断作用域

| role_id | scope_id | scope_kind | target | heads | error_rows | margin_rows | finite_cf_rows | true_class_margin_available | seconds |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| main/f0/shadowsocks/G0/outer | main/f0/shadowsocks/G0/outer/business-0 | business | shadowsocks | 10 | 45 | 45 | 45 | False | 2.780 |
| main/f0/shadowsocks/G0/outer | main/f0/shadowsocks/G0/outer/content-0 | content | shadowsocks | 10 | 180 | 900 | 180 | True | 4.267 |
| main/f0/trojan/G0/outer | main/f0/trojan/G0/outer/business-0 | business | trojan | 10 | 45 | 45 | 45 | False | 2.970 |
| main/f0/trojan/G0/outer | main/f0/trojan/G0/outer/content-0 | content | trojan | 10 | 180 | 900 | 180 | True | 4.234 |
| main/f0/vless/G0/outer | main/f0/vless/G0/outer/business-0 | business | vless | 10 | 45 | 45 | 45 | False | 2.755 |
| main/f0/vless/G0/outer | main/f0/vless/G0/outer/content-0 | content | vless | 10 | 180 | 900 | 180 | True | 4.324 |
| main/f0/vmess/G0/outer | main/f0/vmess/G0/outer/business-0 | business | vmess | 10 | 45 | 45 | 45 | False | 2.834 |
| main/f0/vmess/G0/outer | main/f0/vmess/G0/outer/content-0 | content | vmess | 10 | 180 | 900 | 180 | True | 4.382 |

### 描述性均值误差

以下只是固定先导内、合法C的内容外/业务外误差，不是H、实际目标U恢复或完整分类收益；原单位与各scope标准坐标分别保留，角色化组数不增加独立内容。

| scope_kind | arm | path | mode | raw_all_RMSE | raw_all_signed_mean | standard_all_RMSE | standard_all_signed_mean | raw_H96_RMSE | raw_H96_signed_mean | standard_H96_RMSE | standard_H96_signed_mean | raw_T11_RMSE | raw_T11_signed_mean | standard_T11_RMSE | standard_T11_signed_mean | raw_Q60_RMSE | raw_Q60_signed_mean | standard_Q60_RMSE | standard_Q60_signed_mean | roleized_group_records |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| business | P-RAW | S | uncorrected | 0.33901 | 0.00738 | 3.22746 | 0.59720 | 0.07297 | -0.00000 | 3.81664 | 1.06144 | 0.23962 | 0.06800 | 0.47578 | 0.15272 | 0.54417 | 0.00808 | 2.35783 | -0.06409 | 4 |
| business | P-RAW | T | uncorrected | 0.31025 | 0.00239 | 3.23630 | 0.59204 | 0.07010 | -0.00000 | 3.85127 | 1.06718 | 0.15121 | 0.04540 | 0.34678 | 0.12504 | 0.50514 | -0.00166 | 2.31647 | -0.08256 | 4 |
| business | G-RAW | S | uncorrected | 0.35754 | -0.01120 | 5.51573 | 0.72704 | 0.07901 | -0.00000 | 6.92318 | 1.48026 | 0.40905 | 0.17525 | 0.76615 | 0.29820 | 0.55861 | -0.06331 | 2.66982 | -0.39949 | 4 |
| business | G-RAW | T | uncorrected | 0.34459 | -0.01368 | 5.47344 | 0.70306 | 0.07903 | -0.00000 | 6.87584 | 1.44433 | 0.37240 | 0.15524 | 0.69573 | 0.26022 | 0.54143 | -0.06654 | 2.61483 | -0.40177 | 4 |
| business | P-CONST | S | parent-conditional-diagnostic | 0.12831 | 0.00729 | 0.89253 | 0.05195 | 0.01802 | -0.00000 | 1.08663 | 0.05724 | 0.16701 | 0.04312 | 0.33340 | 0.08197 | 0.19940 | 0.01237 | 0.53648 | 0.03799 | 4 |
| business | P-CONST | S | group-constant-translation | 0.12831 | 0.00729 | 0.89253 | 0.05195 | 0.01802 | -0.00000 | 1.08663 | 0.05724 | 0.16701 | 0.04312 | 0.33340 | 0.08197 | 0.19940 | 0.01237 | 0.53648 | 0.03799 | 4 |
| business | P-CONST | T | parent-conditional-diagnostic | 0.08368 | 0.00230 | 0.76360 | 0.04679 | 0.01405 | -0.00000 | 0.96248 | 0.06298 | 0.07702 | 0.02052 | 0.18906 | 0.05428 | 0.13404 | 0.00263 | 0.36496 | 0.01952 | 4 |
| business | P-CONST | T | group-constant-translation | 0.08368 | 0.00230 | 0.76360 | 0.04679 | 0.01405 | -0.00000 | 0.96248 | 0.06298 | 0.07702 | 0.02052 | 0.18906 | 0.05428 | 0.13404 | 0.00263 | 0.36496 | 0.01952 | 4 |
| business | P-LIN | S | parent-conditional-diagnostic | 0.13131 | 0.00331 | 0.90873 | 0.05765 | 0.01952 | -0.00000 | 1.11401 | 0.08211 | 0.17680 | 0.02699 | 0.35020 | 0.05007 | 0.20298 | 0.00427 | 0.51852 | 0.01991 | 4 |
| business | P-LIN | S | group-constant-translation | 0.13131 | 0.00331 | 0.90873 | 0.05765 | 0.01952 | -0.00000 | 1.11401 | 0.08211 | 0.17680 | 0.02699 | 0.35020 | 0.05007 | 0.20298 | 0.00427 | 0.51852 | 0.01991 | 4 |
| business | P-LIN | T | parent-conditional-diagnostic | 0.08496 | 0.00256 | 0.77844 | 0.04496 | 0.01426 | -0.00000 | 0.98022 | 0.05657 | 0.06689 | 0.02419 | 0.17628 | 0.06151 | 0.13733 | 0.00270 | 0.37626 | 0.02336 | 4 |
| business | P-LIN | T | group-constant-translation | 0.08496 | 0.00256 | 0.77844 | 0.04496 | 0.01426 | -0.00000 | 0.98022 | 0.05657 | 0.06689 | 0.02419 | 0.17628 | 0.06151 | 0.13733 | 0.00270 | 0.37626 | 0.02336 | 4 |
| business | P-LOCAL4 | S | parent-conditional-diagnostic | 0.13118 | 0.00342 | 0.90722 | 0.05750 | 0.01948 | -0.00000 | 1.11192 | 0.08141 | 0.17638 | 0.02744 | 0.34947 | 0.05095 | 0.20282 | 0.00448 | 0.51844 | 0.02045 | 4 |
| business | P-LOCAL4 | S | group-constant-translation | 0.13118 | 0.00342 | 0.90722 | 0.05750 | 0.01948 | -0.00000 | 1.11192 | 0.08141 | 0.17638 | 0.02744 | 0.34947 | 0.05095 | 0.20282 | 0.00448 | 0.51844 | 0.02045 | 4 |
| business | P-LOCAL4 | T | parent-conditional-diagnostic | 0.08494 | 0.00258 | 0.77834 | 0.04487 | 0.01426 | -0.00000 | 0.98013 | 0.05625 | 0.06693 | 0.02409 | 0.17633 | 0.06135 | 0.13729 | 0.00276 | 0.37609 | 0.02364 | 4 |
| business | P-LOCAL4 | T | group-constant-translation | 0.08494 | 0.00258 | 0.77834 | 0.04487 | 0.01426 | -0.00000 | 0.98013 | 0.05625 | 0.06693 | 0.02409 | 0.17633 | 0.06135 | 0.13729 | 0.00276 | 0.37609 | 0.02364 | 4 |
| business | P-FOURIER8 | S | parent-conditional-diagnostic | 0.13087 | 0.00354 | 0.90698 | 0.05742 | 0.01945 | -0.00000 | 1.11236 | 0.08145 | 0.17506 | 0.02872 | 0.34734 | 0.05341 | 0.20251 | 0.00458 | 0.51643 | 0.01972 | 4 |
| business | P-FOURIER8 | S | group-constant-translation | 0.13087 | 0.00354 | 0.90698 | 0.05742 | 0.01945 | -0.00000 | 1.11236 | 0.08145 | 0.17506 | 0.02872 | 0.34734 | 0.05341 | 0.20251 | 0.00458 | 0.51643 | 0.01972 | 4 |
| business | P-FOURIER8 | T | parent-conditional-diagnostic | 0.08512 | 0.00234 | 0.77901 | 0.04454 | 0.01429 | -0.00000 | 0.98120 | 0.05673 | 0.06722 | 0.02322 | 0.17671 | 0.05960 | 0.13754 | 0.00226 | 0.37559 | 0.02228 | 4 |
| business | P-FOURIER8 | T | group-constant-translation | 0.08512 | 0.00234 | 0.77901 | 0.04454 | 0.01429 | -0.00000 | 0.98120 | 0.05673 | 0.06722 | 0.02322 | 0.17671 | 0.05960 | 0.13754 | 0.00226 | 0.37559 | 0.02228 | 4 |
| business | G-CONST | S | parent-conditional-diagnostic | 0.12447 | -0.03428 | 0.67750 | -0.13069 | 0.02142 | -0.00000 | 0.76102 | -0.02874 | 0.12962 | -0.02525 | 0.29505 | -0.09598 | 0.19767 | -0.09079 | 0.57373 | -0.30017 | 4 |
| business | G-CONST | S | group-constant-translation | 0.12447 | -0.03428 | 0.67750 | -0.13069 | 0.02142 | -0.00000 | 0.76102 | -0.02874 | 0.12962 | -0.02525 | 0.29505 | -0.09598 | 0.19767 | -0.09079 | 0.57373 | -0.30017 | 4 |
| business | G-CONST | T | parent-conditional-diagnostic | 0.11213 | -0.03676 | 0.60348 | -0.15466 | 0.02037 | -0.00000 | 0.67818 | -0.06467 | 0.10294 | -0.04526 | 0.24837 | -0.13395 | 0.17969 | -0.09403 | 0.51028 | -0.30245 | 4 |
| business | G-CONST | T | group-constant-translation | 0.11213 | -0.03676 | 0.60348 | -0.15466 | 0.02037 | -0.00000 | 0.67818 | -0.06467 | 0.10294 | -0.04526 | 0.24837 | -0.13395 | 0.17969 | -0.09403 | 0.51028 | -0.30245 | 4 |
| business | G-LIN | S | parent-conditional-diagnostic | 0.13519 | -0.03464 | 0.62422 | -0.13939 | 0.02241 | -0.00000 | 0.68408 | -0.04714 | 0.14448 | -0.02104 | 0.31432 | -0.09062 | 0.21447 | -0.09256 | 0.56174 | -0.29594 | 4 |
| business | G-LIN | S | group-constant-translation | 0.13519 | -0.03464 | 0.62422 | -0.13939 | 0.02241 | -0.00000 | 0.68408 | -0.04714 | 0.14448 | -0.02104 | 0.31432 | -0.09062 | 0.21447 | -0.09256 | 0.56174 | -0.29594 | 4 |
| business | G-LIN | T | parent-conditional-diagnostic | 0.11666 | -0.03862 | 0.59482 | -0.16241 | 0.02063 | -0.00000 | 0.66163 | -0.07261 | 0.10524 | -0.05104 | 0.25417 | -0.14620 | 0.18734 | -0.09814 | 0.51454 | -0.30907 | 4 |
| business | G-LIN | T | group-constant-translation | 0.11666 | -0.03862 | 0.59482 | -0.16241 | 0.02063 | -0.00000 | 0.66163 | -0.07261 | 0.10524 | -0.05104 | 0.25417 | -0.14620 | 0.18734 | -0.09814 | 0.51454 | -0.30907 | 4 |
| business | G-LOCAL4 | S | parent-conditional-diagnostic | 0.13503 | -0.03456 | 0.62370 | -0.13922 | 0.02240 | -0.00000 | 0.68342 | -0.04717 | 0.14425 | -0.02089 | 0.31404 | -0.09038 | 0.21421 | -0.09237 | 0.56140 | -0.29546 | 4 |
| business | G-LOCAL4 | S | group-constant-translation | 0.13503 | -0.03456 | 0.62370 | -0.13922 | 0.02240 | -0.00000 | 0.68342 | -0.04717 | 0.14425 | -0.02089 | 0.31404 | -0.09038 | 0.21421 | -0.09237 | 0.56140 | -0.29546 | 4 |
| business | G-LOCAL4 | T | parent-conditional-diagnostic | 0.11658 | -0.03859 | 0.59506 | -0.16254 | 0.02063 | -0.00000 | 0.66207 | -0.07298 | 0.10525 | -0.05106 | 0.25419 | -0.14626 | 0.18720 | -0.09805 | 0.51428 | -0.30882 | 4 |
| business | G-LOCAL4 | T | group-constant-translation | 0.11658 | -0.03859 | 0.59506 | -0.16254 | 0.02063 | -0.00000 | 0.66207 | -0.07298 | 0.10525 | -0.05106 | 0.25419 | -0.14626 | 0.18720 | -0.09805 | 0.51428 | -0.30882 | 4 |
| business | G-FOURIER8 | S | parent-conditional-diagnostic | 0.13453 | -0.03490 | 0.62323 | -0.13828 | 0.02239 | -0.00000 | 0.68154 | -0.04345 | 0.14162 | -0.02197 | 0.31027 | -0.09230 | 0.21367 | -0.09311 | 0.56372 | -0.29845 | 4 |
| business | G-FOURIER8 | S | group-constant-translation | 0.13453 | -0.03490 | 0.62323 | -0.13828 | 0.02239 | -0.00000 | 0.68154 | -0.04345 | 0.14162 | -0.02197 | 0.31027 | -0.09230 | 0.21367 | -0.09311 | 0.56372 | -0.29845 | 4 |
| business | G-FOURIER8 | T | parent-conditional-diagnostic | 0.11693 | -0.03882 | 0.59571 | -0.16312 | 0.02068 | -0.00000 | 0.66263 | -0.07296 | 0.10551 | -0.05161 | 0.25468 | -0.14733 | 0.18776 | -0.09860 | 0.51550 | -0.31027 | 4 |
| business | G-FOURIER8 | T | group-constant-translation | 0.11693 | -0.03882 | 0.59571 | -0.16312 | 0.02068 | -0.00000 | 0.66263 | -0.07296 | 0.10551 | -0.05161 | 0.25468 | -0.14733 | 0.18776 | -0.09860 | 0.51550 | -0.31027 | 4 |
| business | P-LOCAL4-GroupTarget | S | parent-conditional-diagnostic | 0.12509 | 0.00692 | 0.90341 | 0.06865 | 0.01782 | -0.00000 | 1.11112 | 0.08805 | 0.15666 | 0.04535 | 0.31747 | 0.08854 | 0.19526 | 0.01095 | 0.50971 | 0.03397 | 4 |
| business | P-LOCAL4-GroupTarget | S | group-constant-translation | 0.12509 | 0.00692 | 0.90341 | 0.06865 | 0.01782 | -0.00000 | 1.11112 | 0.08805 | 0.15666 | 0.04535 | 0.31747 | 0.08854 | 0.19526 | 0.01095 | 0.50971 | 0.03397 | 4 |
| business | P-LOCAL4-GroupTarget | T | parent-conditional-diagnostic | 0.08705 | 0.00329 | 0.77922 | 0.04801 | 0.01444 | -0.00000 | 0.98064 | 0.05789 | 0.07991 | 0.02596 | 0.19520 | 0.06401 | 0.13942 | 0.00441 | 0.37724 | 0.02928 | 4 |
| business | P-LOCAL4-GroupTarget | T | group-constant-translation | 0.08705 | 0.00329 | 0.77922 | 0.04801 | 0.01444 | -0.00000 | 0.98064 | 0.05789 | 0.07991 | 0.02596 | 0.19520 | 0.06401 | 0.13942 | 0.00441 | 0.37724 | 0.02928 | 4 |
| business | P-FOURIER8-GroupTarget | S | parent-conditional-diagnostic | 0.12548 | 0.00690 | 0.90384 | 0.06836 | 0.01786 | -0.00000 | 1.11208 | 0.08791 | 0.15774 | 0.04556 | 0.31917 | 0.08892 | 0.19576 | 0.01086 | 0.50846 | 0.03332 | 4 |
| business | P-FOURIER8-GroupTarget | S | group-constant-translation | 0.12548 | 0.00690 | 0.90384 | 0.06836 | 0.01786 | -0.00000 | 1.11208 | 0.08791 | 0.15774 | 0.04556 | 0.31917 | 0.08892 | 0.19576 | 0.01086 | 0.50846 | 0.03332 | 4 |
| business | P-FOURIER8-GroupTarget | T | parent-conditional-diagnostic | 0.08717 | 0.00305 | 0.78036 | 0.04782 | 0.01443 | -0.00000 | 0.98225 | 0.05867 | 0.07927 | 0.02507 | 0.19435 | 0.06255 | 0.13971 | 0.00389 | 0.37733 | 0.02775 | 4 |
| business | P-FOURIER8-GroupTarget | T | group-constant-translation | 0.08717 | 0.00305 | 0.78036 | 0.04782 | 0.01443 | -0.00000 | 0.98225 | 0.05867 | 0.07927 | 0.02507 | 0.19435 | 0.06255 | 0.13971 | 0.00389 | 0.37733 | 0.02775 | 4 |
| business | R | R | reference | 0.09093 | 0.01217 | 0.36364 | 0.04882 | 0.01175 | -0.00000 | 0.36647 | 0.02164 | 0.15552 | 0.06225 | 0.36447 | 0.15268 | 0.13305 | 0.02245 | 0.35078 | 0.07327 | 4 |
| content | P-RAW | S | uncorrected | 0.35158 | 0.01283 | 3.45934 | 0.65930 | 0.08150 | -0.00000 | 4.23031 | 1.11314 | 0.24267 | 0.06306 | 0.47818 | 0.14184 | 0.56364 | 0.02414 | 2.09843 | 0.02802 | 16 |
| content | P-RAW | T | uncorrected | 0.33276 | 0.01035 | 3.48508 | 0.65633 | 0.07795 | 0.00000 | 4.27385 | 1.11600 | 0.15973 | 0.04745 | 0.33286 | 0.12581 | 0.54149 | 0.02010 | 2.11390 | 0.01813 | 16 |
| content | G-RAW | S | uncorrected | 0.38573 | 0.03156 | 7.05555 | 1.11853 | 0.08744 | -0.00000 | 9.09233 | 1.89984 | 0.43743 | 0.23609 | 0.82767 | 0.47405 | 0.60318 | 0.04455 | 2.36457 | -0.01341 | 16 |
| content | G-RAW | T | uncorrected | 0.37801 | 0.02917 | 7.12600 | 1.11576 | 0.08709 | 0.00000 | 9.19338 | 1.89732 | 0.41243 | 0.21427 | 0.77256 | 0.43513 | 0.59329 | 0.04191 | 2.32066 | -0.00994 | 16 |
| content | P-CONST | S | parent-conditional-diagnostic | 0.12806 | 0.01117 | 0.89864 | 0.01072 | 0.02196 | -0.00000 | 1.07429 | -0.03009 | 0.16374 | 0.03176 | 0.33446 | 0.05089 | 0.19705 | 0.02527 | 0.56847 | 0.06866 | 16 |
| content | P-CONST | S | group-constant-translation | 0.12806 | 0.01117 | 0.89864 | 0.01072 | 0.02196 | -0.00000 | 1.07429 | -0.03009 | 0.16374 | 0.03176 | 0.33446 | 0.05089 | 0.19705 | 0.02527 | 0.56847 | 0.06866 | 16 |
| content | P-CONST | T | parent-conditional-diagnostic | 0.08063 | 0.00869 | 0.79630 | 0.00775 | 0.01599 | 0.00000 | 0.99241 | -0.02723 | 0.07367 | 0.01615 | 0.15612 | 0.03486 | 0.12843 | 0.02123 | 0.39293 | 0.05876 | 16 |
| content | P-CONST | T | group-constant-translation | 0.08063 | 0.00869 | 0.79630 | 0.00775 | 0.01599 | 0.00000 | 0.99241 | -0.02723 | 0.07367 | 0.01615 | 0.15612 | 0.03486 | 0.12843 | 0.02123 | 0.39293 | 0.05876 | 16 |
| content | P-LIN | S | parent-conditional-diagnostic | 0.12318 | 0.00763 | 0.70037 | 0.02416 | 0.02095 | -0.00000 | 0.81198 | 0.00694 | 0.17430 | 0.01726 | 0.35356 | 0.02389 | 0.18623 | 0.01807 | 0.51228 | 0.05176 | 16 |
| content | P-LIN | S | group-constant-translation | 0.12318 | 0.00763 | 0.70037 | 0.02416 | 0.02095 | -0.00000 | 0.81198 | 0.00694 | 0.17430 | 0.01726 | 0.35356 | 0.02389 | 0.18623 | 0.01807 | 0.51228 | 0.05176 | 16 |
| content | P-LIN | T | parent-conditional-diagnostic | 0.06789 | 0.00670 | 0.61587 | -0.00108 | 0.01428 | -0.00000 | 0.76548 | -0.03472 | 0.06066 | 0.01137 | 0.13154 | 0.02529 | 0.10816 | 0.01657 | 0.32530 | 0.04791 | 16 |
| content | P-LIN | T | group-constant-translation | 0.06789 | 0.00670 | 0.61587 | -0.00108 | 0.01428 | 0.00000 | 0.76548 | -0.03472 | 0.06066 | 0.01137 | 0.13154 | 0.02529 | 0.10816 | 0.01657 | 0.32530 | 0.04791 | 16 |
| content | P-LOCAL4 | S | parent-conditional-diagnostic | 0.12320 | 0.00769 | 0.70020 | 0.02401 | 0.02096 | -0.00000 | 0.81157 | 0.00640 | 0.17406 | 0.01752 | 0.35316 | 0.02440 | 0.18630 | 0.01819 | 0.51266 | 0.05213 | 16 |
| content | P-LOCAL4 | S | group-constant-translation | 0.12320 | 0.00769 | 0.70020 | 0.02401 | 0.02096 | -0.00000 | 0.81157 | 0.00640 | 0.17406 | 0.01752 | 0.35316 | 0.02440 | 0.18630 | 0.01819 | 0.51266 | 0.05213 | 16 |
| content | P-LOCAL4 | T | parent-conditional-diagnostic | 0.06795 | 0.00674 | 0.61660 | -0.00106 | 0.01429 | -0.00000 | 0.76637 | -0.03487 | 0.06066 | 0.01147 | 0.13157 | 0.02549 | 0.10825 | 0.01667 | 0.32560 | 0.04819 | 16 |
| content | P-LOCAL4 | T | group-constant-translation | 0.06795 | 0.00674 | 0.61660 | -0.00106 | 0.01429 | 0.00000 | 0.76637 | -0.03487 | 0.06066 | 0.01147 | 0.13157 | 0.02549 | 0.10825 | 0.01667 | 0.32560 | 0.04819 | 16 |
| content | P-FOURIER8 | S | parent-conditional-diagnostic | 0.12276 | 0.00789 | 0.70118 | 0.02308 | 0.02099 | -0.00000 | 0.81279 | 0.00441 | 0.17225 | 0.01877 | 0.34987 | 0.02653 | 0.18585 | 0.01852 | 0.51314 | 0.05233 | 16 |
| content | P-FOURIER8 | S | group-constant-translation | 0.12276 | 0.00789 | 0.70118 | 0.02308 | 0.02099 | -0.00000 | 0.81279 | 0.00441 | 0.17225 | 0.01877 | 0.34987 | 0.02653 | 0.18585 | 0.01852 | 0.51314 | 0.05233 | 16 |
| content | P-FOURIER8 | T | parent-conditional-diagnostic | 0.06781 | 0.00699 | 0.61522 | -0.00071 | 0.01422 | 0.00000 | 0.76463 | -0.03545 | 0.06097 | 0.01224 | 0.13167 | 0.02701 | 0.10797 | 0.01722 | 0.32328 | 0.04980 | 16 |
| content | P-FOURIER8 | T | group-constant-translation | 0.06781 | 0.00699 | 0.61522 | -0.00071 | 0.01422 | -0.00000 | 0.76463 | -0.03545 | 0.06097 | 0.01224 | 0.13167 | 0.02701 | 0.10797 | 0.01722 | 0.32328 | 0.04980 | 16 |
| content | G-CONST | S | parent-conditional-diagnostic | 0.12129 | 0.00596 | 0.86141 | 0.00910 | 0.02008 | -0.00000 | 1.03727 | -0.00453 | 0.15073 | 0.02662 | 0.32525 | 0.05487 | 0.18923 | 0.01172 | 0.52075 | 0.02252 | 16 |
| content | G-CONST | S | group-constant-translation | 0.12129 | 0.00596 | 0.86141 | 0.00910 | 0.02008 | -0.00000 | 1.03727 | -0.00453 | 0.15073 | 0.02662 | 0.32525 | 0.05487 | 0.18923 | 0.01172 | 0.52075 | 0.02252 | 16 |
| content | G-CONST | T | parent-conditional-diagnostic | 0.12072 | 0.00358 | 0.96661 | 0.00633 | 0.01885 | 0.00000 | 1.19041 | -0.00705 | 0.13889 | 0.00480 | 0.28397 | 0.01595 | 0.18988 | 0.00907 | 0.50371 | 0.02599 | 16 |
| content | G-CONST | T | group-constant-translation | 0.12072 | 0.00358 | 0.96661 | 0.00633 | 0.01885 | 0.00000 | 1.19041 | -0.00705 | 0.13889 | 0.00480 | 0.28397 | 0.01595 | 0.18988 | 0.00907 | 0.50371 | 0.02599 | 16 |
| content | G-LIN | S | parent-conditional-diagnostic | 0.11422 | 0.00686 | 0.57299 | 0.01876 | 0.01951 | -0.00000 | 0.64703 | 0.00316 | 0.16486 | 0.03258 | 0.34918 | 0.06132 | 0.17312 | 0.01311 | 0.44560 | 0.03593 | 16 |
| content | G-LIN | S | group-constant-translation | 0.11422 | 0.00686 | 0.57299 | 0.01876 | 0.01951 | -0.00000 | 0.64703 | 0.00316 | 0.16486 | 0.03258 | 0.34918 | 0.06132 | 0.17312 | 0.01311 | 0.44560 | 0.03593 | 16 |
| content | G-LIN | T | parent-conditional-diagnostic | 0.10868 | 0.00181 | 0.70481 | 0.00603 | 0.01742 | 0.00000 | 0.83138 | -0.00357 | 0.13217 | -0.00670 | 0.27890 | -0.00859 | 0.17012 | 0.00627 | 0.46115 | 0.02406 | 16 |
| content | G-LIN | T | group-constant-translation | 0.10868 | 0.00181 | 0.70481 | 0.00603 | 0.01742 | 0.00000 | 0.83138 | -0.00357 | 0.13217 | -0.00670 | 0.27890 | -0.00859 | 0.17012 | 0.00627 | 0.46115 | 0.02406 | 16 |
| content | G-LOCAL4 | S | parent-conditional-diagnostic | 0.11428 | 0.00687 | 0.57355 | 0.01847 | 0.01952 | -0.00000 | 0.64761 | 0.00254 | 0.16475 | 0.03255 | 0.34894 | 0.06133 | 0.17325 | 0.01315 | 0.44604 | 0.03610 | 16 |
| content | G-LOCAL4 | S | group-constant-translation | 0.11428 | 0.00687 | 0.57355 | 0.01847 | 0.01952 | -0.00000 | 0.64761 | 0.00254 | 0.16475 | 0.03255 | 0.34894 | 0.06133 | 0.17325 | 0.01315 | 0.44604 | 0.03610 | 16 |
| content | G-LOCAL4 | T | parent-conditional-diagnostic | 0.10873 | 0.00184 | 0.70484 | 0.00594 | 0.01742 | 0.00000 | 0.83139 | -0.00379 | 0.13211 | -0.00650 | 0.27868 | -0.00817 | 0.17022 | 0.00632 | 0.46126 | 0.02409 | 16 |
| content | G-LOCAL4 | T | group-constant-translation | 0.10873 | 0.00184 | 0.70484 | 0.00594 | 0.01742 | 0.00000 | 0.83139 | -0.00379 | 0.13211 | -0.00650 | 0.27868 | -0.00817 | 0.17022 | 0.00632 | 0.46126 | 0.02409 | 16 |
| content | G-FOURIER8 | S | parent-conditional-diagnostic | 0.11368 | 0.00618 | 0.58521 | 0.01654 | 0.01944 | -0.00000 | 0.66442 | 0.00299 | 0.16157 | 0.02995 | 0.34275 | 0.05667 | 0.17280 | 0.01170 | 0.44854 | 0.03087 | 16 |
| content | G-FOURIER8 | S | group-constant-translation | 0.11368 | 0.00618 | 0.58521 | 0.01654 | 0.01944 | -0.00000 | 0.66442 | 0.00299 | 0.16157 | 0.02995 | 0.34275 | 0.05667 | 0.17280 | 0.01170 | 0.44854 | 0.03087 | 16 |
| content | G-FOURIER8 | T | parent-conditional-diagnostic | 0.10894 | 0.00219 | 0.70860 | 0.00608 | 0.01740 | 0.00000 | 0.83630 | -0.00524 | 0.13197 | -0.00531 | 0.27790 | -0.00559 | 0.17062 | 0.00707 | 0.46295 | 0.02634 | 16 |
| content | G-FOURIER8 | T | group-constant-translation | 0.10894 | 0.00219 | 0.70860 | 0.00608 | 0.01740 | 0.00000 | 0.83630 | -0.00524 | 0.13197 | -0.00531 | 0.27790 | -0.00559 | 0.17062 | 0.00707 | 0.46295 | 0.02634 | 16 |
| content | P-LOCAL4-GroupTarget | S | parent-conditional-diagnostic | 0.12027 | 0.01196 | 0.69220 | 0.03745 | 0.02061 | -0.00000 | 0.80392 | 0.01405 | 0.16717 | 0.03839 | 0.34734 | 0.06720 | 0.18294 | 0.02626 | 0.50409 | 0.06943 | 16 |
| content | P-LOCAL4-GroupTarget | S | group-constant-translation | 0.12027 | 0.01196 | 0.69220 | 0.03745 | 0.02061 | -0.00000 | 0.80392 | 0.01405 | 0.16717 | 0.03839 | 0.34734 | 0.06720 | 0.18294 | 0.02626 | 0.50409 | 0.06943 | 16 |
| content | P-LOCAL4-GroupTarget | T | parent-conditional-diagnostic | 0.07322 | 0.00771 | 0.62006 | 0.00358 | 0.01505 | -0.00000 | 0.76697 | -0.03171 | 0.07817 | 0.01171 | 0.17465 | 0.02372 | 0.11440 | 0.01932 | 0.33451 | 0.05634 | 16 |
| content | P-LOCAL4-GroupTarget | T | group-constant-translation | 0.07322 | 0.00771 | 0.62006 | 0.00358 | 0.01505 | -0.00000 | 0.76697 | -0.03171 | 0.07817 | 0.01171 | 0.17465 | 0.02372 | 0.11440 | 0.01932 | 0.33451 | 0.05634 | 16 |
| content | P-FOURIER8-GroupTarget | S | parent-conditional-diagnostic | 0.12024 | 0.01189 | 0.69362 | 0.03571 | 0.02063 | -0.00000 | 0.80561 | 0.01159 | 0.16725 | 0.03805 | 0.34613 | 0.06587 | 0.18286 | 0.02612 | 0.50492 | 0.06879 | 16 |
| content | P-FOURIER8-GroupTarget | S | group-constant-translation | 0.12024 | 0.01189 | 0.69362 | 0.03571 | 0.02063 | -0.00000 | 0.80561 | 0.01159 | 0.16725 | 0.03805 | 0.34613 | 0.06587 | 0.18286 | 0.02612 | 0.50492 | 0.06879 | 16 |
| content | P-FOURIER8-GroupTarget | T | parent-conditional-diagnostic | 0.07254 | 0.00779 | 0.61827 | 0.00349 | 0.01497 | 0.00000 | 0.76513 | -0.03232 | 0.07701 | 0.01211 | 0.17123 | 0.02466 | 0.11339 | 0.01947 | 0.33062 | 0.05692 | 16 |
| content | P-FOURIER8-GroupTarget | T | group-constant-translation | 0.07254 | 0.00779 | 0.61827 | 0.00349 | 0.01497 | -0.00000 | 0.76513 | -0.03232 | 0.07701 | 0.01211 | 0.17123 | 0.02466 | 0.11339 | 0.01947 | 0.33062 | 0.05692 | 16 |
| content | R | R | reference | 0.09424 | 0.00134 | 0.39912 | 0.00629 | 0.01923 | -0.00000 | 0.42718 | 0.00855 | 0.13973 | 0.01229 | 0.29926 | 0.02337 | 0.14147 | 0.00146 | 0.35412 | -0.00046 | 16 |

## 8. 完整轮规模与预算建议

| 项目 | 完整计划数量 |
| --- | --- |
| 新最终LR | 600 |
| 旧参照逻辑端点 | 420 |
| 全部逻辑端点 | 1020 |
| 全部角色化预测 | 24480 |
| 修正器逻辑拟合，含CONST代数求均值 | 5400 |
| 默认新增完整核 | 13920 |
| 未去重新增中心Ridge逻辑上界 | 175200 |
| 缓存条件满足时新增M8摘要行 | 675840 |

实测推算及其缓存假设：

| field | value |
| --- | --- |
| already_activity_seconds | 986.529 |
| components.remaining_kernel_11 | 12064.889 |
| components.remaining_kernel_12 | 506.933 |
| components.remaining_kernel_15 | 2440.929 |
| components.remaining_generation | 19652.360 |
| components.remaining_final_LR | 5460.461 |
| components.remaining_bias_heads | 462.380 |
| components.remaining_diagnostic_scoring | 2091.555 |
| components.future_inventory_H_statistics_report_closeout_allowance | 1200.000 |
| generated_parents_completed | 2304 |
| full_generated_parents_assuming_new_CMB1_keys | 115200 |
| planned_cached_summary_rows | 675840 |
| actual_forecast_summary_rows | 921600 |
| conservative_total_seconds | 55835.911 |
| remaining_conservative_seconds | 54849.381 |
| remaining_component_seconds | 43879.506 |
| safety_multiplier | 1.250 |
| recommended_full_cumulative_budget_seconds | 70200 |
| recommended_gate_seconds | 56160.000 |
| scope | Estimate only; full run not authorized |
| original_generator_unchanged | True |
| cache_note | Raw source full M8 and old exact kernels reused; diagnostic new keys are not old draws |

完整实验必须在用户确认累计上限B与0.8B预计门后启动。应以15/12/11核、P/G、连接F桶和四部署实测成本分项估计，加入已消耗活动、缓存认证、连接账本、H推理、独立统计和收尾额；只给均值不是保守预算。合格40先导最终端点可以认证复用；不符合合同的端点不得混装。

## 9. 停止、未运行与限制

| path | stage | error | type | activity_seconds |
| --- | --- | --- | --- | --- |
| outputs/conditional-mean-bias-20261025/run-01/stops/P1_fixed_pilot-1792913132897545100.json | P1_fixed_pilot | File F:\Program\VSCode\MyGit\ProxyAnalysis\outputs\conditional-mean-bias-20261025\run-01\kernels\main\f0\shadowsocks\G0\outer\P\58771e7dddcc68182dfb9a80105ed10095bae0425e864caa98ddf34ed803a3ba\loco-94a487294b31df211cff3cf905f01292e532fdcf887f10bdaa27b8a29a5501da.pt.18ab3f31b64a494ca16ba4b47985e255.tmp cannot be opened. | RuntimeError | 96.147 |
| outputs/conditional-mean-bias-20261025/run-01/stops/P1_fixed_pilot-1792913469620682600.json | P1_fixed_pilot | measure() got multiple values for argument 'kind' | TypeError | 172.739 |
| outputs/conditional-mean-bias-20261025/run-01/stops/P1_material_replay-1792913097532396100.json | P1_material_replay | int() argument must be a string, a bytes-like object or a real number, not 'method' | TypeError | 84.984 |
| outputs/conditional-mean-bias-20261025/run-01/stops/P1_synthetic-1792913026314436300.json | P1_synthetic | linearIndex.numel()*sliceSize*nElemBefore == expandedValue.numel() INTERNAL ASSERT FAILED at "C:\\cb\\pytorch_1000000000000\\work\\aten\\src\\ATen\\native\\cuda\\Indexing.cu":493, please report a bug to PyTorch. number of flattened indices did not match number of elements in the value tensor: 668 vs 27889 | RuntimeError | 77.379 |
| outputs/conditional-mean-bias-20261025/run-01/stops/P1_synthetic_revision_19bc6e79d95f-1792913210066158400.json | P1_synthetic_revision_19bc6e79d95f | [Errno 2] No such file or directory: 'F:\\Program\\VSCode\\MyGit\\ProxyAnalysis\\outputs\\conditional-mean-bias-20261025\\run-01\\engineering\\synthetic\\long-path\\aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa\\bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb\\loco-cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc.pt.c9bd37dbe48547c09c966aa1425036c1.tmp' | FileNotFoundError | 102.207 |
| outputs/conditional-mean-bias-20261025/run-01/stops/process-1792913026338994600.json | None | linearIndex.numel()*sliceSize*nElemBefore == expandedValue.numel() INTERNAL ASSERT FAILED at "C:\\cb\\pytorch_1000000000000\\work\\aten\\src\\ATen\\native\\cuda\\Indexing.cu":493, please report a bug to PyTorch. number of flattened indices did not match number of elements in the value tensor: 668 vs 27889 | RuntimeError | 77.388 |
| outputs/conditional-mean-bias-20261025/run-01/stops/process-1792913097555996800.json | None | int() argument must be a string, a bytes-like object or a real number, not 'method' | TypeError | 84.992 |
| outputs/conditional-mean-bias-20261025/run-01/stops/process-1792913132923628000.json | None | File F:\Program\VSCode\MyGit\ProxyAnalysis\outputs\conditional-mean-bias-20261025\run-01\kernels\main\f0\shadowsocks\G0\outer\P\58771e7dddcc68182dfb9a80105ed10095bae0425e864caa98ddf34ed803a3ba\loco-94a487294b31df211cff3cf905f01292e532fdcf887f10bdaa27b8a29a5501da.pt.18ab3f31b64a494ca16ba4b47985e255.tmp cannot be opened. | RuntimeError | 96.155 |
| outputs/conditional-mean-bias-20261025/run-01/stops/process-1792913210088160300.json | None | [Errno 2] No such file or directory: 'F:\\Program\\VSCode\\MyGit\\ProxyAnalysis\\outputs\\conditional-mean-bias-20261025\\run-01\\engineering\\synthetic\\long-path\\aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa\\bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb\\loco-cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc.pt.c9bd37dbe48547c09c966aa1425036c1.tmp' | FileNotFoundError | 102.214 |
| outputs/conditional-mean-bias-20261025/run-01/stops/process-1792913469646637100.json | None | measure() got multiple values for argument 'kind' | TypeError | 172.749 |

所有已有停止文件保留。未运行的其余角色/作用域是not_run，不是阴性结果或精确基线回退。工程资格只由权限、谱系、坐标、不变量、原目标、数值和预算决定，不要求LOCAL/Fourier先赢。本轮未授权完整H评价，故这里不能填入新的H-F1、CE、Brier或置信区间。

即使未来完整业务结果正向，也只支持当前q3、固定门控/基、收缩与类别常量平移程序。不能据有限频点识别完整分布、协议状态或LTI传递函数；常量平移的中心化CF应保持，而逐父诊断不受此不变量约束。

![pilot-content-source-error](figures/pilot-content-source-error.png)

![pilot-business-source-error](figures/pilot-business-source-error.png)
