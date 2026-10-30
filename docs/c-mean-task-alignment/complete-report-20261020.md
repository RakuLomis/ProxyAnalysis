# CMA1：合法 C 内容外任务均值校正实验报告

本报告由封存合同、校正轨迹与评分产物生成。旧 CC1、TD1 模型、结果和停止记录均不改写。

## 1 研究问题与冻结边界

检验在原12维连接编码中心加入受限偏置，是否能将合法C上的生成／真实平均判别位置匹配，转化为真实留出post业务用途。不是重新拟合GAN，也不是增加读出网络。L-P特指CC1的CC-P-V，不与PQ2确定性P-small混称。

## 2 数据、权限与独立单位

- 四个已见TCP部署：SS、VLESS、Trojan、VMess；30内容、每内容4重复、480独立访问、23,566对共同有效排他连接。
- 正式60角色：三源288访问＋目标C64访问；每角色H24访问（16C、8U）。目标U训练两侧和实际H-pre始终禁止。
- 源内120任务：144源访问＋48C；query覆盖18个不同内容、288次不同访问。源内分数不是正式H结果。
- 源内query-pre仅在全模型封存后用于离线生成评分；不进入校正、选参或训练。
- 访问、两侧、全部重复和内部连接整体按全局内容分折；角色、候选和随机view不增加独立样本数。

## 3 生成器四折内容外构造

正式C16每折hold4/train12，donor残差内部LOCO11；源内C12每折hold3/train9，donor内部LOCO8。中心、上下文尺度、近邻候选、局部残差均值和zscale均由相应训练子集建立。旧full-C池不能伪装成C内容外池。最终训练仍使用冻结的原完整C核。

冻结S教师本身见过合法C，所以只有生成核对该C内容外；C校正损失是训练反馈，不是独立泛化证据。

## 4 新方法及对照

编码干预为 $z^\delta=z+s_z\odot\delta$，$\delta\in[-0.25,0.25]^{12}$。同一访问各连接共享一个12维校正，保留原残差、donor、随机key和连接数，经原必要可行域解码，再共同汇聚H96/T11/Q60。

每C访问先对8个view的冻结S五维相对分数求均值，匹配真实post相对分数；加 $\|\delta\|^2/12$。P-Align为同次目标；P-GroupAlign和G-Align为同内容匿名4×4目标。内容及四次访问等权。

| 臂 | 材料／目标 |
| --- | --- |
| S / Raw / L-P / L-G | 四条原冻结参照 |
| P-Align | P核＋同次C访问分数目标 |
| P-GroupAlign | 同P核＋匿名内容目标 |
| G-Align | G核＋匿名内容目标 |

P-GroupAlign仍使用真配P核；与它的比较只隔离新增校正目标的访问身份，不是完全无精确关联管线。

## 5 搜索、分类配置和执行顺序

从δ=0开始，固定四档步长0.125/0.0625/0.03125/0.015625；逐12坐标比较正负方向，共至多97次目标评价。仅按既定C训练目标接受改善，不按源内query或H选点。正常完成仅表示固定算法终态，不宣称驻点或全局最优。

最终分类器为原167维六类LR。正式β=0.1仅替换CORAL辅助槽，生成质量为总风险1/30，每类质量1/6；source无CORAL、1200行、源质量2/3和C质量1/3。正式2944行，t继承原角色；source t=4。L2=0.0005(1+t)||W||²，bias不惩罚；CUDA FP64，1024次LBFGS＋最多32次Newton，原坐标梯度≤1e-5，独立重放≤1e-10。

顺序为P0登记→工程零重放→固定12+12作用域预算先导→全540校正和模型封存→源内诊断→H-post预测封存→H标签评分。δ=0且材料严格兼容时直接引用旧模型，不制造新拟合。

## 6 当前完成状态与实际成本

- 状态：未形成完整评分，以下不得解释为业务结论。
- 累计活动时间：0.6157小时。
- 全轮登记上限：1440临时pool、15840逻辑Ridge、540校正、52380候选评价、最多540新业务LR。
- 候选解码／汇聚上限22348800访问view计算当量；正式7臂420逻辑端点、10080行H预测。

### 工程、预算与GPU元数据

来源：`outputs/c-mean-task-alignment-20261020/run-01/engineering/LR-throughput.json`。

| field | value |
| --- | --- |
| passed | 是 |
| engineering_LR | 17 |
| serial_seconds | 1.449099 |
| eight_stream_seconds | 1.372318 |
| maximum_logit_error | 0.000000 |
| maximum_objective_error | 0.000000 |
| selected_workers | 8 |

来源：`outputs/c-mean-task-alignment-20261020/run-01/engineering/complete.json`。

| field | value |
| --- | --- |
| passed | 是 |
| synthetic_only | 是 |
| engineering_business_LR | 17 |
| engineering_center_Ridge | 20 |

来源：`outputs/c-mean-task-alignment-20261020/run-01/pilot/budget.json`。

| field | value |
| --- | --- |
| passed | 否 |
| pilot_activity_seconds | 2216.553821 |
| activity_seconds | 2216.553820 |
| conservative_total_seconds | 29417.233967 |
| remaining_task_estimate | 20320.544119 |
| scoring_IO_and_LR_reserve | 6880.136030 |
| pilot_cap | 3600 |
| full_cap | 28800 |
| conservative_gate | 23040 |

| phase | metric | samples | mean | p50 | p90 | maximum |
| --- | --- | --- | --- | --- | --- | --- |
| engineering | utilization | 8 | 23.250000 | 23.000000 | 37.400000 | 43.000000 |
| engineering | memory_MiB | 8 | 1216.125000 | 1049.000000 | 1619.000000 | 2907.000000 |
| engineering | power_W | 8 | 24.943750 | 26.335000 | 28.020000 | 28.790000 |
| pilot | utilization | 2018 | 30.844400 | 32.000000 | 42.000000 | 76.000000 |
| pilot | memory_MiB | 2018 | 3566.267096 | 3689.000000 | 4352.000000 | 4384.000000 |
| pilot | power_W | 2018 | 19.175253 | 21.430000 | 25.730000 | 35.880000 |

校正训练反馈（不是query/H泛化结果）：

| kind | arm | endpoints | zero_delta | mean_evaluations | mean_updates | objective_zero | objective_end | mean_mse_zero | mean_mse_end | replay_error_max |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| outer | G-Align | 12 | 0 | 97.000000 | 38.583333 | 91.895169 | 30.913161 | 91.895169 | 30.879190 | 0.000000 |
| outer | P-Align | 12 | 0 | 97.000000 | 32.583333 | 50.542966 | 18.795013 | 50.542966 | 18.770669 | 0.000000 |
| outer | P-GroupAlign | 12 | 0 | 97.000000 | 33.916667 | 51.113058 | 19.337579 | 51.113058 | 19.312127 | 0.000000 |
| source | G-Align | 12 | 0 | 97.000000 | 35.833333 | 56.735127 | 25.076566 | 56.735127 | 25.049846 | 0.000000 |
| source | P-Align | 12 | 0 | 97.000000 | 30.750000 | 56.679941 | 30.312741 | 56.679941 | 30.291876 | 0.000000 |
| source | P-GroupAlign | 12 | 0 | 97.000000 | 30.500000 | 56.758971 | 30.133390 | 56.758971 | 30.112023 | 0.000000 |

### 最新停止记录

记录：`outputs/c-mean-task-alignment-20261020/run-01/failures/P2_pilot_budget-1792499363242229000.json`；类型：`RuntimeError`；原因：CMA1 engineering pilot conservative budget gate not met; confirmation required。

停止记录保持原样。报告没有修改配置、续训、评价尚未封存模型或填补缺失分数。

尚无完整业务裁决；不能据局部训练loss或已完成子集宣布成功／失败。

## 10 结论边界与来源

校正训练目标下降、分数均值更接近或必要合法率100%，都不能替代真实H分类用途。只有P-Align超过L-P，才能主张超出当前原生成器；精确身份归因分别受P-GroupAlign和G-Align控制约束。若只P→P改善而真实query/H不改善，应保留生成域失配结论。

编码残差不变不意味着解码后方差、score方差或J保持。该方法不恢复真实TCP会话、信息论可逆性或协议精确开销。本批H已被多次分析，新封存只保证本次流程隔离，不能使它成为新外部盲测。

- 合同：`outputs/c-mean-task-alignment-20261020/run-01/manifests/contract.json`。
- 实施计划：`plan/CMA1-C-content-out-task-mean-alignment-implementation-plan-20261020.md`。
- 输出根：`outputs/c-mean-task-alignment-20261020/run-01`。
