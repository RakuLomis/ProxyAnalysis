# CMA1-RR1-C1：有限材料续跑与原风险核验完整报告

日期：2026年10月21日。本报告只整理C0—C4元数据证据；不是新的分类训练、完整业务评价或恢复授权。

## 1 结论摘要

- 当前记录状态：`material_qualification_complete_full_budget_not_approved`。
- 逐臂决定记录：72/72；显式材料通过记录：72/72。
- 预定范围为复用已有16作用域/48个LR核验，仅补剩余8作用域/24个LR的材料与原风险核验。
- 本次禁止重新训练LR、重新拟合真实Ridge、重新搜索delta和重新构建目标；新拟合数须以封存证据核对，不把旧模型引用计为新训练。
- 完整轮8小时活动上限与6.4小时预计门保持原样；无论材料资格结果如何，本轮结项后均停止，不自动重启完整实验。

恢复资格记录：

| field | value |
| --- | --- |
| H_reads | 0 |
| budget_gate_passed | False |
| endpoint_qualification_complete | True |
| full_cost_estimate_complete | False |
| full_restart_allowed | False |
| new_LR_fits | 0 |
| new_raw_Ridge_fits | 0 |
| passed | False |
| pending | 0 |
| qualified_endpoints | 72 |
| query_reads | 0 |
| ready_for_full_resume | False |
| ready_for_resume | False |
| status | material_qualification_complete_full_budget_not_approved |
| target_U_numeric_reads | 0 |

## 2 历史链与本次授权

原CMA1在P2预计预算门停止；RR1在R3累计修复20分钟上限停止。两次停止均保留，不将新预算授权倒写成旧运行原本通过。

本次独立新增C1最多1200秒活动，计入原累计；累计先导上限由3600秒明确改为4800秒。原RR1的1200秒历史子上限不改，全轮上限28800秒及预计门23040秒不变。

本次恢复合同：

| field | value |
| --- | --- |
| H_reads_allowed | False |
| RR1_contract_sha256 | 556eb52220dc477c76c708367277dec8268caadf632f69927157b29dd3465b4f |
| authorization | User approved C0-C4, added20min, cumulativepilot80min; no full |
| conservative_gate | 23040 |
| continuation_cap | 1200 |
| date | 2026-10-21 |
| full_cap | 28800 |
| full_restart_allowed | False |
| new_training_allowed | False |
| numeric_gates_unchanged | True |
| parent_contract_sha256 | 8449940ca00a8ec2f5a167885233d9e9dc230c358321ad4c04e704e4fb031a58 |
| pilot_cap | 4800 |
| plan | plan/CMA1-RR1-C1-limited-material-risk-continuation-plan-20261020.md |
| plan_sha256 | 307729e849121a581b632b954afb4acc0ad687a53e0a4e40522ad810d427a014 |
| query_reads_allowed | False |
| science_unchanged | True |
| target_U_numeric_allowed | False |
| version | CMA1-RR1-C1-v1 |

继承账本：

| field | value |
| --- | --- |
| accounting | all execution, imports, hashes, CUDA, sealing and reporting; source editing not execution activity |
| conservative_gate | 23040 |
| cumulative_pilot_cap | 4800 |
| full_cap | 28800 |
| new_activity_cap | 1200 |
| old_RR1_stop_not_reset | True |
| old_pilot_cap | 3600 |

旧停止保全核验：

| field | value |
| --- | --- |
| old_stops_preserved | True |
| passed | True |
| scope | stops,ledgers,reports,parent code and consumed certificates |

## 3 冻结的实验设计、模型与权限

原任务包含SS、VLESS、Trojan、VMess四TCP部署、30个全局内容、每内容4次重复、480访问和23,566对共同有效排他TCP连接；仍是六个domain×activity业务、五折全局内容隔离、60正式角色与120源内任务。本先导仅固定f0的12源内作用域和12正式作用域，每作用域三个校正臂，共72个LR端点，不能误写成完成60角色或完整H。

| 臂 | 生成关系 | C目标 | 本次处理 |
| --- | --- | --- | --- |
| P-Align | 原P核 | paired，C-paired的post字段 | 引用已核验目标/delta，材料和风险兼容核验 |
| P-GroupAlign | 原P核 | anonymous，独立C-group-post袋 | 不回退到C-paired取数，不换成G核 |
| G-Align | 原G核 | anonymous，独立C-group-post袋 | 同一原风险门核验 |

167维表示仍为H96＋T11＋Q60。保留12维delta及[-0.25,0.25]范围、M8、原seed、残差/必要可行域、97候选与48次坐标决策、内容和四重复等权，以及原分类槽位/质量、尺度与t、0.0005(1+t)||W||²和bias不惩罚。本次不重新优化以上对象。

CUDA float64风险重放继续要求原坐标最大梯度≤1e-5、独立目标和梯度重放误差≤1e-10；材料必须逐值保持完整x/y/mass/mu/scale/t及行顺序，不能以预测相同或误差很小替代bit-exact。

本次只允许原源库与目标C训练加工包。实际H-pre、目标U训练两侧数值、PCAP/native扫描，以及全部query/H数值包均不开放；封存后的query-pre离线诊断权限也没有在此次有限续跑中启用。元数据审计不是操作系统级隔离证明。

## 4 C0—C4实施步骤与工程验收

| 阶段 | 固定工作 | 明确不做 |
| --- | --- | --- |
| C0 | 哈希核对历史封存与实际消费依赖，确认48已通过/24待办 | 不重做全部10,800资产扫描或目标搜索 |
| C1 | 合成续跑/跳过/预算/封存接口测试 | 不重复已通过的CUDA数学和目标测试 |
| C2 | 按固定顺序重放剩余8作用域材料及原3臂LR风险，保留原4冻结参照口径 | 不拟合新参数或自动回退隐藏不一致 |
| C3 | 合并48继承＋24新增资格，保留16旧＋8新冷计时来源 | 不把旧证书改名为新计算，不创建全轮模型封存 |
| C4 | 预计/预算与详细报告，封存停止 | 不启动剩余156作用域或query/H评价 |

新接口测试：

| field | value |
| --- | --- |
| passed | True |
| synthetic_only | True |

版本差异：

| field | value |
| --- | --- |
| model_loss_data_permissions_numeric_threshold_changes | False |
| original_sources_unchanged | True |
| passed | True |

阶段实际记录：

| file | passed | seconds | state |
| --- | --- | --- | --- |
| C0_resume_evidence.json | True | 8.1487582 | — |
| C1_resume_interface.json | True | 0.0103573 | — |
| C2_remaining_materials.json | True | 297.339375 | — |
| C3_merge_qualification.json | True | 3.4160527 | — |
| C4_budget_closeout.json | True | 0.6949017 | — |

异常/停止记录：

尚无该项封存记录；缺失不视为通过。

继承资格引用摘要：

| field | value |
| --- | --- |
| numerical_recomputation | False |
| passed | True |
| reused_LR_count | 48 |

固定待办清单摘要：

| field | value |
| --- | --- |
| LR_count | 0 |
| initial_LR_count | 24 |

## 5 逐臂材料、来源与原风险结果

本次的“新增24”是24份材料与原风险核验证据，不是24个新训练模型。已通过48份引用仍属于RR1原测量；C1新证书不能改变旧模型文件、delta或风险定义。

| kind | arm | status | endpoints |
| --- | --- | --- | --- |
| outer | G-Align | reused_exact | 12 |
| outer | P-Align | reused_exact | 12 |
| outer | P-GroupAlign | replay_verified | 12 |
| source | G-Align | reused_exact | 12 |
| source | P-Align | reused_exact | 12 |
| source | P-GroupAlign | replay_verified | 12 |

逐臂独立风险极值：

| arm | endpoints | risk_evidence_present | max_gradient_maximum | objective_replay_error_maximum | gradient_replay_error_maximum |
| --- | --- | --- | --- | --- | --- |
| G-Align | 24 | 24 | 9.93244671e-06 | 1.11022302e-16 | 1.38777878e-15 |
| P-Align | 24 | 24 | 9.99484489e-06 | 2.77555756e-17 | 4.96130914e-16 |
| P-GroupAlign | 24 | 24 | 9.93469225e-06 | 5.55111512e-17 | 4.44400918e-16 |

风险证据缺失时显示缺失，不据旧complete推定验收通过。

完整逐端点索引：

| role_id | kind | arm | status | material_verified | certificate_source | measured_in_run | physical_LR_fits | certificate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| source/f0/shadowsocks/G0/i0/vless | source | P-Align | reused_exact | True | outputs/c-mean-task-alignment-20261020/rr1-01/compatibility/source/f0/shadowsocks/G0/i0/vless/P-Align.json | outputs/c-mean-task-alignment-20261020/rr1-01 | 0 | outputs/c-mean-task-alignment-20261020/rr1-01/compatibility/source/f0/shadowsocks/G0/i0/vless/P-Align.json |
| source/f0/shadowsocks/G0/i0/vless | source | P-GroupAlign | replay_verified | True | outputs/c-mean-task-alignment-20261020/rr1-01/compatibility/source/f0/shadowsocks/G0/i0/vless/P-GroupAlign.json | outputs/c-mean-task-alignment-20261020/rr1-01 | 0 | outputs/c-mean-task-alignment-20261020/rr1-01/compatibility/source/f0/shadowsocks/G0/i0/vless/P-GroupAlign.json |
| source/f0/shadowsocks/G0/i0/vless | source | G-Align | reused_exact | True | outputs/c-mean-task-alignment-20261020/rr1-01/compatibility/source/f0/shadowsocks/G0/i0/vless/G-Align.json | outputs/c-mean-task-alignment-20261020/rr1-01 | 0 | outputs/c-mean-task-alignment-20261020/rr1-01/compatibility/source/f0/shadowsocks/G0/i0/vless/G-Align.json |
| source/f0/shadowsocks/G1/i0/vless | source | P-Align | reused_exact | True | outputs/c-mean-task-alignment-20261020/rr1-01/compatibility/source/f0/shadowsocks/G1/i0/vless/P-Align.json | outputs/c-mean-task-alignment-20261020/rr1-01 | 0 | outputs/c-mean-task-alignment-20261020/rr1-01/compatibility/source/f0/shadowsocks/G1/i0/vless/P-Align.json |
| source/f0/shadowsocks/G1/i0/vless | source | P-GroupAlign | replay_verified | True | outputs/c-mean-task-alignment-20261020/rr1-01/compatibility/source/f0/shadowsocks/G1/i0/vless/P-GroupAlign.json | outputs/c-mean-task-alignment-20261020/rr1-01 | 0 | outputs/c-mean-task-alignment-20261020/rr1-01/compatibility/source/f0/shadowsocks/G1/i0/vless/P-GroupAlign.json |
| source/f0/shadowsocks/G1/i0/vless | source | G-Align | reused_exact | True | outputs/c-mean-task-alignment-20261020/rr1-01/compatibility/source/f0/shadowsocks/G1/i0/vless/G-Align.json | outputs/c-mean-task-alignment-20261020/rr1-01 | 0 | outputs/c-mean-task-alignment-20261020/rr1-01/compatibility/source/f0/shadowsocks/G1/i0/vless/G-Align.json |
| source/f0/shadowsocks/G2/i0/vless | source | P-Align | reused_exact | True | outputs/c-mean-task-alignment-20261020/rr1-01/compatibility/source/f0/shadowsocks/G2/i0/vless/P-Align.json | outputs/c-mean-task-alignment-20261020/rr1-01 | 0 | outputs/c-mean-task-alignment-20261020/rr1-01/compatibility/source/f0/shadowsocks/G2/i0/vless/P-Align.json |
| source/f0/shadowsocks/G2/i0/vless | source | P-GroupAlign | replay_verified | True | outputs/c-mean-task-alignment-20261020/rr1-01/compatibility/source/f0/shadowsocks/G2/i0/vless/P-GroupAlign.json | outputs/c-mean-task-alignment-20261020/rr1-01 | 0 | outputs/c-mean-task-alignment-20261020/rr1-01/compatibility/source/f0/shadowsocks/G2/i0/vless/P-GroupAlign.json |
| source/f0/shadowsocks/G2/i0/vless | source | G-Align | reused_exact | True | outputs/c-mean-task-alignment-20261020/rr1-01/compatibility/source/f0/shadowsocks/G2/i0/vless/G-Align.json | outputs/c-mean-task-alignment-20261020/rr1-01 | 0 | outputs/c-mean-task-alignment-20261020/rr1-01/compatibility/source/f0/shadowsocks/G2/i0/vless/G-Align.json |
| source/f0/vless/G0/i0/trojan | source | P-Align | reused_exact | True | outputs/c-mean-task-alignment-20261020/rr1-01/compatibility/source/f0/vless/G0/i0/trojan/P-Align.json | outputs/c-mean-task-alignment-20261020/rr1-01 | 0 | outputs/c-mean-task-alignment-20261020/rr1-01/compatibility/source/f0/vless/G0/i0/trojan/P-Align.json |
| source/f0/vless/G0/i0/trojan | source | P-GroupAlign | replay_verified | True | outputs/c-mean-task-alignment-20261020/rr1-01/compatibility/source/f0/vless/G0/i0/trojan/P-GroupAlign.json | outputs/c-mean-task-alignment-20261020/rr1-01 | 0 | outputs/c-mean-task-alignment-20261020/rr1-01/compatibility/source/f0/vless/G0/i0/trojan/P-GroupAlign.json |
| source/f0/vless/G0/i0/trojan | source | G-Align | reused_exact | True | outputs/c-mean-task-alignment-20261020/rr1-01/compatibility/source/f0/vless/G0/i0/trojan/G-Align.json | outputs/c-mean-task-alignment-20261020/rr1-01 | 0 | outputs/c-mean-task-alignment-20261020/rr1-01/compatibility/source/f0/vless/G0/i0/trojan/G-Align.json |
| source/f0/vless/G1/i0/trojan | source | P-Align | reused_exact | True | outputs/c-mean-task-alignment-20261020/rr1-01/compatibility/source/f0/vless/G1/i0/trojan/P-Align.json | outputs/c-mean-task-alignment-20261020/rr1-01 | 0 | outputs/c-mean-task-alignment-20261020/rr1-01/compatibility/source/f0/vless/G1/i0/trojan/P-Align.json |
| source/f0/vless/G1/i0/trojan | source | P-GroupAlign | replay_verified | True | outputs/c-mean-task-alignment-20261020/rr1-01/compatibility/source/f0/vless/G1/i0/trojan/P-GroupAlign.json | outputs/c-mean-task-alignment-20261020/rr1-01 | 0 | outputs/c-mean-task-alignment-20261020/rr1-01/compatibility/source/f0/vless/G1/i0/trojan/P-GroupAlign.json |
| source/f0/vless/G1/i0/trojan | source | G-Align | reused_exact | True | outputs/c-mean-task-alignment-20261020/rr1-01/compatibility/source/f0/vless/G1/i0/trojan/G-Align.json | outputs/c-mean-task-alignment-20261020/rr1-01 | 0 | outputs/c-mean-task-alignment-20261020/rr1-01/compatibility/source/f0/vless/G1/i0/trojan/G-Align.json |
| source/f0/vless/G2/i0/trojan | source | P-Align | reused_exact | True | outputs/c-mean-task-alignment-20261020/rr1-01/compatibility/source/f0/vless/G2/i0/trojan/P-Align.json | outputs/c-mean-task-alignment-20261020/rr1-01 | 0 | outputs/c-mean-task-alignment-20261020/rr1-01/compatibility/source/f0/vless/G2/i0/trojan/P-Align.json |
| source/f0/vless/G2/i0/trojan | source | P-GroupAlign | replay_verified | True | outputs/c-mean-task-alignment-20261020/rr1-01/compatibility/source/f0/vless/G2/i0/trojan/P-GroupAlign.json | outputs/c-mean-task-alignment-20261020/rr1-01 | 0 | outputs/c-mean-task-alignment-20261020/rr1-01/compatibility/source/f0/vless/G2/i0/trojan/P-GroupAlign.json |
| source/f0/vless/G2/i0/trojan | source | G-Align | reused_exact | True | outputs/c-mean-task-alignment-20261020/rr1-01/compatibility/source/f0/vless/G2/i0/trojan/G-Align.json | outputs/c-mean-task-alignment-20261020/rr1-01 | 0 | outputs/c-mean-task-alignment-20261020/rr1-01/compatibility/source/f0/vless/G2/i0/trojan/G-Align.json |
| source/f0/trojan/G0/i0/vmess | source | P-Align | reused_exact | True | outputs/c-mean-task-alignment-20261020/rr1-01/compatibility/source/f0/trojan/G0/i0/vmess/P-Align.json | outputs/c-mean-task-alignment-20261020/rr1-01 | 0 | outputs/c-mean-task-alignment-20261020/rr1-01/compatibility/source/f0/trojan/G0/i0/vmess/P-Align.json |
| source/f0/trojan/G0/i0/vmess | source | P-GroupAlign | replay_verified | True | outputs/c-mean-task-alignment-20261020/rr1-01/compatibility/source/f0/trojan/G0/i0/vmess/P-GroupAlign.json | outputs/c-mean-task-alignment-20261020/rr1-01 | 0 | outputs/c-mean-task-alignment-20261020/rr1-01/compatibility/source/f0/trojan/G0/i0/vmess/P-GroupAlign.json |
| source/f0/trojan/G0/i0/vmess | source | G-Align | reused_exact | True | outputs/c-mean-task-alignment-20261020/rr1-01/compatibility/source/f0/trojan/G0/i0/vmess/G-Align.json | outputs/c-mean-task-alignment-20261020/rr1-01 | 0 | outputs/c-mean-task-alignment-20261020/rr1-01/compatibility/source/f0/trojan/G0/i0/vmess/G-Align.json |
| source/f0/trojan/G1/i0/vmess | source | P-Align | reused_exact | True | outputs/c-mean-task-alignment-20261020/rr1-01/compatibility/source/f0/trojan/G1/i0/vmess/P-Align.json | outputs/c-mean-task-alignment-20261020/rr1-01 | 0 | outputs/c-mean-task-alignment-20261020/rr1-01/compatibility/source/f0/trojan/G1/i0/vmess/P-Align.json |
| source/f0/trojan/G1/i0/vmess | source | P-GroupAlign | replay_verified | True | outputs/c-mean-task-alignment-20261020/rr1-01/compatibility/source/f0/trojan/G1/i0/vmess/P-GroupAlign.json | outputs/c-mean-task-alignment-20261020/rr1-01 | 0 | outputs/c-mean-task-alignment-20261020/rr1-01/compatibility/source/f0/trojan/G1/i0/vmess/P-GroupAlign.json |
| source/f0/trojan/G1/i0/vmess | source | G-Align | reused_exact | True | outputs/c-mean-task-alignment-20261020/rr1-01/compatibility/source/f0/trojan/G1/i0/vmess/G-Align.json | outputs/c-mean-task-alignment-20261020/rr1-01 | 0 | outputs/c-mean-task-alignment-20261020/rr1-01/compatibility/source/f0/trojan/G1/i0/vmess/G-Align.json |
| source/f0/trojan/G2/i0/vmess | source | P-Align | reused_exact | True | outputs/c-mean-task-alignment-20261020/rr1-01/compatibility/source/f0/trojan/G2/i0/vmess/P-Align.json | outputs/c-mean-task-alignment-20261020/rr1-01 | 0 | outputs/c-mean-task-alignment-20261020/rr1-01/compatibility/source/f0/trojan/G2/i0/vmess/P-Align.json |
| source/f0/trojan/G2/i0/vmess | source | P-GroupAlign | replay_verified | True | outputs/c-mean-task-alignment-20261020/rr1-01/compatibility/source/f0/trojan/G2/i0/vmess/P-GroupAlign.json | outputs/c-mean-task-alignment-20261020/rr1-01 | 0 | outputs/c-mean-task-alignment-20261020/rr1-01/compatibility/source/f0/trojan/G2/i0/vmess/P-GroupAlign.json |
| source/f0/trojan/G2/i0/vmess | source | G-Align | reused_exact | True | outputs/c-mean-task-alignment-20261020/rr1-01/compatibility/source/f0/trojan/G2/i0/vmess/G-Align.json | outputs/c-mean-task-alignment-20261020/rr1-01 | 0 | outputs/c-mean-task-alignment-20261020/rr1-01/compatibility/source/f0/trojan/G2/i0/vmess/G-Align.json |
| source/f0/vmess/G0/i0/shadowsocks | source | P-Align | reused_exact | True | outputs/c-mean-task-alignment-20261020/rr1-01/compatibility/source/f0/vmess/G0/i0/shadowsocks/P-Align.json | outputs/c-mean-task-alignment-20261020/rr1-01 | 0 | outputs/c-mean-task-alignment-20261020/rr1-01/compatibility/source/f0/vmess/G0/i0/shadowsocks/P-Align.json |
| source/f0/vmess/G0/i0/shadowsocks | source | P-GroupAlign | replay_verified | True | outputs/c-mean-task-alignment-20261020/rr1-01/compatibility/source/f0/vmess/G0/i0/shadowsocks/P-GroupAlign.json | outputs/c-mean-task-alignment-20261020/rr1-01 | 0 | outputs/c-mean-task-alignment-20261020/rr1-01/compatibility/source/f0/vmess/G0/i0/shadowsocks/P-GroupAlign.json |
| source/f0/vmess/G0/i0/shadowsocks | source | G-Align | reused_exact | True | outputs/c-mean-task-alignment-20261020/rr1-01/compatibility/source/f0/vmess/G0/i0/shadowsocks/G-Align.json | outputs/c-mean-task-alignment-20261020/rr1-01 | 0 | outputs/c-mean-task-alignment-20261020/rr1-01/compatibility/source/f0/vmess/G0/i0/shadowsocks/G-Align.json |
| source/f0/vmess/G1/i0/shadowsocks | source | P-Align | reused_exact | True | outputs/c-mean-task-alignment-20261020/rr1-01/compatibility/source/f0/vmess/G1/i0/shadowsocks/P-Align.json | outputs/c-mean-task-alignment-20261020/rr1-01 | 0 | outputs/c-mean-task-alignment-20261020/rr1-01/compatibility/source/f0/vmess/G1/i0/shadowsocks/P-Align.json |
| source/f0/vmess/G1/i0/shadowsocks | source | P-GroupAlign | replay_verified | True | outputs/c-mean-task-alignment-20261020/rr1-01/compatibility/source/f0/vmess/G1/i0/shadowsocks/P-GroupAlign.json | outputs/c-mean-task-alignment-20261020/rr1-01 | 0 | outputs/c-mean-task-alignment-20261020/rr1-01/compatibility/source/f0/vmess/G1/i0/shadowsocks/P-GroupAlign.json |
| source/f0/vmess/G1/i0/shadowsocks | source | G-Align | reused_exact | True | outputs/c-mean-task-alignment-20261020/rr1-01/compatibility/source/f0/vmess/G1/i0/shadowsocks/G-Align.json | outputs/c-mean-task-alignment-20261020/rr1-01 | 0 | outputs/c-mean-task-alignment-20261020/rr1-01/compatibility/source/f0/vmess/G1/i0/shadowsocks/G-Align.json |
| source/f0/vmess/G2/i0/shadowsocks | source | P-Align | reused_exact | True | outputs/c-mean-task-alignment-20261020/rr1-01/compatibility/source/f0/vmess/G2/i0/shadowsocks/P-Align.json | outputs/c-mean-task-alignment-20261020/rr1-01 | 0 | outputs/c-mean-task-alignment-20261020/rr1-01/compatibility/source/f0/vmess/G2/i0/shadowsocks/P-Align.json |
| source/f0/vmess/G2/i0/shadowsocks | source | P-GroupAlign | replay_verified | True | outputs/c-mean-task-alignment-20261020/rr1-01/compatibility/source/f0/vmess/G2/i0/shadowsocks/P-GroupAlign.json | outputs/c-mean-task-alignment-20261020/rr1-01 | 0 | outputs/c-mean-task-alignment-20261020/rr1-01/compatibility/source/f0/vmess/G2/i0/shadowsocks/P-GroupAlign.json |
| source/f0/vmess/G2/i0/shadowsocks | source | G-Align | reused_exact | True | outputs/c-mean-task-alignment-20261020/rr1-01/compatibility/source/f0/vmess/G2/i0/shadowsocks/G-Align.json | outputs/c-mean-task-alignment-20261020/rr1-01 | 0 | outputs/c-mean-task-alignment-20261020/rr1-01/compatibility/source/f0/vmess/G2/i0/shadowsocks/G-Align.json |
| main/f0/shadowsocks/G0/outer | outer | P-Align | reused_exact | True | outputs/c-mean-task-alignment-20261020/rr1-01/compatibility/main/f0/shadowsocks/G0/outer/P-Align.json | outputs/c-mean-task-alignment-20261020/rr1-01 | 0 | outputs/c-mean-task-alignment-20261020/rr1-01/compatibility/main/f0/shadowsocks/G0/outer/P-Align.json |
| main/f0/shadowsocks/G0/outer | outer | P-GroupAlign | replay_verified | True | outputs/c-mean-task-alignment-20261020/rr1-01/compatibility/main/f0/shadowsocks/G0/outer/P-GroupAlign.json | outputs/c-mean-task-alignment-20261020/rr1-01 | 0 | outputs/c-mean-task-alignment-20261020/rr1-01/compatibility/main/f0/shadowsocks/G0/outer/P-GroupAlign.json |
| main/f0/shadowsocks/G0/outer | outer | G-Align | reused_exact | True | outputs/c-mean-task-alignment-20261020/rr1-01/compatibility/main/f0/shadowsocks/G0/outer/G-Align.json | outputs/c-mean-task-alignment-20261020/rr1-01 | 0 | outputs/c-mean-task-alignment-20261020/rr1-01/compatibility/main/f0/shadowsocks/G0/outer/G-Align.json |
| main/f0/shadowsocks/G1/outer | outer | P-Align | reused_exact | True | outputs/c-mean-task-alignment-20261020/rr1-01/compatibility/main/f0/shadowsocks/G1/outer/P-Align.json | outputs/c-mean-task-alignment-20261020/rr1-01 | 0 | outputs/c-mean-task-alignment-20261020/rr1-01/compatibility/main/f0/shadowsocks/G1/outer/P-Align.json |
| main/f0/shadowsocks/G1/outer | outer | P-GroupAlign | replay_verified | True | outputs/c-mean-task-alignment-20261020/rr1-01/compatibility/main/f0/shadowsocks/G1/outer/P-GroupAlign.json | outputs/c-mean-task-alignment-20261020/rr1-01 | 0 | outputs/c-mean-task-alignment-20261020/rr1-01/compatibility/main/f0/shadowsocks/G1/outer/P-GroupAlign.json |
| main/f0/shadowsocks/G1/outer | outer | G-Align | reused_exact | True | outputs/c-mean-task-alignment-20261020/rr1-01/compatibility/main/f0/shadowsocks/G1/outer/G-Align.json | outputs/c-mean-task-alignment-20261020/rr1-01 | 0 | outputs/c-mean-task-alignment-20261020/rr1-01/compatibility/main/f0/shadowsocks/G1/outer/G-Align.json |
| main/f0/shadowsocks/G2/outer | outer | P-Align | reused_exact | True | outputs/c-mean-task-alignment-20261020/rr1-01/compatibility/main/f0/shadowsocks/G2/outer/P-Align.json | outputs/c-mean-task-alignment-20261020/rr1-01 | 0 | outputs/c-mean-task-alignment-20261020/rr1-01/compatibility/main/f0/shadowsocks/G2/outer/P-Align.json |
| main/f0/shadowsocks/G2/outer | outer | P-GroupAlign | replay_verified | True | outputs/c-mean-task-alignment-20261020/rr1-01/compatibility/main/f0/shadowsocks/G2/outer/P-GroupAlign.json | outputs/c-mean-task-alignment-20261020/rr1-01 | 0 | outputs/c-mean-task-alignment-20261020/rr1-01/compatibility/main/f0/shadowsocks/G2/outer/P-GroupAlign.json |
| main/f0/shadowsocks/G2/outer | outer | G-Align | reused_exact | True | outputs/c-mean-task-alignment-20261020/rr1-01/compatibility/main/f0/shadowsocks/G2/outer/G-Align.json | outputs/c-mean-task-alignment-20261020/rr1-01 | 0 | outputs/c-mean-task-alignment-20261020/rr1-01/compatibility/main/f0/shadowsocks/G2/outer/G-Align.json |
| main/f0/vless/G0/outer | outer | P-Align | reused_exact | True | outputs/c-mean-task-alignment-20261020/rr1-01/compatibility/main/f0/vless/G0/outer/P-Align.json | outputs/c-mean-task-alignment-20261020/rr1-01 | 0 | outputs/c-mean-task-alignment-20261020/rr1-01/compatibility/main/f0/vless/G0/outer/P-Align.json |
| main/f0/vless/G0/outer | outer | P-GroupAlign | replay_verified | True | outputs/c-mean-task-alignment-20261020/rr1-01/compatibility/main/f0/vless/G0/outer/P-GroupAlign.json | outputs/c-mean-task-alignment-20261020/rr1-01 | 0 | outputs/c-mean-task-alignment-20261020/rr1-01/compatibility/main/f0/vless/G0/outer/P-GroupAlign.json |
| main/f0/vless/G0/outer | outer | G-Align | reused_exact | True | outputs/c-mean-task-alignment-20261020/rr1-01/compatibility/main/f0/vless/G0/outer/G-Align.json | outputs/c-mean-task-alignment-20261020/rr1-01 | 0 | outputs/c-mean-task-alignment-20261020/rr1-01/compatibility/main/f0/vless/G0/outer/G-Align.json |
| main/f0/vless/G1/outer | outer | P-Align | reused_exact | True | outputs/c-mean-task-alignment-20261020/rr1-c1-01/compatibility/main/f0/vless/G1/outer/P-Align.json | outputs/c-mean-task-alignment-20261020/rr1-c1-01 | 0 | outputs/c-mean-task-alignment-20261020/rr1-c1-01/compatibility/main/f0/vless/G1/outer/P-Align.json |
| main/f0/vless/G1/outer | outer | P-GroupAlign | replay_verified | True | outputs/c-mean-task-alignment-20261020/rr1-c1-01/compatibility/main/f0/vless/G1/outer/P-GroupAlign.json | outputs/c-mean-task-alignment-20261020/rr1-c1-01 | 0 | outputs/c-mean-task-alignment-20261020/rr1-c1-01/compatibility/main/f0/vless/G1/outer/P-GroupAlign.json |
| main/f0/vless/G1/outer | outer | G-Align | reused_exact | True | outputs/c-mean-task-alignment-20261020/rr1-c1-01/compatibility/main/f0/vless/G1/outer/G-Align.json | outputs/c-mean-task-alignment-20261020/rr1-c1-01 | 0 | outputs/c-mean-task-alignment-20261020/rr1-c1-01/compatibility/main/f0/vless/G1/outer/G-Align.json |
| main/f0/vless/G2/outer | outer | P-Align | reused_exact | True | outputs/c-mean-task-alignment-20261020/rr1-c1-01/compatibility/main/f0/vless/G2/outer/P-Align.json | outputs/c-mean-task-alignment-20261020/rr1-c1-01 | 0 | outputs/c-mean-task-alignment-20261020/rr1-c1-01/compatibility/main/f0/vless/G2/outer/P-Align.json |
| main/f0/vless/G2/outer | outer | P-GroupAlign | replay_verified | True | outputs/c-mean-task-alignment-20261020/rr1-c1-01/compatibility/main/f0/vless/G2/outer/P-GroupAlign.json | outputs/c-mean-task-alignment-20261020/rr1-c1-01 | 0 | outputs/c-mean-task-alignment-20261020/rr1-c1-01/compatibility/main/f0/vless/G2/outer/P-GroupAlign.json |
| main/f0/vless/G2/outer | outer | G-Align | reused_exact | True | outputs/c-mean-task-alignment-20261020/rr1-c1-01/compatibility/main/f0/vless/G2/outer/G-Align.json | outputs/c-mean-task-alignment-20261020/rr1-c1-01 | 0 | outputs/c-mean-task-alignment-20261020/rr1-c1-01/compatibility/main/f0/vless/G2/outer/G-Align.json |
| main/f0/trojan/G0/outer | outer | P-Align | reused_exact | True | outputs/c-mean-task-alignment-20261020/rr1-c1-01/compatibility/main/f0/trojan/G0/outer/P-Align.json | outputs/c-mean-task-alignment-20261020/rr1-c1-01 | 0 | outputs/c-mean-task-alignment-20261020/rr1-c1-01/compatibility/main/f0/trojan/G0/outer/P-Align.json |
| main/f0/trojan/G0/outer | outer | P-GroupAlign | replay_verified | True | outputs/c-mean-task-alignment-20261020/rr1-c1-01/compatibility/main/f0/trojan/G0/outer/P-GroupAlign.json | outputs/c-mean-task-alignment-20261020/rr1-c1-01 | 0 | outputs/c-mean-task-alignment-20261020/rr1-c1-01/compatibility/main/f0/trojan/G0/outer/P-GroupAlign.json |
| main/f0/trojan/G0/outer | outer | G-Align | reused_exact | True | outputs/c-mean-task-alignment-20261020/rr1-c1-01/compatibility/main/f0/trojan/G0/outer/G-Align.json | outputs/c-mean-task-alignment-20261020/rr1-c1-01 | 0 | outputs/c-mean-task-alignment-20261020/rr1-c1-01/compatibility/main/f0/trojan/G0/outer/G-Align.json |
| main/f0/trojan/G1/outer | outer | P-Align | reused_exact | True | outputs/c-mean-task-alignment-20261020/rr1-c1-01/compatibility/main/f0/trojan/G1/outer/P-Align.json | outputs/c-mean-task-alignment-20261020/rr1-c1-01 | 0 | outputs/c-mean-task-alignment-20261020/rr1-c1-01/compatibility/main/f0/trojan/G1/outer/P-Align.json |
| main/f0/trojan/G1/outer | outer | P-GroupAlign | replay_verified | True | outputs/c-mean-task-alignment-20261020/rr1-c1-01/compatibility/main/f0/trojan/G1/outer/P-GroupAlign.json | outputs/c-mean-task-alignment-20261020/rr1-c1-01 | 0 | outputs/c-mean-task-alignment-20261020/rr1-c1-01/compatibility/main/f0/trojan/G1/outer/P-GroupAlign.json |
| main/f0/trojan/G1/outer | outer | G-Align | reused_exact | True | outputs/c-mean-task-alignment-20261020/rr1-c1-01/compatibility/main/f0/trojan/G1/outer/G-Align.json | outputs/c-mean-task-alignment-20261020/rr1-c1-01 | 0 | outputs/c-mean-task-alignment-20261020/rr1-c1-01/compatibility/main/f0/trojan/G1/outer/G-Align.json |
| main/f0/trojan/G2/outer | outer | P-Align | reused_exact | True | outputs/c-mean-task-alignment-20261020/rr1-c1-01/compatibility/main/f0/trojan/G2/outer/P-Align.json | outputs/c-mean-task-alignment-20261020/rr1-c1-01 | 0 | outputs/c-mean-task-alignment-20261020/rr1-c1-01/compatibility/main/f0/trojan/G2/outer/P-Align.json |
| main/f0/trojan/G2/outer | outer | P-GroupAlign | replay_verified | True | outputs/c-mean-task-alignment-20261020/rr1-c1-01/compatibility/main/f0/trojan/G2/outer/P-GroupAlign.json | outputs/c-mean-task-alignment-20261020/rr1-c1-01 | 0 | outputs/c-mean-task-alignment-20261020/rr1-c1-01/compatibility/main/f0/trojan/G2/outer/P-GroupAlign.json |
| main/f0/trojan/G2/outer | outer | G-Align | reused_exact | True | outputs/c-mean-task-alignment-20261020/rr1-c1-01/compatibility/main/f0/trojan/G2/outer/G-Align.json | outputs/c-mean-task-alignment-20261020/rr1-c1-01 | 0 | outputs/c-mean-task-alignment-20261020/rr1-c1-01/compatibility/main/f0/trojan/G2/outer/G-Align.json |
| main/f0/vmess/G0/outer | outer | P-Align | reused_exact | True | outputs/c-mean-task-alignment-20261020/rr1-c1-01/compatibility/main/f0/vmess/G0/outer/P-Align.json | outputs/c-mean-task-alignment-20261020/rr1-c1-01 | 0 | outputs/c-mean-task-alignment-20261020/rr1-c1-01/compatibility/main/f0/vmess/G0/outer/P-Align.json |
| main/f0/vmess/G0/outer | outer | P-GroupAlign | replay_verified | True | outputs/c-mean-task-alignment-20261020/rr1-c1-01/compatibility/main/f0/vmess/G0/outer/P-GroupAlign.json | outputs/c-mean-task-alignment-20261020/rr1-c1-01 | 0 | outputs/c-mean-task-alignment-20261020/rr1-c1-01/compatibility/main/f0/vmess/G0/outer/P-GroupAlign.json |
| main/f0/vmess/G0/outer | outer | G-Align | reused_exact | True | outputs/c-mean-task-alignment-20261020/rr1-c1-01/compatibility/main/f0/vmess/G0/outer/G-Align.json | outputs/c-mean-task-alignment-20261020/rr1-c1-01 | 0 | outputs/c-mean-task-alignment-20261020/rr1-c1-01/compatibility/main/f0/vmess/G0/outer/G-Align.json |
| main/f0/vmess/G1/outer | outer | P-Align | reused_exact | True | outputs/c-mean-task-alignment-20261020/rr1-c1-01/compatibility/main/f0/vmess/G1/outer/P-Align.json | outputs/c-mean-task-alignment-20261020/rr1-c1-01 | 0 | outputs/c-mean-task-alignment-20261020/rr1-c1-01/compatibility/main/f0/vmess/G1/outer/P-Align.json |
| main/f0/vmess/G1/outer | outer | P-GroupAlign | replay_verified | True | outputs/c-mean-task-alignment-20261020/rr1-c1-01/compatibility/main/f0/vmess/G1/outer/P-GroupAlign.json | outputs/c-mean-task-alignment-20261020/rr1-c1-01 | 0 | outputs/c-mean-task-alignment-20261020/rr1-c1-01/compatibility/main/f0/vmess/G1/outer/P-GroupAlign.json |
| main/f0/vmess/G1/outer | outer | G-Align | reused_exact | True | outputs/c-mean-task-alignment-20261020/rr1-c1-01/compatibility/main/f0/vmess/G1/outer/G-Align.json | outputs/c-mean-task-alignment-20261020/rr1-c1-01 | 0 | outputs/c-mean-task-alignment-20261020/rr1-c1-01/compatibility/main/f0/vmess/G1/outer/G-Align.json |
| main/f0/vmess/G2/outer | outer | P-Align | reused_exact | True | outputs/c-mean-task-alignment-20261020/rr1-c1-01/compatibility/main/f0/vmess/G2/outer/P-Align.json | outputs/c-mean-task-alignment-20261020/rr1-c1-01 | 0 | outputs/c-mean-task-alignment-20261020/rr1-c1-01/compatibility/main/f0/vmess/G2/outer/P-Align.json |
| main/f0/vmess/G2/outer | outer | P-GroupAlign | replay_verified | True | outputs/c-mean-task-alignment-20261020/rr1-c1-01/compatibility/main/f0/vmess/G2/outer/P-GroupAlign.json | outputs/c-mean-task-alignment-20261020/rr1-c1-01 | 0 | outputs/c-mean-task-alignment-20261020/rr1-c1-01/compatibility/main/f0/vmess/G2/outer/P-GroupAlign.json |
| main/f0/vmess/G2/outer | outer | G-Align | reused_exact | True | outputs/c-mean-task-alignment-20261020/rr1-c1-01/compatibility/main/f0/vmess/G2/outer/G-Align.json | outputs/c-mean-task-alignment-20261020/rr1-c1-01 | 0 | outputs/c-mean-task-alignment-20261020/rr1-c1-01/compatibility/main/f0/vmess/G2/outer/G-Align.json |

完整资格封存：

| field | value |
| --- | --- |
| endpoint_count | 72 |
| fixed_pilot_only | True |
| full_experiment | False |
| passed | True |
| pending | 0 |

## 6 冷路径计时、来源与计算量

“冷路径”指该作用域没有命中新版派生材料缓存；不声称清空操作系统磁盘缓存。VLESS/G1原中断作用域必须从完整材料起点冷重做，不能以临时云/部分文件冒充已完成。原采样器独立零偏置重放及donor来源审计保留；不通过删去较重核验制造吞吐收益。

| kind | measured_in_run | scopes | total_seconds | mean_seconds | maximum_seconds |
| --- | --- | --- | --- | --- | --- |
| outer | outputs/c-mean-task-alignment-20261020/rr1-01 | 4 | 170.536114 | 42.6340286 | 44.1879727 |
| outer | outputs/c-mean-task-alignment-20261020/rr1-c1-01 | 8 | 296.321661 | 37.0402076 | 42.5948963 |
| source | outputs/c-mean-task-alignment-20261020/rr1-01 | 12 | 271.100619 | 22.5917183 | 24.234406 |

24作用域逐行记录（保留实际测量run）：

| role_id | kind | measured_in_run | material_seconds | extra_overhead_seconds | fresh_independent_cloud_seconds | batched_aggregate_seconds | bit_exact | passed | physical_LR_fits | timing_kind |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| source/f0/shadowsocks/G0/i0/vless | source | outputs/c-mean-task-alignment-20261020/rr1-01 | 20.7244644 | 0 | 18.3562812 | 0.3056962 | True | True | 0 | new-derived-cache-miss; OS cache not cleared |
| source/f0/shadowsocks/G1/i0/vless | source | outputs/c-mean-task-alignment-20261020/rr1-01 | 22.2909647 | 0 | 19.9632357 | 0.3399783 | True | True | 0 | new-derived-cache-miss; OS cache not cleared |
| source/f0/shadowsocks/G2/i0/vless | source | outputs/c-mean-task-alignment-20261020/rr1-01 | 23.0577694 | 0 | 20.6838751 | 0.3402996 | True | True | 0 | new-derived-cache-miss; OS cache not cleared |
| source/f0/vless/G0/i0/trojan | source | outputs/c-mean-task-alignment-20261020/rr1-01 | 22.182689 | 0 | 19.8850774 | 0.3209925 | True | True | 0 | new-derived-cache-miss; OS cache not cleared |
| source/f0/vless/G1/i0/trojan | source | outputs/c-mean-task-alignment-20261020/rr1-01 | 24.234406 | 0 | 21.7341662 | 0.348872 | True | True | 0 | new-derived-cache-miss; OS cache not cleared |
| source/f0/vless/G2/i0/trojan | source | outputs/c-mean-task-alignment-20261020/rr1-01 | 22.7905231 | 0 | 20.407053 | 0.3599595 | True | True | 0 | new-derived-cache-miss; OS cache not cleared |
| source/f0/trojan/G0/i0/vmess | source | outputs/c-mean-task-alignment-20261020/rr1-01 | 22.5312423 | 0 | 20.2329448 | 0.3016614 | True | True | 0 | new-derived-cache-miss; OS cache not cleared |
| source/f0/trojan/G1/i0/vmess | source | outputs/c-mean-task-alignment-20261020/rr1-01 | 22.2674114 | 0 | 19.9723632 | 0.3014621 | True | True | 0 | new-derived-cache-miss; OS cache not cleared |
| source/f0/trojan/G2/i0/vmess | source | outputs/c-mean-task-alignment-20261020/rr1-01 | 22.6589324 | 0 | 20.1611504 | 0.3049368 | True | True | 0 | new-derived-cache-miss; OS cache not cleared |
| source/f0/vmess/G0/i0/shadowsocks | source | outputs/c-mean-task-alignment-20261020/rr1-01 | 22.491353 | 0 | 20.1286775 | 0.3209686 | True | True | 0 | new-derived-cache-miss; OS cache not cleared |
| source/f0/vmess/G1/i0/shadowsocks | source | outputs/c-mean-task-alignment-20261020/rr1-01 | 23.4223362 | 0 | 20.9437703 | 0.3861925 | True | True | 0 | new-derived-cache-miss; OS cache not cleared |
| source/f0/vmess/G2/i0/shadowsocks | source | outputs/c-mean-task-alignment-20261020/rr1-01 | 22.4485271 | 0 | 20.1088173 | 0.3200901 | True | True | 0 | new-derived-cache-miss; OS cache not cleared |
| main/f0/shadowsocks/G0/outer | outer | outputs/c-mean-task-alignment-20261020/rr1-01 | 44.1879727 | 0 | 41.0960003 | 0.516609 | True | True | 0 | new-derived-cache-miss; OS cache not cleared |
| main/f0/shadowsocks/G1/outer | outer | outputs/c-mean-task-alignment-20261020/rr1-01 | 40.9762416 | 0 | 37.9909227 | 0.5156465 | True | True | 0 | new-derived-cache-miss; OS cache not cleared |
| main/f0/shadowsocks/G2/outer | outer | outputs/c-mean-task-alignment-20261020/rr1-01 | 42.8623251 | 0 | 39.8382137 | 0.5444313 | True | True | 0 | new-derived-cache-miss; OS cache not cleared |
| main/f0/vless/G0/outer | outer | outputs/c-mean-task-alignment-20261020/rr1-01 | 42.5095749 | 0 | 39.509915 | 0.5180027 | True | True | 0 | new-derived-cache-miss; OS cache not cleared |
| main/f0/vless/G1/outer | outer | outputs/c-mean-task-alignment-20261020/rr1-c1-01 | 34.9738081 | 0 | 31.5995166 | 0.4820152 | True | True | 0 | new-derived-cache-miss; OS cache not cleared |
| main/f0/vless/G2/outer | outer | outputs/c-mean-task-alignment-20261020/rr1-c1-01 | 35.8291884 | 0 | 32.6427321 | 0.4783775 | True | True | 0 | new-derived-cache-miss; OS cache not cleared |
| main/f0/trojan/G0/outer | outer | outputs/c-mean-task-alignment-20261020/rr1-c1-01 | 42.5948963 | 0 | 39.3831514 | 0.5105357 | True | True | 0 | new-derived-cache-miss; OS cache not cleared |
| main/f0/trojan/G1/outer | outer | outputs/c-mean-task-alignment-20261020/rr1-c1-01 | 37.0153009 | 0 | 33.8339978 | 0.4999767 | True | True | 0 | new-derived-cache-miss; OS cache not cleared |
| main/f0/trojan/G2/outer | outer | outputs/c-mean-task-alignment-20261020/rr1-c1-01 | 36.9557689 | 0 | 33.735099 | 0.4998874 | True | True | 0 | new-derived-cache-miss; OS cache not cleared |
| main/f0/vmess/G0/outer | outer | outputs/c-mean-task-alignment-20261020/rr1-c1-01 | 36.4932666 | 0 | 33.2679271 | 0.4883925 | True | True | 0 | new-derived-cache-miss; OS cache not cleared |
| main/f0/vmess/G1/outer | outer | outputs/c-mean-task-alignment-20261020/rr1-c1-01 | 36.6759456 | 0 | 33.4381932 | 0.5059818 | True | True | 0 | new-derived-cache-miss; OS cache not cleared |
| main/f0/vmess/G2/outer | outer | outputs/c-mean-task-alignment-20261020/rr1-c1-01 | 35.7834859 | 0 | 32.6581223 | 0.4750037 | True | True | 0 | new-derived-cache-miss; OS cache not cleared |

既有16行与新增8行保持各自时间戳/来源，不将合并行当作C1重新测量。源内12作用域与正式12作用域分层外推，不能把轻的源内计时替代正式作用域。旧C-OOF与align冷成本来自原运行，读缓存的秒数不替代尚未运行角色的冷成本。

## 7 实际活动、全轮预计与预算结项

- 报告观察时C1活动：319.746205秒。
- 报告观察时累计活动：3736.589581秒；累计先导：3736.589584秒。
- 上述为报告生成时快照；最终进程退出账本还包括报告/封存尾部开销，以cost-ledger为准。

账本摘要：

| field | value |
| --- | --- |
| activity_seconds | 3735.57096 |
| conservative_gate | 23040 |
| continuation_cap | 1200 |
| continuation_seconds | 318.727581 |
| full_cap | 28800 |
| last_unix | 1.79251479e+09 |
| parent_activity_seconds | 3416.84337 |
| parent_pilot_seconds | 3416.84338 |
| pilot_cap | 4800 |
| pilot_seconds | 3735.57096 |
| repair_related_seconds | 1518.83596 |

完整预计沿用下式（不因超门调整系数或删去控制）：

\[t_i=t_{i,OOF}^{old}+t_{i,align}^{old}+t_{i,material}^{new}+h_i,\qquad h_i\ge0.\]

\[D=108(1.5)\max_{source}t_i+48(1.5)\max_{outer}t_i,\]

\[\widehat T=T_{activity}+D+(1800+0.25D).\]

新增目标provider/response生产初始化的净开销h尚未逐角色独立测量；本次不重复24套初始化。不含h的数值是登记公式的基础下界，不是实际运行时间的严格下界；不能把unknown报告为已测0。R2的97点兼容核验是一次性修复成本，已计入历史活动，不再乘156。

| field | value |
| --- | --- |
| H_reads | 0 |
| activity_seconds | 3734.19526 |
| budget_gate_passed | False |
| conservative_gate | 23040 |
| conservative_total_base_hours | 7.92166277 |
| conservative_total_base_seconds | 28517.986 |
| continuation_cap | 1200 |
| continuation_seconds | 317.351888 |
| estimate_is_lower_bound_due_unknown_target_overhead | True |
| formula | elapsed(parent+C1)+D+(1800+0.25D), D=108*1.5*max(source)+48*1.5*max(outer), plus unknown h |
| full_cap | 28800 |
| full_cost_estimate_complete | False |
| full_experiment_started | False |
| full_restart_allowed | False |
| new_target_extra_seconds | — |
| passed | False |
| pilot_activity_seconds | 3734.19526 |
| pilot_cap | 4800 |
| query_reads | 0 |
| remaining_task_base_estimate_seconds | 18387.0326 |
| scoring_IO_LR_reserve_seconds | 6396.75814 |
| version | CMA1-RR1-C1-budget-v1 |

分层外推：

| conservative_per_scope_seconds | kind | maximum_seconds | median_seconds | pilot_scopes | remaining_scopes | remaining_seconds |
| --- | --- | --- | --- | --- | --- | --- |
| 106.110961 | source | 70.7406404 | 65.6846058 | 12 | 108 | 11459.9837 |
| 144.313517 | outer | 96.2090113 | 92.5768304 | 12 | 48 | 6927.04881 |

预算门：

| field | value |
| --- | --- |
| added_activity_within20min | True |
| conservative_total_within6p4h | False |
| cumulative_full_within8h | True |
| cumulative_pilot_within80min | True |

未放行原因：

- Base estimate already exceeds original6.4h gate
- New target initialization increment not independently timed; not assumed zero

材料资格、预计完整性和执行授权是三个不同状态。72份材料全部通过也不意味着完整成本已测全，更不意味着23040秒预计门通过。预计仍超门、目标开销未知或端点未齐时均保持不可恢复；本次没有全轮启动授权。

## 8 结论边界与下一决策点

本轮回答的是：原匿名目标取数修复后的固定先导材料，是否与原模型训练风险精确兼容；以及既定预计政策是否允许继续。它不回答校正是否提升业务、不产生新的F1/CE/Brier、不证明协议机制的因果归因，也不把历史H变成外部盲测。

若端点全部合格但预算未通过，应保留“材料核验完成，完整轮预算未获资格”的分开结论；若发生完整性/数值失败，保存精确pending和停止原因，不临时拟合、放宽门或自动重启。若以后希望继续，需先明确处理生产初始化未知成本与完整预算决定，另行获得用户授权。

- 本次运行：`F:\Program\VSCode\MyGit\ProxyAnalysis\outputs\c-mean-task-alignment-20261020\rr1-c1-01`。
- RR1父运行（只读）：`F:\Program\VSCode\MyGit\ProxyAnalysis\outputs\c-mean-task-alignment-20261020\rr1-01`。
- CMA1原运行（只读）：`F:\Program\VSCode\MyGit\ProxyAnalysis\outputs\c-mean-task-alignment-20261020\run-01`。
- 全轮其余156作用域、全模型seal、源内query和实际H预测/评分均未在此有限续跑中执行。
