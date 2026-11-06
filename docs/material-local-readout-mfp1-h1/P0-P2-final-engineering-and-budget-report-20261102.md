# MFP1-H1：P0—P2工程、权限、CUDA与预算先导报告

本轮仅执行独立一小时上限的外层工程先导，包含实现、元数据认证、合成检查、合法训练风险核验、数值拟合与收尾。**完整60角色H评价尚未获得本轮后续预算确认；本报告没有H分类成绩。**原MFP1源内结果、CC1生成器及全部历史停止记录保持。

## 1. 研究问题与固定范围

预定完整轮检验冻结的局部判别学习程序，在历史外层H上能否超过同材料LR、旧L-P、同容量纯post及Group管线。工程先导只验收可实现性、数值质量、权限和成本，不按局部业务F1选择是否运行。

四种风险为S、P0、PW和GW；PW/GW使用各自封存MUR父乘子政策。逐风险、逐outer-fold×目标部署的κ选择直接复用MFP1已封80项，不重新选择seed、κ、专家数或生成质量。

模型为`logits(x)=W x+V psi(x)+b`，原167维主路与局部读出共同训练。固定POST-Q4由该行实际输入视图取得；K≤4门控、T11局部块及真实参考中心化/有限秩白化算法不变。目标为加权CE之和加`0.0025||W||²+0.0025κ||V||²`，bias不惩罚，τ=0。

## 2. 数据与训练权限

每角色合法输入为三源288次访问及目标C64次访问。S风险保留640行X/A/T；P/G风险为2944行X/A/N/T，其中2304行是原288父访问的M8。所有风险CE质量保持六类各1/6；P0/PW/GW生成总质量1/30，S生成质量为0，没有再按行数除损失。门控与白化共同真实参考为352行X/T：U仅source，C的source:target质量为1:2。

数值读取只开放先导合同列出的四个f0/G0外层角色。60角色元数据登记不自动赋予其余角色数值读取权限。独立outer reader仅打开已认证S640 strong bundle和P/G native及窄身份投影，不读取无关core/canonical缓存。IP、端口、SNI、协议身份和内容ID不进入167维分类输入。

实际H-post、H标签、H-pre、query-pre及实际目标U训练数值均不属于本先导权限。完整轮如获新授权，仍须全部模型封存后H-post、全部预测封存后标签，不能沿用旧H访问权限自动放行。

## 3. 完成状态与工程验收

```json
{
  "H_reads": 0,
  "activity_seconds": 1407.2721872329712,
  "counts": {
    "LOCAL": 39,
    "LOCAL_new": 39,
    "OFF": 16,
    "OFF_new": 3,
    "OFF_reused": 13,
    "basis": 12,
    "extra_serial_replays": 4,
    "logical": 96,
    "roles": 4
  },
  "experiment": "MFP1-H1-P0-P2",
  "full_round_authorized": false,
  "hard_seconds": 3600,
  "passed": true
}
```

数值合同继承CUDA float64、原坐标梯度≤10⁻⁵、独立目标与梯度重放误差<10⁻¹⁰；最多1024步LBFGS及32步Newton，迭代/函数评价上限4000/20000。保留已验收类别分块Hessian及四个持久worker/stream，不改变原W/V正则或bias自由度。

```json
{
  "numerical": {
    "max_gradient": 9.98185015599683e-06,
    "max_gradient_replay_error": 2.7176611655521654e-15,
    "max_objective_replay_error": 5.551115123125783e-17
  },
  "permissions": {
    "H_payload_reads": 0,
    "H_reads": 0,
    "full_round_authorized": false,
    "numeric_events": [],
    "numeric_events_count": 41,
    "passed": true,
    "query_pre_reads": 0,
    "target_U_training_numeric_reads": 0
  },
  "synthetic": null
}
```

独立数值环境和合成验收的完整封存分别见`runtime/environment.json`与`P1-synthetic-acceptance.json`；摘要未重复提供的字段不填造。

缺失或停止的工程环节不得被解释为已验收。训练目标、梯度、门控覆盖和恢复误差均不是本轮H业务终点。

## 4. 角色计时与求解成本

| 外层角色 | 资产/风险准备秒 | OFF处理秒 | 局部基秒 | LOCAL拟合窗口秒 | LOCAL新拟合数 | 作用域总秒 |
|---|---:|---:|---:|---:|---:|---:|
| main/f0/shadowsocks/G0/outer | 1.278 | 2.452 | 0.171 | 1.435 | 3 | 5.351 |
| main/f0/vless/G0/outer | 1.161 | 0.479 | 0.164 | 12.736 | 12 | 14.566 |
| main/f0/trojan/G0/outer | 1.258 | 0.486 | 0.165 | 14.464 | 12 | 16.392 |
| main/f0/vmess/G0/outer | 1.146 | 0.089 | 0.172 | 23.922 | 12 | 25.350 |

复用OFF元数据里的历史optimizer秒数不是本轮新拟合耗时。预算按当前资产核验、风险重放和封存的实耗另记；GW新增硬LR单独计费。相同科学候选的串/并行数值重放不增加科学端点数。

以下表中`新拟合=False`行的迭代/函数评价来自旧optimizer记录，仅说明参数来源；当前优化计时为0，不能把旧步数再次计入本轮训练。

| 风险/seed/κ | 新拟合 | 当前optimizer秒 | LBFGS步 | Newton步 | 函数评价 | 原坐标最大梯度 |
|---|---|---:|---:|---:|---:|---:|
| S/2026110101/100 | True | 1.303 | 51 | 0 | 56 | 9.406e-06 |
| S/2026110102/100 | True | 1.325 | 51 | 0 | 56 | 7.736e-06 |
| S/2026110103/100 | True | 1.390 | 51 | 0 | 56 | 7.736e-06 |
| S/2026110101/100 | True | 1.721 | 50 | 0 | 54 | 9.950e-06 |
| P0/2026110101/10 | True | 5.713 | 107 | 0 | 109 | 5.067e-06 |
| PW/2026110101/10 | True | 5.925 | 98 | 0 | 103 | 9.665e-06 |
| GW/2026110101/10 | True | 7.701 | 129 | 0 | 142 | 9.565e-06 |
| S/2026110102/100 | True | 1.870 | 51 | 0 | 55 | 8.407e-06 |
| P0/2026110102/10 | True | 3.792 | 79 | 0 | 85 | 8.400e-06 |
| PW/2026110102/10 | True | 3.793 | 83 | 0 | 87 | 8.313e-06 |
| GW/2026110102/10 | True | 5.154 | 91 | 0 | 97 | 9.509e-06 |
| S/2026110103/100 | True | 1.685 | 49 | 0 | 53 | 7.545e-06 |
| P0/2026110103/10 | True | 3.328 | 74 | 0 | 79 | 8.625e-06 |
| PW/2026110103/10 | True | 2.735 | 78 | 0 | 83 | 6.566e-06 |
| GW/2026110103/10 | True | 3.052 | 105 | 0 | 132 | 9.847e-06 |
| S/2026110101/1 | True | 2.154 | 60 | 0 | 64 | 8.029e-06 |
| P0/2026110101/1 | True | 4.339 | 92 | 0 | 96 | 8.872e-06 |
| PW/2026110101/1 | True | 5.437 | 106 | 0 | 111 | 7.303e-06 |
| GW/2026110101/1 | True | 11.160 | 144 | 0 | 162 | 9.744e-06 |
| S/2026110102/1 | True | 2.319 | 61 | 0 | 63 | 9.210e-06 |
| P0/2026110102/1 | True | 4.551 | 93 | 0 | 99 | 9.919e-06 |
| PW/2026110102/1 | True | 6.853 | 113 | 0 | 118 | 9.697e-06 |
| GW/2026110102/1 | True | 7.453 | 123 | 0 | 137 | 9.225e-06 |
| S/2026110103/1 | True | 1.850 | 51 | 0 | 55 | 9.968e-06 |
| P0/2026110103/1 | True | 2.886 | 74 | 0 | 80 | 9.703e-06 |
| PW/2026110103/1 | True | 3.057 | 76 | 0 | 79 | 9.837e-06 |
| GW/2026110103/1 | True | 2.915 | 87 | 0 | 90 | 9.174e-06 |
| S/2026110101/10 | True | 1.453 | 48 | 0 | 51 | 7.488e-06 |
| P0/2026110101/1 | True | 7.598 | 136 | 0 | 159 | 9.662e-06 |
| PW/2026110101/1 | True | 5.979 | 115 | 0 | 129 | 8.838e-06 |
| GW/2026110101/1 | True | 11.685 | 167 | 0 | 183 | 9.764e-06 |
| S/2026110102/10 | True | 1.331 | 46 | 0 | 48 | 7.660e-06 |
| P0/2026110102/1 | True | 20.980 | 384 | 0 | 677 | 9.944e-06 |
| PW/2026110102/1 | True | 8.999 | 139 | 0 | 152 | 9.982e-06 |
| GW/2026110102/1 | True | 3.271 | 76 | 0 | 79 | 5.935e-06 |
| S/2026110103/10 | True | 1.489 | 45 | 0 | 48 | 9.090e-06 |
| P0/2026110103/1 | True | 8.181 | 123 | 0 | 126 | 5.103e-06 |
| PW/2026110103/1 | True | 7.407 | 120 | 0 | 124 | 9.390e-06 |
| GW/2026110103/1 | True | 3.067 | 74 | 0 | 77 | 7.625e-06 |
| S/0/0 | False | 0.000 | 47 | 0 | 52 | 9.680e-06 |
| P0/0/0 | False | 0.000 | 48 | 0 | 54 | 7.946e-06 |
| PW/0/0 | False | 0.000 | 48 | 0 | 51 | 8.590e-06 |
| GW/0/0 | True | 2.342 | 42 | 0 | 46 | 9.832e-06 |
| S/0/0 | False | 0.000 | 47 | 0 | 52 | 9.050e-06 |
| P0/0/0 | False | 0.000 | 45 | 0 | 49 | 5.906e-06 |
| PW/0/0 | False | 0.000 | 46 | 0 | 49 | 9.852e-06 |
| GW/0/0 | True | 0.384 | 42 | 0 | 47 | 9.364e-06 |
| S/0/0 | False | 0.000 | 50 | 0 | 53 | 8.878e-06 |
| P0/0/0 | False | 0.000 | 50 | 0 | 55 | 9.251e-06 |
| PW/0/0 | False | 0.000 | 50 | 0 | 56 | 8.963e-06 |
| GW/0/0 | True | 0.384 | 45 | 0 | 50 | 9.247e-06 |
| S/0/0 | False | 0.000 | 44 | 0 | 49 | 9.952e-06 |
| P0/0/0 | False | 0.000 | 42 | 0 | 45 | 9.805e-06 |
| PW/0/0 | False | 0.000 | 41 | 0 | 43 | 8.831e-06 |
| GW/0/0 | False | 0.000 | 43 | 0 | 47 | 8.083e-06 |

## 5. CUDA与执行环境

```json
{
  "GPU": {
    "all": {
      "memory_peak_MiB": 2363.0,
      "power_mean_W": 24.62765625,
      "samples": 64,
      "utilization_max": 45.0,
      "utilization_mean": 34.015625
    },
    "device_level_not_process_exclusive": true,
    "errors": 0,
    "fit": {
      "memory_peak_MiB": 2361.0,
      "power_mean_W": 24.965,
      "samples": 56,
      "utilization_max": 45.0,
      "utilization_mean": 33.607142857142854
    },
    "sample_interval_seconds": 1.0,
    "torch_peak_allocated_MiB": 428.02099609375,
    "torch_peak_reserved_MiB": 594.0
  },
  "environment": null
}
```

GPU采样是设备整体观测，不等于本进程独占占用；拟合窗口与全程应分开。显存未占满不代表未使用CUDA。当前先导部分角色只有稀疏活跃臂，不能凭四个worker数量保证四倍加速。

## 6. 完整轮模型规模与复用分母

完整轮为8臂×60角色×3 metric seed＝1440个逻辑评分端点、34560条逻辑预测。根据冻结选择，非OFF局部头上限441；OFF有240个唯一角色/风险定义，其中189个为已认证历史兼容候选、51个非零Group政策下的τ=0硬LR可能须新拟合。MUR G11包含KL，不能代替GW-LR。最大新增拟合上限为441＋51＝492，再扣兼容先导已完成项；逻辑OFF别名不算重复拟合。

下表只估计未完成且实际选中的LOCAL头；为工程重放额外拟合而未被选择的κ，不擅自扣减完整轮工作量。

| 风险/κ | 剩余头 | 源内同族max秒 | 源内max×行比 | 外层同族实测max | 外层同风险max | 采用秒/头 | 覆盖说明 |
|---|---:|---:|---:|---:|---:|---:|---|
| S/k1 | 6 | 155.261 | 307.183 | 2.319 | 2.319 | 307.183 | measured-family plus conservative references |
| S/k10 | 69 | 153.602 | 303.901 | 1.489 | 2.319 | 303.901 | measured-family plus conservative references |
| S/k100 | 30 | 157.608 | 311.826 | 1.870 | 2.319 | 311.826 | measured-family plus conservative references |
| P0/k1 | 39 | 152.437 | 301.595 | 20.980 | 20.980 | 301.595 | measured-family plus conservative references |
| P0/k10 | 33 | 146.783 | 290.410 | 5.713 | 20.980 | 290.410 | measured-family plus conservative references |
| P0/k100 | 27 | 157.216 | 311.051 | 未提供 | 20.980 | 311.051 | unmeasured outer family; source/arm reference only |
| PW/k1 | 39 | 155.227 | 307.116 | 8.999 | 8.999 | 307.116 | measured-family plus conservative references |
| PW/k10 | 33 | 159.445 | 315.462 | 5.925 | 8.999 | 315.462 | measured-family plus conservative references |
| PW/k100 | 27 | 153.782 | 304.257 | 未提供 | 8.999 | 304.257 | unmeasured outer family; source/arm reference only |
| GW/k1 | 48 | 135.582 | 268.248 | 11.685 | 11.685 | 268.248 | measured-family plus conservative references |
| GW/k10 | 33 | 148.729 | 294.260 | 7.701 | 11.685 | 294.260 | measured-family plus conservative references |
| GW/k100 | 18 | 130.342 | 257.881 | 未提供 | 11.685 | 257.881 | unmeasured outer family; source/arm reference only |

未实测的P/G κ=100不能写成已测。预算对每风险/κ取源内同族最大值×2944/1488行比、实测同风险最大值、实测同族最大值中的最大者。该行比参照是保守工程外推，不是计算复杂度定理，也不能保证未见角色不再出现长尾。

## 7. 完整预算建议与敏感性

| 预计口径 | 采用重叠 | 预计剩余 | 预计累计 |
|---|---:|---:|---:|
| 先导pooled主参照 | 3.556 | 16.56小时 | 16.95小时 |
| 压力参照 | 2.000 | 25.29小时 | 25.68小时 |
| 固定2重叠敏感性 | 2.000 | 25.29小时 | 25.68小时 |
| 固定4重叠敏感性 | 4.000 | 15.31小时 | 15.71小时 |

主预计保留20%执行余量、剩余角色资产准备、局部基、复用OFF风险核验、51个新GW-OFF和明确的H I/O/bootstrap/诊断/独立结项预留。新GW-OFF按当前顺序拟合估计，不默认享有四倍并行。

```json
{
  "activity_seconds": 1407.0156395435333,
  "existing_OFF_remaining": 176,
  "extra_pilot_LOCAL_definitions_not_selected": 0,
  "new_GW_OFF_remaining": 48,
  "nonfit_H_io_bootstrap_diagnostics_verification_report_allowance_seconds": 1800.0,
  "observed_pooled_overlap": 3.5562606244104136,
  "remaining_OFF_audit_and_seal_seconds": 4.987046392634511,
  "remaining_basis_count": 141,
  "remaining_basis_seconds": 7.879539429850411,
  "remaining_max_new_fits": 450,
  "remaining_prepare_seconds": 71.56171119399369,
  "selected_LOCAL_done": 39,
  "selected_LOCAL_remaining": 402,
  "selected_LOCAL_total": 441,
  "source_timing_authority": {
    "models": 4320,
    "path": "outputs/material-local-readout-mfp1/run-03/full-r3/models/local-registry.json",
    "query_scores_read": false,
    "sha256": "cd5346897a43c5b0f4b4ee82ca5f534826c98f586248b6f4a281992f14a09150"
  },
  "suggested_cumulative_hard_seconds": 77400,
  "suggested_forecast_gate_seconds": 61920.0,
  "uncertainty_multiplier": 1.2
}
```

建议累计硬预算约21.50小时，对应0.8倍保守预计门约17.20小时。建议按半小时向上取整，包含本次先导已发生活动；**它不是完整轮授权。**

此前MFP1源内轮的15小时授权不延伸到本次H1。完整H1累计硬上限和预计门须新确认；若希望预计仅预警，也须明确新授权，不能从旧warning-only政策推定。用户确认等待不计活动，已发生的实现、工程、核验和收尾均应继承。

## 8. 后续与结论边界

本轮不报告F1、CE、Brier业务性能，不读取H来判断哪个预算或模型更合适。工程通过后仍等待完整预算确认。完整评价应按固定六项比较、30全局内容的分层共享bootstrap与60角色外层汇总实施，不能把本次工程门或旧源内分数替代外层结果。


## 独立只读核验与最终活动交接

```json
{
  "budget": {
    "H_reads": 0,
    "activity_closed_unix": 1793589308.5975056,
    "charged_activity_seconds": 1423.6621975898743,
    "conservative_closeout_allowance_seconds": 15,
    "full_round_authorized": false,
    "hard_seconds": 3600,
    "measured_activity_seconds": 1408.6621975898743,
    "passed": true,
    "waiting_counts_as_activity": false
  },
  "verification": {
    "GW_LR_new_fits": 3,
    "LOCAL_new_fits": 39,
    "LOCAL_scientific_definitions": 39,
    "OFF_exact_reuses": 13,
    "OFF_scientific_definitions": 16,
    "activity_seconds": 1407.3001866340637,
    "actual_H_payload_reads": 0,
    "basis_count": 12,
    "extra_serial_replays": 4,
    "full_round_authorized": false,
    "hard_seconds": 3600,
    "inference": 0,
    "logical_seed_endpoints": 96,
    "max_gradient_replay": 2.7176611655521654e-15,
    "max_objective_replay": 5.551115123125783e-17,
    "max_original_gradient": 9.98185015599683e-06,
    "new_fits": 0,
    "parent": "outputs/material-local-readout-mfp1-h1/run-01/P0-P2-complete.json",
    "passed": true,
    "pilot_roles": 4,
    "rescoring": 0,
    "tensor_deserializations": 0,
    "verification": "independent-stdlib-JSON-opaque-SHA"
  }
}
```


## 预算复核、Q4独立生产者认证与最终交接

原自动报告、预测JSON和封存全部保留。补充复核仅读取元数据，未新增训练、H推理或业务统计。Q4独立证书从已认证生产者JSON/AST重新确认索引106/98/99/27、T11[96:107]和Z167-POS顺序；没有放宽模型或门限。

本次最终累计活动2396.429秒（约39.94分钟），包括自动先导完成后的预算解释、独立只读检查、Q4补充与30秒保守收尾。原自动阶段1423.662秒只是较早交接快照，完整轮应继承本响应收尾的最新值；等待用户确认不计活动。

### 新完整轮资源建议

建议另行确认累计8小时硬上限、6.4小时仅预警、5分钟收尾，包含上述已发生先导活动。原来源极值压力估计仍保留，不将其改判为已通过；选择8小时是一个有限计算预算，不保证完成。模型、损失、选择和数值门保持，H-post只能全部模型封存后开放，标签只能全部预测封存后评分，H-pre/query-pre/目标U训练数值始终禁用。完整轮当前未启动。

# MFP1-H1：P2预算情景补充与完整轮建议

2026-11-02。只读取已封P2计时，未改原预测/报告、模型、损失、权重、数值门或权限；没有新训练、推理、H读取或业务统计。**完整轮仍待确认。**

先导39个LOCAL的拟合窗口共52.556秒，最长单头20.980秒；经验pooled重叠3.556261。三个真正零维V、τ=0的GW硬LR耗时2.342、0.384、0.384秒。原P2全部LOCAL族和GW-OFF由“源内同族max×行比”支配，主累计预计16.95小时、2重叠压力25.68小时，建议21.5小时硬预算。这些记录保留；source长尾确有1024步LBFGS＋Newton案例，不因外层先导快就抹除。

## 三种条件情景

A只用外层同族实测max，未覆盖κ100以同arm max代理；B全部κ用同arm实测max；A/B的48个GW-OFF仍保留原14,124.484秒串行来源压力成本。C的LOCAL同B，但GW-OFF改用**实际GW硬LR**最大2.342秒×48＝112.439秒，不再把局部头成本当成零维V硬LR成本。

准备71.562秒、局部基7.880秒、OFF核验/封存4.987秒及H I/O/bootstrap/诊断/核验/报告1800秒均继承原P2；三情景均用原1.2余量。公式为`剩余=1.2×(LOCAL串行工作/重叠+GW串行工作+上述固定工作)`。

| 情景 | 经验重叠3.556累计h | 重叠2累计h | 重叠4累计h |
|---|---:|---:|---:|
| A_outer_family_GW_source_stress | 6.06 | 6.32 | 6.02 |
| B_outer_arm_GW_source_stress | 6.14 | 6.46 | 6.09 |
| C_outer_arm_GW_actual_OFF | 1.47 | 1.78 | 1.42 |

累计值使用原P2活动截面1407.016秒；本复核与最终收尾活动仍须加入最新交接，不能重置为此旧截面。固定4重叠不是加速承诺，三情景都不是可靠上界。

## 12族成本与未覆盖风险

| 风险/κ | 剩余头 | 外层同族max秒 | A秒/头 | B/C秒/头 |
|---|---:|---:|---:|---:|
| S/k1 | 6 | 2.319 | 2.319 | 2.319 |
| S/k10 | 69 | 1.489 | 1.489 | 2.319 |
| S/k100 | 30 | 1.870 | 1.870 | 2.319 |
| P0/k1 | 39 | 20.980 | 20.980 | 20.980 |
| P0/k10 | 33 | 5.713 | 5.713 | 20.980 |
| P0/k100 | 27 | 未实测 | 20.980 | 20.980 |
| PW/k1 | 39 | 8.999 | 8.999 | 8.999 |
| PW/k10 | 33 | 5.925 | 5.925 | 8.999 |
| PW/k100 | 27 | 未实测 | 8.999 | 8.999 |
| GW/k1 | 48 | 11.685 | 11.685 | 11.685 |
| GW/k10 | 33 | 7.701 | 7.701 | 11.685 |
| GW/k100 | 18 | 未实测 | 11.685 | 11.685 |

P0/100、PW/100、GW/100剩余27/27/18头，共72头（LOCAL余量17.91%）没有外层同族实测。不能由更强正则保证更快；若只把这72头恢复原source行比压力成本，经验重叠下A累计约7.96小时，C累计约3.36小时。其余已测族及48个GW-LR在其他折/mask仍可能出现新长尾；G0先导不代表完整队列。

## 建议与确认节点

建议用户新确认：**完整H1累计8小时硬上限、5分钟收尾预留，6.4小时预计仅预警**，包含已发生先导、实现、预算复核和后续活动；等待确认不计活动。它是一次固定计算预算选择，不是声称八小时超过原17小时来源压力包络，亦不保证两小时或八小时完成。预计超6.4小时继续如实预警；实际硬限到达则安全停止，保留端点，不跳臂、不补造完整矩阵、不自动追加预算。

原21.5小时建议不是唯一必须预算，原source压力、A/B较保守情景与C外层实测情景并列保留。未经新确认不启动完整H；此前MFP1源内15小时/warning-only权限不继承。

来源：`P0-P2-complete.json`、`verified-complete.json`所绑定`P2-forecast.json`、`P0-P2-acceptance.json`、`timing.json`。详细秒数/摘要/假设落盘于`outputs/material-local-readout-mfp1-h1/run-01/budget-review/outer-pilot-scenarios.json`。
