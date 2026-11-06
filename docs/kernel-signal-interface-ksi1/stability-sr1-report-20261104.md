# KSI1-SR1：已有细档解的有限后验稳定性复核

日期：2026-11-04。本报告仅汇总新复核已保存的JSON元数据，不覆盖原先导、旧模型、原144项资格或任何分类分数。

## 1. 执行状态与范围

|项目|记录|
|---|---|
|执行完成标志|True|
|状态|stability-review-complete|
|角色记录数|12|
|本轮累计活动秒|2106.5|
|输入摘要|outputs/kernel-signal-interface-ksi1/run-01/stability-sr1/summary.json|
|摘要SHA|040459c803515c9cf94841cc6280e3d9e7dd1b22598ea065ef57da611148d364|
|模型／损失／权重变化|0|
|实际H／query-pre／目标U训练数值|保持关闭|

本轮复用12个固定角色的84个已有细档点，每点独立重算原目标、残余梯度与Hessian，并至多执行一次已登记Newton验算。没有重新运行LBFGS或搜索新的混合比例；验算参数不成为新业务模型。

## 2. 原资格保持

原144项检查的未获资格记录保持；原粗→细风险变化指标仍为旧诊断量。新fine→verify稳定性只检验最终细档解经独立核验和有限校正后的变化，不能据此回写旧门已经通过。

```json
{
  "finite_checks": 144,
  "preserved": true,
  "qualified": 0,
  "weak": 123
}
```

## 3. 新后验复核结果

```json
{
  "Newton_trials": 84,
  "fine_qualified_checks": 120,
  "fine_verified_derivative_stable": 144,
  "finite_checks": 144,
  "new_LR_fits": 0,
  "old_final_qualified_checks": 0,
  "old_records_unchanged": true,
  "original_frozen_qualified_checks": 85,
  "point_verifications": 84,
  "posterior_points_verified": 84,
  "registered_fine_FD_error_passed": 120,
  "registered_verified_FD_error_passed": 120,
  "roles": 12,
  "uncertainty_passed": 144,
  "weak_or_unresolved": 0
}
```

必须分别阅读：执行完成、细档风险/导数稳定、细档中心的局部导数资格，以及原冻结theta0响应的可解释性。原/细中心差较大时，即使细档自身稳定，也不能自动把原theta0响应判为合格。

|角色|执行|细档点数|细档稳定|导数资格|来源|
|---|---|---|---|---|---|
|source/f0/shadowsocks/G0/i1/vless|True|见记录|见记录|见记录|outputs/kernel-signal-interface-ksi1/run-01/stability-sr1/roles/623742d19a66186b546f/stability-result.json|
|source/f0/shadowsocks/G1/i1/vless|True|见记录|见记录|见记录|outputs/kernel-signal-interface-ksi1/run-01/stability-sr1/roles/958e1fa3051b3de093bf/stability-result.json|
|source/f0/shadowsocks/G2/i1/vless|True|见记录|见记录|见记录|outputs/kernel-signal-interface-ksi1/run-01/stability-sr1/roles/878d511753be54b53952/stability-result.json|
|source/f0/vless/G0/i1/trojan|True|见记录|见记录|见记录|outputs/kernel-signal-interface-ksi1/run-01/stability-sr1/roles/f5fe3b0c790e24fb2093/stability-result.json|
|source/f0/vless/G1/i1/trojan|True|见记录|见记录|见记录|outputs/kernel-signal-interface-ksi1/run-01/stability-sr1/roles/a438173492525b327e14/stability-result.json|
|source/f0/vless/G2/i1/trojan|True|见记录|见记录|见记录|outputs/kernel-signal-interface-ksi1/run-01/stability-sr1/roles/494d89659e779c4aef7c/stability-result.json|
|source/f0/trojan/G0/i1/vmess|True|见记录|见记录|见记录|outputs/kernel-signal-interface-ksi1/run-01/stability-sr1/roles/1d3094ce08c34cb7b592/stability-result.json|
|source/f0/trojan/G1/i1/vmess|True|见记录|见记录|见记录|outputs/kernel-signal-interface-ksi1/run-01/stability-sr1/roles/142f71afe758350cf577/stability-result.json|
|source/f0/trojan/G2/i1/vmess|True|见记录|见记录|见记录|outputs/kernel-signal-interface-ksi1/run-01/stability-sr1/roles/4a6e25cc8cff221ec80e/stability-result.json|
|source/f0/vmess/G0/i1/shadowsocks|True|见记录|见记录|见记录|outputs/kernel-signal-interface-ksi1/run-01/stability-sr1/roles/644ceb901006041345c1/stability-result.json|
|source/f0/vmess/G1/i1/shadowsocks|True|见记录|见记录|见记录|outputs/kernel-signal-interface-ksi1/run-01/stability-sr1/roles/9ccf6e37755602984eeb/stability-result.json|
|source/f0/vmess/G2/i1/shadowsocks|True|见记录|见记录|见记录|outputs/kernel-signal-interface-ksi1/run-01/stability-sr1/roles/3b08017bc56f9ce212ef/stability-result.json|

### source/f0/shadowsocks/G0/i1/vless

```json
{
  "H_reads": 0,
  "count": 12,
  "empirical_check_not_certified_error_bound": true,
  "fine_derivative_qualified": false,
  "new_LBFGS_fits": 0,
  "new_mixing_points": 0,
  "old_qualification_records_not_rewritten": true,
  "original_classification_models_unchanged": true,
  "passed": true,
  "qualified_at_fine_count": 5,
  "qualified_at_original_frozen_count": 5,
  "query_pre_reads": 0,
  "role_id": "source/f0/shadowsocks/G0/i1/vless",
  "seconds": 0.02422249992378056,
  "source_query_post_only_offline": true,
  "target_U_training_numeric_reads": 0,
  "version": "KSI1-SR1-one-Newton-posterior-check-v1"
}
```

### source/f0/shadowsocks/G1/i1/vless

```json
{
  "H_reads": 0,
  "count": 12,
  "empirical_check_not_certified_error_bound": true,
  "fine_derivative_qualified": false,
  "new_LBFGS_fits": 0,
  "new_mixing_points": 0,
  "old_qualification_records_not_rewritten": true,
  "original_classification_models_unchanged": true,
  "passed": true,
  "qualified_at_fine_count": 9,
  "qualified_at_original_frozen_count": 5,
  "query_pre_reads": 0,
  "role_id": "source/f0/shadowsocks/G1/i1/vless",
  "seconds": 0.02337670000270009,
  "source_query_post_only_offline": true,
  "target_U_training_numeric_reads": 0,
  "version": "KSI1-SR1-one-Newton-posterior-check-v1"
}
```

### source/f0/shadowsocks/G2/i1/vless

```json
{
  "H_reads": 0,
  "count": 12,
  "empirical_check_not_certified_error_bound": true,
  "fine_derivative_qualified": false,
  "new_LBFGS_fits": 0,
  "new_mixing_points": 0,
  "old_qualification_records_not_rewritten": true,
  "original_classification_models_unchanged": true,
  "passed": true,
  "qualified_at_fine_count": 8,
  "qualified_at_original_frozen_count": 8,
  "query_pre_reads": 0,
  "role_id": "source/f0/shadowsocks/G2/i1/vless",
  "seconds": 0.01320239994674921,
  "source_query_post_only_offline": true,
  "target_U_training_numeric_reads": 0,
  "version": "KSI1-SR1-one-Newton-posterior-check-v1"
}
```

### source/f0/vless/G0/i1/trojan

```json
{
  "H_reads": 0,
  "count": 12,
  "empirical_check_not_certified_error_bound": true,
  "fine_derivative_qualified": false,
  "new_LBFGS_fits": 0,
  "new_mixing_points": 0,
  "old_qualification_records_not_rewritten": true,
  "original_classification_models_unchanged": true,
  "passed": true,
  "qualified_at_fine_count": 11,
  "qualified_at_original_frozen_count": 11,
  "query_pre_reads": 0,
  "role_id": "source/f0/vless/G0/i1/trojan",
  "seconds": 0.029603000031784177,
  "source_query_post_only_offline": true,
  "target_U_training_numeric_reads": 0,
  "version": "KSI1-SR1-one-Newton-posterior-check-v1"
}
```

### source/f0/vless/G1/i1/trojan

```json
{
  "H_reads": 0,
  "count": 12,
  "empirical_check_not_certified_error_bound": true,
  "fine_derivative_qualified": true,
  "new_LBFGS_fits": 0,
  "new_mixing_points": 0,
  "old_qualification_records_not_rewritten": true,
  "original_classification_models_unchanged": true,
  "passed": true,
  "qualified_at_fine_count": 12,
  "qualified_at_original_frozen_count": 2,
  "query_pre_reads": 0,
  "role_id": "source/f0/vless/G1/i1/trojan",
  "seconds": 0.02583619998767972,
  "source_query_post_only_offline": true,
  "target_U_training_numeric_reads": 0,
  "version": "KSI1-SR1-one-Newton-posterior-check-v1"
}
```

### source/f0/vless/G2/i1/trojan

```json
{
  "H_reads": 0,
  "count": 12,
  "empirical_check_not_certified_error_bound": true,
  "fine_derivative_qualified": false,
  "new_LBFGS_fits": 0,
  "new_mixing_points": 0,
  "old_qualification_records_not_rewritten": true,
  "original_classification_models_unchanged": true,
  "passed": true,
  "qualified_at_fine_count": 9,
  "qualified_at_original_frozen_count": 4,
  "query_pre_reads": 0,
  "role_id": "source/f0/vless/G2/i1/trojan",
  "seconds": 0.026170099852606654,
  "source_query_post_only_offline": true,
  "target_U_training_numeric_reads": 0,
  "version": "KSI1-SR1-one-Newton-posterior-check-v1"
}
```

### source/f0/trojan/G0/i1/vmess

```json
{
  "H_reads": 0,
  "count": 12,
  "empirical_check_not_certified_error_bound": true,
  "fine_derivative_qualified": false,
  "new_LBFGS_fits": 0,
  "new_mixing_points": 0,
  "old_qualification_records_not_rewritten": true,
  "original_classification_models_unchanged": true,
  "passed": true,
  "qualified_at_fine_count": 10,
  "qualified_at_original_frozen_count": 10,
  "query_pre_reads": 0,
  "role_id": "source/f0/trojan/G0/i1/vmess",
  "seconds": 0.06250280002132058,
  "source_query_post_only_offline": true,
  "target_U_training_numeric_reads": 0,
  "version": "KSI1-SR1-one-Newton-posterior-check-v1"
}
```

### source/f0/trojan/G1/i1/vmess

```json
{
  "H_reads": 0,
  "count": 12,
  "empirical_check_not_certified_error_bound": true,
  "fine_derivative_qualified": false,
  "new_LBFGS_fits": 0,
  "new_mixing_points": 0,
  "old_qualification_records_not_rewritten": true,
  "original_classification_models_unchanged": true,
  "passed": true,
  "qualified_at_fine_count": 8,
  "qualified_at_original_frozen_count": 8,
  "query_pre_reads": 0,
  "role_id": "source/f0/trojan/G1/i1/vmess",
  "seconds": 0.02140039997175336,
  "source_query_post_only_offline": true,
  "target_U_training_numeric_reads": 0,
  "version": "KSI1-SR1-one-Newton-posterior-check-v1"
}
```

### source/f0/trojan/G2/i1/vmess

```json
{
  "H_reads": 0,
  "count": 12,
  "empirical_check_not_certified_error_bound": true,
  "fine_derivative_qualified": true,
  "new_LBFGS_fits": 0,
  "new_mixing_points": 0,
  "old_qualification_records_not_rewritten": true,
  "original_classification_models_unchanged": true,
  "passed": true,
  "qualified_at_fine_count": 12,
  "qualified_at_original_frozen_count": 12,
  "query_pre_reads": 0,
  "role_id": "source/f0/trojan/G2/i1/vmess",
  "seconds": 0.02706280001439154,
  "source_query_post_only_offline": true,
  "target_U_training_numeric_reads": 0,
  "version": "KSI1-SR1-one-Newton-posterior-check-v1"
}
```

### source/f0/vmess/G0/i1/shadowsocks

```json
{
  "H_reads": 0,
  "count": 12,
  "empirical_check_not_certified_error_bound": true,
  "fine_derivative_qualified": true,
  "new_LBFGS_fits": 0,
  "new_mixing_points": 0,
  "old_qualification_records_not_rewritten": true,
  "original_classification_models_unchanged": true,
  "passed": true,
  "qualified_at_fine_count": 12,
  "qualified_at_original_frozen_count": 10,
  "query_pre_reads": 0,
  "role_id": "source/f0/vmess/G0/i1/shadowsocks",
  "seconds": 0.032428800128400326,
  "source_query_post_only_offline": true,
  "target_U_training_numeric_reads": 0,
  "version": "KSI1-SR1-one-Newton-posterior-check-v1"
}
```

### source/f0/vmess/G1/i1/shadowsocks

```json
{
  "H_reads": 0,
  "count": 12,
  "empirical_check_not_certified_error_bound": true,
  "fine_derivative_qualified": true,
  "new_LBFGS_fits": 0,
  "new_mixing_points": 0,
  "old_qualification_records_not_rewritten": true,
  "original_classification_models_unchanged": true,
  "passed": true,
  "qualified_at_fine_count": 12,
  "qualified_at_original_frozen_count": 2,
  "query_pre_reads": 0,
  "role_id": "source/f0/vmess/G1/i1/shadowsocks",
  "seconds": 0.030772200087085366,
  "source_query_post_only_offline": true,
  "target_U_training_numeric_reads": 0,
  "version": "KSI1-SR1-one-Newton-posterior-check-v1"
}
```

### source/f0/vmess/G2/i1/shadowsocks

```json
{
  "H_reads": 0,
  "count": 12,
  "empirical_check_not_certified_error_bound": true,
  "fine_derivative_qualified": true,
  "new_LBFGS_fits": 0,
  "new_mixing_points": 0,
  "old_qualification_records_not_rewritten": true,
  "original_classification_models_unchanged": true,
  "passed": true,
  "qualified_at_fine_count": 12,
  "qualified_at_original_frozen_count": 8,
  "query_pre_reads": 0,
  "role_id": "source/f0/vmess/G2/i1/shadowsocks",
  "seconds": 0.027056700084358454,
  "source_query_post_only_offline": true,
  "target_U_training_numeric_reads": 0,
  "version": "KSI1-SR1-one-Newton-posterior-check-v1"
}
```

## 4. 验收口径与边界

新U_fv使用同一原步长h=.01/.02及同一右侧二阶差分，按中心、h及2h风险变化的3/4/1系数形成经验包络。导数误差门继续为1e−5+1e−3×max(|FD|,|implicit|)，包络需≤门的1/4。该包络是后验经验核验，不是严格误差上界。
一次Newton验算只提供有限精度证据。若trial在浮点平台与原参数相同，应结合独立残差、Hessian和线性方程核验报告；不能把同一快照复制为另一精度层而制造零差。若trial未满足登记条件，明确标为该点未获资格，不搜索更好候选或追加求解。
原始两步长的FD误差失败仍保留。两步长误差比及Richardson量若出现，只是截断误差的描述性诊断，不替代本轮原始FD主门，也不作为新的模型或通过标准。
细档稳定不代表F1提高，也不证明前训练—后训练衔接是唯一原因。实际H、完整108角色扩展及A1干预均不在本轮自动放行范围内。

## 5. 计时、CUDA与权限

```json
[
  {
    "phase": "SR0-authentication",
    "seconds": 4.801737800007686
  },
  {
    "phase": "SR1-engineering",
    "seconds": 1.0525337001308799
  },
  {
    "phase": "SR2-all84-training-point-verifications",
    "seconds": 15.719551099929959
  },
  {
    "phase": "SR3-offline-query-stability",
    "seconds": 13.43160460004583
  }
]
```

```json
{
  "all": {
    "memory_peak_MiB": 2738.0,
    "power_mean_W": 25.825937500000002,
    "samples": 32,
    "utilization_max": 82.0,
    "utilization_mean": 29.65625
  },
  "device_level_not_process_exclusive": true,
  "errors": 0,
  "fit": {
    "memory_peak_MiB": 2738.0,
    "power_mean_W": 29.803333333333335,
    "samples": 15,
    "utilization_max": 82.0,
    "utilization_mean": 36.333333333333336
  },
  "sample_interval_seconds": 1.0
}
```

```json
{
  "H_reads": 0,
  "new_material_generations": 0,
  "new_model_fits": 0,
  "old_query_metadata_reads": 12,
  "old_reference_reads": 24,
  "old_training_response_reads": 24,
  "parent": {
    "H_reads": 0,
    "existing_prediction_reads": 1,
    "material_tensor_reads": 24,
    "model_tensor_reads": 72,
    "new_generation": 0,
    "query_pre_reads": 0,
    "source_query_post_reads": 12,
    "target_U_training_numeric_reads": 0,
    "training_role_reads": 24
  },
  "query_pre_reads": 0,
  "source_query_post_diagnostic_calls": 12,
  "target_U_training_numeric_reads": 0
}
```

继承原1小时先导累计预算及5分钟收尾，等待用户确认的空档不计活动；新增开发、验算和报告计入。预算到限安全收尾，不重置计时。

## 6. 后续节点

以已登记门逐项报告通过、失败、弱信号和无法判定。保留旧冻结预测/M8分解证据；是否扩展完整诊断，需要依据本轮质量结果与剩余预算另行决定。不得因为计时成本低或个别方向有利而直接启动全轮或A1。
