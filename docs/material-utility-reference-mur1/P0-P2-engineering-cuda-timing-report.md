# MUR1 P0—P2工程、CUDA与预算先导报告

本报告仅覆盖工程与预算先导；完整实验未启动。没有读取实际H、source-query post/标签、query-pre或目标U训练数值。

## 1. 执行结论

- 状态：`pilot_complete_full_confirmation_required`。
- 独立累计活动：19.69分钟；授权硬上限60分钟，包含编码和收尾。
- CC1、native M8、旧实验参数与结果不修改；本轮只训练登记的小型LR工程/候选端点。

## 2. 实验设计与权限

固定L-P-4平台C1/D05/BOLD/MN，167维六类LR。C类内部生成质量2.5%、U类5%，全局生成质量1/30。
原X/A/T输入和逐行质量保持，父M8共同乘以[0.5,1.5]范围内且业务×源部署质量守恒的倍数。ψ候选为−1/0/+1。
正KL系数固定0.05；保护仅真实source-post和target-C-post，每业务1/6，C源:目标=1:2。
原W L2=0.0025，bias不惩罚。KL软目标数据质量为1+τ，不除以1+τ；原目标重放包含参考熵常数。

先导固定source f0/i0的12任务和outer f0的12角色。source三家族×三方向108逻辑端点；outer每角色五个预登记正KL工程点与三个旧参照，共96逻辑端点。
source-query已获准作为后续META开发反馈，但本先导不消费query数值，也不选择政策。实际H完整评价仍需用户确认。

## 3. 工程验收

| 项目 | 结果 |
|---|---|
| passed | `True` |
| metadata_scopes | `180` |
| policy_groups | `20` |
| pilot_source_scopes | `12` |
| pilot_outer_scopes | `12` |
| logical_endpoints | `204` |
| new_LR_fits | `132` |
| actual_session_new_fits | `124` |
| reused_compatible_new_endpoints | `8` |
| old_uniform_reference_aliases | `72` |
| full_six_class_bridge | `True` |
| source_bridge_parents | `144` |
| outer_bridge_parents | `288` |
| bounded_weights | `[0.5, 1.5]` |
| M8_intact | `True` |
| original_X_A_T_values_and_masses_unchanged | `True` |
| gen_mass | `1/30` |
| protect_C_source_to_target | `1:2` |
| same_P_G_protect | `True` |
| lambda_x | `0.0025` |
| bias_regularized | `False` |
| max_original_gradient | `9.99452407096215e-06` |
| max_objective_replay_error | `2.498001805406602e-16` |
| max_gradient_replay_error | `4.7271214720367993e-17` |
| readonly_recovery_new_fits | `0` |
| source_query_post_reads | `0` |
| source_query_label_reads | `0` |
| source_query_pre_reads | `0` |
| actual_H_post_reads | `0` |
| actual_H_label_reads | `0` |
| actual_H_pre_reads | `0` |
| target_U_training_numeric_reads | `0` |
| new_generator_fits | `0` |
| old_results_unchanged | `True` |
| full_started | `False` |

完整JSON：`outputs/material-utility-reference-mur1/run-01/P0-P2-acceptance.json`。

## 4. 数值政策

CUDA float64；原坐标最大梯度≤1e-5；独立目标与梯度重放误差均<1e-10。原零初始化，LBFGS最多1024更新、Newton最多32更新，max_iter=4000/max_eval=20000。
正KL新增接口独立验证原式与软目标折叠、解析/自动微分梯度、Hessian方向和τ=0退化；旧uniform+τ0通过原模型精确复用，不以重新拟合制造近似相同的基线。

## 5. CUDA实测

- 全过程采样数：104；GPU平均利用率28.89%，峰值100.00%。
- 设备显存峰值：7901.0MiB；Torch allocated峰值4946.6MiB，reserved峰值6048.0MiB。
- 拟合窗口平均利用率：39.03%，采样数33。
- 全过程利用率含CPU认证、元数据、文件封存和收尾；nvidia-smi为整卡指标，包含桌面等其他负载，不将其全部归因于本实验。
- 小LR线搜索/驻点检查包含CPU调度与同步；本轮采用四流并发，保留float64和原数值门，不以显存填满为目标。

## 6. 详细计时

| 阶段 | 活动秒 |
|---|---:|
| runtime-auth-and-import-order | 1.970 |
| P0-certified-inventory-and-contract | 5.713 |
| P1-synthetic-permission-weight-bridge-soft-objective | 6.331 |
| P2-fixed-24-scope-CUDA-pilot | 131.754 |
| P2-readonly-recovery-and-independent-original-risk | 71.269 |
| P2-acceptance-forecast-and-seal-preparation | 0.022 |

| 作用域 | 层级 | 准备秒 | 拟合墙钟秒 | 新LR | 旧别名 |
|---|---|---:|---:|---:|---:|
| `source/f0/shadowsocks/G0/i0/vless` | source | 0.445 | 0.134 | 0 | 3 |
| `source/f0/shadowsocks/G1/i0/vless` | source | 0.481 | 4.507 | 4 | 3 |
| `source/f0/shadowsocks/G2/i0/vless` | source | 0.438 | 5.048 | 6 | 3 |
| `source/f0/vless/G0/i0/trojan` | source | 0.469 | 3.305 | 6 | 3 |
| `source/f0/vless/G1/i0/trojan` | source | 0.484 | 4.478 | 6 | 3 |
| `source/f0/vless/G2/i0/trojan` | source | 0.422 | 3.329 | 6 | 3 |
| `source/f0/trojan/G0/i0/vmess` | source | 0.432 | 3.310 | 6 | 3 |
| `source/f0/trojan/G1/i0/vmess` | source | 0.443 | 3.162 | 6 | 3 |
| `source/f0/trojan/G2/i0/vmess` | source | 0.378 | 3.439 | 6 | 3 |
| `source/f0/vmess/G0/i0/shadowsocks` | source | 0.459 | 4.152 | 6 | 3 |
| `source/f0/vmess/G1/i0/shadowsocks` | source | 0.472 | 3.701 | 6 | 3 |
| `source/f0/vmess/G2/i0/shadowsocks` | source | 0.389 | 3.834 | 6 | 3 |
| `main/f0/shadowsocks/G0/outer` | outer | 0.778 | 2.977 | 5 | 3 |
| `main/f0/shadowsocks/G1/outer` | outer | 0.888 | 3.610 | 5 | 3 |
| `main/f0/shadowsocks/G2/outer` | outer | 0.914 | 3.618 | 5 | 3 |
| `main/f0/vless/G0/outer` | outer | 0.882 | 2.143 | 5 | 3 |
| `main/f0/vless/G1/outer` | outer | 0.844 | 2.422 | 5 | 3 |
| `main/f0/vless/G2/outer` | outer | 0.875 | 1.755 | 5 | 3 |
| `main/f0/trojan/G0/outer` | outer | 0.855 | 2.988 | 5 | 3 |
| `main/f0/trojan/G1/outer` | outer | 0.754 | 2.127 | 5 | 3 |
| `main/f0/trojan/G2/outer` | outer | 0.831 | 2.733 | 5 | 3 |
| `main/f0/vmess/G0/outer` | outer | 0.847 | 1.909 | 5 | 3 |
| `main/f0/vmess/G1/outer` | outer | 0.779 | 2.014 | 5 | 3 |
| `main/f0/vmess/G2/outer` | outer | 0.835 | 2.242 | 5 | 3 |

各模型LBFGS/Newton次数、函数评价、重放误差及独立收敛核验见端点registry和逐端点元数据。

## 7. 完整轮预算建议

- 剩余科学端点最多新增LR：996。
- 常见预计剩余：20.3分钟。
- 保守预计剩余（含加载、认证、META选择、预测、统计和收尾）：47.2分钟。
- 保守累计预计：1.11小时。
- 建议完整轮累计硬上限8小时、保守预计门6.4小时，包含本先导全部活动；该预算当前仅为建议，完整轮等待用户确认。

| 成本项 | 剩余数量 | 常见单位秒 | 保守单位秒 |
|---|---:|---:|---:|
| source-hard | 648 | 0.554 | 1.094 |
| outer-hard | 60 | 0.554 | 1.094 |
| outer-soft | 288 | 0.390 | 0.768 |

## 8. 后续边界

完整轮按20组(f,实际目标)隔离政策开发，不全局池化120任务；META选后成绩不算独立成功。主候选P11提前固定，九臂和八项H比较全部保留。
所有outer模型及政策封存后才开放H-post；预测封存后才评分。旧RFD1、CC1及停止记录保持原状。
本报告的通过仅表示工程实现与有限运行预算可用，不提供新的F1、CE/Brier或配对增量结论。
