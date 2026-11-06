# RFD1 P0—P2工程、权限与预算报告

日期：2026-10-30。

执行状态：**pilot_complete_full_budget_confirmation_required**；传入总体验收：**是**。
本报告只消费本轮调用方已整理的汇总。P0—P2不读取任何本轮source-query或H数值、不评分业务、不以局部F1放行；完整实验仍待用户确认。

## 1. 本轮问题与固定设计

RFD1分解L-P与F-P之间四项已登记风险因素：C生成替换开关、U生成5%／50%剂量、U其余真实风险OLD／RR配方、U生成native／RR均值位置。16个P组合加S-4、RR-0、OLD-0、G-LP4、G-FP，共21规则。
本轮研究对象是完整六分类训练风险的归因，不把16格中的最高点事后升级为新主算法。全部167维输入、M8、冻结生成核、原尺度、t=4、L2=.0025及bias不惩罚保持不变。
源内各scope有两源144次访问＋目标C48次，合法训练192次；外层三源288次＋目标C64次，合法训练352次。分类单位是父访问，内部连接、两侧、重复和M8均随内容整体划分。

## 2. 权限及跨层屏障

实际目标U训练pre/post、query-pre与H-pre持续禁止。先导只使用合法训练能力、元数据及纯人工工程夹具；不借父外层参数或外层核补源内作用域。
完整执行的顺序固定为：两层全部3780模型端点认证封存→两层post统一预测→全部90720无标签预测封存→各层分别解锁标签及评分。不能先看source成绩后删改outer矩阵。

| 能力 | 实际读取计数 |
| --- | ---: |
| source-query-post | 0 |
| source-query标签 | 0 |
| source/query-pre | 0 |
| H-post | 0 |
| H标签 | 0 |
| H-pre | 0 |
| 目标U训练数值 | 0 |

缺失计数字段只显示“未提供汇总”。不能把没有记录等同于审计为零，不能事后补写历史访问日志。

## 3. P0材料与角点认证

默认认证复用TD1源内每scope全六类P/G native M8缓存，各1152行；外层沿用原CC1全六类M8各2304行。不调用生成器、不新增C生成；如默认缓存无法认证，应按登记边界停止，不能静默改为外层核或重采样。
P-R/G-R只对U加各自业务常量，使其均值匹配原RR。P/G减去自己的生成均值；RR使用原CORAL及冻结Post_delta。位置因子必须保持父内／父间中心化数组，且重放历史F-P/F-G实际U材料。
source的L-P-4角点是本轮新建1488行风险，历史没有同作用域、已真实query过的L-P-4端点可引用。其验收是独立逐类配方展开、尺度和充分求解；不能伪造旧预测重放，尤其不能借父外层L-P模型。外层对应2944行L-P-4与1312行F-P，才执行已有认证端点的原材料、目标及梯度重放。
每类质量固定1/6、总质量1，不再除行数；生成占比原LP为C类2.5%、U类5%、全目标1/30，FP为U类50%、全目标1/6，分母不能混用。

### 材料、来源与数值验收汇总

| field | value |
| --- | --- |
| passed | 是 |
| scopes_completed | 28 |
| source_scopes_completed | 12 |
| outer_scopes_completed | 16 |
| logical_models | 588 |
| new_scientific_models | 448 |
| actual_session_new_fits | 448 |
| old_reused | 140 |
| extra_G_reuse_activated | 是 |
| max_original_gradient | 9.994524e-06 |
| max_objective_replay_error | 8.326673e-17 |
| max_gradient_replay_error | 5.551115e-17 |
| max_atomic_CE_replay_error | 5.551115e-17 |
| full_metadata_scopes | 180 |
| closed_training_numeric_read_events | 384 |
| no_new_generation | 是 |
| no_kernel_loaded | 是 |
| readonly_recovery_new_fits | 0 |
| source_query_post_reads | 0 |
| source_query_label_reads | 0 |
| source_query_pre_reads | 0 |
| actual_H_post_reads | 0 |
| actual_H_label_reads | 0 |
| actual_H_pre_reads | 0 |
| target_U_training_numeric_reads | 0 |
| scientific_contract_unchanged | 是 |
| dependencies_changed | 否 |
| old_stops_preserved | 是 |

## 4. 先导名单、复用与实际拟合

名单固定为原source f0×i0四角色×三mask共12任务，加outer f0全部12角色与四个历史t1角色共16，合计28scope×21＝588逻辑端点；不根据业务结果挑名单。
基础兼容候选为source每scope4旧／17新、outer每scope5旧／16新：先导最多460新＋128旧，全轮最多3000新＋780旧。若额外56个原生t4的G-LP4严格认证成功，理论可降至全轮2944新＋836旧、先导448新＋140旧；该优化是否激活只能按本次实际验收，不能预先宣称。

| 实际计数项 | 传入汇总 |
| --- | ---: |
| 已完成scope | 28 |
| 已完成source任务 | 12 |
| 已完成outer角色 | 16 |
| 逻辑端点 | 588 |
| 新科学模型 | 448 |
| 本次会话实际新拟合 | 448 |
| 旧认证端点 | 140 |
| 额外Group复用激活 | 是 |

端点个数、实际优化器调用、兼容复用、逻辑别名与重试分别记账。尚未拟合的端点不默认为回退。已有端点只能在成员、标签、质量、坐标、正则、目标及求解定义的完整指纹通过后复用；F1或臂名相同不能认证材料等价。

## 5. 工程与数值边界

全部新读出为CUDA float64的167→6多项LR，原零初始化、可逆预条件化，L2仍施于原W，bias无惩罚。NR2为最多1024次LBFGS＋32次Newton，4000次迭代／20000次函数评价；原坐标最大梯度≤1e−5，独立目标／梯度重放误差各<1e−10。
21规则的有理数质量、行数、四因子不变量、七contrast单位及人工跨层屏障单独验收。E主效应每格系数±1/8；交互每格±1/4，f=c×d应得到I_CD=1。主效应之和不是LP→FP角点差，不能作唯一责任百分比分摊。
没有MSE、trace、训练CE或source业务分数放行门；工程通过不代表下游分类有收益。

## 6. 详细计时、累计预算与CUDA

- 本轮累计活动：1698.634秒（28.31分钟）。
- 独立先导累计上限：3600秒（60分钟）。
- 源码接入、认证、人工工程、28scope拟合／回读、停止修复及报告收尾均计入；不能把并行线程时间相加冒充墙时。

| field | value |
| --- | --- |
| samples | 423 |
| utilization_mean | 32.27423 |
| utilization_peak | 77 |
| device_memory_peak_MiB | 8019 |
| allocated_peak_MiB | 5371.00049 |
| reserved_peak_MiB | 6282 |

来源认证、文件哈希、原风险回读与CPU线搜索控制会形成GPU空档；本轮不以增加未登记模型或改精度来制造利用率。

### 逐scope计时

| scope_id | level | prepare_seconds | old_reused | expected_new_fits | fit_and_diagnostic_wall_seconds | total_seconds | new_fits | owned_scientific_models | models | query_reads |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| source/f0/shadowsocks/G0/i0/vless | source | 2.30424 | 4 | 17 | 45.26919 | 47.66856 | 17 | 17 | 21 | 0 |
| source/f0/shadowsocks/G1/i0/vless | source | 2.32933 | 4 | 17 | 37.31230 | 39.73211 | 17 | 17 | 21 | 0 |
| source/f0/shadowsocks/G2/i0/vless | source | 2.27341 | 4 | 17 | 46.90627 | 49.26013 | 17 | 17 | 21 | 0 |
| source/f0/vless/G0/i0/trojan | source | 2.42861 | 4 | 17 | 15.53734 | 18.04565 | 17 | 17 | 21 | 0 |
| source/f0/vless/G1/i0/trojan | source | 2.30072 | 4 | 17 | 17.63767 | 20.02823 | 17 | 17 | 21 | 0 |
| source/f0/vless/G2/i0/trojan | source | 2.28512 | 4 | 17 | 16.66019 | 19.03073 | 17 | 17 | 21 | 0 |
| source/f0/trojan/G0/i0/vmess | source | 2.45122 | 4 | 17 | 20.27699 | 22.81808 | 17 | 17 | 21 | 0 |
| source/f0/trojan/G1/i0/vmess | source | 2.36326 | 4 | 17 | 13.62322 | 16.07576 | 17 | 17 | 21 | 0 |
| source/f0/trojan/G2/i0/vmess | source | 2.26797 | 4 | 17 | 19.43970 | 21.79553 | 17 | 17 | 21 | 0 |
| source/f0/vmess/G0/i0/shadowsocks | source | 2.36259 | 4 | 17 | 9.86173 | 12.31884 | 17 | 17 | 21 | 0 |
| source/f0/vmess/G1/i0/shadowsocks | source | 2.29833 | 4 | 17 | 12.14651 | 14.53992 | 17 | 17 | 21 | 0 |
| source/f0/vmess/G2/i0/shadowsocks | source | 2.31960 | 4 | 17 | 9.83782 | 12.25194 | 17 | 17 | 21 | 0 |
| main/f0/shadowsocks/G0/outer | outer | 4.47242 | 6 | 15 | 7.90812 | 12.51297 | 15 | 15 | 21 | 0 |
| main/f0/shadowsocks/G1/outer | outer | 4.61464 | 6 | 15 | 9.00245 | 13.74950 | 15 | 15 | 21 | 0 |
| main/f0/shadowsocks/G2/outer | outer | 4.40792 | 6 | 15 | 8.46974 | 13.00529 | 15 | 15 | 21 | 0 |
| main/f0/vless/G0/outer | outer | 4.48077 | 6 | 15 | 12.18970 | 16.81531 | 15 | 15 | 21 | 0 |
| main/f0/vless/G1/outer | outer | 4.72333 | 6 | 15 | 18.77749 | 23.65472 | 15 | 15 | 21 | 0 |
| main/f0/vless/G2/outer | outer | 4.33618 | 6 | 15 | 19.71033 | 24.18378 | 15 | 15 | 21 | 0 |
| main/f0/trojan/G0/outer | outer | 4.24479 | 6 | 15 | 15.18349 | 19.57515 | 15 | 15 | 21 | 0 |
| main/f0/trojan/G1/outer | outer | 4.32195 | 6 | 15 | 17.19163 | 21.67296 | 15 | 15 | 21 | 0 |
| main/f0/trojan/G2/outer | outer | 4.35195 | 6 | 15 | 17.14783 | 21.63994 | 15 | 15 | 21 | 0 |
| main/f0/vmess/G0/outer | outer | 4.33874 | 6 | 15 | 22.94290 | 27.42891 | 15 | 15 | 21 | 0 |
| main/f0/vmess/G1/outer | outer | 4.31026 | 6 | 15 | 13.28968 | 17.75182 | 15 | 15 | 21 | 0 |
| main/f0/vmess/G2/outer | outer | 4.48854 | 6 | 15 | 18.77334 | 23.41173 | 15 | 15 | 21 | 0 |
| main/f1/vless/G2/outer | outer | 4.30378 | 5 | 16 | 17.93653 | 22.35547 | 16 | 16 | 21 | 0 |
| main/f3/vless/G1/outer | outer | 4.27977 | 5 | 16 | 20.69279 | 25.08370 | 16 | 16 | 21 | 0 |
| main/f3/vless/G2/outer | outer | 4.30907 | 5 | 16 | 20.67895 | 25.10200 | 16 | 16 | 21 | 0 |
| main/f4/vless/G2/outer | outer | 4.30687 | 5 | 16 | 18.63405 | 23.06016 | 16 | 16 | 21 | 0 |

### 阶段计时

| phase | seconds |
| --- | --- |
| runtime-and-source-authentication | 5.37253 |
| P0-closed-metadata-inventory-180 | 20.85784 |
| P1-synthetic-contract-risk-and-CUDA | 4.53967 |
| P0-all-28-material-and-historical-risk-preflight | 102.59224 |
| P2-28-scope-original-risk-pilot | 633.16219 |
| P2-independent-seal-and-readonly-recovery | 125.76497 |

## 7. 完整轮预算建议与确认节点

完整scope为120源内＋60外层，共3780逻辑模型；source60480、outer30240条预测，总90720。两个层级分别为18／30独立内容、288／480唯一访问，不能把角色、八视图或复用端点当新增独立样本。
拟议完整累计硬上限8小时、保守预计门6.4小时，包含先导；这是待用户确认的新预算，不沿用历史轮次余额，也不是承诺耗时。

| field | value |
| --- | --- |
| full_authorized | 否 |
| total_logical_models | 3780 |
| qualified_candidate_total_old | 836 |
| expected_total_new_scientific_models | 2944 |
| pilot_new_scientific_models | 448 |
| remaining_new_scientific_models | 2496 |
| remaining_old_qualification_candidates | 696 |
| remaining_scopes | 152 |
| levels.source.remaining_scopes | 108 |
| levels.source.pilot_max_scope_seconds | 49.26013 |
| levels.source.conservative_remaining_seconds | 6650.11717 |
| levels.outer.remaining_scopes | 44 |
| levels.outer.pilot_max_scope_seconds | 27.42891 |
| levels.outer.conservative_remaining_seconds | 1508.58999 |
| inference_statistics_closeout_reserve_seconds | 1200 |
| estimated_remaining_seconds | 9358.70716 |
| conservative_cumulative_seconds | 11057.29159 |
| proposed_hard_seconds | 28800 |
| proposed_expected_gate_seconds | 23040 |
| passes_proposed_expected_gate | 是 |
| note | Both layers must seal all models before either query/H; forecast is not authorization. |

预计必须覆盖剩余不同形状scope、冷认证／热恢复、最慢部署、全部风险及诊断、两层封存／推理／bootstrap与收尾储备。先导计时不齐全或工程未通过时，不以粗估自动启动完整轮。若默认全缓存失败，额外物化权限及成本须单独登记。

## 8. 未来统计及本阶段结论边界

未来每层在部署×mask内先合并该层内容折的完整六类CM，再算U/C/all F1，并等权汇总。四平均主效应和三交互各层独立组成七项家族，双侧99.285714%、10000次业务分层共享内容簇bootstrap，seed2026103007；source18内容每业务3、outer30每业务5。两个家族不拼池，也不声明全14项联合0.05保证。
C代价按相对S-4及L-P-4完整报告，总体允许损失1个百分点、每部署2个百分点，是实践筛查而非统计非劣或逐角色启用门。Group只在两个端点作控制，不据此覆盖全部16格的精确身份归因。
本先导没有真实query/H分类结果。工程与预算资格只说明能否进入预登记的完整实验；最高点估计、局部几何改善和角点重放都不构成新算法效力证据。旧结果、原停止及审计缺口保持原状。
