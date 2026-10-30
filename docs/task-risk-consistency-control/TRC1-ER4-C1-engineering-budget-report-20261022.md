# TRC1-ER4-C1：工程执行修订 P0—P2 先导详细报告

日期：2026-10-22。范围只到可信来源登记、固定工程先导与预算核验；本报告不包含源内query或实际H的业务分类结论。

**当前状态：P0—P2工程检查已完成；最终收尾资格以completion.json为准，完整实验尚未启动。**

本次是独立ER4-C1命名空间中的工程修订；原run与原停止记录均未覆盖。本版先完成旧ER4独立封存核验与输入/端点兼容检查，复用44份receipt和176个工程解，仅补80次LR及P2；原P0的720项检查通过来源和输入哈希复核后继承，不重新加载全部核。沿用ER1的监督及收尾接口。模型、损失、数据权限、正则、候选和数值验收门保持原合同。报告生成后仍需完成封存、最终账本和completion；本报告中的检查状态不能替代最终completion.json的严格passed状态。

| field | value |
| --- | --- |
| prior_activity_seconds | 1783.000000 |
| new_parent_activity_seconds | 657.702051 |
| cumulative_activity_seconds | 2440.702052 |
| pilot_cap_seconds | 3000.000000 |
| import_startup_activity_included | 是 |
| supervisor_epoch_not_overwritten | 是 |
| closeout_stage | report_before_final_seal |
| primary_state | P0_P2_engineering_ready_for_closeout |



本次未提供该项完整产物，不能据此填零或宣布通过。

## 1 研究问题与已执行范围

TRC1拟检验：在相同基础P/G核及最终small训练风险下，用合法C真实内容外CE选择有限漂移候选，是否比匹配零点学生的分数均值目标更有业务用途。DI1揭示目标恢复与真实迁移失配，但没有证明改用CE一定有效。本次只核验实现、数值稳定性与成本，不选择获胜候选。

| field | value |
| --- | --- |
| contents | 30 |
| distinct_visits | 480 |
| exact_outer_zero_aliases | 0 |
| fold_pools | 576 |
| fold_resources | 288 |
| full_C_pools | 144 |
| new_outer_zero_t4_models_required | 8 |
| new_source_small_zero_models_required | 24 |
| old_t_counts | {'t1': 4, 't4': 56} |
| outer_roles | 60 |
| pilot_LR_max | 256 |
| pilot_fold_kernel_waves | 64 |
| pilot_outer_receipts | 32 |
| pilot_outer_scopes | 4 |
| pilot_source_receipts | 32 |
| pilot_source_scopes | 4 |
| pool_checks | 720 |
| potential_outer_zero_aliases | 112 |
| scopes | 72 |
| source_pre_connections | 23566 |
| source_tasks | 12 |
| completed_fold_kernel_receipts | 64 |
| fits_started | 256 |
| fits_accepted | 256 |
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

本版累计包含旧176次和新80次物理工程拟合，不能将256次都称为本轮新训练。所有学生为CUDA float64的167维六类LR，固定t＝4：加权CE＋0.0025||W||²，bias不惩罚。真实源／CORAL／生成／真实C质量为1/3、0.3、1/30、1/3；每类质量1/6，总质量1，不再除以行数或view数以外的额外分母。

数值后端保持原1024次LBFGS＋最多32次Newton，max_iter＝4000、max_eval＝20000；原坐标最大梯度≤1e-5，独立目标及梯度重放≤1e-10。没有新网络或优化器政策。

Mean使用同fold、同K、δ＝0学生作为冻结教师，五维固定Helmert类别对比坐标。M-P为同次生成均值分数与真实post分数的MSE；M-G为匿名同内容均值目标MSE。**G袋内不可约常数只单列，不加入M-G选择分数，也不加入M-G零点分母。**这是新合同，不冒充旧完整4×4平方损失在归一化后仍等价。

Risk对每候选重新充分拟合small学生，再评价其真实held C的CE。该目标只需要业务标签，没有新的逐访问pre/post目标桥；R-P/R-G的身份差异来自基础核管线。四臂是紧凑对照矩阵，不能把P/G在两种目标中的变化解释成完全对称的factorial身份效应。

四fold原始反馈先等权汇总，然后各自除以δ＝0原始反馈（下限1e-12），再加||δ||²/12，ρ＝1。MSE和CE采用新的无量纲定义；不是沿用旧目标单位。全25库全部非零候选惩罚相同，为0.0013020833；因此只检验零点和单坐标±0.125的有限库，不声称完整12维联合优化。

训练源M8云key冻结为`TRC1-fold-v1|{role_id}|fold={fold}`，purpose为`classification-train`；所有候选共享同一潜在云、donor、噪声、父访问顺序和zscale，不重抽直到有利。

## 4 工程与数值验收

| field | value |
| --- | --- |
| old_assets_unchanged | 是 |
| execution_checks_passed | 是 |
| passed | 是 |
| primary_state | P0_P2_engineering_ready_for_closeout |
| closeout_stage | report_before_final_seal |

| field | value |
| --- | --- |
| four_fold_groups | 16 |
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
| main/f0/trojan/G2/outer | G | 0 | 4 | 7.400015 | 7.400015 | 1.964235 | 1.964235 | 0.177474 | 0.177474 | 0.953125 | 3.254235 |
| main/f0/trojan/G2/outer | G | 1 | 4 | 7.377256 | 7.377256 | 1.964235 | 1.964235 | 0.176690 | 0.177474 | 0.968750 | 3.256657 |
| main/f0/trojan/G2/outer | G | 2 | 4 | 7.972070 | 7.972070 | 1.964235 | 1.964235 | 0.177020 | 0.177474 | 0.968750 | 3.258694 |
| main/f0/trojan/G2/outer | P | 0 | 4 | 4.099842 | 4.099842 | 0 | 0 | 0.259347 | 0.259347 | 0.937500 | 3.616782 |
| main/f0/trojan/G2/outer | P | 1 | 4 | 4.352361 | 4.352361 | 0 | 0 | 0.250941 | 0.259347 | 0.921875 | 3.640802 |
| main/f0/trojan/G2/outer | P | 2 | 4 | 4.397181 | 4.397181 | 0 | 0 | 0.263656 | 0.259347 | 0.921875 | 3.624180 |
| main/f0/vless/G1/outer | G | 0 | 4 | 7.442241 | 7.442241 | 2.004611 | 2.004611 | 0.294751 | 0.294751 | 0.875000 | 3.060947 |
| main/f0/vless/G1/outer | G | 1 | 4 | 7.045839 | 7.045839 | 2.004611 | 2.004611 | 0.290664 | 0.294751 | 0.890625 | 3.082774 |
| main/f0/vless/G1/outer | G | 2 | 4 | 8.062334 | 8.062334 | 2.004611 | 2.004611 | 0.289603 | 0.294751 | 0.875000 | 3.057168 |
| main/f0/vless/G1/outer | P | 0 | 4 | 4.300682 | 4.300682 | 0 | 0 | 0.304816 | 0.304816 | 0.890625 | 3.379828 |
| main/f0/vless/G1/outer | P | 1 | 4 | 4.587423 | 4.587423 | 0 | 0 | 0.297311 | 0.304816 | 0.890625 | 3.402956 |
| main/f0/vless/G1/outer | P | 2 | 4 | 4.747558 | 4.747558 | 0 | 0 | 0.309772 | 0.304816 | 0.875000 | 3.359878 |
| main/f0/vmess/G0/outer | G | 0 | 4 | 8.158312 | 8.158312 | 2.186433 | 2.186433 | 0.405299 | 0.405299 | 0.859375 | 2.398209 |
| main/f0/vmess/G0/outer | G | 1 | 4 | 9.753843 | 9.753843 | 2.186433 | 2.186433 | 0.401135 | 0.405299 | 0.859375 | 2.415590 |
| main/f0/vmess/G0/outer | G | 2 | 4 | 6.606098 | 6.606098 | 2.186433 | 2.186433 | 0.405858 | 0.405299 | 0.859375 | 2.405739 |
| main/f0/vmess/G0/outer | P | 0 | 4 | 9.060228 | 9.060228 | 0 | 0 | 0.431886 | 0.431886 | 0.906250 | 2.484374 |
| main/f0/vmess/G0/outer | P | 1 | 4 | 10.155380 | 10.155380 | 0 | 0 | 0.425909 | 0.431886 | 0.906250 | 2.494754 |
| main/f0/vmess/G0/outer | P | 2 | 4 | 8.177715 | 8.177715 | 0 | 0 | 0.426455 | 0.431886 | 0.906250 | 2.500812 |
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
| main/f0/trojan/G2/outer | G | 0 | 7.400015 | 0.177474 | 否 | 否 | 0 | 1.000000 | 1.000000 | 0 | 0 |
| main/f0/trojan/G2/outer | G | 1 | 7.400015 | 0.177474 | 否 | 否 | 0.001302 | 0.998226 | 0.996884 | 0 | 0 |
| main/f0/trojan/G2/outer | G | 2 | 7.400015 | 0.177474 | 否 | 否 | 0.001302 | 1.078607 | 0.998744 | 0 | 0 |
| main/f0/trojan/G2/outer | P | 0 | 4.099842 | 0.259347 | 否 | 否 | 0 | 1.000000 | 1.000000 | 0 | 0 |
| main/f0/trojan/G2/outer | P | 1 | 4.099842 | 0.259347 | 否 | 否 | 0.001302 | 1.062894 | 0.968890 | 0 | 0 |
| main/f0/trojan/G2/outer | P | 2 | 4.099842 | 0.259347 | 否 | 否 | 0.001302 | 1.073826 | 1.017915 | 0 | 0 |
| main/f0/vless/G1/outer | G | 0 | 7.442241 | 0.294751 | 否 | 否 | 0 | 1.000000 | 1.000000 | 0 | 0 |
| main/f0/vless/G1/outer | G | 1 | 7.442241 | 0.294751 | 否 | 否 | 0.001302 | 0.948038 | 0.987436 | 0 | 0 |
| main/f0/vless/G1/outer | G | 2 | 7.442241 | 0.294751 | 否 | 否 | 0.001302 | 1.084623 | 0.983837 | 0 | 0 |
| main/f0/vless/G1/outer | P | 0 | 4.300682 | 0.304816 | 否 | 否 | 0 | 1.000000 | 1.000000 | 0 | 0 |
| main/f0/vless/G1/outer | P | 1 | 4.300682 | 0.304816 | 否 | 否 | 0.001302 | 1.067975 | 0.976683 | 0 | 0 |
| main/f0/vless/G1/outer | P | 2 | 4.300682 | 0.304816 | 否 | 否 | 0.001302 | 1.105210 | 1.017563 | 0 | 0 |
| main/f0/vmess/G0/outer | G | 0 | 8.158312 | 0.405299 | 否 | 否 | 0 | 1.000000 | 1.000000 | 0 | 0 |
| main/f0/vmess/G0/outer | G | 1 | 8.158312 | 0.405299 | 否 | 否 | 0.001302 | 1.196873 | 0.991030 | 0 | 0 |
| main/f0/vmess/G0/outer | G | 2 | 8.158312 | 0.405299 | 否 | 否 | 0.001302 | 0.811040 | 1.002683 | 0 | 0 |
| main/f0/vmess/G0/outer | P | 0 | 9.060228 | 0.431886 | 否 | 否 | 0 | 1.000000 | 1.000000 | 0 | 0 |
| main/f0/vmess/G0/outer | P | 1 | 9.060228 | 0.431886 | 否 | 否 | 0.001302 | 1.122177 | 0.987462 | 0 | 0 |
| main/f0/vmess/G0/outer | P | 2 | 9.060228 | 0.431886 | 否 | 否 | 0.001302 | 0.903897 | 0.988726 | 0 | 0 |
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
| outer | 0.795234 | 1.158442 | 15.676781 | 19.182477 | 0.175264 | 0.319368 | 1.396713 | 4.113679 | 0.443031 | 0.545476 | 0.357974 | 0.432313 | 1.875469 | 2.037071 | 0.038518 | 0.099467 | 0.141092 | 0.207180 | 21.087217 | 24.034353 |
| source | 0.812453 | 1.290591 | 8.933093 | 10.020476 | 0.151415 | 0.194392 | 2.240719 | 9.983405 | 0.659511 | 1.004627 | 0.328975 | 0.348798 | 1.415201 | 1.516397 | 0.056905 | 0.096881 | 0.166038 | 0.189819 | 14.935550 | 24.384439 |

| kind | scopes | observed_fits | fit_mean_seconds | fit_p50_seconds | fit_p95_seconds | fit_max_seconds | protected_fit_seconds | fold_students_max | final_students_max | material_pipeline_p95_seconds | conservative_seconds |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| source | 12 | 128 | 0.725057 | 0.669710 | 0.897006 | 8.270042 | 1.304660 | 2400 | 72 | 17.786220 | 5382.950038 |
| outer | 60 | 128 | 0.459936 | 0.441321 | 0.547289 | 2.978079 | 0.684112 | 12000 | 248 | 26.921300 | 24574.194354 |

| field | value |
| --- | --- |
| completed_pilot_seconds | 2407.016747 |
| P0_seconds | 165.572931 |
| full_fold_students_max | 14400 |
| full_new_final_and_zero_max | 320 |
| full_new_LR_max | 14720 |
| engineering_fits | 256 |
| old_outer_zero_alias_candidates | 112 |
| source_clouds | 126720 |
| unshifted_feature_rows | 1013760 |
| finalization_reserve_seconds | 2995.714439 |
| continuation_revalidation_reserve_seconds | 165.572931 |
| conservative_total_seconds | 35525.448507 |
| conservative_total_hours | 9.868180 |
| recommended_full_activity_cap_hours | 13 |
| recommended_estimate_gate_hours | 10.400000 |
| full_budget_confirmed | 否 |
| full_run_started | 否 |
| extrapolation | scalar original NR2; P95 + slow deployment +25% unseen-role reserve; no concurrent-LR speedup assumed |
| uncertainty | Final full-C 2944 rows and unobserved folds/groups are extrapolated, not measured runtimes |
| disk_estimate_GiB_range | [0.5, 3.0] |
| disk_policy | stream candidate matrices; save small models/audits, not25 copies of all M8 source rows |

成本包括来源核验、训练云、摘要生成、充分LR、独立复算、模型封存、held读取、冻结评分和报告。父进程活动时钟为累计依据，不把CPU/CUDA或并行worker墙钟重复相加。累计为原封存活动＋本次监督器起点后的父进程活动（包含解释器启动和导入），不从零清账。本报告所显示活动是调用时快照，随后报告/封存尾差以最终账本为准。audit、监控停止、partial counts/receipts、stop、report、ledger和seal各自独立保护；收尾异常单列，绝不替换原执行错误。监督器日志属于父监控，不由worker复制或重写成完成审计。

### 5.1 CUDA利用率与并发解释

本轮充分学生仍调用原标量NR2求解器；正式预算按其实测完整成本估计，没有声称已经实现32模型并发LR，也不将旧神经网络batch吞吐套用到本轮凸学生。P2可在最后一个已授权held-C矩阵上，用冻结模型进行32／16／8静态forward并发与可选CUDA Graph探针。该探针不读取held标签、不拟合或更新参数，不能代表LR线搜索／Newton的训练加速。

| field | value |
| --- | --- |
| passed | 是 |
| scope | {'role_id': 'main/f0/vmess/G0/outer', 'fold': 3, 'K': 'G', 'released': True} |
| input_source | cached held-C post after release |
| input_rows | 16 |
| input_columns | 167 |
| labels_received | 否 |
| package_reads | 0 |
| new_fits | 0 |
| parameter_updates | 0 |
| physical_models | 4 |
| job_tiers | [32, 16, 8] |
| max_streams | 8 |
| largest_passed_forward_job_tier | 32 |
| serial_LR_only | 是 |
| concurrent_LR_verified | 否 |
| batched_solver_verified | 否 |
| CUDA_Graph_dynamic_solver | 否 |
| model_and_loss_changed | 否 |
| tolerance | 1.000e-10 |
| dtype | CUDA float64 |
| tiers | [{'jobs': 32, 'distinct_frozen_models': 4, 'logical_alias_jobs': 28, 'input_rows': 16, 'streams': 8, 'repetitions': 10, 'normalization_included_in_each_timed_forward': True, 'serial_total_seconds': 0.05969500000355765, 'batched_total_seconds': 0.0037480000173673034, 'streams_total_seconds': 0.09568349999608472, 'serial_max_logit_error': 0.0, 'batched_max_logit_error': 0.0, 'streams_max_logit_error': 0.0, 'batched_speedup_vs_serial': 15.927161079761422, 'streams_speedup_vs_serial': 0.6238797703470328, 'graph': {'attempted': True, 'enabled': True, 'captured': 'static frozen forward only', 'dynamic_LBFGS_captured': False, 'new_fits': 0, 'max_logit_error': 0.0, 'total_seconds': 0.004909500014036894, 'seconds_per_replay': 0.0004909500014036894, 'speedup_vs_serial': 12.159079301941532}, 'passed': True}, {'jobs': 16, 'distinct_frozen_models': 4, 'logical_alias_jobs': 12, 'input_rows': 16, 'streams': 8, 'repetitions': 10, 'normalization_included_in_each_timed_forward': True, 'serial_total_seconds': 0.009997999994084239, 'batched_total_seconds': 0.003406900039408356, 'streams_total_seconds': 0.027735300012864172, 'serial_max_logit_error': 0.0, 'batched_max_logit_error': 0.0, 'streams_max_logit_error': 0.0, 'batched_speedup_vs_serial': 2.9346326215724536, 'streams_speedup_vs_serial': 0.36047924448075097, 'graph': {'attempted': True, 'enabled': True, 'captured': 'static frozen forward only', 'dynamic_LBFGS_captured': False, 'new_fits': 0, 'max_logit_error': 0.0, 'total_seconds': 0.0023445000406354666, 'seconds_per_replay': 0.00023445000406354665, 'speedup_vs_serial': 4.2644486333104625}, 'passed': True}, {'jobs': 8, 'distinct_frozen_models': 4, 'logical_alias_jobs': 4, 'input_rows': 16, 'streams': 8, 'repetitions': 10, 'normalization_included_in_each_timed_forward': True, 'serial_total_seconds': 0.008506799989845604, 'batched_total_seconds': 0.004087999986950308, 'streams_total_seconds': 0.015882600040640682, 'serial_max_logit_error': 0.0, 'batched_max_logit_error': 0.0, 'streams_max_logit_error': 0.0, 'batched_speedup_vs_serial': 2.0809197693250896, 'streams_speedup_vs_serial': 0.535604999690117, 'graph': {'attempted': True, 'enabled': True, 'captured': 'static frozen forward only', 'dynamic_LBFGS_captured': False, 'new_fits': 0, 'max_logit_error': 0.0, 'total_seconds': 0.002154999994672835, 'seconds_per_replay': 0.00021549999946728348, 'speedup_vs_serial': 3.947471002725955}, 'passed': True}] |
| original_gradient_and_objective_replay | the same four accepted student receipts, not a new fit |
| original_max_gradient | 9.123e-06 |
| original_objective_replay_error | 2.776e-17 |
| original_gradient_replay_error | 4.163e-17 |
| measured_scope | tiny frozen inference only; do not extrapolate these speedups to NR2 fitting |
| wall_seconds | 0.451963 |

| field | value |
| --- | --- |
| passed | 是 |
| telemetry_only | 是 |
| interval_seconds | 2.000000 |
| started_unix | 1792653238.243952 |
| ended_unix | 1792653638.240655 |
| wall_seconds | 399.996664 |
| samples | 201 |
| nvidia_smi_executable | C:\WINDOWS\system32\nvidia-smi.EXE |
| nvidia_smi_missing | 否 |
| successful_GPU_samples | 201 |
| GPU_utilization_mean_percent | 30.263682 |
| GPU_utilization_max_percent | 66.000000 |
| GPU_memory_used_peak_MiB | 2051.000000 |
| CUDA_peak_allocated_bytes | 1060833792 |
| CUDA_peak_reserved_bytes | 1121976320 |
| CPU_one_core_percent_max | 101.391027 |
| process_RSS_peak_bytes | 1573912576 |
| sampler_errors | 0 |
| sample_path | outputs/task-risk-consistency-control-20261022/engineering-repair-04-c1/P2/telemetry-samples.jsonl |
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

来源：`plan/TRC1-task-objective-training-risk-consistency-controlled-plan-20261022.md`；ER4-C1代码：`eval/task_risk_consistency_control_er4_c1/`；输出：`outputs/task-risk-consistency-control-20261022/engineering-repair-04-c1/`；旧输出：`outputs/task-risk-consistency-control-20261022/run-01/`只读保留。
