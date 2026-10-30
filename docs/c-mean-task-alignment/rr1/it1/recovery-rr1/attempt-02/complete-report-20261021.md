# CMA1-IT1-RR1：安全停止、访问封存与有限续跑详细报告

日期：2026年10月21日。范围仅为R0—R5工程修复及剩余8项目标初始化计时；不是完整业务实验。

## 1 结论与执行边界

- 当前封存状态：`stopped_pending`。
- 合并作用域16/24；配对32/48；有效完整序列64/96；逐臂构造192/288。
- 本轮新增作用域0/8；原16项按引用复用，没有重新测量。
- 新8项实际访问审计完整性：`false`；历史16项完整访问审计：`false`，旧缺口没有修复。
- 全部72个LR的材料与原风险资格继续来自RR1/C1；本轮没有重新训练LR、拟合Ridge、生成M8云或搜索delta。
- 无论计时和工程验收是否通过，结束后停止；预算建议不是恢复完整轮的授权。

资格标志：

| 字段 | 值 |
| --- | --- |
| activity_within900 | True |
| all_runtime_components_measured | False |
| cumulative_pilot_within95min | True |
| failure | RuntimeError: Worker TypeError: exchange() got multiple values for argument 'kind' |
| finite_execution_passed | False |
| full_experiment_started | False |
| full_restart_allowed | False |
| historical_16_scope_access_audit_complete | False |
| historical_audit_gap_preserved | True |
| journal_entries | 1 |
| journal_tail_bytes | 0 |
| new_8_scope_access_audit_complete | False |
| new_model_fits | 0 |
| preserved_old_stops | True |
| registered_estimate_inputs_complete | False |
| state | stopped_pending |
| target_init_inputs_complete | False |

完整实验预算概览：

| 预算量 | 小时 | 含义 |
| --- | --- | --- |
| 登记公式累计预计 | 未封存 | 已发生累计活动＋剩余成本＋原预留 |
| 额外诊断包络累计预计 | 未封存 | 敏感性包络，可能与原预留重叠 |
| 恢复后登记剩余预计 | 未封存 | 不重复执行历史活动 |
| 恢复后包络剩余预计 | 未封存 | 包含额外诊断初始化敏感性 |
| 建议累计活动上限 | 未封存 | 尚未授权 |
| 对应建议预计门 | 未封存 | 尚未授权，不能替代6.4小时原门 |
| 建议追加可用活动 | 未封存 | 建议累计预算减已计费活动，而非从零再给一轮 |

## 2 历史断点、复用与不可修复的审计限制

原CMA1、RR1、C1及IT1停止均保留。旧IT1保守计费915.395986566秒，超过其900秒上限15.395986566秒；本轮没有将旧停止改成通过，没有扣除旧中断间隔，也没有将旧记录重命名为新的预算额度。

旧IT1保存65段三臂序列、195次构造，其中仅64段/192次属于完整16个作用域。第65段为`source/f0/trojan/G2/i0/vmess`的孤立old AB序列，原样保留，但不与本轮另一进程的新序列拼接。本轮只对该待办作用域及其余7项完整重测AB/BA，因此成功合并应为16＋8项、32＋16配对、64＋32序列、192＋96构造。

旧IT2没有完整封存实际访问日志。旧16项的指纹、缓存与文件哈希可以支持数值计时复用，但不能据此补造零越权日志。本轮新日志只覆盖本轮实际完成的序列；API日志也不是操作系统级全访问证明。

旧结果引用摘要：

| 字段 | 值 |
| --- | --- |
| historical_access_audit_complete | False |
| measured_in_run | outputs/c-mean-task-alignment-20261020/rr1-it1-01 |
| missing_access_log_reconstructed | False |
| provenance | historical numerical evidence reused; historical runtime access gap retained |
| run_id | 291a2316a58244a99e7cbcb65d56e647 |

旧结果逐项引用（含来源与审计级别）：

尚无该项封存记录；缺失不视为通过，也不以零秒补齐。

旧代码、账本、停止、报告和计时表保全：

| 字段 | 值 |
| --- | --- |
| inherited_asset_hashes_not_rehashed | True |
| initial_engineering_stop_preserved | True |
| old_stops_preserved | True |
| passed | True |

## 3 授权、冻结内容与数据权限

用户授权本轮最多900秒活动并计入原累计，将累计先导上限调整为5700秒（95分钟）。完整轮累计28800秒（8小时）和预计门23040秒（6.4小时）不变；本轮不启动完整实验。

父账本继承累计活动4651.995934466395秒、累计先导4651.995936966414秒。旧IT1的915.395986566秒已经包含在父累计中，不能再重复计入，也不能从本轮起重置累计时钟。

任务仍为SS/VLESS/Trojan/VMess四TCP部署、30全局内容、四重复、480访问、六业务和五折内容隔离。特征为167维H96＋T11＋Q60；原CC1核/残差/必要可行域、M8云、12维delta、搜索、权重、槽位、尺度、正则和bias政策不变。原LR最大梯度≤1e-5及目标/梯度重放误差≤1e-10等门均未修改。

只消费允许C范围的已封存云、教师及目标依赖；历史P-Group的paired post仅comparison-only，新版匿名路径仍只读C-group-post。禁止实际H-pre、目标U训练两侧数值、query/H数值与业务评分；本轮不启用历史合同中封存后query-pre离线诊断权限。

合同：

| 字段 | 值 |
| --- | --- |
| activity_cap_seconds | 900 |
| approved_plan | plan/CMA1-IT1-RR1-safe-stop-audit-and-limited-resume-plan-20261021.md |
| approved_plan_sha256 | 63c49b301b51014846dc211ac1670b5f876f235c68505b346316b057e0c1392d |
| closeout_reserve_seconds | 120 |
| conservative_gate_seconds | 23040 |
| cooperative_stop_seconds | 780 |
| cumulative_pilot_cap_seconds | 5700 |
| date | 2026-10-21 |
| force_stop_seconds | 810 |
| full_cap_seconds | 28800 |
| full_restart_allowed | False |
| h_rule | max(0,new_AB-old_AB,new_BA-old_BA) |
| historical_access_audit_complete | False |
| model_loss_permissions_numeric_gates_unchanged | True |
| new_model_fits_allowed | False |
| no_clock_reset | True |
| parent_activity_seconds | 4651.995934 |
| parent_pilot_seconds | 4651.995937 |
| query_H_allowed | False |
| report_cutoff_seconds | 890 |
| run_id | 291a2316a58244a99e7cbcb65d56e647 |
| source_editing_not_runtime | True |
| target_U_numeric_allowed | False |
| version | CMA1-IT1-RR1-safe-limited-v1 |

## 4 R0—R5修复与实际执行记录

| 阶段 | 本轮工作 | 不执行 |
| --- | --- | --- |
| R0 | 校验16项引用、排除孤立序列、继承账本、固定8项清单 | 不重测旧16项、不重做72个LR风险 |
| R1 | 独立协调器、合作停止、实时父时钟、预算准入与收尾预留 | 不依赖终端Ctrl+C常规停止 |
| R2 | read-intent与实际访问分离，序列日志及持久回执提交 | 不以intent冒充已观察读取 |
| R3 | 合成资源/假时钟故障验收 | 不重复科学/CUDA数学研究 |
| R4 | 只补固定8项，AB/BA及三臂顺序不变 | 不生成云、不拟合模型、不改目标 |
| R5 | 合并、预计、报告及最终账本，随后停止 | 不promotion、不H/query预测、不启动全轮 |

工程/故障验收：

| 字段 | 值 |
| --- | --- |
| cuda_imported | False |
| model_fits | 0 |
| passed | True |
| run_id | 291a2316a58244a99e7cbcb65d56e647 |
| scientific_data_read | False |
| scope | stdlib control and API-journal checks, not OS-wide audit proof |
| seconds | 0.1255819 |

工程测试逐项：

尚无该项封存记录；缺失不视为通过，也不以零秒补齐。

实际阶段：

| file | passed | state | seconds | reason |
| --- | --- | --- | --- | --- |
| R0_recovery.json | True | 未封存 | 7.8083679 | 未封存 |
| R1_control.json | True | 未封存 | 7.99112 | 未封存 |
| R2_durable_audit.json | True | 未封存 | 7.9988603 | 未封存 |
| R3_CUDA_interface.json | True | 未封存 | 13.6122605 | 未封存 |
| R3_engineering.json | True | 未封存 | 8.0066139 | 未封存 |
| R5_metadata_merged.json | True | 未封存 | 13.7545288 | 未封存 |

异常或停止记录：

| file | passed | state | seconds | reason |
| --- | --- | --- | --- | --- |
| coordinator.json | 未封存 | 未封存 | 未封存 | RuntimeError: Worker TypeError: exchange() got multiple values for argument 'kind' |

## 5 安全停止、持续记账与访问回执

协调器拥有持续运行的单调时钟，覆盖导入、spawn、setup、数值、同步、哈希、日志、报告和封存；父子并发wall time不重复相加。每5秒及安全边界写账本，worker正常或异常退出都不等于协调器的封存工作结束。

总活动900秒、累计先导5700秒及完整累计28800秒同时检查；至少预留120秒收尾。到活动780秒不再开启新数值序列；作用域准入还需容纳该类完整保守工作量和收尾。合作停止等待当前安全序列提交，30秒无响应才升级隔离；未提交in-flight序列保持pending。约890秒前结束可推迟报告工作，不能为了文档强行越界。

每个序列先提交read-intent（只表示授权/计划），计时中保留原轻量实际访问收集，CUDA同步后提交实际事件增量、缓存、指纹与计时；协调器持久化journal并返回SHA回执后才允许下一序列。日志失败、IPC失败或回执校验失败停止，不把缺失写成零访问。所有审计fsync和汇总在原计时窗口外执行。

当前封存序列回执条数：0。新作用域获得访问资格仍以qualification与各回执共同通过为准，不能仅凭文件存在、worker退出码0或报告生成成功判定。

序列级回执：

尚无该项封存记录；缺失不视为通过，也不以零秒补齐。

## 6 计时边界、路径、缓存与兼容性

旧align_seconds已包含旧初始化，所以预算只新增同边界new−old净差，不直接叠加新版完整耗时。同一作用域第一轮AB（old→new），第二轮BA（new→old）；版本内三臂固定P-Align→P-GroupAlign→G-Align，不挑最快轮次，不在两版间插入97候选搜索，不逐臂清空缓存。

旧/新模块、teacher/target缓存及输出隔离；保持相同prepare后哈希状态。teacher应首次miss后两次hit，新版target为paired miss、anonymous miss、anonymous hit，consumer固定alignment。不清空OS缓存，不称真实磁盘cold；未改变原CUDA FP64路径与指纹规则。生产指纹仍在计时内，证书比较在窗口外。

逐臂缓存及指纹：

| version | arm | builds | teacher_cache_hit_true | teacher_cache_hit_false | teacher_cache_hit_missing | target_cache_hit_true | target_cache_hit_false | target_cache_hit_missing | fingerprint_verified_true | fingerprint_verified_false | fingerprint_verified_missing |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| new | G-Align | 32 | 32 | 0 | 0 | 32 | 0 | 0 | 32 | 0 | 0 |
| new | P-Align | 32 | 0 | 32 | 0 | 0 | 32 | 0 | 32 | 0 | 0 |
| new | P-GroupAlign | 32 | 32 | 0 | 0 | 0 | 32 | 0 | 32 | 0 | 0 |
| old | G-Align | 32 | 32 | 0 | 0 | 0 | 0 | 32 | 32 | 0 | 0 |
| old | P-Align | 32 | 0 | 32 | 0 | 0 | 0 | 32 | 32 | 0 | 0 |
| old | P-GroupAlign | 32 | 32 | 0 | 0 | 0 | 0 | 32 | 32 | 0 | 0 |

完整序列分层耗时：

| kind | version | sequences | seconds_mean | seconds_max | seconds_sum |
| --- | --- | --- | --- | --- | --- |
| outer | new | 16 | 11.12070322 | 11.2188827 | 177.9312516 |
| outer | old | 16 | 11.79414524 | 12.0585175 | 188.7063239 |
| source | new | 16 | 9.0225124 | 9.2433928 | 144.3601984 |
| source | old | 16 | 9.641209131 | 9.9337043 | 154.2593461 |

净增量分层：

| kind | scopes | h_seconds_sum | h_seconds_mean | h_seconds_max | h_zero |
| --- | --- | --- | --- | --- | --- |
| outer | 8 | 0 | 0 | 0 | 8 |
| source | 8 | 0 | 0 | 0 | 8 |

新增8项逐项结果（秒）：

尚无该项封存记录；缺失不视为通过，也不以零秒补齐。

完整24项合并表（秒）：

| role_id | kind | role_target | query_deployment | old_AB | new_AB | delta_AB | old_BA | new_BA | delta_BA | h_seconds | historical_access_audit_complete | measured_in_run |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| source/f0/shadowsocks/G0/i0/vless | source | shadowsocks | vless | 9.7213113 | 8.9914003 | -0.729911 | 9.6172451 | 8.9527149 | -0.6645302 | 0 | False | outputs/c-mean-task-alignment-20261020/rr1-it1-01 |
| main/f0/shadowsocks/G0/outer | outer | shadowsocks | shadowsocks | 12.0585175 | 11.2080579 | -0.8504596 | 11.8647658 | 11.180062 | -0.6847038 | 0 | False | outputs/c-mean-task-alignment-20261020/rr1-it1-01 |
| source/f0/shadowsocks/G1/i0/vless | source | shadowsocks | vless | 9.6505671 | 9.0362337 | -0.6143334 | 9.9337043 | 9.1287683 | -0.804936 | 0 | False | outputs/c-mean-task-alignment-20261020/rr1-it1-01 |
| main/f0/shadowsocks/G1/outer | outer | shadowsocks | shadowsocks | 12.0418605 | 11.2132971 | -0.8285634 | 11.7503992 | 11.1492376 | -0.6011616 | 0 | False | outputs/c-mean-task-alignment-20261020/rr1-it1-01 |
| source/f0/shadowsocks/G2/i0/vless | source | shadowsocks | vless | 9.6081591 | 9.0066308 | -0.6015283 | 9.4907228 | 8.9058553 | -0.5848675 | 0 | False | outputs/c-mean-task-alignment-20261020/rr1-it1-01 |
| main/f0/shadowsocks/G2/outer | outer | shadowsocks | shadowsocks | 11.7716582 | 11.0744041 | -0.6972541 | 11.804482 | 11.2188827 | -0.5855993 | 0 | False | outputs/c-mean-task-alignment-20261020/rr1-it1-01 |
| source/f0/vless/G0/i0/trojan | source | vless | trojan | 9.5116852 | 9.0074117 | -0.5042735 | 9.6074026 | 8.9587658 | -0.6486368 | 0 | False | outputs/c-mean-task-alignment-20261020/rr1-it1-01 |
| main/f0/vless/G0/outer | outer | vless | vless | 11.7515705 | 11.0259934 | -0.7255771 | 11.6154828 | 11.1914027 | -0.4240801 | 0 | False | outputs/c-mean-task-alignment-20261020/rr1-it1-01 |
| source/f0/vless/G1/i0/trojan | source | vless | trojan | 9.668116 | 9.0073592 | -0.6607568 | 9.6793045 | 9.0189164 | -0.6603881 | 0 | False | outputs/c-mean-task-alignment-20261020/rr1-it1-01 |
| main/f0/vless/G1/outer | outer | vless | vless | 11.708996 | 11.0804515 | -0.6285445 | 11.8867936 | 11.0434495 | -0.8433441 | 0 | False | outputs/c-mean-task-alignment-20261020/rr1-it1-01 |
| source/f0/vless/G2/i0/trojan | source | vless | trojan | 9.7800194 | 9.2433928 | -0.5366266 | 9.7094244 | 8.9797732 | -0.7296512 | 0 | False | outputs/c-mean-task-alignment-20261020/rr1-it1-01 |
| main/f0/vless/G2/outer | outer | vless | vless | 11.7252755 | 11.1285619 | -0.5967136 | 11.604419 | 11.0744692 | -0.5299498 | 0 | False | outputs/c-mean-task-alignment-20261020/rr1-it1-01 |
| source/f0/trojan/G0/i0/vmess | source | trojan | vmess | 9.4637232 | 8.9186408 | -0.5450824 | 9.6057953 | 9.001079 | -0.6047163 | 0 | False | outputs/c-mean-task-alignment-20261020/rr1-it1-01 |
| main/f0/trojan/G0/outer | outer | trojan | trojan | 11.7199035 | 11.0850293 | -0.6348742 | 11.6981319 | 10.9639108 | -0.7342211 | 0 | False | outputs/c-mean-task-alignment-20261020/rr1-it1-01 |
| source/f0/trojan/G1/i0/vmess | source | trojan | vmess | 9.5631418 | 9.1477562 | -0.4153856 | 9.649024 | 9.0555 | -0.593524 | 0 | False | outputs/c-mean-task-alignment-20261020/rr1-it1-01 |
| main/f0/trojan/G1/outer | outer | trojan | trojan | 11.8724905 | 11.2185899 | -0.6539006 | 11.8315774 | 11.075452 | -0.7561254 | 0 | False | outputs/c-mean-task-alignment-20261020/rr1-it1-01 |

role_target是角色组织字段，query_deployment是源内伪目标实际部署，两者不能混称某协议测试成绩。本轮没有任何业务评分，不能由计时结果推导F1或业务收益。

48个有效配对：

| role_id | kind | round | order | old_seconds | new_seconds | signed_delta | measured_in_run |
| --- | --- | --- | --- | --- | --- | --- | --- |
| source/f0/shadowsocks/G0/i0/vless | source | AB | old-new | 9.7213113 | 8.9914003 | -0.729911 | outputs/c-mean-task-alignment-20261020/rr1-it1-01 |
| source/f0/shadowsocks/G0/i0/vless | source | BA | new-old | 9.6172451 | 8.9527149 | -0.6645302 | outputs/c-mean-task-alignment-20261020/rr1-it1-01 |
| main/f0/shadowsocks/G0/outer | outer | AB | old-new | 12.0585175 | 11.2080579 | -0.8504596 | outputs/c-mean-task-alignment-20261020/rr1-it1-01 |
| main/f0/shadowsocks/G0/outer | outer | BA | new-old | 11.8647658 | 11.180062 | -0.6847038 | outputs/c-mean-task-alignment-20261020/rr1-it1-01 |
| source/f0/shadowsocks/G1/i0/vless | source | AB | old-new | 9.6505671 | 9.0362337 | -0.6143334 | outputs/c-mean-task-alignment-20261020/rr1-it1-01 |
| source/f0/shadowsocks/G1/i0/vless | source | BA | new-old | 9.9337043 | 9.1287683 | -0.804936 | outputs/c-mean-task-alignment-20261020/rr1-it1-01 |
| main/f0/shadowsocks/G1/outer | outer | AB | old-new | 12.0418605 | 11.2132971 | -0.8285634 | outputs/c-mean-task-alignment-20261020/rr1-it1-01 |
| main/f0/shadowsocks/G1/outer | outer | BA | new-old | 11.7503992 | 11.1492376 | -0.6011616 | outputs/c-mean-task-alignment-20261020/rr1-it1-01 |
| source/f0/shadowsocks/G2/i0/vless | source | AB | old-new | 9.6081591 | 9.0066308 | -0.6015283 | outputs/c-mean-task-alignment-20261020/rr1-it1-01 |
| source/f0/shadowsocks/G2/i0/vless | source | BA | new-old | 9.4907228 | 8.9058553 | -0.5848675 | outputs/c-mean-task-alignment-20261020/rr1-it1-01 |
| main/f0/shadowsocks/G2/outer | outer | AB | old-new | 11.7716582 | 11.0744041 | -0.6972541 | outputs/c-mean-task-alignment-20261020/rr1-it1-01 |
| main/f0/shadowsocks/G2/outer | outer | BA | new-old | 11.804482 | 11.2188827 | -0.5855993 | outputs/c-mean-task-alignment-20261020/rr1-it1-01 |
| source/f0/vless/G0/i0/trojan | source | AB | old-new | 9.5116852 | 9.0074117 | -0.5042735 | outputs/c-mean-task-alignment-20261020/rr1-it1-01 |
| source/f0/vless/G0/i0/trojan | source | BA | new-old | 9.6074026 | 8.9587658 | -0.6486368 | outputs/c-mean-task-alignment-20261020/rr1-it1-01 |
| main/f0/vless/G0/outer | outer | AB | old-new | 11.7515705 | 11.0259934 | -0.7255771 | outputs/c-mean-task-alignment-20261020/rr1-it1-01 |
| main/f0/vless/G0/outer | outer | BA | new-old | 11.6154828 | 11.1914027 | -0.4240801 | outputs/c-mean-task-alignment-20261020/rr1-it1-01 |
| source/f0/vless/G1/i0/trojan | source | AB | old-new | 9.668116 | 9.0073592 | -0.6607568 | outputs/c-mean-task-alignment-20261020/rr1-it1-01 |
| source/f0/vless/G1/i0/trojan | source | BA | new-old | 9.6793045 | 9.0189164 | -0.6603881 | outputs/c-mean-task-alignment-20261020/rr1-it1-01 |
| main/f0/vless/G1/outer | outer | AB | old-new | 11.708996 | 11.0804515 | -0.6285445 | outputs/c-mean-task-alignment-20261020/rr1-it1-01 |
| main/f0/vless/G1/outer | outer | BA | new-old | 11.8867936 | 11.0434495 | -0.8433441 | outputs/c-mean-task-alignment-20261020/rr1-it1-01 |
| source/f0/vless/G2/i0/trojan | source | AB | old-new | 9.7800194 | 9.2433928 | -0.5366266 | outputs/c-mean-task-alignment-20261020/rr1-it1-01 |
| source/f0/vless/G2/i0/trojan | source | BA | new-old | 9.7094244 | 8.9797732 | -0.7296512 | outputs/c-mean-task-alignment-20261020/rr1-it1-01 |
| main/f0/vless/G2/outer | outer | AB | old-new | 11.7252755 | 11.1285619 | -0.5967136 | outputs/c-mean-task-alignment-20261020/rr1-it1-01 |
| main/f0/vless/G2/outer | outer | BA | new-old | 11.604419 | 11.0744692 | -0.5299498 | outputs/c-mean-task-alignment-20261020/rr1-it1-01 |
| source/f0/trojan/G0/i0/vmess | source | AB | old-new | 9.4637232 | 8.9186408 | -0.5450824 | outputs/c-mean-task-alignment-20261020/rr1-it1-01 |
| source/f0/trojan/G0/i0/vmess | source | BA | new-old | 9.6057953 | 9.001079 | -0.6047163 | outputs/c-mean-task-alignment-20261020/rr1-it1-01 |
| main/f0/trojan/G0/outer | outer | AB | old-new | 11.7199035 | 11.0850293 | -0.6348742 | outputs/c-mean-task-alignment-20261020/rr1-it1-01 |
| main/f0/trojan/G0/outer | outer | BA | new-old | 11.6981319 | 10.9639108 | -0.7342211 | outputs/c-mean-task-alignment-20261020/rr1-it1-01 |
| source/f0/trojan/G1/i0/vmess | source | AB | old-new | 9.5631418 | 9.1477562 | -0.4153856 | outputs/c-mean-task-alignment-20261020/rr1-it1-01 |
| source/f0/trojan/G1/i0/vmess | source | BA | new-old | 9.649024 | 9.0555 | -0.593524 | outputs/c-mean-task-alignment-20261020/rr1-it1-01 |
| main/f0/trojan/G1/outer | outer | AB | old-new | 11.8724905 | 11.2185899 | -0.6539006 | outputs/c-mean-task-alignment-20261020/rr1-it1-01 |
| main/f0/trojan/G1/outer | outer | BA | new-old | 11.8315774 | 11.075452 | -0.7561254 | outputs/c-mean-task-alignment-20261020/rr1-it1-01 |

\[\Delta_{i,k}=t^{new}_{i,k}-t^{old}_{i,k},\qquad h_i=\max(0,\Delta_{i,AB},\Delta_{i,BA}).\]

h是两次有符号净差的非负最大值，不是新版初始化总耗时，也不是置信上界。缺失作用域不填均值/零；旧16项的h不重新估计，也不外推给新8项。

## 7 活动账本、收尾与预算验收

- 当前已封存本轮活动观测：13.762625秒（0.229377分钟；0.003823小时）。
- 累计活动观测：4665.758559秒（77.762643分钟；1.296044小时）。
- 累计先导观测：4665.758562秒（77.762643分钟；1.296044小时）。
- 以上为报告读取账本时的观测点，可能早于最后原子提交；最终cost-ledger与finalization receipt为权威。
- 不使用任意固定5秒冻结整个收尾；报告、同步、封存的实际成本仍由父协调器持续采样。若最后提交存在尚未采样区间，必须在finalization中明确边界，不能将报告快照冒充精确退出秒数。

账本字段：

| 字段 | 值 |
| --- | --- |
| accounting | One live parent monotonic interval, no parent/child double charging |
| activity_cap_seconds | 900 |
| activity_seconds | 4665.758559 |
| completed_new_scopes | 0 |
| conservative_gate_seconds | 23040 |
| coordinator_pid | 25408 |
| full_cap_seconds | 28800 |
| parent_activity_seconds | 4651.995934 |
| parent_pilot_seconds | 4651.995937 |
| pilot_cap_seconds | 5700 |
| pilot_seconds | 4665.758562 |
| prior_launcher_tool_window_seconds_charged | 5.0521388 |
| rr1_activity_seconds | 13.762625 |
| run_id | 291a2316a58244a99e7cbcb65d56e647 |
| snapshot_precedes_last_commit | True |
| snapshot_unix | 1792550704 |
| stage | R5_metadata_merged |
| state | closing |

最终封存回执（若尚未生成，则本报告不声称最终预算已通过）：

尚无该项封存记录；缺失不视为通过，也不以零秒补齐。

本轮没有训练吞吐实验。文件哈希、I/O、CPU准备和CUDA聚合混合wall time，不通过额外并发或额外预热改变原匹配计时语义。

## 8 完整实验预计与尚待批准的预算建议

登记公式及既有计时行保持不变：

\[b_i=t^{old}_{i,OOF}+t^{old}_{i,align}+t^{C1}_{i,material},\qquad t_i=b_i+h_i.\]

\[D=108(1.5)\max_{source}t_i+48(1.5)\max_{outer}t_i.\]

\[\widehat T_{registered}=A_{end}+D+(1800+0.25D).\]

108及48为剩余source/outer作用域，本轮没有执行它们。原1.5系数和1800＋0.25D预留不因超门而调整。剩余预计为D＋1800＋0.25D，不能再把历史/本轮活动重复执行或加一次。

\[E_{diag}=120\max_{source}h_i+60\max_{outer}h_i,\qquad \widehat T_{envelope}=\widehat T_{registered}+E_{diag}.\]

额外包络可能与原预留重叠；它不是M64全流程实测。LR、未来难角色、I/O、预测、评分、报告等并未全部逐项测量，因此即使24项初始化输入补齐，all_runtime_components_measured仍为false。该预计是登记规划量，不保证实际墙钟。

预算明细：

| 字段 | 值 |
| --- | --- |
| accounting_observation | merge_and_estimate invocation; final ledger includes subsequent closeout |
| activity_seconds | 4665.712565 |
| all_runtime_components_measured | False |
| budget_revision_approved | False |
| complete | False |
| full_restart_allowed | False |
| historical_16_scope_access_audit_complete | False |
| new_8_scope_access_audit_complete | False |
| new_model_fits | 0 |
| old_conservative_gate_hours | 6.4 |
| old_full_cap_hours | 8 |
| passed | False |
| pilot_seconds | 4665.712567 |
| registered_estimate_inputs_complete | False |
| status | limited_timing_stopped_pending |
| target_init_inputs_complete | False |
| timing_seconds | 13.7166305 |
| version | CMA1-IT1-RR1-estimate-v1 |

分层外推：

尚无该项封存记录；缺失不视为通过，也不以零秒补齐。

现行门检查：

| 字段 | 值 |
| --- | --- |
| activity_within15min | True |
| cumulative_full_activity_within8h | True |
| cumulative_pilot_within95min | True |
| old_6p4_hour_estimate_passed | False |

\[B_{request}=0.5\left\lceil2\frac{\widehat T_{envelope}(hours)}{0.8}\right\rceil\;hours,\quad G_{request}=0.8B_{request}.\]

建议的追加可用活动为B_request减最终累计实耗，不是从零重置完整轮。新预算与预计门仅为申请建议，原8小时/6.4小时仍约束执行。无论预算建议落在哪一档，都不自动启动完整实验。

预算原因：

尚无该项封存记录；缺失不视为通过，也不以零秒补齐。

## 9 结项判定与下一决策点

应独立区分：计时输入是否补齐、新8项访问回执是否完整、旧文件是否保全、本轮900秒与累计95分钟是否通过、原完整8小时/6.4小时门是否通过，以及用户是否批准完整恢复。前五者中的任一文件存在都不代替其余条件。

若24项完成可将target_init_inputs_complete及registered_estimate_inputs_complete记为true，同时继续保持historical_16_scope_access_audit_complete=false、all_runtime_components_measured=false、full_restart_allowed=false。未齐则保留精确pending，不由报告自动补齐资格。

本轮只提供有限工程/计时证据，没有新的F1、CE、Brier、混淆矩阵或分类贡献结论；不会重写旧结果，也不把历史数据的内部复核称为外部盲测。下一步需用户另行确认累计预算及完整恢复合同。

## 10 产物索引

- 当前仓库：`F:\Program\VSCode\MyGit\ProxyAnalysis`。
- 本轮输出：`F:\Program\VSCode\MyGit\ProxyAnalysis\outputs\c-mean-task-alignment-20261020\it1-rr1-02`。
- 详细报告：`F:\Program\VSCode\MyGit\ProxyAnalysis\docs\c-mean-task-alignment\rr1\it1\recovery-rr1\attempt-02\complete-report-20261021.md`。
- 断点与保全：manifests/contract.json、reuse-16.json、preserved.json、qualification.json。
- 控制与访问：engineering/control-audit-tests.json、audits/sequence-receipts.json及序列journal/intent。
- 计时：timings/new-scope-summary.parquet、scope-summary.parquet、pairs.parquet、sequences.parquet、arms.parquet。
- 预算与收尾：cost-ledger.json、budget/estimate.json、finalization.json、stages/、failures/。
