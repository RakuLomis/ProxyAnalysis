# PSD1 P0/P1工程、CUDA与预算报告

日期：2026-10-27。状态：**通过P0/P1工程验收，等待完整预算确认**。

本轮只有工程先导与合法源内选参。没有实际H分类结果，没有读取实际H或目标U训练数值；完整实验未启动。

## 1. 设计与固定设置

冻结CC1生成器、旧PP/RP材料、八视图及LIN／LOCAL4／GroupTarget头。正式规划为P/R位置×NONE/ID/MARG×LR/RFF十二核心，加LIN、GT、RR、S与旧L-P，共21规则。

| item | value |
| --- | --- |
| 先导活动上限秒 | 3600 |
| 收尾预留秒 | 120 |
| 频率seed | [2026102701, 2026102702, 2026102703] |
| 频率对 | 32 |
| 原输入维数 | 167 |
| RFF扩展输入 | 231 |
| kappa | [0.25, 1.0, 4.0] |
| lambda_x | 0.0005*(1+t_r) |
| lambda_F | lambda_x*kappa/167 |
| bias正则 | False |
| LBFGS阶段 | 1024 |
| Newton最多 | 32 |
| 总迭代 | 4000 |
| 函数评价 | 20000 |
| 原梯度门 | 0.000010 |
| 目标梯度重放门 | 0.000000 |


## 2. 实际完成范围

| item | value |
| --- | --- |
| passed | True |
| roles | 6 |
| source_tasks | 12 |
| source_candidate_fits | 216 |
| formal_new_fits | 204 |
| historical_reused | 42 |
| endpoints | 246 |
| source_prediction_rows | 5184 |
| scientific_new_fits | 420 |
| engineering_replay_fits | 12 |
| synthetic_Newton_fits | 1 |
| actual_H_reads | 0 |
| target_U_training_numeric_reads | 0 |
| new_M8 | 0 |
| new_kernel | 0 |
| new_heads | 0 |
| old_results_preserved | True |
| full_experiment_started | False |
| full_authorization_required | True |
| selected_concurrency | 4 |
| full_conservative_seconds | 38218.804599 |
| full_numerical_remaining_seconds | 27782.539402 |
| full_nonfit_remaining_seconds | 480.827907 |
| overhead_reserve_seconds | 1800.000000 |
| safety_multiplier | 1.250000 |
| forecast_assumes_serial_execution | True |
| reference_budget_seconds | 28800.000000 |
| reference_forecast_gate_seconds | 23040.000000 |
| reference_eight_hour_gate_passed | False |


六个先导角色固定覆盖四部署与三个遮蔽，每个正式角色两个源内任务。先导选择216拟合、正式204新拟合、42旧LR复用，共246正式物理端点。三seed均保留，未挑最好seed。

## 3. 工程与权限核验

检查原PP/RP指纹、同业务48父中心化、C64行不变、MARG12352行全局质量、逐供体固定参数风险、231维RFF及两块L2的解析／autograd／差分／Hessian。Newton路径用单独合成工程求解覆盖；不通过局部F1或MSE选臂。

| stage | status | reads | source_query_post | source_query_label | actual_H_reads |
| --- | --- | --- | --- | --- | --- |
| P0_registration | complete | 0 | 0 | 0 | 0 |
| P1_CUDA_throughput | complete | 5 | 0 | 0 | 0 |
| P1_engineering_budget_acceptance | complete | 0 | 0 | 0 | 0 |
| P1_fixed_formal_pilot | complete | 108 | 0 | 0 | 0 |
| P1_source_selection | complete | 264 | 12 | 12 | 0 |
| P1_synthetic_math_permissions_and_Newton | complete | 0 | 0 | 0 | 0 |


实际目标H与target-U没有读取接口。源内query-post只在候选模型屏障后读取，标签仅在全部候选预测屏障后读取；query不参与尺度、CORAL、带宽、Post校准或训练风险。

## 4. 数值求解与详细拟合计时

| kind | dimensions | MARG | fits | seconds_sum | seconds_mean | seconds_max | Newton_used | maximum_original_gradient | maximum_objective_replay_error | maximum_gradient_replay_error |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| source-selection | 231 | False | 216 | 192.062263 | 0.889177 | 10.754054 | 0 | 0.000010 | 0.000000 | 0.000000 |
| formal-new | 167 | False | 18 | 14.001763 | 0.777876 | 1.087562 | 0 | 0.000010 | 0.000000 | 0.000000 |
| formal-new | 167 | True | 6 | 5.156712 | 0.859452 | 0.978613 | 0 | 0.000009 | 0.000000 | 0.000000 |
| formal-new | 231 | False | 144 | 224.488418 | 1.558947 | 4.127751 | 0 | 0.000010 | 0.000000 | 0.000000 |
| formal-new | 231 | True | 36 | 75.890734 | 2.108076 | 3.988209 | 0 | 0.000010 | 0.000000 | 0.000000 |


时间为单拟合墙钟与原坐标验收。CUDA event区间另保存在逐拟合日志；它包含该流的事件间隔，不能与整卡忙碌时间等同。

## 5. 准备、认证与非拟合成本

| kind | role_id | total | fit | non_fit |
| --- | --- | --- | --- | --- |
| source | main/f0/shadowsocks/G0/outer | 46.098966 | 42.133201 | 3.965764 |
| source | main/f0/vless/G1/outer | 33.421050 | 29.271023 | 4.150027 |
| source | main/f0/trojan/G2/outer | 28.949234 | 24.931994 | 4.017240 |
| source | main/f0/vmess/G0/outer | 32.803701 | 28.904217 | 3.899484 |
| source | main/f0/shadowsocks/G1/outer | 42.636373 | 38.726605 | 3.909768 |
| source | main/f0/vless/G2/outer | 32.089135 | 28.095223 | 3.993913 |
| formal | main/f0/shadowsocks/G0/outer | 35.229364 | 30.475170 | 4.754194 |
| formal | main/f0/vless/G1/outer | 90.511824 | 86.412834 | 4.098990 |
| formal | main/f0/trojan/G2/outer | 91.507898 | 87.287401 | 4.220497 |
| formal | main/f0/vmess/G0/outer | 40.575560 | 36.434549 | 4.141011 |
| formal | main/f0/shadowsocks/G1/outer | 32.445851 | 28.352551 | 4.093301 |
| formal | main/f0/vless/G2/outer | 54.868854 | 50.575123 | 4.293732 |


non_fit包括各作用域读取、认证、Post-only校准、频率及特征构造、原风险重放、源内推理评分与写盘。不能把本轮仅记为420个小LR。

## 6. CUDA利用率与吞吐

| item | value |
| --- | --- |
| card_memory_includes_other_processes | True |
| max_utilization | 79.000000 |
| mean_utilization | 36.376963 |
| path | outputs/position-shape-discriminative-readout-20261027/run-01/engineering/GPU-sampling-1793072505872986500.parquet |
| peak_card_memory_MiB | 5264.000000 |
| process_peak_allocated_MiB | 1179.617676 |
| process_peak_reserved_MiB | 3422.000000 |
| samples | 573 |
| sha256 | d47df95de88e2a55465be06e2e01a3501e1db044b3c1e59e6ed6a915e9078546 |


| concurrency | models | models_per_second | numerical_replay_eligible | seconds |
| --- | --- | --- | --- | --- |
| 1 | 4 | 1.182091 | True | 3.383834 |
| 2 | 4 | 1.223251 | True | 3.269976 |
| 4 | 4 | 1.339264 | True | 2.986716 |


整卡利用率与memory.used来自nvidia-smi采样，包含其它进程；Torch allocated/reserved是本进程计数。低占用可能发生于认证、I/O、CPU元数据和小矩阵／线搜索阶段，不能仅用整轮平均值评价数值阶段吞吐。

数值重放合格后选择的调度并发数：4。实际工程重放尝试12次，接受12次，失败0次；另有一次合成Newton工程求解。未改损失或数值门，未使用CUDA Graph。

## 7. 源内参数选择记录

| role_id | role_target | kappa_RR | kappa_S | kappa_shared |
| --- | --- | --- | --- | --- |
| main/f0/shadowsocks/G0/outer | shadowsocks | 1.000000 | 1.000000 | 1.000000 |
| main/f0/shadowsocks/G1/outer | shadowsocks | 4.000000 | 4.000000 | 4.000000 |
| main/f0/vless/G1/outer | vless | 0.250000 | 0.250000 | 0.250000 |
| main/f0/vless/G2/outer | vless | 0.250000 | 4.000000 | 1.000000 |
| main/f0/trojan/G2/outer | trojan | 1.000000 | 0.250000 | 0.250000 |
| main/f0/vmess/G0/outer | vmess | 4.000000 | 4.000000 | 4.000000 |


主八材料共用由RR/S等权U-CE选择的κ，RR和S各自有相同候选机会。三个seed先平均指标后选择。内部CE条件于历史t与本次有限选择，不作为实际H的泛化结果。

## 8. 诊断可用范围

已有合法C诊断为unshifted_M8，缺少scope-safe PP/RP位置资产的绝对量登记NA；本次未补核、生成M8或用full-C平移拼接。正式材料的类均值与质量核验不受该缺口阻断。

## 9. 累计活动与完整预算建议

报告时活动快照：639.746110秒（10.662分钟）。最终累计以退出后不可变budget snapshot和pilot-completion为准；本报告receipt不绑定可变ledger，避免报告后的正常收尾造成旧哈希过期。

| stage | status | seconds |
| --- | --- | --- |
| P0_registration | complete | 51.563023 |
| P1_CUDA_throughput | complete | 9.900965 |
| P1_engineering_budget_acceptance | complete | 3.724317 |
| P1_fixed_formal_pilot | complete | 345.182099 |
| P1_source_selection | complete | 216.048647 |
| P1_synthetic_math_permissions_and_Newton | complete | 1.184681 |


| item | value |
| --- | --- |
| source_RFF | 1944 |
| formal_standard_RFF | 1296 |
| formal_MARG_RFF | 324 |
| formal_new_LR | 216 |
| reused_LR_certificates | 378 |
| source_tasks | 108 |
| formal_roles | 54 |


| item | value |
| --- | --- |
| source_RFF | 10.754054 |
| standard_RFF | 4.127751 |
| MARG_RFF | 3.988209 |
| LR | 1.087562 |


完整轮串行保守预计（含已经发生的先导）：10.616小时；另计了实测非拟合初始化成本、1800秒H/统计/报告预留，并在剩余计算和非拟合成本上加25%余量。

预算建议：累计硬上限13.5小时，预计门10.8小时。这是建议，完整预算仍需用户确认；当前入口拒绝自动启动完整实验。

## 10. 来源、旧记录与停止边界

新命名空间独立输出；旧生成器、数据、模型、结果、停止和审计缺口保留。源码修订与执行快照有明确handoff。身份冲突、越权或数值门失败不自动回退成成功；预算只用于有限工程先导，不授权读取实际H。

本次错误：无。
