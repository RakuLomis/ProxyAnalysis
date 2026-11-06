# KTA1：漂移核连接条件化先导、权限与预算报告

状态：`pilot_complete_pending_independent_closeout`。工程/数值验收通过标志：`True`。
本报告只记录当前已执行范围、工程计时和预算，不把先导或局部恢复指标当作完整源内业务结果。实际H仍关闭，完整轮必须经独立预算确认。

## 1. 研究问题与本轮唯一主要修改

在固定167维访问表示、必要可行codec、M8和原small风险的前提下，保持旧q3八内容与donor访问共享，仅将donor访问内的连接残差抽样由均匀改为基于十个pre连接log统计的条件概率。
K10仅改变解析条件中心；K01仅改变中心化条件残差形状；K11为预指定完整候选。PERM仅破坏新增条件与整12维残差的连接绑定，不能称为完全无配对管线。
没有新增MUR重权、KL、MoE/Fourier读出、类均值对齐、RR插值或网络容量。

## 2. 任务、固定训练资源与完成范围

完整设计有120个合法META源内任务，来自20个(outer折,排除部署)政策组，每组6任务。每任务两源144访问、伪目标C四业务12内容48访问，真实query只在完整模型封存后按新合同开放post；query-pre、实际H和目标U训练数值不进入本先导。
P1诊断MIX与LOBO均训练9内容36访问，留3内容12访问；每内容四次重复。K=8不修改，donor-LOCO中心再排除自身内容。当前先导若只测代表性一折，不能标为已完成480个折或完整120任务。

| 层级 | 预定资源/范围 | 本报告解释 |
| --- | --- | --- |
| 固定先导 | 12个登记META任务 | 仅报告控制器实际已完成者 |
| 完整源内 | 120任务、18个query内容、288不同query访问 | 尚未完成则不得据先导填科学结果 |
| 完整外层 | 60角色、30内容、480不同访问 | 独立合同后才能开放H-post/标签 |
| M8/M64 | 训练8视图、概率诊断64视图 | 合成视图不增加独立内容数 |

实际完成计数（以控制器封存为准）：
```json
{
  "completed_source_tasks": 12,
  "endpoints": 108,
  "new_fits": 72,
  "new_scientific_fits": 60,
  "new_baseline_fits": 12,
  "reused_reference_endpoints": 36,
  "reduced_C9_pools": 16,
  "new_ridge_centers": 160,
  "probability_bag_cells": 16,
  "strict_probe_fits": 8,
  "strict_probe_not_yet_measured": false,
  "full_source_tasks": 0,
  "actual_H_predictions": 0
}
```

## 3. 原风险、坐标与分类器

分类为CUDA float64、六类充分求解LR，固定t=4，原W L2=0.0025，bias不惩罚。所有方法使用原S坐标与CORAL；仅五个新方法替换N数值，标签、原行顺序及质量不变。

| 臂 | source计算行 | 定义 |
| --- | --- | --- |
| S | 336 = X144+A144+T48 | 合法真实post及原CORAL参照 |
| Raw | 480 = X144+A144+Raw144+T48 | 独立源pre摘要、单视图small参照 |
| K00P/K00G | 1488 = X144+A144+N1152+T48 | 冻结原P/G生成材料与风险 |
| K10P/K01P/K11P/K11G/K11Pperm | 各1488 | 只替换N槽的1152行数值 |

每类总质量1/6、总风险1；原S的U类X/A各0.5，C类X/A各0.25、T0.5。small方法仅将A的10%转入额外视图：U的X/A/N为0.5/0.45/0.05；C为0.25/0.225/0.025且T0.5。全局N质量1/30。CE为质量加权求和，不再除以行数或类别数。
Raw没有兼容历史参数时，允许按已认证source-pre摘要构造本轮同定义Raw480并新拟合，记为必要的新baseline fit；不伪造历史Raw复用，也不将Raw复制8次冒充原风险。
原数值资格保持：最大原坐标梯度≤1e−5，原目标和独立梯度重放误差<1e−10。核Ridge、概率归一、解析b1、gamma0旧路径、可行codec及身份排除另行验收。

## 4. 四层诊断与权限边界

- 输入：只用pre与训练尺度，记录13维支撑、最近距离、donor ESS和最大连接权重；不按post或是否分类错误选供体。
- 编码：原12维编码的CRPS、energy、中心误差和80%/90%覆盖；使用M²经验V统计而不是连续密度/似然。
- codec/汇聚：记录latent→encode(decode)→atomic→Z167，保留整数/零方向/边界操作和真实原子往返；各空间误差不相减成因果责任百分比。
- 任务：同一内容的MIX/LOBO及S/T路径共用严格排除该源内容、排除目标整个held业务的六类真实post探针；其他同业务源内容保留。
T路径可在独立评分端使用合法C真实同连接目标；S路径只对同内容目标post袋评分，不能按重复号或连接序号伪造跨部署同次访问。P/G训练与评分能力隔离；G不读取P残差或跨侧桥。
已有CMB1外层内容/业务外表、TD1交叉矩阵和CMA1结果作为历史证据认证复用，不列作本轮新增结果。CMA1旧teacher并非完整交叉拟合，不能偷作合格业务外探针。

当前工程/权限验收明细：
```json
{
  "metadata": {
    "passed": true,
    "metadata_only": true,
    "source_tasks": 120,
    "pilot_tasks": 12,
    "calibration_heads": 960,
    "strict_probe_definitions": 1440,
    "packages": 840,
    "baseline_reuse_candidates": 360,
    "raw_reuse_candidates": 0,
    "training_tensor_reads": 0,
    "kernel_tensor_reads": 0,
    "source_query_reads": 0,
    "H_reads": 0,
    "target_U_training_numeric_reads": 0,
    "historical_CMA1_access_audit_gap_preserved": true
  },
  "reader": {
    "passed": true,
    "source_scopes": 120,
    "narrow_packages": 840,
    "numerical_reads": 0,
    "H_reader": false,
    "source_query_reader": false,
    "target_U_reader": false
  },
  "conditional": {
    "passed": true,
    "synthetic_only": true,
    "device": "cuda.float64",
    "records": [
      {
        "kind": "P",
        "variant": "K10",
        "b1_numpy_max_error": 1.3877787807814457e-17,
        "atomic_finite": true
      },
      {
        "kind": "P",
        "variant": "K01",
        "b1_numpy_max_error": 1.3877787807814457e-17,
        "atomic_finite": true
      },
      {
        "kind": "P",
        "variant": "K11",
        "b1_numpy_max_error": 1.3877787807814457e-17,
        "atomic_finite": true
      },
      {
        "kind": "G",
        "variant": "K11",
        "b1_numpy_max_error": 1.8041124150158794e-16,
        "atomic_finite": true
      }
    ],
    "legacy_K00_gamma0_exact": true,
    "analytic_mean_independent_enumeration": true,
    "four_cell_latent_identities": true,
    "G_anonymous_independent_post": true,
    "shared_bundle_matches_individual": true,
    "PERM_whole_vector_multisets": true,
    "bandwidth_CPU_CUDA_match": true,
    "real_data_reads": 0,
    "real_model_reads": 0,
    "H_reads": 0,
    "new_real_training": 0
  },
  "risk_and_scores": {
    "passed": true,
    "synthetic_only": true,
    "risks": 9,
    "new_variants": 5,
    "source_real": 144,
    "target_C_real": 48,
    "scientific_rows": {
      "S": 336,
      "Raw": 480,
      "P_G": 1488
    },
    "generated_mass": 0.03333333333333333,
    "classes_balanced": true,
    "only_N_values_changed": true,
    "probe_rows": 172,
    "probe_scope": {
      "passed": true,
      "scope_id": "synthetic-source-risk",
      "held_content": "synthetic-y0-c0",
      "held_business": 0,
      "source_rows": 136,
      "target_C_rows": 36,
      "rows": 172,
      "whole_source_content_excluded": true,
      "target_business_excluded": true,
      "six_class_source_support": true,
      "no_A_or_N": true,
      "probe_only": true,
      "H_reads": 0,
      "query_pre_reads": 0,
      "target_U_training_numeric_reads": 0
    },
    "H_reads": 0,
    "query_pre_reads": 0,
    "new_fits": 0
  },
  "runtime": {
    "passed": true,
    "numerical": {
      "passed": true,
      "version": "MFP1-local-block-original-coordinate-NR2-v1",
      "source_sha256": "9b8a7660843facce7ece23a355a8487d6df72b3ad1a7900c849777de7fbe76f5",
      "installed_step_sha256": "644900c719f7933debf48b0e9a7cbc95b568114c5897800d00d496d0b3a1454b",
      "installed_line_search_sha256": "91321f272f618e1b6ef6da6c4d341c7eeb7c2132f74518e2d753b50d7d3a65d0",
      "torch_version": "2.5.1",
      "adaptation_provenance": {
        "adaptation": "copied pure local LBFGS AST adaptation; no runtime legacy imports",
        "source": "eval/role_asymmetric_transfer_v1/solver_v4.py",
        "source_sha256": "6fba4ad758ab15457a1792db841e5a12289dc8b8f3acc96b6eb76b50996e5c5a",
        "functions": [
          "_line_function",
          "install_local_step"
        ]
      },
      "old_controller_imported": false,
      "global_optimizer_patched": false,
      "policy": {
        "max_iter": 4000,
        "max_eval": 20000,
        "lbfgs_phase_updates": 1024,
        "newton_max_updates": 32,
        "original_gradient_max": 1e-05,
        "objective_replay_tolerance": 1e-10,
        "gradient_replay_tolerance": 1e-10
      }
    },
    "hessian": {
      "passed": true,
      "version": "MFP1-class-block-equivalent-Hessian-v1",
      "adapter_sha256": "534a80adb97035382f1b9793674b454ab94c2b6e50712b3e7d44642636bff46a",
      "original_head_sha256": "9b8a7660843facce7ece23a355a8487d6df72b3ad1a7900c849777de7fbe76f5",
      "original_hessian_function_sha256": "c9de1440d9445c75dd1aac808b2053e80c57d566df1701b5f1dc75c288500156",
      "private_module": "convex_head",
      "replaced_attribute": "reduced_hessian",
      "mathematical_change": false,
      "objective_changed": false,
      "gradient_changed": false,
      "regularization_changed": false,
      "bias_regularized": false,
      "acceptance_gates_changed": false,
      "global_Torch_optimizer_patched": false,
      "original_parameter_order": "six W/V rows, then five bias contrasts",
      "temporary_policy": "six-class upper block products; max Nxd weighted-design temporary",
      "no_N_class2_d2_tensor": true
    },
    "workers": 4,
    "streams": 4,
    "numerical_policy_changed": false,
    "production_device": "cuda.float64"
  }
}
```
```json
{
  "training_tensor_reads": 12,
  "training_arrow_reads": 252,
  "kernel_tensor_reads": 24,
  "H_reads": 0,
  "source_query_reads": 0,
  "query_pre_reads": 0,
  "target_U_training_numeric_reads": 0,
  "actual_H_reads": 0,
  "actual_H_pre_reads": 0,
  "source_query_pre_reads": 0,
  "historical_CMA1_access_audit_complete": false,
  "full_round_authorized": false
}
```

## 5. 计时与CUDA

累计活动：2068.914 s (34.48 min)。该实验独立计费，不继承已结束H1的剩余额度；人工等待是否计费以本轮budget origin/closeout为准。
核构建、LOCO、M64评分、M8生成、原风险重放、LR、认证I/O及收尾分别记录。不能把全成本称为“只有60个小LR”；并发优化器秒数之和也不等于墙钟。
```json
[
  {
    "scope_id": "source/f0/shadowsocks/G0/i1/vless",
    "phase": "full-C-generation-and-classifier",
    "seconds": 44.87048080004752,
    "generation_seconds": 28.94409290002659,
    "LR_wall_seconds": 7.105358799919486,
    "new_fits": 6,
    "reuse": 3
  },
  {
    "scope_id": "source/f0/shadowsocks/G1/i1/vless",
    "phase": "full-C-generation-and-classifier",
    "seconds": 46.70446870010346,
    "generation_seconds": 31.444179999874905,
    "LR_wall_seconds": 6.725185899995267,
    "new_fits": 6,
    "reuse": 3
  },
  {
    "scope_id": "source/f0/shadowsocks/G2/i1/vless",
    "phase": "full-C-generation-and-classifier",
    "seconds": 46.033250600099564,
    "generation_seconds": 31.153903999831527,
    "LR_wall_seconds": 5.644434199901298,
    "new_fits": 6,
    "reuse": 3
  },
  {
    "scope_id": "source/f0/vless/G0/i1/trojan",
    "phase": "full-C-generation-and-classifier",
    "seconds": 45.6206714999862,
    "generation_seconds": 31.300567800179124,
    "LR_wall_seconds": 5.056785000022501,
    "new_fits": 6,
    "reuse": 3
  },
  {
    "scope_id": "source/f0/vless/G1/i1/trojan",
    "phase": "full-C-generation-and-classifier",
    "seconds": 44.48741960013285,
    "generation_seconds": 31.59652359993197,
    "LR_wall_seconds": 4.205658699851483,
    "new_fits": 6,
    "reuse": 3
  },
  {
    "scope_id": "source/f0/vless/G2/i1/trojan",
    "phase": "full-C-generation-and-classifier",
    "seconds": 44.80361449997872,
    "generation_seconds": 32.17164269997738,
    "LR_wall_seconds": 3.728666700189933,
    "new_fits": 6,
    "reuse": 3
  },
  {
    "scope_id": "source/f0/trojan/G0/i1/vmess",
    "phase": "full-C-generation-and-classifier",
    "seconds": 42.22171130008064,
    "generation_seconds": 29.332015400053933,
    "LR_wall_seconds": 3.664996299892664,
    "new_fits": 6,
    "reuse": 3
  },
  {
    "scope_id": "source/f0/trojan/G1/i1/vmess",
    "phase": "full-C-generation-and-classifier",
    "seconds": 43.81977269984782,
    "generation_seconds": 31.00280460016802,
    "LR_wall_seconds": 3.60257580014877,
    "new_fits": 6,
    "reuse": 3
  },
  {
    "scope_id": "source/f0/trojan/G2/i1/vmess",
    "phase": "full-C-generation-and-classifier",
    "seconds": 44.169010600075126,
    "generation_seconds": 32.37964379996993,
    "LR_wall_seconds": 3.0601633999031037,
    "new_fits": 6,
    "reuse": 3
  },
  {
    "scope_id": "source/f0/vmess/G0/i1/shadowsocks",
    "phase": "full-C-generation-and-classifier",
    "seconds": 44.257413000101224,
    "generation_seconds": 31.53359659994021,
    "LR_wall_seconds": 4.081584900151938,
    "new_fits": 6,
    "reuse": 3
  },
  {
    "scope_id": "source/f0/vmess/G1/i1/shadowsocks",
    "phase": "full-C-generation-and-classifier",
    "seconds": 42.4833343999926,
    "generation_seconds": 30.870630400022492,
    "LR_wall_seconds": 2.498547499999404,
    "new_fits": 6,
    "reuse": 3
  },
  {
    "scope_id": "source/f0/vmess/G2/i1/shadowsocks",
    "phase": "full-C-generation-and-classifier",
    "seconds": 44.27104049990885,
    "generation_seconds": 31.64354890002869,
    "LR_wall_seconds": 4.117824000073597,
    "new_fits": 6,
    "reuse": 3
  },
  {
    "scope_id": "source/f0/vmess/G0/i1/shadowsocks",
    "phase": "strict-probe",
    "seconds": 0.9408031001221389
  },
  {
    "scope_id": "source/f0/vmess/G0/i1/shadowsocks",
    "phase": "C9-MIX",
    "seconds": 3.408561000134796
  },
  {
    "scope_id": "source/f0/vmess/G0/i1/shadowsocks",
    "phase": "strict-probe",
    "seconds": 1.253760099876672
  },
  {
    "scope_id": "source/f0/vmess/G0/i1/shadowsocks",
    "phase": "C9-LOBO",
    "seconds": 4.2189611999783665
  },
  {
    "scope_id": "source/f0/vless/G0/i1/trojan",
    "phase": "strict-probe",
    "seconds": 0.8709023999981582
  },
  {
    "scope_id": "source/f0/vless/G0/i1/trojan",
    "phase": "C9-MIX",
    "seconds": 4.00842500012368
  },
  {
    "scope_id": "source/f0/vless/G0/i1/trojan",
    "phase": "strict-probe",
    "seconds": 0.7553114998154342
  },
  {
    "scope_id": "source/f0/vless/G0/i1/trojan",
    "phase": "C9-LOBO",
    "seconds": 3.438780999975279
  },
  {
    "scope_id": "source/f0/shadowsocks/G0/i1/vless",
    "phase": "strict-probe",
    "seconds": 0.9367706999182701
  },
  {
    "scope_id": "source/f0/shadowsocks/G0/i1/vless",
    "phase": "C9-MIX",
    "seconds": 4.19761689985171
  },
  {
    "scope_id": "source/f0/shadowsocks/G0/i1/vless",
    "phase": "strict-probe",
    "seconds": 0.8232520997989923
  },
  {
    "scope_id": "source/f0/shadowsocks/G0/i1/vless",
    "phase": "C9-LOBO",
    "seconds": 3.667347899870947
  },
  {
    "scope_id": "source/f0/trojan/G0/i1/vmess",
    "phase": "strict-probe",
    "seconds": 0.6676358000840992
  },
  {
    "scope_id": "source/f0/trojan/G0/i1/vmess",
    "phase": "C9-MIX",
    "seconds": 3.3408522000536323
  },
  {
    "scope_id": "source/f0/trojan/G0/i1/vmess",
    "phase": "strict-probe",
    "seconds": 0.8050667999777943
  },
  {
    "scope_id": "source/f0/trojan/G0/i1/vmess",
    "phase": "C9-LOBO",
    "seconds": 3.6391936000436544
  }
]
```

CUDA监控（设备采样可能包含其他进程；训练作用域窗口不等于纯kernel执行）：
```json
{
  "all": {
    "samples": 522,
    "utilization_mean": 34.4367816091954,
    "utilization_max": 89.0,
    "memory_peak_MiB": 2205.0,
    "power_mean_W": 14.331647509578543
  },
  "fit": {
    "samples": 388,
    "utilization_mean": 35.371134020618555,
    "utilization_max": 89.0,
    "memory_peak_MiB": 2205.0,
    "power_mean_W": 14.442190721649483
  },
  "sample_interval_seconds": 1.0,
  "device_level_not_process_exclusive": true,
  "errors": 0
}
```

## 6. 完整预算建议与尚未覆盖的费用

```json
{
  "full_round_authorized": false,
  "empirical_only": true,
  "source120_generation_LR_seconds_maxscope": 5604.536244012415,
  "calibration960_two_kind_scopes_seconds": 4050.202751979232,
  "strict_probe1440_seconds": 1805.4145438224077,
  "strict_probe1440_cost_unmeasured": false,
  "complete_budget_not_yet_certified": false,
  "additional_costs": [
    "M64 T/S four-layer full diagnostics",
    "readback, bootstrap, reporting"
  ],
  "actual_H_requires_separate_contract": true
}
```

完整源内主矩阵最多新增600个新核科学LR，另有480个旧基线/控制的兼容引用候选；若Raw缺同定义参数，最多额外120个新baseline LR。严格held-C探针、范围不同的MIX/LOBO核及M64概率评分另计。
未经实测的核×held层×输入路径不能用一个最快full-C角色直接外推；应展示同族最大值、作用域准备与读回、统计收尾预留及并发敏感性。预算建议是经验预测，不是运行时间上界。
完整轮活动硬限及预计门仍待用户确认；本报告不自动继承8小时、15小时或历史warning-only政策。

## 7. 后续执行与停止规则

工程、权限、数值和预算验收通过后，按确认合同完成有限源内矩阵；不要求某个局部RMSE、某个f0或某个消融必须先赢。全部模型与固定核封存后才开放source-query-post，全部预测封存后才标签评分。
主候选固定K11-P；五项主比较为相对旧L-P、S、Raw、K11-G和K11-P-PERM。九臂全部保留，不在源内看分数后改选四格最高者。
若仅概率或恢复改善而完整真实post任务无新增支持，应结项本候选；若数值/权限/预算停止，应标实施未完成，保留旧结果、端点、停止及审计限制，不当成科学负结果。
实际H与目标U训练两侧继续关闭；即使源内通过，外层也必须独立授权。未获query-pre直接核验证授权时，概率迁移结论仅限held-C业务外代理，不能写成直接验证真实U核。
