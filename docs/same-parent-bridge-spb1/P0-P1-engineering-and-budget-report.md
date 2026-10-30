# SPB1 P0—P1：工程、CUDA与预算先导报告

状态：**通过，等待完整轮预算确认**。

本轮只验证同父RR/P桥接的身份、材料、原风险与数值执行。未读取真实query、实际H、query-pre或目标U训练数值，没有业务F1结果。

## 1. 固定设计

beta=0.5；Z167-POS；CC1及原M8保持不变；RR为原CORAL＋Post-delta；相同CUDA64六类LR，CE＋0.0025||W||²，bias不惩罚。
四新臂BP/BG/BP-REP/MIX-P；四旧参照RR/P-O/G-O/S。REP为同源部署×同内容四重复固定循环；MIX为480行独立风险，不是平均向量。

## 2. 完成数量与权限

- 固定源内任务：12/12；新LR：48/48；旧LR重放：48/48。
- 新增源metadata能力仅恢复训练访问身份；native先过滤协议/源U内容，再仅读取身份列。源post摘要仅投影原身份列，RR数值直接复用冻结张量。
- 实际H、query-post、query-pre及目标U训练数值读取均为0。真实源U属于合法训练资源，区别于被禁止的目标U。

## 3. 数值与材料验收

包括身份乱序/缺失/重复/错盐负例，均值保持、父内协方差乘0.25、父间交叉协方差、beta零一端点、原质量及MIX480风险。
求解政策：1024 LBFGS＋最多32 Newton、4000迭代/20000函数评价；原坐标梯度≤1e−5，独立目标/梯度重放<1e−10。

实际每任务原风险、参数SHA、来源桥、材料矩与成员清单见输出目录；不以RMSE或trace更小作为放行条件。

## 4. 逐任务计时

| 任务 | 身份与材料秒 | 旧风险重放秒 | 四个新LR并发秒 | 总秒 |
| --- | ---: | ---: | ---: | ---: |
| source/f0/shadowsocks/G0/i0/vless | 0.389 | 0.125 | 6.321 | 6.840 |
| source/f0/shadowsocks/G1/i0/vless | 0.342 | 0.115 | 4.696 | 5.157 |
| source/f0/shadowsocks/G2/i0/vless | 0.345 | 0.117 | 3.598 | 4.063 |
| source/f0/vless/G0/i0/trojan | 0.471 | 0.113 | 2.862 | 3.451 |
| source/f0/vless/G1/i0/trojan | 0.348 | 0.113 | 2.482 | 2.948 |
| source/f0/vless/G2/i0/trojan | 0.342 | 0.111 | 2.669 | 3.127 |
| source/f0/trojan/G0/i0/vmess | 0.410 | 0.115 | 3.841 | 4.371 |
| source/f0/trojan/G1/i0/vmess | 0.337 | 0.117 | 1.993 | 2.451 |
| source/f0/trojan/G2/i0/vmess | 0.358 | 0.115 | 2.192 | 2.668 |
| source/f0/vmess/G0/i0/shadowsocks | 0.336 | 0.110 | 3.242 | 3.692 |
| source/f0/vmess/G1/i0/shadowsocks | 0.356 | 0.106 | 3.152 | 3.619 |
| source/f0/vmess/G2/i0/shadowsocks | 0.335 | 0.111 | 3.196 | 3.647 |

## 5. 阶段计时

| 阶段 | 秒 |
| --- | ---: |
| runtime_native_imports | 5.148 |
| P0_source_and_contract_authentication | 0.815 |
| P1_synthetic_engineering | 2.161 |
| P1_training_only_task | 6.930 |
| P1_training_only_task | 5.256 |
| P1_training_only_task | 4.152 |
| P1_training_only_task | 3.542 |
| P1_training_only_task | 3.039 |
| P1_training_only_task | 3.213 |
| P1_training_only_task | 4.461 |
| P1_training_only_task | 2.543 |
| P1_training_only_task | 2.757 |
| P1_training_only_task | 3.782 |
| P1_training_only_task | 3.705 |
| P1_training_only_task | 3.733 |
| P1_independent_completion_verification | 1.810 |

## 6. CUDA与活动预算

- 累计活动：778.470秒；先导硬上限1800秒，含代码实现、合成验收、启动及收尾。
- 全进程GPU采样：25；平均利用率32.36%，峰值50.00%。
- Torch峰值allocated 2614.08 MiB；reserved 2718.00 MiB；设备显存采样峰值4470.00 MiB。
- 利用率包含身份认证/IO时段；逐拟合CUDA事件时间由原数值日志保留，不能用全进程低利用率推断CPU训练。

## 7. 完整轮预算建议

最慢已验收任务6.840秒；剩余108任务、432次新拟合。
剩余任务按最慢值×1.25预留923.4秒；全局核验/推理/统计/收尾另预留900秒，保守预计累计2601.8秒（0.723小时）。
完整统计成本尚未实测，900秒是显式预留，不能称为测得成本。建议完整轮累计硬上限2小时、预计门1.6小时，包含本次全部先导活动；最终启动前须确认预算。

## 结项边界

工程通过仅说明身份与风险实现有效，不说明桥接提高业务分类。完整120任务需在独立恢复合同下封存全部960模型后再统一推理评分，原18内容/288不同query访问的支持不增加。
生成器、旧模型、旧预测/统计、旧停止与审计缺口均保留。
