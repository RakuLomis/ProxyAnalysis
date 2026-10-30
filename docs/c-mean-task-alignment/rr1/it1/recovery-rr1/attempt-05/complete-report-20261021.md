# CMA1-IT1-RR1：安全停止、访问封存与有限续跑详细报告

日期：2026年10月21日。范围仅为R0—R5工程修复及剩余8项目标初始化计时；不是完整业务实验。

## 1 结论与执行边界

- 当前封存状态：`timing_inputs_complete_awaiting_full_budget_confirmation`。
- 合并作用域24/24；配对48/48；有效完整序列96/96；逐臂构造288/288。
- 本轮新增作用域8/8；原16项按引用复用，没有重新测量。
- 新8项实际访问审计完整性：`true`；历史16项完整访问审计：`false`，旧缺口没有修复。
- 全部72个LR的材料与原风险资格继续来自RR1/C1；本轮没有重新训练LR、拟合Ridge、生成M8云或搜索delta。
- 无论计时和工程验收是否通过，结束后停止；预算建议不是恢复完整轮的授权。

资格标志：

| 字段 | 值 |
| --- | --- |
| activity_within900 | True |
| all_runtime_components_measured | False |
| cumulative_pilot_within95min | True |
| failure | 未封存 |
| finite_execution_passed | True |
| full_experiment_started | False |
| full_restart_allowed | False |
| historical_16_scope_access_audit_complete | False |
| historical_audit_gap_preserved | True |
| journal_entries | 90 |
| journal_tail_bytes | 0 |
| new_8_scope_access_audit_complete | True |
| new_model_fits | 0 |
| preserved_old_stops | True |
| registered_estimate_inputs_complete | True |
| state | timing_inputs_complete_awaiting_full_budget_confirmation |
| target_init_inputs_complete | True |

完整实验预算概览：

| 预算量 | 小时 | 含义 |
| --- | --- | --- |
| 登记公式累计预计 | 8.369179651 | 已发生累计活动＋剩余成本＋原预留 |
| 额外诊断包络累计预计 | 8.369179651 | 敏感性包络，可能与原预留重叠 |
| 恢复后登记剩余预计 | 6.884386305 | 不重复执行历史活动 |
| 恢复后包络剩余预计 | 6.884386305 | 包含额外诊断初始化敏感性 |
| 建议累计活动上限 | 10.5 | 尚未授权 |
| 对应建议预计门 | 8.4 | 尚未授权，不能替代6.4小时原门 |
| 建议追加可用活动 | 9.015206654 | 建议累计预算减已计费活动，而非从零再给一轮 |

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
| run_id | ab298b478b4a4d5bbca01e4dfc940f5a |

旧结果逐项引用（含来源与审计级别）：

尚无该项封存记录；缺失不视为通过，也不以零秒补齐。

旧代码、账本、停止、报告和计时表保全：

| 字段 | 值 |
| --- | --- |
| inherited_asset_hashes_not_rehashed | True |
| initial_engineering_stops_preserved | True |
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
| run_id | ab298b478b4a4d5bbca01e4dfc940f5a |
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
| run_id | ab298b478b4a4d5bbca01e4dfc940f5a |
| scientific_data_read | False |
| scope | stdlib control and API-journal checks, not OS-wide audit proof |
| seconds | 0.1254859 |

工程测试逐项：

尚无该项封存记录；缺失不视为通过，也不以零秒补齐。

实际阶段：

| file | passed | state | seconds | reason |
| --- | --- | --- | --- | --- |
| R0_recovery.json | True | 未封存 | 228.42921 | 未封存 |
| R1_control.json | True | 未封存 | 228.6136432 | 未封存 |
| R2_durable_audit.json | True | 未封存 | 228.6213948 | 未封存 |
| R3_CUDA_interface.json | True | 未封存 | 234.1698011 | 未封存 |
| R3_engineering.json | True | 未封存 | 228.6288082 | 未封存 |
| R4_remaining_eight.json | True | 未封存 | 693.2446148 | 未封存 |
| R5_metadata_merged.json | True | 未封存 | 696.6645995 | 未封存 |

异常或停止记录：

尚无该项封存记录；缺失不视为通过，也不以零秒补齐。

## 5 安全停止、持续记账与访问回执

协调器拥有持续运行的单调时钟，覆盖导入、spawn、setup、数值、同步、哈希、日志、报告和封存；父子并发wall time不重复相加。每5秒及安全边界写账本，worker正常或异常退出都不等于协调器的封存工作结束。

总活动900秒、累计先导5700秒及完整累计28800秒同时检查；至少预留120秒收尾。到活动780秒不再开启新数值序列；作用域准入还需容纳该类完整保守工作量和收尾。合作停止等待当前安全序列提交，30秒无响应才升级隔离；未提交in-flight序列保持pending。约890秒前结束可推迟报告工作，不能为了文档强行越界。

每个序列先提交read-intent（只表示授权/计划），计时中保留原轻量实际访问收集，CUDA同步后提交实际事件增量、缓存、指纹与计时；协调器持久化journal并返回SHA回执后才允许下一序列。日志失败、IPC失败或回执校验失败停止，不把缺失写成零访问。所有审计fsync和汇总在原计时窗口外执行。

当前封存序列回执条数：32。新作用域获得访问资格仍以qualification与各回执共同通过为准，不能仅凭文件存在、worker退出码0或报告生成成功判定。

序列级回执：

| byte_end | durably_committed | entry_hash | event_id | fsync_seconds | journal_path | prev_hash | run_id | sequence_id |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 451033 | True | 0ad499803b91bd8f9c5e467e9dd41a52bbb05f6ca3dd6a9a332186b8d70387ab | 5 | 0.0009325999999 | F:\Program\VSCode\MyGit\ProxyAnalysis\outputs\c-mean-task-alignment-20261020\it1-rr1-05\audits\journal.jsonl | d663ca348622e0487b4edd62c76d225df861c9c549ba4afe0ae05d5a1c7fade8 | ab298b478b4a4d5bbca01e4dfc940f5a | source/f0/trojan/G2/i0/vmess\|AB\|old |
| 634340 | True | 40b92ccce4ce66ef43de584d81c54bf280f5821c5b93d750c96a5e176702d292 | 7 | 0.001041499985 | F:\Program\VSCode\MyGit\ProxyAnalysis\outputs\c-mean-task-alignment-20261020\it1-rr1-05\audits\journal.jsonl | d75a2ad900e50c775b3294331312a190c51105d8653075009bb466b10d65048e | ab298b478b4a4d5bbca01e4dfc940f5a | source/f0/trojan/G2/i0/vmess\|AB\|new |
| 817646 | True | 94750d05bcc334e267ad0dede6866b8488fd83b445d26c7500f2148604b80ff6 | 9 | 0.000899000006 | F:\Program\VSCode\MyGit\ProxyAnalysis\outputs\c-mean-task-alignment-20261020\it1-rr1-05\audits\journal.jsonl | aa48c602be8225a58426d33c37bf44d821bebda09d52f1e254427146d6d43d4a | ab298b478b4a4d5bbca01e4dfc940f5a | source/f0/trojan/G2/i0/vmess\|BA\|new |
| 1000536 | True | df0a2cc8e6cf22c6eb79e4cf2bd47afac63f9f926015cb71cecde282676c7212 | 11 | 0.00107269999 | F:\Program\VSCode\MyGit\ProxyAnalysis\outputs\c-mean-task-alignment-20261020\it1-rr1-05\audits\journal.jsonl | b9cffe70c82fd9e74f8829c0df8ef6f1cefe9d2bd53c7ca38bd1decebd832675 | ab298b478b4a4d5bbca01e4dfc940f5a | source/f0/trojan/G2/i0/vmess\|BA\|old |
| 1583210 | True | 86fad3f0be9580f22c4de125034ec0dfe3972e797ba845442d22f1b8991d6df3 | 16 | 0.0009407000034 | F:\Program\VSCode\MyGit\ProxyAnalysis\outputs\c-mean-task-alignment-20261020\it1-rr1-05\audits\journal.jsonl | 77e3e6672d5f2b9480607390852326e2e614d1726ab0d5fe199d75c47b7232de | ab298b478b4a4d5bbca01e4dfc940f5a | main/f0/trojan/G2/outer\|AB\|old |
| 1816014 | True | bfd761743827e52bd142fbc07d3f66d7593bd48d5b7142c20b7a81917717d184 | 18 | 0.0009281999955 | F:\Program\VSCode\MyGit\ProxyAnalysis\outputs\c-mean-task-alignment-20261020\it1-rr1-05\audits\journal.jsonl | a1470603cae5eb39e795ad51840277d84e22b32ac97337310e108aaa8d9e49fb | ab298b478b4a4d5bbca01e4dfc940f5a | main/f0/trojan/G2/outer\|AB\|new |
| 2048817 | True | d05ceca09ca201f27b5e241660711bfeff2efe3cc5c16e6821da753288d45898 | 20 | 0.0009643000085 | F:\Program\VSCode\MyGit\ProxyAnalysis\outputs\c-mean-task-alignment-20261020\it1-rr1-05\audits\journal.jsonl | 2fca7dc2f4bd8bc462163d1dd426aef373474ac5d258c33fdceaeea05cb63b99 | ab298b478b4a4d5bbca01e4dfc940f5a | main/f0/trojan/G2/outer\|BA\|new |
| 2281217 | True | 031713aca7be97b584a90f9288bd0956b698bbc336b99d6ff357ab663ca05715 | 22 | 0.0009713000036 | F:\Program\VSCode\MyGit\ProxyAnalysis\outputs\c-mean-task-alignment-20261020\it1-rr1-05\audits\journal.jsonl | 9df359308bd21062f1241d7cf364370b1e4421750148d3ea9692c7aacf80d1e8 | ab298b478b4a4d5bbca01e4dfc940f5a | main/f0/trojan/G2/outer\|BA\|old |
| 2750487 | True | 8818e69f5c07c40be2c1997b74a2bed706485a51b60289d32c91b1eea363aa49 | 27 | 0.00106000001 | F:\Program\VSCode\MyGit\ProxyAnalysis\outputs\c-mean-task-alignment-20261020\it1-rr1-05\audits\journal.jsonl | 957925adacc89ac16a71587a19ccc37c50e3055ea2a8befc11de7baace1c29db | ab298b478b4a4d5bbca01e4dfc940f5a | source/f0/vmess/G0/i0/shadowsocks\|AB\|old |
| 2937599 | True | c263e80742bba8ee57910d263200bbe2fbdc91715e8e763ce84ad91c57262922 | 29 | 0.001092799997 | F:\Program\VSCode\MyGit\ProxyAnalysis\outputs\c-mean-task-alignment-20261020\it1-rr1-05\audits\journal.jsonl | dedef34965bfe7892048a32a356a40d2593a08d6ccb7e8ac225d29cef9849e9f | ab298b478b4a4d5bbca01e4dfc940f5a | source/f0/vmess/G0/i0/shadowsocks\|AB\|new |
| 3124712 | True | 2cec67ed3222adeef45fb233f606e99ab96a46dc8cba4a898d6c524b786b5d18 | 31 | 0.001055200002 | F:\Program\VSCode\MyGit\ProxyAnalysis\outputs\c-mean-task-alignment-20261020\it1-rr1-05\audits\journal.jsonl | 444406fade00c7b222171289fc8e971aae583babf5c27b37a4769da6d0438f62 | ab298b478b4a4d5bbca01e4dfc940f5a | source/f0/vmess/G0/i0/shadowsocks\|BA\|new |
| 3311390 | True | 35e932e2bff97288f2ce8e259d7d8c0104dff04687c94d0f442a674fc51bbf72 | 33 | 0.0009171999991 | F:\Program\VSCode\MyGit\ProxyAnalysis\outputs\c-mean-task-alignment-20261020\it1-rr1-05\audits\journal.jsonl | 6bdb865304aa94775710e8f7bbcd4e94d51af729cfffcd78637c450fd9593cfc | ab298b478b4a4d5bbca01e4dfc940f5a | source/f0/vmess/G0/i0/shadowsocks\|BA\|old |
| 3891687 | True | 6de187c5897ec6e641101186b7d8116a16abfb11983278a8ece9ab826eaa9e5a | 38 | 0.0008571000071 | F:\Program\VSCode\MyGit\ProxyAnalysis\outputs\c-mean-task-alignment-20261020\it1-rr1-05\audits\journal.jsonl | d9cc0db91e568146f16e527ba226f04d4c8e59871d644fcee4ee30b9e76e8512 | ab298b478b4a4d5bbca01e4dfc940f5a | main/f0/vmess/G0/outer\|AB\|old |
| 4123459 | True | 91c5be847909d919ea88889fc4d41dda7d98418a1554603e7abddc6e5d822a44 | 40 | 0.0009029999783 | F:\Program\VSCode\MyGit\ProxyAnalysis\outputs\c-mean-task-alignment-20261020\it1-rr1-05\audits\journal.jsonl | 2e0296297b7f6047adad8cbaff245a4a6dd2bfa534abd49fa965b751decadbeb | ab298b478b4a4d5bbca01e4dfc940f5a | main/f0/vmess/G0/outer\|AB\|new |
| 4355231 | True | bb5ab87c0eb63c1973247d2f80c90d9d603d21d3145bfbd121fbf0378a6fad90 | 42 | 0.001047600002 | F:\Program\VSCode\MyGit\ProxyAnalysis\outputs\c-mean-task-alignment-20261020\it1-rr1-05\audits\journal.jsonl | 0fc09cd2adcdaf212cf1c3b1c9f9d596659dc6fc5d01202b4f95f45652bdda9a | ab298b478b4a4d5bbca01e4dfc940f5a | main/f0/vmess/G0/outer\|BA\|new |
| 4586600 | True | cad3b7954d9819fcce2dcb1d629e201cec60807ea5c4db96e37c69c2110ba407 | 44 | 0.0009728999867 | F:\Program\VSCode\MyGit\ProxyAnalysis\outputs\c-mean-task-alignment-20261020\it1-rr1-05\audits\journal.jsonl | e010f27e9ecc92e5adbee27f6c182776ae0cf166a3af8f8813a9c5e9bdbcf102 | ab298b478b4a4d5bbca01e4dfc940f5a | main/f0/vmess/G0/outer\|BA\|old |
| 5055790 | True | 80d52108bc2ea7a9594859d0b17ba0d94937afc7fe845e183f267d66d185f907 | 49 | 0.000952900009 | F:\Program\VSCode\MyGit\ProxyAnalysis\outputs\c-mean-task-alignment-20261020\it1-rr1-05\audits\journal.jsonl | a20d513401810d2d9ef4c292170c59d2f2d6d8637b9af0b245575ca1e3c072ba | ab298b478b4a4d5bbca01e4dfc940f5a | source/f0/vmess/G1/i0/shadowsocks\|AB\|old |
| 5242880 | True | 945c0d745436eb69bbc88c01d8603102c9177a3e643ab1e3a9ae61867b17b98a | 51 | 0.00111110002 | F:\Program\VSCode\MyGit\ProxyAnalysis\outputs\c-mean-task-alignment-20261020\it1-rr1-05\audits\journal.jsonl | 9eae16c650440efbc5162886604e47268f7e4d1d0fa16e10994ead65fe53a859 | ab298b478b4a4d5bbca01e4dfc940f5a | source/f0/vmess/G1/i0/shadowsocks\|AB\|new |
| 5429970 | True | 8290adc43095b58efb186c65766ea154120d3d2c59fd34db4d7bb8828dc2eb85 | 53 | 0.000885299989 | F:\Program\VSCode\MyGit\ProxyAnalysis\outputs\c-mean-task-alignment-20261020\it1-rr1-05\audits\journal.jsonl | 25b0b03b53f3d4a977edf86814658e41d315d2120142103f208f8689bf1d5101 | ab298b478b4a4d5bbca01e4dfc940f5a | source/f0/vmess/G1/i0/shadowsocks\|BA\|new |
| 5616628 | True | 3c46ad251780c221f7de19bbae903220a9a96e8f2b9282337d6f27e2217f3af2 | 55 | 0.000947499997 | F:\Program\VSCode\MyGit\ProxyAnalysis\outputs\c-mean-task-alignment-20261020\it1-rr1-05\audits\journal.jsonl | 3876fef21f7284460d4f4c34406b104b0a60a68ad141174b33bdf88779b85948 | ab298b478b4a4d5bbca01e4dfc940f5a | source/f0/vmess/G1/i0/shadowsocks\|BA\|old |
| 6196877 | True | 45d0acf50ca67baedfd305df4988e30cf45f1662036ca8bd654ec4b614f496d6 | 60 | 0.00102689999 | F:\Program\VSCode\MyGit\ProxyAnalysis\outputs\c-mean-task-alignment-20261020\it1-rr1-05\audits\journal.jsonl | 3187e6430527538825f4f3b3c1fac94515e06e5049ceaacc8296571240ce8bb2 | ab298b478b4a4d5bbca01e4dfc940f5a | main/f0/vmess/G1/outer\|AB\|old |
| 6428625 | True | 46b2be1e4c77eae5e7bcfb568284139be55147d6ed0a5948f721e32227936f9a | 62 | 0.0011122 | F:\Program\VSCode\MyGit\ProxyAnalysis\outputs\c-mean-task-alignment-20261020\it1-rr1-05\audits\journal.jsonl | 2474d6ecc9293861e581cc3314ba9c9b90a7ce3988800f3115a3f3b70f1776bd | ab298b478b4a4d5bbca01e4dfc940f5a | main/f0/vmess/G1/outer\|AB\|new |
| 6660372 | True | 92793da3435a90cbf655004452a90763dda55c574a3e3b173a80ccc7476cf407 | 64 | 0.000988499989 | F:\Program\VSCode\MyGit\ProxyAnalysis\outputs\c-mean-task-alignment-20261020\it1-rr1-05\audits\journal.jsonl | 3d077a84306ebf017492691b16787abb24de0f2aa740030d26bf44b6fd11f21d | ab298b478b4a4d5bbca01e4dfc940f5a | main/f0/vmess/G1/outer\|BA\|new |
| 6891718 | True | 38f0483b7d64c709903eeab81e09fe826dd882de976a38ee06ed3e35ce3fd7cd | 66 | 0.001033500012 | F:\Program\VSCode\MyGit\ProxyAnalysis\outputs\c-mean-task-alignment-20261020\it1-rr1-05\audits\journal.jsonl | e8f0b2e6485c6afc6071ffffc0da57761d8b3e544cadc64bae97e7aa2a619d4d | ab298b478b4a4d5bbca01e4dfc940f5a | main/f0/vmess/G1/outer\|BA\|old |
| 7360995 | True | 2a8a789643a43ebd57340ac6b6c0f09e59bcce5f8f879a5cc584b5bd5851f2c6 | 71 | 0.0009247000271 | F:\Program\VSCode\MyGit\ProxyAnalysis\outputs\c-mean-task-alignment-20261020\it1-rr1-05\audits\journal.jsonl | bb2028f8f7fb1504d721e10ab4c6e65d775ea15005b4d32261af0873ac659e2a | ab298b478b4a4d5bbca01e4dfc940f5a | source/f0/vmess/G2/i0/shadowsocks\|AB\|old |
| 7548130 | True | d9b2d169028c33acac18ae97e7a6e4be6995427dbdc2dff2ace51029ee90d6be | 73 | 0.0009725999844 | F:\Program\VSCode\MyGit\ProxyAnalysis\outputs\c-mean-task-alignment-20261020\it1-rr1-05\audits\journal.jsonl | 3a704ba8b3f8a6406417abb334801890efb05c4815855b909bb100262d3c08ba | ab298b478b4a4d5bbca01e4dfc940f5a | source/f0/vmess/G2/i0/shadowsocks\|AB\|new |
| 7735265 | True | 86f85910d024404b060b0f4ac6cb1f82377cbb939de491411db21a39428d5728 | 75 | 0.001060200011 | F:\Program\VSCode\MyGit\ProxyAnalysis\outputs\c-mean-task-alignment-20261020\it1-rr1-05\audits\journal.jsonl | e33d08ea94a4708ac60be75ae49984b5af34cd6f16b6c5c6216e334022b8da82 | ab298b478b4a4d5bbca01e4dfc940f5a | source/f0/vmess/G2/i0/shadowsocks\|BA\|new |
| 7921967 | True | 28c7d9c0d1fe21b0093dc534c2f5835e7f8053f465a08ddef2d982fcd7dd977e | 77 | 0.0009804000147 | F:\Program\VSCode\MyGit\ProxyAnalysis\outputs\c-mean-task-alignment-20261020\it1-rr1-05\audits\journal.jsonl | 92db3cf4a9f70242ab873b0d98b0bd26c5d46eedaf03e3813dc66d2847d413e7 | ab298b478b4a4d5bbca01e4dfc940f5a | source/f0/vmess/G2/i0/shadowsocks\|BA\|old |
| 8502355 | True | 27fe53689c61d59d6e2474694ef16a943e3a1a87226d7e0c47fbdfc1e1a295e3 | 82 | 0.0008647000068 | F:\Program\VSCode\MyGit\ProxyAnalysis\outputs\c-mean-task-alignment-20261020\it1-rr1-05\audits\journal.jsonl | ff4ccd7c8b4ec52e722afb1272e30e0068bda09adb23ff0a96e00cbe7f1f8301 | ab298b478b4a4d5bbca01e4dfc940f5a | main/f0/vmess/G2/outer\|AB\|old |
| 8734168 | True | 6d45287222cc81e125e2f4e21a8baf91b97bc09f929097b7e3f5128a8a931451 | 84 | 0.0009724999836 | F:\Program\VSCode\MyGit\ProxyAnalysis\outputs\c-mean-task-alignment-20261020\it1-rr1-05\audits\journal.jsonl | 95d89582759f165df2c7bbfc38770b7f5ce958b2a15aab9976ab257c976e3dbc | ab298b478b4a4d5bbca01e4dfc940f5a | main/f0/vmess/G2/outer\|AB\|new |
| 8965981 | True | f0c369339974ad501ad969bc13388f56ac9fc855ffa7a1d5fa00d3401ae4d2c5 | 86 | 0.001153799996 | F:\Program\VSCode\MyGit\ProxyAnalysis\outputs\c-mean-task-alignment-20261020\it1-rr1-05\audits\journal.jsonl | 96ca9de23136e8d3cd9ded320977db6662eb48aaaae4b26d56b386cb1d9530f9 | ab298b478b4a4d5bbca01e4dfc940f5a | main/f0/vmess/G2/outer\|BA\|new |
| 9197393 | True | d45d760fff79a8fc64d70711f2ac19675a68818b36d605e00f45db9312f1534e | 88 | 0.001053500018 | F:\Program\VSCode\MyGit\ProxyAnalysis\outputs\c-mean-task-alignment-20261020\it1-rr1-05\audits\journal.jsonl | 910a41cdaea455132af22788a784617314627fe37c738c03ceffa67f02825a62 | ab298b478b4a4d5bbca01e4dfc940f5a | main/f0/vmess/G2/outer\|BA\|old |

## 6 计时边界、路径、缓存与兼容性

旧align_seconds已包含旧初始化，所以预算只新增同边界new−old净差，不直接叠加新版完整耗时。同一作用域第一轮AB（old→new），第二轮BA（new→old）；版本内三臂固定P-Align→P-GroupAlign→G-Align，不挑最快轮次，不在两版间插入97候选搜索，不逐臂清空缓存。

旧/新模块、teacher/target缓存及输出隔离；保持相同prepare后哈希状态。teacher应首次miss后两次hit，新版target为paired miss、anonymous miss、anonymous hit，consumer固定alignment。不清空OS缓存，不称真实磁盘cold；未改变原CUDA FP64路径与指纹规则。生产指纹仍在计时内，证书比较在窗口外。

逐臂缓存及指纹：

| version | arm | builds | teacher_cache_hit_true | teacher_cache_hit_false | teacher_cache_hit_missing | target_cache_hit_true | target_cache_hit_false | target_cache_hit_missing | fingerprint_verified_true | fingerprint_verified_false | fingerprint_verified_missing |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| new | G-Align | 48 | 48 | 0 | 0 | 48 | 0 | 0 | 48 | 0 | 0 |
| new | P-Align | 48 | 0 | 48 | 0 | 0 | 48 | 0 | 48 | 0 | 0 |
| new | P-GroupAlign | 48 | 48 | 0 | 0 | 0 | 48 | 0 | 48 | 0 | 0 |
| old | G-Align | 48 | 48 | 0 | 0 | 0 | 0 | 48 | 48 | 0 | 0 |
| old | P-Align | 48 | 0 | 48 | 0 | 0 | 0 | 48 | 48 | 0 | 0 |
| old | P-GroupAlign | 48 | 48 | 0 | 0 | 0 | 0 | 48 | 48 | 0 | 0 |

完整序列分层耗时：

| kind | version | sequences | seconds_mean | seconds_max | seconds_sum |
| --- | --- | --- | --- | --- | --- |
| outer | new | 24 | 11.41162231 | 12.0768494 | 273.8789354 |
| outer | old | 24 | 12.08880428 | 13.0190534 | 290.1313027 |
| source | new | 24 | 9.293186004 | 9.9919668 | 223.0364641 |
| source | old | 24 | 9.864939338 | 10.4581329 | 236.7585441 |

净增量分层：

| kind | scopes | h_seconds_sum | h_seconds_mean | h_seconds_max | h_zero |
| --- | --- | --- | --- | --- | --- |
| outer | 12 | 0 | 0 | 0 | 12 |
| source | 12 | 0 | 0 | 0 | 12 |

新增8项逐项结果（秒）：

| role_id | kind | role_target | query_deployment | old_AB | new_AB | delta_AB | old_BA | new_BA | delta_BA | h_seconds | access_audit_complete | measured_in_run |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| source/f0/vmess/G2/i0/shadowsocks | source | vmess | shadowsocks | 10.0045742 | 9.7069464 | -0.2976278 | 10.3580866 | 9.7136472 | -0.6444394 | 0 | True | outputs/c-mean-task-alignment-20261020/it1-rr1-05 |
| source/f0/trojan/G2/i0/vmess | source | trojan | vmess | 10.3833652 | 9.9303894 | -0.4529758 | 10.4279097 | 9.6935163 | -0.7343934 | 0 | True | outputs/c-mean-task-alignment-20261020/it1-rr1-05 |
| main/f0/vmess/G0/outer | outer | vmess | vmess | 12.7600898 | 12.0404024 | -0.7196874 | 12.5548933 | 12.0711776 | -0.4837157 | 0 | True | outputs/c-mean-task-alignment-20261020/it1-rr1-05 |
| source/f0/vmess/G0/i0/shadowsocks | source | vmess | shadowsocks | 10.3133194 | 9.8792711 | -0.4340483 | 10.2905369 | 9.9919668 | -0.2985701 | 0 | True | outputs/c-mean-task-alignment-20261020/it1-rr1-05 |
| source/f0/vmess/G1/i0/shadowsocks | source | vmess | shadowsocks | 10.4581329 | 9.8089225 | -0.6492104 | 10.2632731 | 9.951606 | -0.3116671 | 0 | True | outputs/c-mean-task-alignment-20261020/it1-rr1-05 |
| main/f0/vmess/G2/outer | outer | vmess | vmess | 12.6759038 | 11.9621341 | -0.7137697 | 12.482007 | 12.0768494 | -0.4051576 | 0 | True | outputs/c-mean-task-alignment-20261020/it1-rr1-05 |
| main/f0/trojan/G2/outer | outer | trojan | trojan | 13.0190534 | 12.0064566 | -1.0125968 | 12.7537625 | 12.0087099 | -0.7450526 | 0 | True | outputs/c-mean-task-alignment-20261020/it1-rr1-05 |
| main/f0/vmess/G1/outer | outer | vmess | vmess | 12.8426621 | 11.913036 | -0.9296261 | 12.3366069 | 11.8689178 | -0.4676891 | 0 | True | outputs/c-mean-task-alignment-20261020/it1-rr1-05 |

完整24项合并表（秒）：

| role_id | kind | role_target | query_deployment | old_AB | new_AB | delta_AB | old_BA | new_BA | delta_BA | h_seconds | access_audit_complete | historical_access_audit_complete | measured_in_run |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| source/f0/shadowsocks/G0/i0/vless | source | shadowsocks | vless | 9.7213113 | 8.9914003 | -0.729911 | 9.6172451 | 8.9527149 | -0.6645302 | 0 | 未封存 | False | outputs/c-mean-task-alignment-20261020/rr1-it1-01 |
| main/f0/shadowsocks/G0/outer | outer | shadowsocks | shadowsocks | 12.0585175 | 11.2080579 | -0.8504596 | 11.8647658 | 11.180062 | -0.6847038 | 0 | 未封存 | False | outputs/c-mean-task-alignment-20261020/rr1-it1-01 |
| source/f0/shadowsocks/G1/i0/vless | source | shadowsocks | vless | 9.6505671 | 9.0362337 | -0.6143334 | 9.9337043 | 9.1287683 | -0.804936 | 0 | 未封存 | False | outputs/c-mean-task-alignment-20261020/rr1-it1-01 |
| main/f0/shadowsocks/G1/outer | outer | shadowsocks | shadowsocks | 12.0418605 | 11.2132971 | -0.8285634 | 11.7503992 | 11.1492376 | -0.6011616 | 0 | 未封存 | False | outputs/c-mean-task-alignment-20261020/rr1-it1-01 |
| source/f0/shadowsocks/G2/i0/vless | source | shadowsocks | vless | 9.6081591 | 9.0066308 | -0.6015283 | 9.4907228 | 8.9058553 | -0.5848675 | 0 | 未封存 | False | outputs/c-mean-task-alignment-20261020/rr1-it1-01 |
| main/f0/shadowsocks/G2/outer | outer | shadowsocks | shadowsocks | 11.7716582 | 11.0744041 | -0.6972541 | 11.804482 | 11.2188827 | -0.5855993 | 0 | 未封存 | False | outputs/c-mean-task-alignment-20261020/rr1-it1-01 |
| source/f0/vless/G0/i0/trojan | source | vless | trojan | 9.5116852 | 9.0074117 | -0.5042735 | 9.6074026 | 8.9587658 | -0.6486368 | 0 | 未封存 | False | outputs/c-mean-task-alignment-20261020/rr1-it1-01 |
| main/f0/vless/G0/outer | outer | vless | vless | 11.7515705 | 11.0259934 | -0.7255771 | 11.6154828 | 11.1914027 | -0.4240801 | 0 | 未封存 | False | outputs/c-mean-task-alignment-20261020/rr1-it1-01 |
| source/f0/vless/G1/i0/trojan | source | vless | trojan | 9.668116 | 9.0073592 | -0.6607568 | 9.6793045 | 9.0189164 | -0.6603881 | 0 | 未封存 | False | outputs/c-mean-task-alignment-20261020/rr1-it1-01 |
| main/f0/vless/G1/outer | outer | vless | vless | 11.708996 | 11.0804515 | -0.6285445 | 11.8867936 | 11.0434495 | -0.8433441 | 0 | 未封存 | False | outputs/c-mean-task-alignment-20261020/rr1-it1-01 |
| source/f0/vless/G2/i0/trojan | source | vless | trojan | 9.7800194 | 9.2433928 | -0.5366266 | 9.7094244 | 8.9797732 | -0.7296512 | 0 | 未封存 | False | outputs/c-mean-task-alignment-20261020/rr1-it1-01 |
| main/f0/vless/G2/outer | outer | vless | vless | 11.7252755 | 11.1285619 | -0.5967136 | 11.604419 | 11.0744692 | -0.5299498 | 0 | 未封存 | False | outputs/c-mean-task-alignment-20261020/rr1-it1-01 |
| source/f0/trojan/G0/i0/vmess | source | trojan | vmess | 9.4637232 | 8.9186408 | -0.5450824 | 9.6057953 | 9.001079 | -0.6047163 | 0 | 未封存 | False | outputs/c-mean-task-alignment-20261020/rr1-it1-01 |
| main/f0/trojan/G0/outer | outer | trojan | trojan | 11.7199035 | 11.0850293 | -0.6348742 | 11.6981319 | 10.9639108 | -0.7342211 | 0 | 未封存 | False | outputs/c-mean-task-alignment-20261020/rr1-it1-01 |
| source/f0/trojan/G1/i0/vmess | source | trojan | vmess | 9.5631418 | 9.1477562 | -0.4153856 | 9.649024 | 9.0555 | -0.593524 | 0 | 未封存 | False | outputs/c-mean-task-alignment-20261020/rr1-it1-01 |
| main/f0/trojan/G1/outer | outer | trojan | trojan | 11.8724905 | 11.2185899 | -0.6539006 | 11.8315774 | 11.075452 | -0.7561254 | 0 | 未封存 | False | outputs/c-mean-task-alignment-20261020/rr1-it1-01 |
| source/f0/vmess/G2/i0/shadowsocks | source | vmess | shadowsocks | 10.0045742 | 9.7069464 | -0.2976278 | 10.3580866 | 9.7136472 | -0.6444394 | 0 | True | False | outputs/c-mean-task-alignment-20261020/it1-rr1-05 |
| source/f0/trojan/G2/i0/vmess | source | trojan | vmess | 10.3833652 | 9.9303894 | -0.4529758 | 10.4279097 | 9.6935163 | -0.7343934 | 0 | True | False | outputs/c-mean-task-alignment-20261020/it1-rr1-05 |
| main/f0/vmess/G0/outer | outer | vmess | vmess | 12.7600898 | 12.0404024 | -0.7196874 | 12.5548933 | 12.0711776 | -0.4837157 | 0 | True | False | outputs/c-mean-task-alignment-20261020/it1-rr1-05 |
| source/f0/vmess/G0/i0/shadowsocks | source | vmess | shadowsocks | 10.3133194 | 9.8792711 | -0.4340483 | 10.2905369 | 9.9919668 | -0.2985701 | 0 | True | False | outputs/c-mean-task-alignment-20261020/it1-rr1-05 |
| source/f0/vmess/G1/i0/shadowsocks | source | vmess | shadowsocks | 10.4581329 | 9.8089225 | -0.6492104 | 10.2632731 | 9.951606 | -0.3116671 | 0 | True | False | outputs/c-mean-task-alignment-20261020/it1-rr1-05 |
| main/f0/vmess/G2/outer | outer | vmess | vmess | 12.6759038 | 11.9621341 | -0.7137697 | 12.482007 | 12.0768494 | -0.4051576 | 0 | True | False | outputs/c-mean-task-alignment-20261020/it1-rr1-05 |
| main/f0/trojan/G2/outer | outer | trojan | trojan | 13.0190534 | 12.0064566 | -1.0125968 | 12.7537625 | 12.0087099 | -0.7450526 | 0 | True | False | outputs/c-mean-task-alignment-20261020/it1-rr1-05 |
| main/f0/vmess/G1/outer | outer | vmess | vmess | 12.8426621 | 11.913036 | -0.9296261 | 12.3366069 | 11.8689178 | -0.4676891 | 0 | True | False | outputs/c-mean-task-alignment-20261020/it1-rr1-05 |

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
| source/f0/vmess/G2/i0/shadowsocks | source | AB | old-new | 10.0045742 | 9.7069464 | -0.2976278 | outputs/c-mean-task-alignment-20261020/it1-rr1-05 |
| source/f0/vmess/G2/i0/shadowsocks | source | BA | new-old | 10.3580866 | 9.7136472 | -0.6444394 | outputs/c-mean-task-alignment-20261020/it1-rr1-05 |
| source/f0/trojan/G2/i0/vmess | source | AB | old-new | 10.3833652 | 9.9303894 | -0.4529758 | outputs/c-mean-task-alignment-20261020/it1-rr1-05 |
| source/f0/trojan/G2/i0/vmess | source | BA | new-old | 10.4279097 | 9.6935163 | -0.7343934 | outputs/c-mean-task-alignment-20261020/it1-rr1-05 |
| main/f0/vmess/G0/outer | outer | AB | old-new | 12.7600898 | 12.0404024 | -0.7196874 | outputs/c-mean-task-alignment-20261020/it1-rr1-05 |
| main/f0/vmess/G0/outer | outer | BA | new-old | 12.5548933 | 12.0711776 | -0.4837157 | outputs/c-mean-task-alignment-20261020/it1-rr1-05 |
| source/f0/vmess/G0/i0/shadowsocks | source | AB | old-new | 10.3133194 | 9.8792711 | -0.4340483 | outputs/c-mean-task-alignment-20261020/it1-rr1-05 |
| source/f0/vmess/G0/i0/shadowsocks | source | BA | new-old | 10.2905369 | 9.9919668 | -0.2985701 | outputs/c-mean-task-alignment-20261020/it1-rr1-05 |
| source/f0/vmess/G1/i0/shadowsocks | source | AB | old-new | 10.4581329 | 9.8089225 | -0.6492104 | outputs/c-mean-task-alignment-20261020/it1-rr1-05 |
| source/f0/vmess/G1/i0/shadowsocks | source | BA | new-old | 10.2632731 | 9.951606 | -0.3116671 | outputs/c-mean-task-alignment-20261020/it1-rr1-05 |
| main/f0/vmess/G2/outer | outer | AB | old-new | 12.6759038 | 11.9621341 | -0.7137697 | outputs/c-mean-task-alignment-20261020/it1-rr1-05 |
| main/f0/vmess/G2/outer | outer | BA | new-old | 12.482007 | 12.0768494 | -0.4051576 | outputs/c-mean-task-alignment-20261020/it1-rr1-05 |
| main/f0/trojan/G2/outer | outer | AB | old-new | 13.0190534 | 12.0064566 | -1.0125968 | outputs/c-mean-task-alignment-20261020/it1-rr1-05 |
| main/f0/trojan/G2/outer | outer | BA | new-old | 12.7537625 | 12.0087099 | -0.7450526 | outputs/c-mean-task-alignment-20261020/it1-rr1-05 |
| main/f0/vmess/G1/outer | outer | AB | old-new | 12.8426621 | 11.913036 | -0.9296261 | outputs/c-mean-task-alignment-20261020/it1-rr1-05 |
| main/f0/vmess/G1/outer | outer | BA | new-old | 12.3366069 | 11.8689178 | -0.4676891 | outputs/c-mean-task-alignment-20261020/it1-rr1-05 |

\[\Delta_{i,k}=t^{new}_{i,k}-t^{old}_{i,k},\qquad h_i=\max(0,\Delta_{i,AB},\Delta_{i,BA}).\]

h是两次有符号净差的非负最大值，不是新版初始化总耗时，也不是置信上界。缺失作用域不填均值/零；旧16项的h不重新估计，也不外推给新8项。

## 7 活动账本、收尾与预算验收

- 当前已封存本轮活动观测：696.672454秒（11.611208分钟；0.193520小时）。
- 累计活动观测：5348.668388秒（89.144473分钟；1.485741小时）。
- 累计先导观测：5348.668391秒（89.144473分钟；1.485741小时）。
- 以上为报告读取账本时的观测点，可能早于最后原子提交；最终cost-ledger与finalization receipt为权威。
- 不使用任意固定5秒冻结整个收尾；报告、同步、封存的实际成本仍由父协调器持续采样。若最后提交存在尚未采样区间，必须在finalization中明确边界，不能将报告快照冒充精确退出秒数。

账本字段：

| 字段 | 值 |
| --- | --- |
| accounting | One live parent monotonic interval, no parent/child double charging |
| activity_cap_seconds | 900 |
| activity_seconds | 5348.668388 |
| completed_new_scopes | 8 |
| conservative_gate_seconds | 23040 |
| coordinator_pid | 19632 |
| full_cap_seconds | 28800 |
| parent_activity_seconds | 4651.995934 |
| parent_pilot_seconds | 4651.995937 |
| pilot_cap_seconds | 5700 |
| pilot_seconds | 5348.668391 |
| prior_launcher_tool_window_seconds_charged | 224.05 |
| rr1_activity_seconds | 696.6724538 |
| run_id | ab298b478b4a4d5bbca01e4dfc940f5a |
| snapshot_precedes_last_commit | True |
| snapshot_unix | 1792551563 |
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
| D_seconds | 18387.03256 |
| accounting_observation | merge_and_estimate invocation; final ledger includes subsequent closeout |
| activity_seconds | 5345.256047 |
| all_runtime_components_measured | False |
| budget_minimum_planning_hours | 10.46147456 |
| budget_requested_hours | 10.5 |
| budget_revision_approved | False |
| complete | True |
| diagnostic_extra_envelope_seconds | 0 |
| envelope_note | extra120max_source(h)+60max_outer(h), may overlap reserve; not acceptance gate |
| envelope_remaining_hours | 6.884386305 |
| envelope_total_hours | 8.369179651 |
| envelope_total_seconds | 30129.04674 |
| formula | A_observed+D+(1800+0.25D); D=162max_source(b+h)+72max_outer(b+h) |
| full_restart_allowed | False |
| h_rule | max(0,new_AB-old_AB,new_BA-old_BA) |
| historical_16_scope_access_audit_complete | False |
| new_8_scope_access_audit_complete | True |
| new_model_fits | 0 |
| new_suggested_gate_hours | 8.4 |
| old_conservative_gate_hours | 6.4 |
| old_full_cap_hours | 8 |
| passed | False |
| pilot_seconds | 5345.256049 |
| registered_estimate_inputs_complete | True |
| registered_total_hours | 8.369179651 |
| registered_total_seconds | 30129.04674 |
| remaining_hours | 6.884386305 |
| remaining_seconds | 24783.7907 |
| reserve_seconds | 6396.75814 |
| status | timing_inputs_complete_awaiting_full_budget_confirmation |
| suggested_additional_hours | 9.015206654 |
| target_init_inputs_complete | True |
| timing_seconds | 693.2601121 |
| version | CMA1-IT1-RR1-estimate-v1 |

分层外推：

| diagnostic_increment_envelope_seconds | kind | maximum_init_increment_seconds | maximum_seconds | median_seconds | pilot_scopes | remaining_scopes | remaining_seconds |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | source | 0 | 70.7406404 | 65.68460585 | 12 | 108 | 11459.98374 |
| 0 | outer | 0 | 96.2090113 | 92.57683045 | 12 | 48 | 6927.048814 |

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
- 本轮输出：`F:\Program\VSCode\MyGit\ProxyAnalysis\outputs\c-mean-task-alignment-20261020\it1-rr1-05`。
- 详细报告：`F:\Program\VSCode\MyGit\ProxyAnalysis\docs\c-mean-task-alignment\rr1\it1\recovery-rr1\attempt-05\complete-report-20261021.md`。
- 断点与保全：manifests/contract.json、reuse-16.json、preserved.json、qualification.json。
- 控制与访问：engineering/control-audit-tests.json、audits/sequence-receipts.json及序列journal/intent。
- 计时：timings/new-scope-summary.parquet、scope-summary.parquet、pairs.parquet、sequences.parquet、arms.parquet。
- 预算与收尾：cost-ledger.json、budget/estimate.json、finalization.json、stages/、failures/。
