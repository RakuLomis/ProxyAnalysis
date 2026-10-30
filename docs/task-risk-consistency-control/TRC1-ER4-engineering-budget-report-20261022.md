# TRC1-ER4：工程执行修订 P0—P2 先导详细报告

日期：2026-10-22。范围只到可信来源登记、固定工程先导与预算核验；本报告不包含源内query或实际H的业务分类结论。

**当前状态：先导停止或未完成；已合格端点保留，不能将缺项填零或改判通过。**

本次是独立ER4命名空间中的工程修订；原run与原停止记录均未覆盖。本版继承C1的complete元数据解析器、历史补充索引认证链，恢复P0—P2；沿用已验证的Arrow-first入口及累计账本。沿用ER1的监督及收尾接口。模型、损失、数据权限、正则、候选和数值验收门保持原合同。报告生成后仍需完成封存、最终账本和completion；本报告中的检查状态不能替代最终completion.json的严格passed状态。

| field | value |
| --- | --- |
| prior_activity_seconds | 771.000000 |
| new_parent_activity_seconds | 969.194882 |
| cumulative_activity_seconds | 1740.194883 |
| pilot_cap_seconds | 1800.000000 |
| import_startup_activity_included | 是 |
| supervisor_epoch_not_overwritten | 是 |
| closeout_stage | report_before_final_seal |
| primary_state | stop_pilot_cumulative_budget |

| field | value |
| --- | --- |
| type | SafeStop |
| message | 30min cumulative pilot cap: 60s closeout reserve reached |
| traceback | Traceback (most recent call last):   File "F:\Program\VSCode\MyGit\ProxyAnalysis\eval\task_risk_consistency_control_er4\run_pilot.py", line 229, in main     c.guard();receipts.append(engineering.run_fold(r,fold,K))                               ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^   File "F:\Program\VSCode\MyGit\ProxyAnalysis\eval\task_risk_consistency_control_er4\engineering.py", line 82, in run_fold     c.guard()   File "F:\Program\VSCode\MyGit\ProxyAnalysis\eval\task_risk_consistency_control_er4\common.py", line 115, in guard     if elapsed()>=1740.:raise SafeStop('30min cumulative pilot cap: 60s closeout reserve reached')                         ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^ common.SafeStop: 30min cumulative pilot cap: 60s closeout reserve reached  |

本次未提供该项完整产物，不能据此填零或宣布通过。

## 1 研究问题与已执行范围

TRC1拟检验：在相同基础P/G核及最终small训练风险下，用合法C真实内容外CE选择有限漂移候选，是否比匹配零点学生的分数均值目标更有业务用途。DI1揭示目标恢复与真实迁移失配，但没有证明改用CE一定有效。本次只核验实现、数值稳定性与成本，不选择获胜候选。

| field | value |
| --- | --- |
| scopes | 72 |
| source_tasks | 12 |
| outer_roles | 60 |
| fold_resources | 288 |
| fold_pools | 576 |
| full_C_pools | 144 |
| pool_checks | 720 |
| distinct_visits | 480 |
| contents | 30 |
| source_pre_connections | 23566 |
| potential_outer_zero_aliases | 112 |
| exact_outer_zero_aliases | 0 |
| new_outer_zero_t4_models_required | 8 |
| new_source_small_zero_models_required | 24 |
| pilot_source_scopes | 4 |
| pilot_outer_scopes | 4 |
| pilot_fold_kernel_waves | 64 |
| pilot_source_receipts | 32 |
| pilot_outer_receipts | 32 |
| pilot_LR_max | 256 |
| old_t_counts | {'t4': 56, 't1': 4} |
| completed_fold_kernel_receipts | 44 |
| fits_started | 176 |
| fits_accepted | 176 |
| complete_inventory_available | 是 |

固定工程集合为f0的四源内作用域＋四正式作用域：按SS／VLESS／Trojan／VMess分别配G0／G1／G2／G0。每作用域P/G两核、四内容折、三个固定候选，另独立重拟合每个零点一次。完整先导对应64个fold×K单元、192个主学生＋64个独立零点复算＝256次物理LR拟合。

三个工程候选为δ＝0、−0.125e₀、+0.125e₀，仅是原25候选库中的固定子集。没有跑完25候选、没有挑δ、没有依据某部署反馈决定扩充范围。

## 2 来源、权限及阶段屏障

沿用167维Z167-POS、四TCP部署、原内容折和P/G核。旧CMA1、DI1、CR1产物只读，历史停止、访问日志与SHA来源缺口保留，不用新P0回填当时不存在的记录。

每内折的held C内容从所有源部署和目标C训练中全局排除；先按元数据成员及Arrow过滤，再加载数值。mu/scale、CORAL及学生仅由剩余真实source/C训练数据构建。源内也使用small四槽，不再调用旧生成质量2/3的source分支。

每个fold/K另存scope.json、smallstats.json、slot-zero-row-metadata.parquet、slot-smallstats.json、各候选materials清单及总material-manifest.json。行清单保留行键、父访问、内容、输入视图、标签、sample_mass和来源；候选保存训练/行指纹与provenance。source-cloud-audits.json按父访问顺序保留固定key/purpose、每访问zero_replay、sampler audit和zscale；不落盘潜在云或25份候选矩阵。材料准备和封存成本进入实际计时。

| 范围 | 训练源访问 | 训练C访问 | M8生成行 | 四槽计算行 | held C访问 |
| --- | --- | --- | --- | --- | --- |
| 源内fold | 120 | 36 | 960 | 1236 | 12 |
| 正式fold | 240 | 48 | 1920 | 2448 | 16 |

每个fold/K先充分拟合、验收并封存三个主候选与独立零点复算，随后才释放held C-post/labels。held C-pre的原M8云只用于Mean对照，不进入该折学生训练。P均值目标来自C-paired的同次桥；G均值目标来自独立C-group-post匿名袋，不经C-post身份桥构造。

本次没有读取源内query、实际H-post/H标签、实际H-pre、目标U训练两侧或native PCAP。held C全部属于合法C校正反馈，不能称为最终方法的独立业务测试。

## 3 模型、候选和风险定义

所有学生为CUDA float64的167维六类LR，固定t＝4：加权CE＋0.0025||W||²，bias不惩罚。真实源／CORAL／生成／真实C质量为1/3、0.3、1/30、1/3；每类质量1/6，总质量1，不再除以行数或view数以外的额外分母。

数值后端保持原1024次LBFGS＋最多32次Newton，max_iter＝4000、max_eval＝20000；原坐标最大梯度≤1e-5，独立目标及梯度重放≤1e-10。没有新网络或优化器政策。

Mean使用同fold、同K、δ＝0学生作为冻结教师，五维固定Helmert类别对比坐标。M-P为同次生成均值分数与真实post分数的MSE；M-G为匿名同内容均值目标MSE。**G袋内不可约常数只单列，不加入M-G选择分数，也不加入M-G零点分母。**这是新合同，不冒充旧完整4×4平方损失在归一化后仍等价。

Risk对每候选重新充分拟合small学生，再评价其真实held C的CE。该目标只需要业务标签，没有新的逐访问pre/post目标桥；R-P/R-G的身份差异来自基础核管线。四臂是紧凑对照矩阵，不能把P/G在两种目标中的变化解释成完全对称的factorial身份效应。

四fold原始反馈先等权汇总，然后各自除以δ＝0原始反馈（下限1e-12），再加||δ||²/12，ρ＝1。MSE和CE采用新的无量纲定义；不是沿用旧目标单位。全25库全部非零候选惩罚相同，为0.0013020833；因此只检验零点和单坐标±0.125的有限库，不声称完整12维联合优化。

训练源M8云key冻结为`TRC1-fold-v1|{role_id}|fold={fold}`，purpose为`classification-train`；所有候选共享同一潜在云、donor、噪声、父访问顺序和zscale，不重抽直到有利。

## 4 工程与数值验收

| field | value |
| --- | --- |
| passed | 否 |
| primary_state | stop_pilot_cumulative_budget |
| closeout_stage | report_before_final_seal |

| field | value |
| --- | --- |
| four_fold_groups | 10 |
| maximum_M_normalized_repeat_difference | 0 |
| maximum_Q_normalized_repeat_difference | 0 |
| normalized_repeat_gate | 0.000010 |
| independent_refit_logits_are_descriptive | 是 |
| fitted_parameter_bit_equivalence_required | 否 |

同一冻结参数的批量／逐行前向核对门为1e-10。独立重新拟合的零点不要求参数或logits逐位相同；其logit差仅描述。正式重复稳定性门是四fold汇总、按各自零点归一化后，选择分数波动≤1e-5。Mean用原零点与独立复算零点分别作为教师，所有三候选都重算M原始项；Risk记录独立零点Q，检验替代零点归一化带来的分数变化。

### 4.1 原始M/Q反馈与匿名常数：只作工程观察

| role_id | K | candidate_id | folds | M_raw | M_raw_repeat_teacher | anonymous_within_post_constant | anonymous_within_post_constant_repeat_teacher | Q_raw | Q_raw_zero_repeat | accuracy_C | true_margin_C |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| main/f0/shadowsocks/G0/outer | G | 0 | 4 | 8.370828 | 8.370828 | 2.425962 | 2.425962 | 0.528613 | 0.528613 | 0.828125 | 2.435648 |
| main/f0/shadowsocks/G0/outer | G | 1 | 4 | 8.731204 | 8.731204 | 2.425962 | 2.425962 | 0.516729 | 0.528613 | 0.828125 | 2.473241 |
| main/f0/shadowsocks/G0/outer | G | 2 | 4 | 8.191051 | 8.191051 | 2.425962 | 2.425962 | 0.539818 | 0.528613 | 0.843750 | 2.441327 |
| main/f0/shadowsocks/G0/outer | P | 0 | 4 | 2.635725 | 2.635725 | 0 | 0 | 0.539847 | 0.539847 | 0.843750 | 3.024797 |
| main/f0/shadowsocks/G0/outer | P | 1 | 4 | 2.704610 | 2.704610 | 0 | 0 | 0.548505 | 0.539847 | 0.843750 | 3.012447 |
| main/f0/shadowsocks/G0/outer | P | 2 | 4 | 3.092225 | 3.092225 | 0 | 0 | 0.545058 | 0.539847 | 0.828125 | 3.023291 |
| source/f0/shadowsocks/G0/i0/vless | G | 0 | 4 | 7.291160 | 7.291160 | 2.611988 | 2.611988 | 0.305288 | 0.305288 | 0.875000 | 2.897552 |
| source/f0/shadowsocks/G0/i0/vless | G | 1 | 4 | 8.997619 | 8.997619 | 2.611988 | 2.611988 | 0.292425 | 0.305288 | 0.895833 | 2.917354 |
| source/f0/shadowsocks/G0/i0/vless | G | 2 | 4 | 6.604867 | 6.604867 | 2.611988 | 2.611988 | 0.283712 | 0.305288 | 0.916667 | 2.922169 |
| source/f0/shadowsocks/G0/i0/vless | P | 0 | 4 | 5.476033 | 5.476033 | 0 | 0 | 0.562507 | 0.562507 | 0.875000 | 2.918753 |
| source/f0/shadowsocks/G0/i0/vless | P | 1 | 4 | 5.275262 | 5.275262 | 0 | 0 | 0.545403 | 0.562507 | 0.875000 | 2.930033 |
| source/f0/shadowsocks/G0/i0/vless | P | 2 | 4 | 5.965529 | 5.965529 | 0 | 0 | 0.557303 | 0.562507 | 0.875000 | 2.914997 |
| source/f0/trojan/G2/i0/vmess | G | 0 | 4 | 7.950605 | 7.950605 | 2.281967 | 2.281967 | 0.526534 | 0.526534 | 0.875000 | 2.072987 |
| source/f0/trojan/G2/i0/vmess | G | 1 | 4 | 7.376833 | 7.376833 | 2.281967 | 2.281967 | 0.523816 | 0.526534 | 0.895833 | 2.122528 |
| source/f0/trojan/G2/i0/vmess | G | 2 | 4 | 8.949237 | 8.949237 | 2.281967 | 2.281967 | 0.530952 | 0.526534 | 0.895833 | 2.068644 |
| source/f0/trojan/G2/i0/vmess | P | 0 | 4 | 7.887150 | 7.887150 | 0 | 0 | 0.596153 | 0.596153 | 0.833333 | 2.423839 |
| source/f0/trojan/G2/i0/vmess | P | 1 | 4 | 7.599264 | 7.599264 | 0 | 0 | 0.567262 | 0.596153 | 0.833333 | 2.444537 |
| source/f0/trojan/G2/i0/vmess | P | 2 | 4 | 9.012362 | 9.012362 | 0 | 0 | 0.592501 | 0.596153 | 0.854167 | 2.426446 |
| source/f0/vless/G1/i0/trojan | G | 0 | 4 | 8.077399 | 8.077399 | 1.850353 | 1.850353 | 0.240932 | 0.240932 | 0.895833 | 3.096552 |
| source/f0/vless/G1/i0/trojan | G | 1 | 4 | 7.869658 | 7.869658 | 1.850353 | 1.850353 | 0.249269 | 0.240932 | 0.895833 | 3.091000 |
| source/f0/vless/G1/i0/trojan | G | 2 | 4 | 8.695744 | 8.695744 | 1.850353 | 1.850353 | 0.223573 | 0.240932 | 0.916667 | 3.139511 |
| source/f0/vless/G1/i0/trojan | P | 0 | 4 | 4.493351 | 4.493351 | 0 | 0 | 0.374564 | 0.374564 | 0.916667 | 3.299834 |
| source/f0/vless/G1/i0/trojan | P | 1 | 4 | 4.714040 | 4.714040 | 0 | 0 | 0.372084 | 0.374564 | 0.916667 | 3.341742 |
| source/f0/vless/G1/i0/trojan | P | 2 | 4 | 4.898243 | 4.898243 | 0 | 0 | 0.389675 | 0.374564 | 0.937500 | 3.255926 |
| source/f0/vmess/G0/i0/shadowsocks | G | 0 | 4 | 8.136736 | 8.136736 | 2.404223 | 2.404223 | 0.430378 | 0.430378 | 0.854167 | 2.429393 |
| source/f0/vmess/G0/i0/shadowsocks | G | 1 | 4 | 8.587038 | 8.587038 | 2.404223 | 2.404223 | 0.425277 | 0.430378 | 0.854167 | 2.444161 |
| source/f0/vmess/G0/i0/shadowsocks | G | 2 | 4 | 8.490813 | 8.490813 | 2.404223 | 2.404223 | 0.443449 | 0.430378 | 0.833333 | 2.379623 |
| source/f0/vmess/G0/i0/shadowsocks | P | 0 | 4 | 2.542053 | 2.542053 | 0 | 0 | 0.379129 | 0.379129 | 0.833333 | 3.325344 |
| source/f0/vmess/G0/i0/shadowsocks | P | 1 | 4 | 3.071180 | 3.071180 | 0 | 0 | 0.404029 | 0.379129 | 0.833333 | 3.342124 |
| source/f0/vmess/G0/i0/shadowsocks | P | 2 | 4 | 5.079112 | 5.079112 | 0 | 0 | 0.374124 | 0.379129 | 0.833333 | 3.300415 |

### 4.2 归一化与零点复算敏感性：不选候选

| role_id | K | candidate_id | M0_denominator | Q0_denominator | M0_floor_active | Q0_floor_active | penalty | M_score | Q_score | M_score_repeat_difference | Q_score_repeat_difference |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| main/f0/shadowsocks/G0/outer | G | 0 | 8.370828 | 0.528613 | 否 | 否 | 0 | 1.000000 | 1.000000 | 0 | 0 |
| main/f0/shadowsocks/G0/outer | G | 1 | 8.370828 | 0.528613 | 否 | 否 | 0.001302 | 1.044354 | 0.978822 | 0 | 0 |
| main/f0/shadowsocks/G0/outer | G | 2 | 8.370828 | 0.528613 | 否 | 否 | 0.001302 | 0.979825 | 1.022499 | 0 | 0 |
| main/f0/shadowsocks/G0/outer | P | 0 | 2.635725 | 0.539847 | 否 | 否 | 0 | 1.000000 | 1.000000 | 0 | 0 |
| main/f0/shadowsocks/G0/outer | P | 1 | 2.635725 | 0.539847 | 否 | 否 | 0.001302 | 1.027437 | 1.017338 | 0 | 0 |
| main/f0/shadowsocks/G0/outer | P | 2 | 2.635725 | 0.539847 | 否 | 否 | 0.001302 | 1.174499 | 1.010954 | 0 | 0 |
| source/f0/shadowsocks/G0/i0/vless | G | 0 | 7.291160 | 0.305288 | 否 | 否 | 0 | 1.000000 | 1.000000 | 0 | 0 |
| source/f0/shadowsocks/G0/i0/vless | G | 1 | 7.291160 | 0.305288 | 否 | 否 | 0.001302 | 1.235347 | 0.959169 | 0 | 0 |
| source/f0/shadowsocks/G0/i0/vless | G | 2 | 7.291160 | 0.305288 | 否 | 否 | 0.001302 | 0.907175 | 0.930627 | 0 | 0 |
| source/f0/shadowsocks/G0/i0/vless | P | 0 | 5.476033 | 0.562507 | 否 | 否 | 0 | 1.000000 | 1.000000 | 0 | 0 |
| source/f0/shadowsocks/G0/i0/vless | P | 1 | 5.476033 | 0.562507 | 否 | 否 | 0.001302 | 0.964638 | 0.970894 | 0 | 0 |
| source/f0/shadowsocks/G0/i0/vless | P | 2 | 5.476033 | 0.562507 | 否 | 否 | 0.001302 | 1.090691 | 0.992051 | 0 | 0 |
| source/f0/trojan/G2/i0/vmess | G | 0 | 7.950605 | 0.526534 | 否 | 否 | 0 | 1.000000 | 1.000000 | 0 | 0 |
| source/f0/trojan/G2/i0/vmess | G | 1 | 7.950605 | 0.526534 | 否 | 否 | 0.001302 | 0.929135 | 0.996139 | 0 | 0 |
| source/f0/trojan/G2/i0/vmess | G | 2 | 7.950605 | 0.526534 | 否 | 否 | 0.001302 | 1.126907 | 1.009692 | 0 | 0 |
| source/f0/trojan/G2/i0/vmess | P | 0 | 7.887150 | 0.596153 | 否 | 否 | 0 | 1.000000 | 1.000000 | 0 | 0 |
| source/f0/trojan/G2/i0/vmess | P | 1 | 7.887150 | 0.596153 | 否 | 否 | 0.001302 | 0.964801 | 0.952840 | 0 | 0 |
| source/f0/trojan/G2/i0/vmess | P | 2 | 7.887150 | 0.596153 | 否 | 否 | 0.001302 | 1.143966 | 0.995176 | 0 | 0 |
| source/f0/vless/G1/i0/trojan | G | 0 | 8.077399 | 0.240932 | 否 | 否 | 0 | 1.000000 | 1.000000 | 0 | 0 |
| source/f0/vless/G1/i0/trojan | G | 1 | 8.077399 | 0.240932 | 否 | 否 | 0.001302 | 0.975583 | 1.035907 | 0 | 0 |
| source/f0/vless/G1/i0/trojan | G | 2 | 8.077399 | 0.240932 | 否 | 否 | 0.001302 | 1.077855 | 0.929256 | 0 | 0 |
| source/f0/vless/G1/i0/trojan | P | 0 | 4.493351 | 0.374564 | 否 | 否 | 0 | 1.000000 | 1.000000 | 0 | 0 |
| source/f0/vless/G1/i0/trojan | P | 1 | 4.493351 | 0.374564 | 否 | 否 | 0.001302 | 1.050417 | 0.994682 | 0 | 0 |
| source/f0/vless/G1/i0/trojan | P | 2 | 4.493351 | 0.374564 | 否 | 否 | 0.001302 | 1.091411 | 1.041644 | 0 | 0 |
| source/f0/vmess/G0/i0/shadowsocks | G | 0 | 8.136736 | 0.430378 | 否 | 否 | 0 | 1.000000 | 1.000000 | 0 | 0 |
| source/f0/vmess/G0/i0/shadowsocks | G | 1 | 8.136736 | 0.430378 | 否 | 否 | 0.001302 | 1.056644 | 0.989450 | 0 | 0 |
| source/f0/vmess/G0/i0/shadowsocks | G | 2 | 8.136736 | 0.430378 | 否 | 否 | 0.001302 | 1.044818 | 1.031673 | 0 | 0 |
| source/f0/vmess/G0/i0/shadowsocks | P | 0 | 2.542053 | 0.379129 | 否 | 否 | 0 | 1.000000 | 1.000000 | 0 | 0 |
| source/f0/vmess/G0/i0/shadowsocks | P | 1 | 2.542053 | 0.379129 | 否 | 否 | 0.001302 | 1.209452 | 1.066979 | 0 | 0 |
| source/f0/vmess/G0/i0/shadowsocks | P | 2 | 2.542053 | 0.379129 | 否 | 否 | 0.001302 | 1.999338 | 0.988100 | 0 | 0 |

这里的CE、accuracy及margin都是合法held C的校正反馈，不是source-query/H成绩。未要求候选M/Q必须下降，也未要求四臂必须显著超过旧L-P；本轮不计算新统计区间。

## 5 实际成本与完整实验预计

| kind | prepare_seconds__mean | prepare_seconds__max | source_cloud_seconds__mean | source_cloud_seconds__max | source_feature_seconds__mean | source_feature_seconds__max | main_fit_seconds__mean | main_fit_seconds__max | repeat_fit_seconds__mean | repeat_fit_seconds__max | seal_seconds__mean | seal_seconds__max | held_read_seconds__mean | held_read_seconds__max | held_feature_seconds__mean | held_feature_seconds__max | scoring_seconds__mean | scoring_seconds__max | total_seconds__mean | total_seconds__max |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| outer | 0.739553 | 0.887031 | 18.142943 | 19.182477 | 0.294099 | 0.319368 | 1.142281 | 1.290411 | 0.393814 | 0.444543 | 0.328039 | 0.349904 | 1.680779 | 1.726820 | 0.034021 | 0.045165 | 0.114327 | 0.131307 | 23.038621 | 24.034353 |
| source | 0.812453 | 1.290591 | 8.933093 | 10.020476 | 0.151415 | 0.194392 | 2.240719 | 9.983405 | 0.659511 | 1.004627 | 0.328975 | 0.348798 | 1.415201 | 1.516397 | 0.056905 | 0.096881 | 0.166038 | 0.189819 | 14.935550 | 24.384439 |

本次未提供该项完整产物，不能据此填零或宣布通过。

本次未提供该项完整产物，不能据此填零或宣布通过。

成本包括来源核验、训练云、摘要生成、充分LR、独立复算、模型封存、held读取、冻结评分和报告。父进程活动时钟为累计依据，不把CPU/CUDA或并行worker墙钟重复相加。累计为原封存活动＋本次监督器起点后的父进程活动（包含解释器启动和导入），不从零清账。本报告所显示活动是调用时快照，随后报告/封存尾差以最终账本为准。audit、监控停止、partial counts/receipts、stop、report、ledger和seal各自独立保护；收尾异常单列，绝不替换原执行错误。监督器日志属于父监控，不由worker复制或重写成完成审计。

### 5.1 CUDA利用率与并发解释

本轮充分学生仍调用原标量NR2求解器；正式预算按其实测完整成本估计，没有声称已经实现32模型并发LR，也不将旧神经网络batch吞吐套用到本轮凸学生。P2可在最后一个已授权held-C矩阵上，用冻结模型进行32／16／8静态forward并发与可选CUDA Graph探针。该探针不读取held标签、不拟合或更新参数，不能代表LR线搜索／Newton的训练加速。

本次未提供该项完整产物，不能据此填零或宣布通过。

| field | value |
| --- | --- |
| passed | 是 |
| telemetry_only | 是 |
| interval_seconds | 2.000000 |
| started_unix | 1792645062.306677 |
| ended_unix | 1792645990.774220 |
| wall_seconds | 928.467653 |
| samples | 463 |
| nvidia_smi_executable | C:\WINDOWS\system32\nvidia-smi.EXE |
| nvidia_smi_missing | 否 |
| successful_GPU_samples | 463 |
| GPU_utilization_mean_percent | 27.598272 |
| GPU_utilization_max_percent | 93.000000 |
| GPU_memory_used_peak_MiB | 1530.000000 |
| CUDA_peak_allocated_bytes | 376562688 |
| CUDA_peak_reserved_bytes | 513802240 |
| CPU_one_core_percent_max | 100.960061 |
| process_RSS_peak_bytes | 1727721472 |
| sampler_errors | 0 |
| sample_path | outputs/task-risk-consistency-control-20261022/engineering-repair-04/P2/telemetry-samples.jsonl |
| new_fits | 0 |
| CPU_training_fallback | 否 |
| inference_or_solver_speedup_not_inferred_from_utilization | 是 |

### 5.2 完整方法的成本基数

| 项目 | 登记上限或条件 |
| --- | --- |
| 未来完整范围 | 12个源内描述任务＋全60正式角色＝72作用域 |
| 主候选库 | 25＝零点＋12坐标各±0.125 |
| fold学生 | 72×2核×4fold×25＝14,400（已包含Mean零点教师） |
| 四臂最终学生 | 最多288 |
| 新Z-P/Z-G基线 | 最多32：24源内＋8正式；其余112须核验后别名 |
| 方法本体拟合上限 | 14,720，不包含额外工程复算 |
| 本轮工程 | 192主学生＋64独立复算；192仅在恢复合同核验后可复用 |

不能把256个工程解全当成完整库端点，也不能重复收费其中将来真正兼容复用的主学生。若全部192主学生兼容，方法后续至多14,528新拟合；加本轮64额外复算，从头累计最多14,784，其他工程检查另行计数。预算还必须覆盖生成/读取/封存/预测/评分，不能仅用每LR合成吞吐乘次数。

## 6 后续状态与明确停止边界

本轮P0—P2不产生完整业务结论，不自动启动P3/P4。完整轮数值预算仍须依据先导预计明确确认；不能将用户同意研究方向解释为未给上限的无限续跑。若预计超门、权限冲突、验收失败或来源不一致，保留原停止和已合格端点，不改门、不加时、不自动重跑。

后续若获授权，按原计划完成全部72作用域／60正式角色，全部模型封存→源内描述性预测封存及评分→H-post全预测封存→H标签统一评分，不先看f0再决定其他折。

六项拟议主比较为R-P相对旧L-P、匹配Z-P、S、Raw、M-P、R-G；共享30内容簇10,000次bootstrap，每项99.1666667%区间，仅在未来完整评价中计算。C总体1pp／各部署2pp实践代价、CE/Brier、全六类F1和最差部署均保留。此处没有计算这些业务终点。

## 7 结论边界

本次能够成立的最强结论只是：来源、全局内容隔离、small风险实现、充分学生拟合、先封存后held评分、反馈数值稳定性及计算预算是否满足预先登记的工程要求。它不能证明CE目标比Mean有效，不能证明精确身份有新增业务贡献，更不能推断未校准U或实际H提高。

旧CMA1的科学结论、旧H结果及审计缺口均保持不变。即使本轮先导通过，后续仍是同批历史数据内部验证，不成为外部盲测或新的独立数据集。

来源：`plan/TRC1-task-objective-training-risk-consistency-controlled-plan-20261022.md`；ER4代码：`eval/task_risk_consistency_control_er4/`；输出：`outputs/task-risk-consistency-control-20261022/engineering-repair-04/`；旧输出：`outputs/task-risk-consistency-control-20261022/run-01/`只读保留。
