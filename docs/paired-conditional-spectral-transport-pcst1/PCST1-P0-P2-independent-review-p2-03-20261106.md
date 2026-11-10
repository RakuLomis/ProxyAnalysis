# PCST1 P0—P2 工程与预算验收

固定先导 p2-03 独立核验通过，累计记账 21 分钟。先导上限为 1 小时，包含 5 分钟收尾。

## 数据和端点

- 固定 36 角色包括 12 个历史方向和 24 个轮换方向。216 个新 CUDA64 凸头和 72 个精确回放参照合计 288 个逻辑端点。
- 72 个 post-only 训练投影覆盖 6912 个角色内父访问，逐父回放 Z167 最大绝对误差为 0。谱块独立标准化并执行 CORAL。
- 认证的首次生成器拟合作用域为 {'full-C': 12, 'LOBO': 4, 'MIX': 4}。每作用域 P 和 Perm 各固定 400 步。复用追溯到首次拟合。
- 四个固定角色各跑一次 LOBO 与 MIX，共八个 M64 T/S 计时划分。计时路径仅取得留出 C-pre。完整 C 拟合是另一个作用域，可合法使用这些访问的 C-post。
- 独立复核读取 367 份收据，核对 1105 份成员哈希和 3940 条顺序事件。模型与生成器仅作文件哈希核对。query-post、query-pre、query 标签、实际 H 与目标 U 训练数值的读取计数均为零。

## CUDA 与分阶段计时

运行环境为 Python 3.12.8、Torch 2.5.1、CUDA 12.4，GPU 为 NVIDIA GeForce RTX 4060 Ti。
四工作槽执行凸头。设备采样 1474 次，平均利用率 45.487109905020354%，最高 98.0%。Torch 峰值分配 664.9 MiB，峰值保留 956.0 MiB。设备采样可包含其他工作。

| 阶段 | 观测数 | 中位秒 | P90 秒 | 最慢秒 | 剩余外推单元 |
|---|---:|---:|---:|---:|---:|
| K00_hard_M8 | 36 | 3.020 | 3.133 | 3.213 | 324 |
| PCST_hard_M8 | 36 | 2.443 | 2.559 | 2.600 | 324 |
| arrow_training_projection | 36 | 0.147 | 0.155 | 0.166 | 324 |
| exact_old_endpoint_replay | 36 | 0.030 | 0.033 | 0.035 | 324 |
| generators | 12 | 7.495 | 7.914 | 8.105 | 108 |
| new_LR_wall | 36 | 3.451 | 5.676 | 6.728 | 324 |
| post_only_spectral_projection | 36 | 0.491 | 0.513 | 0.578 | 324 |
| risk_and_spectral_CORAL | 36 | 0.205 | 0.357 | 0.432 | 324 |
| role_seal | 36 | 0.040 | 0.044 | 0.048 | 324 |
| K00_probe_fit | 8 | 0.288 | 0.303 | 0.303 | 288 |
| PCST_probe_fits | 8 | 5.168 | 5.624 | 5.624 | 280 |
| hard_M64_T_and_S | 8 | 1.548 | 1.702 | 1.702 | 288 |
| read_prepare | 8 | 0.032 | 0.036 | 0.036 | 288 |

## 完整轮预算建议

- 剩余 324 个分类角色。上游需为 288 个划分重做 K00 拟合、读取与 M64 生成。先导八个划分只封存 PCST 生成器，因此兼容时有 280 个新增 PCST 成对拟合作用域。
- 原封存预算表少计了上述非 PCST 环节各八个单元，已在本报告独立更正。主要计算按中位数估计还需 1 小时 40 分钟。
- 保守累计预计 2 小时 42 分钟，逐阶段最慢情景 2 小时 49 分钟。含 24 分钟 的评分和收尾预计。
- 建议累计硬上限 4 小时，保守预计门 3.2 小时，均含先导活动。正式查询谱、评分与独立重放还需在完整轮实现和计时。

## 保留的停止记录

- p2-01，阶段 runtime。No module named 'common'
- p2-02，阶段 fixed36-training-material-and-LR。cumsum_cuda_kernel does not have a deterministic implementation, but you set 'torch.use_deterministic_algorithms(True)'. You can turn off determinism just for this operation, or you can use the 'warn_only=True' option, if that's acceptable for your application. You can also file an issue at https://github.com/pytorch/pytorch/issues to help us prioritize adding deterministic support for this operation.

完整轮待确认，当前没有完整源内业务成绩。
