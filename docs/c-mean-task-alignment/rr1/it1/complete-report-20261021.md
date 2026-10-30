# CMA1-RR1-IT1：目标初始化匹配计时与完整实验预算报告

日期：2026年10月21日。范围为IT0—IT4有限工程计时；不是完整实验、重新训练或新的业务结果。

**结项补充：本轮未完成全部24作用域，不能放行完整实验。**完整保存16作用域/32配对；另有一段未配对的旧初始化，因此保存的完整序列为65段、response构造为195次。数值计时被主动中断以保留收尾时间，终端中断绕过原程序finally；独立元数据结项已将该问题和缺失的IT2过程访问日志如实记录。

保守计费活动为915.395987秒（15分15.396秒），**超过900秒上限15.396秒，本轮活动预算验收不通过**。不能因为数值计时在上限前主动停止就宣称整个执行符合15分钟门。累计活动4651.995934秒（77分31.996秒），仍低于累计80分钟；原8小时/6.4小时政策和全部数值门未改变。

## 1 结论与当前状态

- 封存状态：`target_initialization_timing_stopped_pending`。
- 已记录作用域：16/24；匹配轮次：32/48；完整初始化序列：65/96；逐臂构造：195/288。
- 全部72个LR的材料与原风险资格来自已封存的RR1/C1，本轮只核对引用，不重新拟合或重复完整风险核验。
- 本轮活动上限900秒并计入原累计；累计先导4800秒、完整轮28800秒及预计门23040秒均保持不变。
- 无论计时结果如何，IT4后强制停止；本报告中的新预算建议不构成预算修改或完整轮恢复授权。

资格与完整性标志：

| field | value |
| --- | --- |
| IT2_access_log_missing | True |
| all_runtime_components_measured | False |
| completed_scopes | 16 |
| full_restart_allowed | False |
| no_new_training | True |
| pending_scopes | 8 |
| reason | Operator stopped before15min for closeout;24scope timing incomplete |
| registered_estimate_inputs_complete | False |
| status | target_initialization_timing_stopped_pending |
| target_init_inputs_complete | False |

| 预算量 | 小时 | 含义 |
| --- | --- | --- |
| 原登记公式累计预计 | 未封存 | 已发生累计活动＋剩余成本＋原预留 |
| 额外诊断包络累计预计 | 未封存 | 额外保守敏感性，可能与预留重叠 |
| 恢复后剩余预计 | 未封存 | 不重新执行历史活动 |
| 建议申请的累计活动预算 | 未封存 | 尚未批准 |
| 对应建议预计门 | 未封存 | 尚未批准，不能替代原6.4小时门 |
| 新预算下追加可用活动 | 未封存 | 累计预算减最终累计实耗，不从零另给一轮 |

## 2 历史链与本轮授权

原CMA1的`P2_pilot_budget_stopped`、RR1的20分钟修复停止和C1的“材料资格完成、完整轮预算未批准”均保留。本轮不将历史停止倒写为通过，不覆盖旧报告、模型、delta、指纹或封存预算。

继承C1最终退出账本：累计活动3736.5999479000166秒，累计先导3736.5999504000356秒。本轮最多增加900秒，因此即使用满预算仍应在80分钟累计先导内；未用余量不自动转成额外计时额度。

合同：

| field | value |
| --- | --- |
| approved_plan | plan/CMA1-RR1-IT1-target-initialization-timing-and-full-recovery-plan-20261021.md |
| conservative_gate | 23040 |
| date | 2026-10-21 |
| finalization_allowance_seconds | 5 |
| full_cap | 28800 |
| full_restart_allowed | False |
| h_rule | max(0,new_AB-old_AB,new_BA-old_BA) |
| model_loss_permissions_numeric_gates_unchanged | True |
| new_training_allowed | False |
| old_C_paired_route_comparison_only | True |
| pilot_cap | 4800 |
| plan_sha256 | 860c1a98252d96a29112394b733776e89f5c45de64beaec4c0daee95cd3175b7 |
| query_H_allowed | False |
| source_editing_not_runtime | True |
| target_U_numeric_allowed | False |
| timing_cap | 900 |
| user_authorization | IT0-IT4,15min counted cumulative80min/full8h/gate6.4h unchanged; no full restart |
| version | CMA1-RR1-IT1-v1 |

历史资产保全与复用：

| field | value |
| --- | --- |
| old_stops_preserved | True |
| passed | True |

本次只定点核对实际消费的教师、封存C-cloud、合法C目标依赖与既有资格；不重跑历史10,800文件全盘扫描。哈希读取C-paired文件字节与数值读取其pre字段是不同操作；旧比较路径的数值读取仍仅投影post字段。

## 3 冻结的模型、目标、数据与验收门

任务仍为SS、VLESS、Trojan、VMess四TCP部署，30全局内容、四重复、480访问、六业务与五折内容隔离。完整计划包含120源内作用域和60正式作用域；本轮只复用固定f0的12源内＋12正式先导作用域，不能误报完成全部180作用域。

167维H96＋T11＋Q60、原CC1核/残差/必要可行域、M8云、12维delta、原搜索、内容与重复权重、分类槽位、尺度、L2及bias政策均未改变。原LR最大梯度≤1e-5、目标和梯度独立重放误差≤1e-10等数值门不变；本轮不通过重训或修改门限消除初始化差异。

只允许原源库/目标C范围内的既有封存云、教师与C目标包。禁止实际H-pre、目标U训练两侧数值、PCAP/native扫描、全部query/H数值读取及业务评分。即便历史合同允许模型封存后的query-pre离线诊断，本次计时也没有启用该权限。

## 4 IT0—IT4实际步骤

| 阶段 | 预定工作 | 不执行 |
| --- | --- | --- |
| IT0 | 冻结旧停止/代码/资产/预算引用，登记24作用域及计时合同 | 不重新拟合或重做旧资格 |
| IT1 | 合成spy检查顺序、缓存、隔离、累计guard与计时接口；单列必要CUDA预热 | 不重复旧科学数值研究 |
| IT2 | 同一24作用域、两轮AB/BA的旧/新三臂完整初始化 | 不生成C云、不搜索delta、不解LR |
| IT3 | 合并净增量、原公式预计与额外诊断包络，给出预算建议 | 不改变现行8小时/6.4小时政策 |
| IT4 | 封存、详细报告与强制停止 | 不调用完整轮runner或任何query/H接口 |

接口工程检查：

| field | value |
| --- | --- |
| OS_cache_cleared | False |
| anonymous_route | C-group-post |
| negative_reads_rejected | 2 |
| new_models | 0 |
| numerical_goal_or_gate_changes | False |
| old_original_builder_private_import | True |
| passed | True |
| synthetic_only | True |
| teacher_dicts_independent | True |
| warmup_seconds | 0.08964399999 |

实际阶段记录：

| file | passed | state | seconds | reason |
| --- | --- | --- | --- | --- |
| IT0_registration.json | True | — | 3.116506 | — |
| IT1_interface_engineering.json | True | — | 0.5998352 | — |

异常/停止记录：

| file | passed | state | seconds | reason |
| --- | --- | --- | --- | --- |
| operator-budget-stop.json | — | stop_requested | 856.68 | Stop requested before the 900-second activity cap to retain bounded closeout time; 16 of 24 scopes complete, 8 pending. No numerical or identity failure was observed in completed sequences. |

## 5 计时边界与新旧取数路径

旧`align_seconds`已经包含旧三臂response初始化，因此不能把新版完整初始化耗时直接叠加到旧align。本轮使用同一生产边界配对计时；旧路径只作comparison-only，不进入新版训练或目标缓存。

| 臂 | 旧比较路径 | 新生产路径 |
| --- | --- | --- |
| P-Align | P云＋paired post | P云＋paired/alignment |
| P-GroupAlign | P云＋历史paired post，仅比较 | P云＋anonymous/alignment，C-group-post |
| G-Align | G云＋group post | G云＋anonymous/alignment缓存复用 |

计时覆盖角色/权限检查、C-cloud seal核对、目标读取与聚合、CPU/GPU转移、冻结教师首次加载、目标构造、权重/常数、生产指纹及CUDA同步。旧/新模块对象、teacher和target缓存、OUT及账本隔离，不以修改旧模块全局变量实现“比较”。

同一版本三臂顺序保持P-Align→P-GroupAlign→G-Align；teacher应首次miss后两次hit。新版target应paired miss、anonymous miss、第三臂anonymous hit，consumer为alignment。不逐臂清空缓存，也不把diagnostic缓存命中冒充alignment。

封存云加载、合法C依赖预哈希及prepare后状态建立单列入本轮活动，不作为新增生产初始化增量。旧/新序列从同一prepare后哈希状态开始；未清空OS缓存，不宣称真实磁盘cold。初始化间不插入97候选搜索；这是生产初始化边界的有限重放，不是未来整个角色全流程的直接冷测量。

## 6 完整性、缓存与计时结果

固定第一轮AB（旧→新）、第二轮BA（新→旧）；两轮都保留，不挑最快一轮。24作用域×2配对＝48配对，合计96完整序列、288次response构造；这些都不是模型拟合。

每臂缓存和指纹汇总：

| version | arm | builds | teacher_cache_hit_true | teacher_cache_hit_false | teacher_cache_hit_missing | target_cache_hit_true | target_cache_hit_false | target_cache_hit_missing | fingerprint_verified_true | fingerprint_verified_false | fingerprint_verified_missing | arm_seconds_sum | arm_seconds_mean |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| new | G-Align | 32 | 32 | 0 | 0 | 32 | 0 | 0 | 32 | 0 | 0 | 90.567715 | 2.830241094 |
| new | P-Align | 32 | 0 | 32 | 0 | 0 | 32 | 0 | 32 | 0 | 0 | 116.319503 | 3.634984469 |
| new | P-GroupAlign | 32 | 32 | 0 | 0 | 0 | 32 | 0 | 32 | 0 | 0 | 115.4018346 | 3.606307331 |
| old | G-Align | 33 | 33 | 0 | 0 | 0 | 0 | 33 | 33 | 0 | 0 | 117.0389726 | 3.546635533 |
| old | P-Align | 33 | 0 | 33 | 0 | 0 | 0 | 33 | 33 | 0 | 0 | 118.1539873 | 3.580423858 |
| old | P-GroupAlign | 33 | 33 | 0 | 0 | 0 | 0 | 33 | 33 | 0 | 0 | 117.39348 | 3.557378182 |

目标、raw_targets、weights、group_constant、教师、P/G云顺序与旧/新fingerprint均应对照既有证据。历史P-Group浮点归约差别沿用已封存兼容规则，不要求本来不同的旧/新路径逐位相同，也不放宽原门。

完整序列分层耗时：

| kind | version | sequences | seconds_sum | seconds_mean | seconds_max |
| --- | --- | --- | --- | --- | --- |
| outer | new | 16 | 177.9312516 | 11.12070322 | 11.2188827 |
| outer | old | 16 | 188.7063239 | 11.79414524 | 12.0585175 |
| source | new | 16 | 144.3601984 | 9.0225124 | 9.2433928 |
| source | old | 17 | 163.8819217 | 9.640113041 | 9.9337043 |

净增量分层汇总：

| kind | scopes | h_seconds_sum | h_seconds_mean | h_seconds_max | h_equals_zero |
| --- | --- | --- | --- | --- | --- |
| outer | 8 | 0 | 0 | 0 | 8 |
| source | 8 | 0 | 0 | 0 | 8 |

24作用域匹配表（秒）：

| role_id | kind | old_AB | new_AB | delta_AB | old_BA | new_BA | delta_BA | h_seconds |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| source/f0/shadowsocks/G0/i0/vless | source | 9.7213113 | 8.9914003 | -0.729911 | 9.6172451 | 8.9527149 | -0.6645302 | 0 |
| main/f0/shadowsocks/G0/outer | outer | 12.0585175 | 11.2080579 | -0.8504596 | 11.8647658 | 11.180062 | -0.6847038 | 0 |
| source/f0/shadowsocks/G1/i0/vless | source | 9.6505671 | 9.0362337 | -0.6143334 | 9.9337043 | 9.1287683 | -0.804936 | 0 |
| main/f0/shadowsocks/G1/outer | outer | 12.0418605 | 11.2132971 | -0.8285634 | 11.7503992 | 11.1492376 | -0.6011616 | 0 |
| source/f0/shadowsocks/G2/i0/vless | source | 9.6081591 | 9.0066308 | -0.6015283 | 9.4907228 | 8.9058553 | -0.5848675 | 0 |
| main/f0/shadowsocks/G2/outer | outer | 11.7716582 | 11.0744041 | -0.6972541 | 11.804482 | 11.2188827 | -0.5855993 | 0 |
| source/f0/vless/G0/i0/trojan | source | 9.5116852 | 9.0074117 | -0.5042735 | 9.6074026 | 8.9587658 | -0.6486368 | 0 |
| main/f0/vless/G0/outer | outer | 11.7515705 | 11.0259934 | -0.7255771 | 11.6154828 | 11.1914027 | -0.4240801 | 0 |
| source/f0/vless/G1/i0/trojan | source | 9.668116 | 9.0073592 | -0.6607568 | 9.6793045 | 9.0189164 | -0.6603881 | 0 |
| main/f0/vless/G1/outer | outer | 11.708996 | 11.0804515 | -0.6285445 | 11.8867936 | 11.0434495 | -0.8433441 | 0 |
| source/f0/vless/G2/i0/trojan | source | 9.7800194 | 9.2433928 | -0.5366266 | 9.7094244 | 8.9797732 | -0.7296512 | 0 |
| main/f0/vless/G2/outer | outer | 11.7252755 | 11.1285619 | -0.5967136 | 11.604419 | 11.0744692 | -0.5299498 | 0 |
| source/f0/trojan/G0/i0/vmess | source | 9.4637232 | 8.9186408 | -0.5450824 | 9.6057953 | 9.001079 | -0.6047163 | 0 |
| main/f0/trojan/G0/outer | outer | 11.7199035 | 11.0850293 | -0.6348742 | 11.6981319 | 10.9639108 | -0.7342211 | 0 |
| source/f0/trojan/G1/i0/vmess | source | 9.5631418 | 9.1477562 | -0.4153856 | 9.649024 | 9.0555 | -0.593524 | 0 |
| main/f0/trojan/G1/outer | outer | 11.8724905 | 11.2185899 | -0.6539006 | 11.8315774 | 11.075452 | -0.7561254 | 0 |

48个配对轮次的有符号差：

| role_id | kind | round | order | old_seconds | new_seconds | signed_delta |
| --- | --- | --- | --- | --- | --- | --- |
| source/f0/shadowsocks/G0/i0/vless | source | AB | old-new | 9.7213113 | 8.9914003 | -0.729911 |
| source/f0/shadowsocks/G0/i0/vless | source | BA | new-old | 9.6172451 | 8.9527149 | -0.6645302 |
| main/f0/shadowsocks/G0/outer | outer | AB | old-new | 12.0585175 | 11.2080579 | -0.8504596 |
| main/f0/shadowsocks/G0/outer | outer | BA | new-old | 11.8647658 | 11.180062 | -0.6847038 |
| source/f0/shadowsocks/G1/i0/vless | source | AB | old-new | 9.6505671 | 9.0362337 | -0.6143334 |
| source/f0/shadowsocks/G1/i0/vless | source | BA | new-old | 9.9337043 | 9.1287683 | -0.804936 |
| main/f0/shadowsocks/G1/outer | outer | AB | old-new | 12.0418605 | 11.2132971 | -0.8285634 |
| main/f0/shadowsocks/G1/outer | outer | BA | new-old | 11.7503992 | 11.1492376 | -0.6011616 |
| source/f0/shadowsocks/G2/i0/vless | source | AB | old-new | 9.6081591 | 9.0066308 | -0.6015283 |
| source/f0/shadowsocks/G2/i0/vless | source | BA | new-old | 9.4907228 | 8.9058553 | -0.5848675 |
| main/f0/shadowsocks/G2/outer | outer | AB | old-new | 11.7716582 | 11.0744041 | -0.6972541 |
| main/f0/shadowsocks/G2/outer | outer | BA | new-old | 11.804482 | 11.2188827 | -0.5855993 |
| source/f0/vless/G0/i0/trojan | source | AB | old-new | 9.5116852 | 9.0074117 | -0.5042735 |
| source/f0/vless/G0/i0/trojan | source | BA | new-old | 9.6074026 | 8.9587658 | -0.6486368 |
| main/f0/vless/G0/outer | outer | AB | old-new | 11.7515705 | 11.0259934 | -0.7255771 |
| main/f0/vless/G0/outer | outer | BA | new-old | 11.6154828 | 11.1914027 | -0.4240801 |
| source/f0/vless/G1/i0/trojan | source | AB | old-new | 9.668116 | 9.0073592 | -0.6607568 |
| source/f0/vless/G1/i0/trojan | source | BA | new-old | 9.6793045 | 9.0189164 | -0.6603881 |
| main/f0/vless/G1/outer | outer | AB | old-new | 11.708996 | 11.0804515 | -0.6285445 |
| main/f0/vless/G1/outer | outer | BA | new-old | 11.8867936 | 11.0434495 | -0.8433441 |
| source/f0/vless/G2/i0/trojan | source | AB | old-new | 9.7800194 | 9.2433928 | -0.5366266 |
| source/f0/vless/G2/i0/trojan | source | BA | new-old | 9.7094244 | 8.9797732 | -0.7296512 |
| main/f0/vless/G2/outer | outer | AB | old-new | 11.7252755 | 11.1285619 | -0.5967136 |
| main/f0/vless/G2/outer | outer | BA | new-old | 11.604419 | 11.0744692 | -0.5299498 |
| source/f0/trojan/G0/i0/vmess | source | AB | old-new | 9.4637232 | 8.9186408 | -0.5450824 |
| source/f0/trojan/G0/i0/vmess | source | BA | new-old | 9.6057953 | 9.001079 | -0.6047163 |
| main/f0/trojan/G0/outer | outer | AB | old-new | 11.7199035 | 11.0850293 | -0.6348742 |
| main/f0/trojan/G0/outer | outer | BA | new-old | 11.6981319 | 10.9639108 | -0.7342211 |
| source/f0/trojan/G1/i0/vmess | source | AB | old-new | 9.5631418 | 9.1477562 | -0.4153856 |
| source/f0/trojan/G1/i0/vmess | source | BA | new-old | 9.649024 | 9.0555 | -0.593524 |
| main/f0/trojan/G1/outer | outer | AB | old-new | 11.8724905 | 11.2185899 | -0.6539006 |
| main/f0/trojan/G1/outer | outer | BA | new-old | 11.8315774 | 11.075452 | -0.7561254 |

完整96序列与288逐臂证据分别保存在`timings/sequences.parquet`、`timings/arms.parquet`；它们含轮次、版本、顺序、缓存和指纹信息，不能将逐臂秒数与整序列秒数再相加。

预算固定采用：

\[\Delta_{i,k}=t^{new}_{i,k}-t^{old}_{i,k},\qquad h_i=\max(0,\Delta_{i,AB},\Delta_{i,BA}).\]

`h_i`是两次配对差的非负最大值，不是新版初始化总耗时。负差、轮次差异和取零依据均保留。它是有限实测预算代理，不是统计置信上界或严格性能保证。未完成的scope不以均值或0补齐，不能用缺失更快角色放行预算。

## 7 活动账本与GPU观测

- 报告生成观察时IT1活动：915.395987秒（0.254277小时）。
- 同时累计活动：4651.995934秒（1.292221小时）。
- 同时累计先导：4651.995937秒（1.292221小时）。
- 最后元数据事务在冻结预算账本前明确计入5秒收尾预留；账本同时保留预留前实测活动。finalization侧车检查实际尾部是否落在预留内，不把预留冒充精确实测秒数。若超出则停止并更新失败账本，不保留成功资格。
- 整序列wall time包含相同的逐臂计时包装、guard和计数记录；生产指纹本身仍在build计时内，只有与历史证书的比较放在计时之外。逐臂秒数和整序列秒数不重复相加。

账本：

| field | value |
| --- | --- |
| accounting_is_conservative | True |
| activity_seconds | 4651.995934 |
| conservative_gate | 23040 |
| finalization_allowance_seconds | 5 |
| full_cap | 28800 |
| last_unix | 1792543522 |
| parent_activity_seconds | 3736.599948 |
| parent_pilot_seconds | 3736.59995 |
| pilot_cap | 4800 |
| pilot_seconds | 4651.995937 |
| timing_cap | 900 |
| timing_seconds | 915.3959866 |

GPU遥测：

尚无该项封存记录；缺失不视为通过，不以零秒补齐。

本次为哈希、文件读取、CPU准备与CUDA聚合混合计时，不是训练吞吐测试。GPU利用率不能据此解释模型质量，也不通过额外真实作用域预热或并发改变原初始化缓存语义。

## 8 完整轮预计、原门与待批准预算

复用C1的24行材料冷计时及原OOF/align计时，逐行加入本次净增量：

\[b_i=t^{old}_{i,OOF}+t^{old}_{i,align}+t^{C1}_{i,material},\quad t_i=b_i+h_i.\]

\[D=108(1.5)\max_{source}t_i+48(1.5)\max_{outer}t_i.\]

\[\widehat T_{registered}=A_{end}+D+(1800+0.25D).\]

108和48分别是剩余source、outer作用域。它们未在本轮运行；1.5及预留系数沿用原合同，不因超门调整。累计完整预计包括所有历史与本轮活动，批准恢复后剩余预计不再重复执行历史活动。剩余活动不是保证墙钟；中断、机器争用与未来难角色会影响实际耗时。

全模型封存后的M64诊断还会在180作用域构造response。主表仍保留原1800＋0.25D预留，该预留还包括LR、预测、评分、I/O和报告，不能声称已分别测量完成。额外敏感性包络为：

\[E_{diag}=120\max_{source}h_i+60\max_{outer}h_i,\qquad \widehat T_{envelope}=\widehat T_{registered}+E_{diag}.\]

包络可能与原预留重叠，不是新的数值验收门，也不是M64全流程实测成本。应同时报告登记公式和包络，不按哪个更容易通过来切换。即使目标初始化输入已补齐，`all_runtime_components_measured`仍应为false。

预算明细：

尚无该项封存记录；缺失不视为通过，不以零秒补齐。

分层外推明细：

尚无该项封存记录；缺失不视为通过，不以零秒补齐。

现行门检查：

尚无该项封存记录；缺失不视为通过，不以零秒补齐。

待授权建议继续沿用原0.8预计/上限比例：

\[B_{request}=0.5\left\lceil2\frac{\widehat T_{envelope}(hours)}{0.8}\right\rceil\;hours,\qquad G_{request}=0.8B_{request}.\]

这是由已登记包络计算出的0.5小时向上取整规划档，不是“保证足够的实际时间”。申请的追加额度应为B_request减最终累计已用活动，而非从零再授予一轮B_request。原8小时上限/6.4小时门现阶段仍具有约束力，新建议只有在用户另行确认后才生效；本轮不会自动提高时间预算或启动剩余训练。

## 9 结项、边界与下一决策点

本轮只回答修复后初始化的有限生产边界净开销和预算规划，不产生F1、CE、Brier、业务混淆矩阵或分类增益结论。初始化兼容通过不等于完整实验完成；新增部署/相同历史数据也不构成外部盲测。

若24作用域齐全且证据一致，可标记目标初始化与登记预计输入完整；仍须区分“输入已齐”“原预算通过”“恢复获授权”。若预算或完整性失败，保存精确pending和原停止，不自动增加轮次、替换角色、拟合模型或读取query/H。

下一步只能在用户明确批准完整恢复合同及新的累计预算/预计门后推进；届时仍须复用合法72端点，固定补全156作用域，全部540端点资格封存后再依原顺序诊断、封存预测及评分。这些未来工作均未在IT0—IT4中执行，也未因本报告获得授权。

## 10 产物位置

- 本轮输出：`F:\Program\VSCode\MyGit\ProxyAnalysis\outputs\c-mean-task-alignment-20261020\rr1-it1-01`。
- 详细报告：`F:\Program\VSCode\MyGit\ProxyAnalysis\docs\c-mean-task-alignment\rr1\it1\complete-report-20261021.md`。
- 原CMA1（只读）：`F:\Program\VSCode\MyGit\ProxyAnalysis\outputs\c-mean-task-alignment-20261020\run-01`。
- RR1（只读）：`F:\Program\VSCode\MyGit\ProxyAnalysis\outputs\c-mean-task-alignment-20261020\rr1-01`。
- C1（只读）：`F:\Program\VSCode\MyGit\ProxyAnalysis\outputs\c-mean-task-alignment-20261020\rr1-c1-01`。
- 主要审计文件：`manifests/contract.json`、`manifests/preserved.json`、`manifests/qualification.json`、`engineering/interface-tests.json`、`timings/arms.parquet`、`timings/sequences.parquet`、`timings/pairs.parquet`、`timings/scope-summary.parquet`、`budget/estimate.json`、`cost-ledger.json`。

## 11 实际停止、部分结果与预算说明（结项复核补充）

本节只据已封存JSON/派生计时表补充复盘，不重新调用初始化、分类器、生成器或训练。`budget/estimate.json`没有产生；上一节的该路径是完整情况下的预定产物，不应据此认为完整预计已完成。当前预算证据为`budget/incomplete-lower-bound.json`。

### 11.1 完成情况和数值结果

| 项目 | 实际结果 |
| --- | ---: |
| 固定作用域 | 16/24（8 source＋8 outer） |
| 完整old/new配对 | 32/48 |
| 保存的完整三臂序列 | 65/96 |
| 保存且指纹核对通过的构造 | 195/288 |
| 完整作用域的h | 16项均为0 |
| AB原始new−old | −0.850460至−0.415386秒 |
| BA原始new−old | −0.843344至−0.424080秒 |
| 新训练/校正搜索 | 未执行 |

65段中只有64段属于16个完整作用域；多出的一段是首个待办`source/f0/trojan/G2/i0/vmess`的旧版AB初始化。它没有对应的新版AB结果，不能形成额外配对，也不能把该作用域判为完成。后续跨进程续测应保持其历史归属，不能把另一时段的新序列与它拼成同一AB计时。

仅按完整配对作用域统计，三臂初始化均值约为：source旧9.641秒、新9.023秒；outer旧11.794秒、新11.121秒。旧/新实际调用及缓存结构均符合合同，所有保存的指纹均匹配已有资格。已测16项的新路径略快，按冻结非负规则h取0；这不是未测8项h也为0的证据。

setup均值为source9.051秒、outer11.335秒。setup独立计入本轮活动，没有重复算作生产初始化净增量。source/outer及role_target/query_deployment始终分开登记。

### 11.2 中断、记账和审计缺口

1. 原进程最后可见heartbeat为861.699267秒。随后主动请求终端中断，原进程退出，但没有运行其finally；原始heartbeat账本和进度快照保存在`manifests/interrupted-runtime.json`。
2. 独立元数据结项保守计入heartbeat至结项启动间的44.379157秒间隔（含未精确分离的停机/处理间隙），加上元数据进程启动成本及明确的5秒收尾预留，账本合计915.395987秒。该值是保守计费，不是声称GPU连续计算了15分15秒。
3. 因此本轮15分钟活动门不通过；不回改该账本、不延长旧合同、不将超限改判通过。累计先导仍低于80分钟，但剩余约148秒不足以补齐8作用域。
4. IT2的API访问日志原本在stage finally写出，因中断未封存。**不能补写成完整过程审计，也不能宣称已由整阶段访问日志独立证明query/H读取为0。**已有代码能力限制、response来源和产物未发现越权或新训练；这是较窄的证据，不是OS级或完整过程证明。
5. 独立只读复核了191个保全文件和4个封存源文件SHA，均未变；原CMA1、RR1、C1停止记录和模型资格仍保留。详见`manifests/post-stop-review.json`。

### 11.3 剩余固定清单

| kind | role_id |
| --- | --- |
| source | source/f0/trojan/G2/i0/vmess |
| outer | main/f0/trojan/G2/outer |
| source | source/f0/vmess/G0/i0/shadowsocks |
| outer | main/f0/vmess/G0/outer |
| source | source/f0/vmess/G1/i0/shadowsocks |
| outer | main/f0/vmess/G1/outer |
| source | source/f0/vmess/G2/i0/shadowsocks |
| outer | main/f0/vmess/G2/outer |

缺失项保持unknown，没有填0，也没有根据已测协议替代。

### 11.4 目前能给出的预算结论

由冻结定义h≥0，可以给出登记预计公式的下界，而不是完整点预计：

\[
\widehat T_{lower}
=4651.995934+(18387.032558+6396.758140)
=29435.786632s=8.176607398h.
\]

该下界已超过原6.4小时预计门，甚至高于8小时累计上限；但它不是实际物理运行时间的严格下界。未测h没有被插补成0，只有其数学非负性用于计算下界。恢复后剩余登记成本的下界约6.8844小时。

若继续沿用80%预计/上限比例，仅这个乐观下界对应的最低0.5小时规划档就已是10.5小时；**这不是当前可批准的完整预算建议**。补齐计时的新增活动、未测h和额外诊断包络仍会提高所需预算。不能将10.5小时写成“已确定足够”。

剩余8项按已测同类setup＋四序列均值约需414秒（6分54秒）纯工作，不含新的注册、I/O、GC、报告和异常余量。若以后申请有限续测，建议在独立恢复计划中登记保守上限、累计先导扩展和只读收尾机制，再经用户确认；当前148秒先导余额不够。该工作量推算仅用于下一次计时预算，不用于填补完整实验的缺失h。

本轮实际完成IT0、IT1和IT2的部分计时；IT3完整预计没有执行，IT4由独立只读元数据结项替代，不能标为原五阶段全部通过。当前保持`target_initialization_timing_stopped_pending`。未启动完整实验。
