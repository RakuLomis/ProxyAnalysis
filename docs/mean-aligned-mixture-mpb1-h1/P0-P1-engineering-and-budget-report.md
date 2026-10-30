# MPB1-H1 P0—P1工程、权限与预算先导报告

日期：2026-10-30。

执行状态：**P0_P1_passed_awaiting_full_budget_confirmation**。
本报告只整理调用方提供的封存汇总。先导不读取各角色的H数值、不进行H试评分；完整实验仍待用户确认。

## 1. 固定实验与本轮权限

将源内已冻结的Full-C＋半RR／半P训练风险迁移到原60个外层角色。β固定0.5，Z167-POS＝H96＋T11＋Q60-POS；新方法及匹配控制固定t=4，六类线性LR、原尺度及NR2数值门保持不变。
训练使用各角色允许的三源288次访问及目标C64次访问；该角色目标U训练两侧数值和H-pre持续禁止。H-post只能在全60角色模型端点封存后开放，H标签只能在全部逻辑预测封存后开放。
角色之间采用各自内容折及作用域，不共享跨角色学习得到的参数。所谓先导“0 H读取”指未打开各角色H能力包，不声称一个全局内容从未在其他合法训练角色中出现。

### 实际读取计数

| 能力 | 实际事件数 |
| --- | ---: |
| H-post | 0 |
| H标签 | 0 |
| H-pre | 0 |
| 目标U训练数值 | 0 |

缺失计数字段显示“未提供汇总”，不能自动将缺失记录解释为已审计的零。所有历史停止、修复及审计缺口由执行记录保留，本报告不补造历史事件。

## 2. 历史正则与七个逻辑臂

历史60角色的S／L-P原生t为56个t=4、4个t=1。新S-4／L-P-4只有在原生t=4且风险、坐标、参数及来源均相同时才建立精确别名；四个t=1角色在原训练材料上以t=4另行拟合。历史参数及原t=1目标不改写。
本轮保留F-P、F-RR、F-G、S-4、L-P-4、S-legacy、L-P-legacy。既检验匹配正则，也直接对照历史完整管线，不根据H结果选择更弱的版本。
L-P沿用原全六类small风险，2944行；不能改成仅U的生成材料。RR保留其原CORAL与Post_delta，不重算映射。

| 逻辑臂 | 每角色风险行数 | 先导用途 |
| --- | ---: | --- |
| F-P／F-G | 1312 | 固定Full-C448＋RR-U96＋生成U768 |
| F-RR | 544 | 同Full-C448＋RR-U96 |
| S-4／S-legacy | 640 | 匹配正则与历史强post控制 |
| L-P-4／L-P-legacy | 2944 | 匹配正则与历史small配对控制 |

Full-C中source-C raw／CORAL各192行、每行1/1152；真实C64行、每行1/192。U混合为RR96行每行1/576、生成768行每行1/4608；F-RR的RR-U每行1/288。总质量1、六类各1/6；损失不再除行数，bias不加L2。

## 3. 先导范围与实际端点

先导固定f0全部12角色，再加原生t=1的4个角色，共16个互异角色。它们按正则身份预登记，不按H表现选择。

| 计数 | 计划上限／固定数 | 本次提供的实际汇总 |
| --- | ---: | ---: |
| 已完成角色 | 16 | 16 |
| 新科学模型（含已核验复用） | 56＝48主模型＋8匹配控制 | 56 |
| 本次会话实际新拟合 | 可因兼容复用而少于56 | 56 |
| legacy唯一参数 | 32 | 32 |
| 匹配逻辑别名 | 24 | 24 |
| 逻辑端点 | 112 | 112 |
| 唯一参数端点 | 最多88 | 88 |

全轮计划为420逻辑端点；在全部历史兼容核验通过时，最多188新拟合＋120历史唯一模型＝308不同参数，另112个精确逻辑别名。先导通过后剩44角色最多新增132个主模型。别名不是额外训练或额外独立证据。

## 4. 工程、数值与屏障验收

验收只涉及来源、成员、材料、质量、CUDA数值、启动与收尾；没有先导F1放行门。充分训练目标仍为原带权CE＋原W上的L2，保留1024次LBFGS＋最多32次Newton、4000次迭代／20000次函数评价的统一政策。原坐标最大梯度≤1e−5，目标及梯度独立重放误差各<1e−10。
历史t=1参照按其原0.001目标核验；新t=4和匹配控制按0.0025目标核验，不能用错误目标拒绝旧模型。
屏障顺序固定为：全60角色逻辑模型封存→H-post统一推理→全10080逻辑预测封存→H标签评分。P0/P1只走模型侧。

| 验收字段 | 传入值 |
| --- | --- |
| passed | 是 |
| pilot_roles | 16.000 |
| logical_models | 112.000 |
| new_scientific_models | 56.000 |
| legacy_unique_models | 32.000 |
| exact_aliases | 24.000 |
| unique_models | 88.000 |
| actual_session_new_fits | 56.000 |
| verified_member_files | 312.000 |
| max_gradient | 9.994524e-06 |
| objective_replay_error | 5.551115e-17 |
| gradient_replay_error | 2.081668e-17 |
| max_lbfgs_updates | 81.000 |
| max_function_evaluations | 86.000 |
| max_newton_updates | 0.000 |
| accepted_recovery_new_fits | 0.000 |
| legacy_S_without_original_training_fingerprint | 16.000 |
| actual_H_post_reads | 0.000 |
| actual_H_label_reads | 0.000 |
| actual_H_pre_reads | 0.000 |
| target_U_training_numeric_reads | 0.000 |

## 5. 详细计时与CUDA

- 累计活动：812.565秒（13.54分钟）。
- 当前累计先导硬上限：3600.000秒（60.00分钟）。
- 先导、接口停止、修复、源码交接及报告收尾都计入同一累计活动台账；不能把并行求解的线程时间相加冒充墙时，也不能只按GPU活跃秒计费。

| GPU指标 | 汇总 |
| --- | --- |
| 设备 | 未提供汇总 |
| 利用率均值（%） | 27.686 |
| 利用率峰值（%） | 52.000 |
| Torch峰值allocated（MiB） | 3670.880 |
| Torch峰值reserved（MiB） | 4424.000 |
| 整卡占用峰值（MiB） | 6134.000 |

采用Pytorch312既有依赖及pandas／Arrow先于Torch的启动顺序，数值使用CUDA float64。来源认证、材料解包、哈希／文件封存与CPU控制会产生GPU空档；低平均利用率本身不代表训练无效。设备占用可能包含其他进程。

### 逐角色计时

| 角色 | 新拟合 | 别名 | legacy | 总墙时（秒） |
| --- | ---: | ---: | ---: | ---: |
| main/f0/shadowsocks/G0/outer | 3 | 2 | 2 | 10.995 |
| main/f0/shadowsocks/G1/outer | 3 | 2 | 2 | 2.582 |
| main/f0/shadowsocks/G2/outer | 3 | 2 | 2 | 2.401 |
| main/f0/vless/G0/outer | 3 | 2 | 2 | 1.793 |
| main/f0/vless/G1/outer | 3 | 2 | 2 | 1.961 |
| main/f0/vless/G2/outer | 3 | 2 | 2 | 2.306 |
| main/f0/trojan/G0/outer | 3 | 2 | 2 | 2.089 |
| main/f0/trojan/G1/outer | 3 | 2 | 2 | 1.795 |
| main/f0/trojan/G2/outer | 3 | 2 | 2 | 2.256 |
| main/f0/vmess/G0/outer | 3 | 2 | 2 | 2.451 |
| main/f0/vmess/G1/outer | 3 | 2 | 2 | 1.771 |
| main/f0/vmess/G2/outer | 3 | 2 | 2 | 2.611 |
| main/f1/vless/G2/outer | 5 | 0 | 2 | 2.899 |
| main/f3/vless/G1/outer | 5 | 0 | 2 | 3.038 |
| main/f3/vless/G2/outer | 5 | 0 | 2 | 3.049 |
| main/f4/vless/G2/outer | 5 | 0 | 2 | 3.088 |

### 阶段计时

| 阶段 | 状态 | 秒 |
| --- | --- | ---: |
| runtime_native_imports | 见验收记录 | 5.186 |
| P0_authenticated_outer_contract | 见验收记录 | 7.661 |
| P1_synthetic_materials_numeric_permissions_closeout | 见验收记录 | 1.251 |
| P1_outer_training_role | 见验收记录 | 11.118 |
| P1_outer_training_role | 见验收记录 | 2.702 |
| P1_outer_training_role | 见验收记录 | 2.525 |
| P1_outer_training_role | 见验收记录 | 1.909 |
| P1_outer_training_role | 见验收记录 | 2.083 |
| P1_outer_training_role | 见验收记录 | 2.429 |
| P1_outer_training_role | 见验收记录 | 2.209 |
| P1_outer_training_role | 见验收记录 | 1.911 |
| P1_outer_training_role | 见验收记录 | 2.374 |
| P1_outer_training_role | 见验收记录 | 2.570 |
| P1_outer_training_role | 见验收记录 | 1.885 |
| P1_outer_training_role | 见验收记录 | 2.731 |
| P1_outer_training_role | 见验收记录 | 3.022 |
| P1_outer_training_role | 见验收记录 | 3.163 |
| P1_outer_training_role | 见验收记录 | 3.176 |
| P1_outer_training_role | 见验收记录 | 3.208 |
| P1_independent_seal_and_readonly_recovery | 见验收记录 | 14.589 |

## 6. 完整实验预计与确认节点

完整运行仍待用户确认。本报告给出的是先导估计，不是已经完成的H评价，也不把源内约80.67%的结果当成外层结果。

| 预计字段 | 传入值 |
| --- | --- |
| passed | 是 |
| pilot_activity_seconds | 812.563 |
| cold_slowest_role_seconds | 10.995 |
| remaining_roles | 44.000 |
| new_remaining_fits | 132.000 |
| remaining_legacy_unique_models | 88.000 |
| remaining_role_allowance_seconds | 604.720 |
| unmeasured_global_lifecycle_reserve_seconds | 900.000 |
| conservative_cumulative_seconds | 2317.283 |
| proposed_cumulative_hard_seconds | 7200.000 |
| proposed_conservative_gate_seconds | 5760.000 |
| full_authorized | 否 |

上述预计字段只描述计时估计，不替代工程验收；即使计时已齐全，工程未通过时也不能据此启动完整轮。预计应覆盖剩余44角色、最慢材料／求解形状、旧参数核验、全局模型封存、H-post推理、统计与收尾储备。2944行LP控制及冷资产认证不可按模型数简单忽略。完整预算须包含已发生的全部先导活动。
后续若执行H评价，预登记六项F-P对照使用一个99.1666667%家族，共享30内容、六业务各五内容的10000次分层bootstrap；实践主参照为S-legacy，C总体F1损失不超过1个百分点、各部署不超过2个百分点。
H曾在历史研究中使用。本轮是固定方案的完整内部外层验证，不是首次外部盲测。源内P/G差异不显著、U准确率与概率质量可能和F1不同步，后续必须完整报告CE、Brier、修复／新增错误及C↔U方向，不能只列最高F1。

## 7. 本阶段结论边界

工程和预算验收通过，只表明具备进入下一阶段的条件；它没有证明F-P会超过历史84.16%或85.90%，没有建立精确身份的新增业务效力，也没有执行实际H分类。
源码、材料、模型、数据权限及数值门若需要改变，应单独登记；普通可逆接口修复也须保留原停止与恢复链，不覆盖旧结果。
