# GDA1：P0—P2工程、CUDA与预算先导报告

日期：2026-10-31。本报告仅覆盖已授权工程先导；不包含query分类成绩或完整source/H结果。

## 1. 执行状态

```json
{
  "H_reads": 0,
  "activity_seconds": 875.4090440273285,
  "completed_scopes": 24,
  "error": null,
  "full_started": false,
  "hard_seconds": 3600,
  "new_fits": 192,
  "new_generator_fits": 0,
  "new_teacher_fits": 0,
  "passed": true,
  "physical_endpoints": 264,
  "source_query_reads": 0,
  "status": "pilot_complete_full_confirmation_required"
}
```


## 2. 固定设计

同一P生成材料、167维坐标、M8与L-P-4风险下，比较旧CE差、同父梯度GP、同内容同部署梯度中心GG、输入余弦XI、GP乘子归属置换GS。所有零方向共用原uniform，S-4冻结。

梯度为(p−onehot_y)[x;1]的6×168矩阵，含bias、不含L2；生成父先计算八视图梯度再平均，Group先平均四个真实X梯度。权重范围[0.5,1.5]，原cell质量和M8保持，生成质量恒1/30。

本轮原LR目标、t=4、lambda=0.0025、bias不惩罚、1024次LBFGS阶段及最多32次Newton、原梯度1e−5及目标/梯度重放1e−10门保持。

## 3. 工程任务与端点

固定f0全部24个source任务，覆盖两inner。每任务11个不同候选风险，其中CE±与uniform核验后复用；8个新风险最多192次新LR。五评分家族的零方向为逻辑别名。每个source含144次合法源访问及48次伪目标C访问；不把M8或角色累加当成独立访问。

## 4. 工程与数值验收

```json
{
  "H_reads": 0,
  "all_same_P_material": true,
  "business_performance_gate": false,
  "distinct_candidate_endpoints": 264,
  "logical_family_endpoints": 360,
  "max_gradient_replay_error": 2.0816681711721685e-17,
  "max_new_fits": 192,
  "max_objective_replay_error": 5.551115123125783e-17,
  "max_original_gradient": 9.994669187162402e-06,
  "new_fits": 192,
  "new_generator_fits": 0,
  "new_teacher_fits": 0,
  "numerical_access_events": 192,
  "old_results_unchanged": true,
  "passed": true,
  "pilot_scopes": 24,
  "query_pre_reads": 0,
  "readonly_recovery_new_fits": 0,
  "source_query_reads": 0,
  "source_scopes_registered": 120,
  "target_U_training_numeric_reads": 0
}
```


## 5. 合成验收

```json
{
  "permissions": {
    "H_reads": 0,
    "artificial_only": true,
    "file_opens": 0,
    "passed": true,
    "permission_canaries_rejected": 11,
    "query_reads": 0,
    "tensor_loads": 0
  },
  "scores_and_policies": {
    "CE_original_block_reduction_exact": true,
    "CUDA_dtype": "float64",
    "H_reads": 0,
    "analytic_vs_autograd_max": 1.1102230246251565e-16,
    "artificial_only": true,
    "checked_family_direction_policies": 15,
    "class_contrast_isometry_max": 3.907985046680551e-14,
    "common_logit_gauge_score_max": 1.3322676295501878e-15,
    "gradient_at_mean_input_counterexample": 0.021520635625324074,
    "negative_cases": 6,
    "new_inference": 0,
    "new_training": 0,
    "original_inputs_unchanged": true,
    "passed": true,
    "query_reads": 0,
    "real_payload_reads": 0,
    "undefined_cell_uniform": true,
    "zero_denominator_not_divided": true
  },
  "training": {
    "H_reads": 0,
    "analytic_gradient_abs_error": 0.0,
    "artificial_only": true,
    "bias_regularized": false,
    "dependency_changes": false,
    "device": "cuda",
    "dtype": "float64",
    "independent_autograd_error": 8.023096076392733e-18,
    "model_parameter_loads": 0,
    "new_classifier_fits": 0,
    "original_objective_abs_error": 0.0,
    "original_stationarity_gate_preserved": true,
    "passed": true,
    "production_training_tensor_reads": 0,
    "query_reads": 0,
    "rejected_unknown_routes": 5,
    "rows": 288,
    "unknown_paths_rejected_before_open": true,
    "zero_common_bias_invariant": true
  }
}
```


## 6. 环境与CUDA

```json
{
  "CUDA": "12.4",
  "GPU": "NVIDIA GeForce RTX 4060 Ti",
  "TF32": false,
  "dependencies_changed": false,
  "executable": "D:\\Tools\\Anaconda\\envs\\Pytorch312\\python.exe",
  "numpy": "2.0.1",
  "pandas": "2.2.3",
  "parallel_streams": 4,
  "pyarrow": "24.0.0",
  "python": "3.12.8 | packaged by Anaconda, Inc. | (main, Dec 11 2024, 16:48:34) [MSC v.1929 64 bit (AMD64)]",
  "torch": "2.5.1",
  "training_dtype": "cuda.float64"
}
```


```json
{
  "all": {
    "memory_peak_MiB": 7447.0,
    "power_mean_W": 22.92873417721519,
    "samples": 79,
    "utilization_max": 61.0,
    "utilization_mean": 33.31645569620253
  },
  "errors": 0,
  "fit": {
    "memory_peak_MiB": 7261.0,
    "power_mean_W": 23.832978723404256,
    "samples": 47,
    "utilization_max": 43.0,
    "utilization_mean": 33.829787234042556
  },
  "sampling_seconds": 2.0,
  "torch_peak_allocated_MiB": 5288.24560546875,
  "torch_peak_reserved_MiB": 5798.0
}
```


GPU利用率按2秒采样，并分开全部活动与fit时间窗。当前是小型凸LR和解析评分，GPU采样不等于数值验收；来源认证、文件I/O、变长线搜索及CUDA同步均单列计时。

## 7. 逐作用域计时

```json
[
  {
    "endpoints": 11,
    "excluded_deployment": "shadowsocks",
    "fit_end_unix": 1793446685.3735788,
    "fit_start_unix": 1793446677.8229403,
    "fit_wall_seconds": 7.550622999900952,
    "level": "source",
    "new_fits": 8,
    "prepare_detail": {
      "H_reads": 0,
      "level": "source",
      "prepare_seconds": 0.26388369989581406,
      "query_reads": 0,
      "scope_id": "source/f0/shadowsocks/G0/i0/vless",
      "source_parents": 144,
      "training_rows": 1488
    },
    "prepare_seconds": 0.2639119999948889,
    "query_deployment": "vless",
    "readonly_seconds": 0.1665808001998812,
    "scope_id": "source/f0/shadowsocks/G0/i0/vless",
    "total_seconds": 9.57791359978728
  },
  {
    "endpoints": 11,
    "excluded_deployment": "trojan",
    "fit_end_unix": 1793446690.6539733,
    "fit_start_unix": 1793446687.6064274,
    "fit_wall_seconds": 3.047105300007388,
    "level": "source",
    "new_fits": 8,
    "prepare_detail": {
      "H_reads": 0,
      "level": "source",
      "prepare_seconds": 0.24602099996991456,
      "query_reads": 0,
      "scope_id": "source/f0/trojan/G0/i0/vmess",
      "source_parents": 144,
      "training_rows": 1488
    },
    "prepare_seconds": 0.24608350009657443,
    "query_deployment": "vmess",
    "readonly_seconds": 0.16053600003942847,
    "scope_id": "source/f0/trojan/G0/i0/vmess",
    "total_seconds": 5.246170999947935
  },
  {
    "endpoints": 11,
    "excluded_deployment": "vless",
    "fit_end_unix": 1793446695.9827008,
    "fit_start_unix": 1793446692.8203275,
    "fit_wall_seconds": 3.1621377000119537,
    "level": "source",
    "new_fits": 8,
    "prepare_detail": {
      "H_reads": 0,
      "level": "source",
      "prepare_seconds": 0.20854289992712438,
      "query_reads": 0,
      "scope_id": "source/f0/vless/G0/i0/trojan",
      "source_parents": 144,
      "training_rows": 1488
    },
    "prepare_seconds": 0.20860390015877783,
    "query_deployment": "trojan",
    "readonly_seconds": 0.1527005999814719,
    "scope_id": "source/f0/vless/G0/i0/trojan",
    "total_seconds": 5.293862499995157
  },
  {
    "endpoints": 11,
    "excluded_deployment": "vmess",
    "fit_end_unix": 1793446702.0188744,
    "fit_start_unix": 1793446698.1632636,
    "fit_wall_seconds": 3.8560110998805612,
    "level": "source",
    "new_fits": 8,
    "prepare_detail": {
      "H_reads": 0,
      "level": "source",
      "prepare_seconds": 0.21021319995634258,
      "query_reads": 0,
      "scope_id": "source/f0/vmess/G0/i0/shadowsocks",
      "source_parents": 144,
      "training_rows": 1488
    },
    "prepare_seconds": 0.21028109989129007,
    "query_deployment": "shadowsocks",
    "readonly_seconds": 0.14228170015849173,
    "scope_id": "source/f0/vmess/G0/i0/shadowsocks",
    "total_seconds": 5.995422100182623
  },
  {
    "endpoints": 11,
    "excluded_deployment": "shadowsocks",
    "fit_end_unix": 1793446710.3190475,
    "fit_start_unix": 1793446704.1969514,
    "fit_wall_seconds": 6.122370900120586,
    "level": "source",
    "new_fits": 8,
    "prepare_detail": {
      "H_reads": 0,
      "level": "source",
      "prepare_seconds": 0.20998509996570647,
      "query_reads": 0,
      "scope_id": "source/f0/shadowsocks/G1/i0/vless",
      "source_parents": 144,
      "training_rows": 1488
    },
    "prepare_seconds": 0.2100567000452429,
    "query_deployment": "vless",
    "readonly_seconds": 0.13632809999398887,
    "scope_id": "source/f0/shadowsocks/G1/i0/vless",
    "total_seconds": 8.266892599873245
  },
  {
    "endpoints": 11,
    "excluded_deployment": "trojan",
    "fit_end_unix": 1793446715.7791317,
    "fit_start_unix": 1793446712.509212,
    "fit_wall_seconds": 3.2705672001466155,
    "level": "source",
    "new_fits": 8,
    "prepare_detail": {
      "H_reads": 0,
      "level": "source",
      "prepare_seconds": 0.2079080999828875,
      "query_reads": 0,
      "scope_id": "source/f0/trojan/G1/i0/vmess",
      "source_parents": 144,
      "training_rows": 1488
    },
    "prepare_seconds": 0.20799410017207265,
    "query_deployment": "vmess",
    "readonly_seconds": 0.1413342000450939,
    "scope_id": "source/f0/trojan/G1/i0/vmess",
    "total_seconds": 5.4380463000852615
  },
  {
    "endpoints": 11,
    "excluded_deployment": "vless",
    "fit_end_unix": 1793446721.8837662,
    "fit_start_unix": 1793446717.8542337,
    "fit_wall_seconds": 4.029308500001207,
    "level": "source",
    "new_fits": 8,
    "prepare_detail": {
      "H_reads": 0,
      "level": "source",
      "prepare_seconds": 0.20888669998385012,
      "query_reads": 0,
      "scope_id": "source/f0/vless/G1/i0/trojan",
      "source_parents": 144,
      "training_rows": 1488
    },
    "prepare_seconds": 0.20897949999198318,
    "query_deployment": "trojan",
    "readonly_seconds": 0.1500163997989148,
    "scope_id": "source/f0/vless/G1/i0/trojan",
    "total_seconds": 6.081969999941066
  },
  {
    "endpoints": 11,
    "excluded_deployment": "vmess",
    "fit_end_unix": 1793446727.8916576,
    "fit_start_unix": 1793446724.0489662,
    "fit_wall_seconds": 3.84255429985933,
    "level": "source",
    "new_fits": 8,
    "prepare_detail": {
      "H_reads": 0,
      "level": "source",
      "prepare_seconds": 0.20384029997512698,
      "query_reads": 0,
      "scope_id": "source/f0/vmess/G1/i0/shadowsocks",
      "source_parents": 144,
      "training_rows": 1488
    },
    "prepare_seconds": 0.20391639997251332,
    "query_deployment": "shadowsocks",
    "readonly_seconds": 0.1460533000063151,
    "scope_id": "source/f0/vmess/G1/i0/shadowsocks",
    "total_seconds": 5.975594300078228
  },
  {
    "endpoints": 11,
    "excluded_deployment": "shadowsocks",
    "fit_end_unix": 1793446734.8953016,
    "fit_start_unix": 1793446730.0790646,
    "fit_wall_seconds": 4.816686900099739,
    "level": "source",
    "new_fits": 8,
    "prepare_detail": {
      "H_reads": 0,
      "level": "source",
      "prepare_seconds": 0.2140053000766784,
      "query_reads": 0,
      "scope_id": "source/f0/shadowsocks/G2/i0/vless",
      "source_parents": 144,
      "training_rows": 1488
    },
    "prepare_seconds": 0.2140837002079934,
    "query_deployment": "vless",
    "readonly_seconds": 0.14258429990150034,
    "scope_id": "source/f0/shadowsocks/G2/i0/vless",
    "total_seconds": 6.97337819985114
  },
  {
    "endpoints": 11,
    "excluded_deployment": "trojan",
    "fit_end_unix": 1793446740.6441035,
    "fit_start_unix": 1793446737.0434756,
    "fit_wall_seconds": 3.60111579997465,
    "level": "source",
    "new_fits": 8,
    "prepare_detail": {
      "H_reads": 0,
      "level": "source",
      "prepare_seconds": 0.2064652000553906,
      "query_reads": 0,
      "scope_id": "source/f0/trojan/G2/i0/vmess",
      "source_parents": 144,
      "training_rows": 1488
    },
    "prepare_seconds": 0.20652809995226562,
    "query_deployment": "vmess",
    "readonly_seconds": 0.1458534998819232,
    "scope_id": "source/f0/trojan/G2/i0/vmess",
    "total_seconds": 5.723211699863896
  },
  {
    "endpoints": 11,
    "excluded_deployment": "vless",
    "fit_end_unix": 1793446746.2019308,
    "fit_start_unix": 1793446742.8627484,
    "fit_wall_seconds": 3.3393329998943955,
    "level": "source",
    "new_fits": 8,
    "prepare_detail": {
      "H_reads": 0,
      "level": "source",
      "prepare_seconds": 0.20460269995965064,
      "query_reads": 0,
      "scope_id": "source/f0/vless/G2/i0/trojan",
      "source_parents": 144,
      "training_rows": 1488
    },
    "prepare_seconds": 0.20466749998740852,
    "query_deployment": "trojan",
    "readonly_seconds": 0.1390831999015063,
    "scope_id": "source/f0/vless/G2/i0/trojan",
    "total_seconds": 5.524369300110266
  },
  {
    "endpoints": 11,
    "excluded_deployment": "vmess",
    "fit_end_unix": 1793446752.3332033,
    "fit_start_unix": 1793446748.3637023,
    "fit_wall_seconds": 3.969853200018406,
    "level": "source",
    "new_fits": 8,
    "prepare_detail": {
      "H_reads": 0,
      "level": "source",
      "prepare_seconds": 0.20847290009260178,
      "query_reads": 0,
      "scope_id": "source/f0/vmess/G2/i0/shadowsocks",
      "source_parents": 144,
      "training_rows": 1488
    },
    "prepare_seconds": 0.2085611999500543,
    "query_deployment": "shadowsocks",
    "readonly_seconds": 0.14176040003076196,
    "scope_id": "source/f0/vmess/G2/i0/shadowsocks",
    "total_seconds": 6.106363500002772
  },
  {
    "endpoints": 11,
    "excluded_deployment": "shadowsocks",
    "fit_end_unix": 1793446760.003957,
    "fit_start_unix": 1793446754.561726,
    "fit_wall_seconds": 5.442010700004175,
    "level": "source",
    "new_fits": 8,
    "prepare_detail": {
      "H_reads": 0,
      "level": "source",
      "prepare_seconds": 0.2058749001007527,
      "query_reads": 0,
      "scope_id": "source/f0/shadowsocks/G0/i1/vless",
      "source_parents": 144,
      "training_rows": 1488
    },
    "prepare_seconds": 0.2059488999657333,
    "query_deployment": "vless",
    "readonly_seconds": 0.15274499985389411,
    "scope_id": "source/f0/shadowsocks/G0/i1/vless",
    "total_seconds": 7.655140900053084
  },
  {
    "endpoints": 11,
    "excluded_deployment": "trojan",
    "fit_end_unix": 1793446764.9578748,
    "fit_start_unix": 1793446762.196198,
    "fit_wall_seconds": 2.761341500096023,
    "level": "source",
    "new_fits": 8,
    "prepare_detail": {
      "H_reads": 0,
      "level": "source",
      "prepare_seconds": 0.2020931001752615,
      "query_reads": 0,
      "scope_id": "source/f0/trojan/G0/i1/vmess",
      "source_parents": 144,
      "training_rows": 1488
    },
    "prepare_seconds": 0.20215280004777014,
    "query_deployment": "vmess",
    "readonly_seconds": 0.14893659995868802,
    "scope_id": "source/f0/trojan/G0/i1/vmess",
    "total_seconds": 4.920978199923411
  },
  {
    "endpoints": 11,
    "excluded_deployment": "vless",
    "fit_end_unix": 1793446772.2403975,
    "fit_start_unix": 1793446767.1927283,
    "fit_wall_seconds": 5.048199400072917,
    "level": "source",
    "new_fits": 8,
    "prepare_detail": {
      "H_reads": 0,
      "level": "source",
      "prepare_seconds": 0.2033565000165254,
      "query_reads": 0,
      "scope_id": "source/f0/vless/G0/i1/trojan",
      "source_parents": 144,
      "training_rows": 1488
    },
    "prepare_seconds": 0.20342719997279346,
    "query_deployment": "trojan",
    "readonly_seconds": 0.14418400009162724,
    "scope_id": "source/f0/vless/G0/i1/trojan",
    "total_seconds": 7.24758129986003
  },
  {
    "endpoints": 11,
    "excluded_deployment": "vmess",
    "fit_end_unix": 1793446777.9576511,
    "fit_start_unix": 1793446774.4136257,
    "fit_wall_seconds": 3.544777800096199,
    "level": "source",
    "new_fits": 8,
    "prepare_detail": {
      "H_reads": 0,
      "level": "source",
      "prepare_seconds": 0.20284699997864664,
      "query_reads": 0,
      "scope_id": "source/f0/vmess/G0/i1/shadowsocks",
      "source_parents": 144,
      "training_rows": 1488
    },
    "prepare_seconds": 0.20291209989227355,
    "query_deployment": "shadowsocks",
    "readonly_seconds": 0.151756800012663,
    "scope_id": "source/f0/vmess/G0/i1/shadowsocks",
    "total_seconds": 5.6984251998364925
  },
  {
    "endpoints": 11,
    "excluded_deployment": "shadowsocks",
    "fit_end_unix": 1793446786.5579267,
    "fit_start_unix": 1793446780.220461,
    "fit_wall_seconds": 6.337277000071481,
    "level": "source",
    "new_fits": 8,
    "prepare_detail": {
      "H_reads": 0,
      "level": "source",
      "prepare_seconds": 0.27889760001562536,
      "query_reads": 0,
      "scope_id": "source/f0/shadowsocks/G1/i1/vless",
      "source_parents": 144,
      "training_rows": 1488
    },
    "prepare_seconds": 0.2789696999825537,
    "query_deployment": "vless",
    "readonly_seconds": 0.1427307000849396,
    "scope_id": "source/f0/shadowsocks/G1/i1/vless",
    "total_seconds": 8.56416320009157
  },
  {
    "endpoints": 11,
    "excluded_deployment": "trojan",
    "fit_end_unix": 1793446791.8236644,
    "fit_start_unix": 1793446788.7218797,
    "fit_wall_seconds": 3.1022960001137108,
    "level": "source",
    "new_fits": 8,
    "prepare_detail": {
      "H_reads": 0,
      "level": "source",
      "prepare_seconds": 0.23674049996770918,
      "query_reads": 0,
      "scope_id": "source/f0/trojan/G1/i1/vmess",
      "source_parents": 144,
      "training_rows": 1488
    },
    "prepare_seconds": 0.2368191999848932,
    "query_deployment": "vmess",
    "readonly_seconds": 0.13518929993733764,
    "scope_id": "source/f0/trojan/G1/i1/vmess",
    "total_seconds": 5.229179299902171
  },
  {
    "endpoints": 11,
    "excluded_deployment": "vless",
    "fit_end_unix": 1793446797.6114342,
    "fit_start_unix": 1793446793.893293,
    "fit_wall_seconds": 3.7179161000531167,
    "level": "source",
    "new_fits": 8,
    "prepare_detail": {
      "H_reads": 0,
      "level": "source",
      "prepare_seconds": 0.21011390001513064,
      "query_reads": 0,
      "scope_id": "source/f0/vless/G1/i1/trojan",
      "source_parents": 144,
      "training_rows": 1488
    },
    "prepare_seconds": 0.2101831000763923,
    "query_deployment": "trojan",
    "readonly_seconds": 0.14502430008724332,
    "scope_id": "source/f0/vless/G1/i1/trojan",
    "total_seconds": 5.769789699930698
  },
  {
    "endpoints": 11,
    "excluded_deployment": "vmess",
    "fit_end_unix": 1793446803.077704,
    "fit_start_unix": 1793446799.7083375,
    "fit_wall_seconds": 3.369286600034684,
    "level": "source",
    "new_fits": 8,
    "prepare_detail": {
      "H_reads": 0,
      "level": "source",
      "prepare_seconds": 0.20227150013670325,
      "query_reads": 0,
      "scope_id": "source/f0/vmess/G1/i1/shadowsocks",
      "source_parents": 144,
      "training_rows": 1488
    },
    "prepare_seconds": 0.20234229997731745,
    "query_deployment": "shadowsocks",
    "readonly_seconds": 0.15311399986967444,
    "scope_id": "source/f0/vmess/G1/i1/shadowsocks",
    "total_seconds": 5.446593899978325
  },
  {
    "endpoints": 11,
    "excluded_deployment": "shadowsocks",
    "fit_end_unix": 1793446809.9834106,
    "fit_start_unix": 1793446805.2373798,
    "fit_wall_seconds": 4.746010800125077,
    "level": "source",
    "new_fits": 8,
    "prepare_detail": {
      "H_reads": 0,
      "level": "source",
      "prepare_seconds": 0.21165909990668297,
      "query_reads": 0,
      "scope_id": "source/f0/shadowsocks/G2/i1/vless",
      "source_parents": 144,
      "training_rows": 1488
    },
    "prepare_seconds": 0.21173120010644197,
    "query_deployment": "vless",
    "readonly_seconds": 0.13816480012610555,
    "scope_id": "source/f0/shadowsocks/G2/i1/vless",
    "total_seconds": 6.863407299853861
  },
  {
    "endpoints": 11,
    "excluded_deployment": "trojan",
    "fit_end_unix": 1793446815.059196,
    "fit_start_unix": 1793446812.1971443,
    "fit_wall_seconds": 2.8617378000635654,
    "level": "source",
    "new_fits": 8,
    "prepare_detail": {
      "H_reads": 0,
      "level": "source",
      "prepare_seconds": 0.20393020007759333,
      "query_reads": 0,
      "scope_id": "source/f0/trojan/G2/i1/vmess",
      "source_parents": 144,
      "training_rows": 1488
    },
    "prepare_seconds": 0.2040074998512864,
    "query_deployment": "vmess",
    "readonly_seconds": 0.14374740002676845,
    "scope_id": "source/f0/trojan/G2/i1/vmess",
    "total_seconds": 5.0527872000820935
  },
  {
    "endpoints": 11,
    "excluded_deployment": "vless",
    "fit_end_unix": 1793446820.5131977,
    "fit_start_unix": 1793446817.2855942,
    "fit_wall_seconds": 3.2282360000535846,
    "level": "source",
    "new_fits": 8,
    "prepare_detail": {
      "H_reads": 0,
      "level": "source",
      "prepare_seconds": 0.21509249997325242,
      "query_reads": 0,
      "scope_id": "source/f0/vless/G2/i1/trojan",
      "source_parents": 144,
      "training_rows": 1488
    },
    "prepare_seconds": 0.2151808999478817,
    "query_deployment": "trojan",
    "readonly_seconds": 0.13331199996173382,
    "scope_id": "source/f0/vless/G2/i1/trojan",
    "total_seconds": 5.4181059000547975
  },
  {
    "endpoints": 11,
    "excluded_deployment": "vmess",
    "fit_end_unix": 1793446827.1199367,
    "fit_start_unix": 1793446822.7007966,
    "fit_wall_seconds": 4.41868959995918,
    "level": "source",
    "new_fits": 8,
    "prepare_detail": {
      "H_reads": 0,
      "level": "source",
      "prepare_seconds": 0.20376299996860325,
      "query_reads": 0,
      "scope_id": "source/f0/vmess/G2/i1/shadowsocks",
      "source_parents": 144,
      "training_rows": 1488
    },
    "prepare_seconds": 0.20383529993705451,
    "query_deployment": "shadowsocks",
    "readonly_seconds": 0.1467206000816077,
    "scope_id": "source/f0/vmess/G2/i1/shadowsocks",
    "total_seconds": 6.5887079001404345
  }
]
```


## 8. 原始预算估计（保留，当前建议见第12节）

```json
{
  "activity_seconds": 875.3801503181458,
  "conservative_cumulative_seconds": 3546.8119211792946,
  "conservative_remaining_seconds": 2671.431770861149,
  "full_authorized": false,
  "includes_scope_preparation_and_audit": true,
  "new_META_inference_rows_max": 25920,
  "nonfit_conservative_reserve_seconds": 1200,
  "observed_max_new_LR_seconds": 5.205271099926904,
  "observed_max_prepare_seconds": 0.2789696999825537,
  "observed_max_scope_fit_wall_seconds": 7.550622999900952,
  "observed_median_new_LR_seconds": 1.6617409999016672,
  "passed": true,
  "passes_proposed_forecast_gate": true,
  "pilot_completed_new_fits": 192,
  "proposed_cumulative_hard_seconds": 28800,
  "proposed_forecast_gate_seconds": 23040,
  "query_scoring_executed": false,
  "remaining_max_new_lr": 768,
  "remaining_source_scopes": 96,
  "requires_user_confirmation": true,
  "typical_cumulative_seconds": 1858.3066543191671,
  "typical_remaining_seconds": 982.9265040010214,
  "uncertainty_multiplier": 1.2
}
```


完整轮仍待预算确认。本轮不进行query推理、评分或方向选择；192个工程端点合格也不意味着新评分已有业务增益。完整source若获批准，只补剩余96任务并复用合格先导，再全局封存模型、预测、标签评分和开发选择。实际H仍需独立合同。

## 9. 权限与结论边界

仅合法source训练材料、冻结参考参数和元数据身份桥进入数值路径。未读取META/query输入、标签或评分表、query-pre、实际H及目标U训练数值；未拟合生成器、教师或实际outer模型。高梯度一致性不是因果效用，也不是内容外恢复证明。

实现期有两次人工JSON结构检查仅保留工具记录，未纳入common会话读取日志，不能回填为完整程序审计。随后4.75秒元数据预检与正式执行均有结构化日志；这些活动全部计入同一累计预算。披露保存在engineering/development-access-note.json。

原停止记录与旧结果保留。恢复只复用风险、数值门、来源和封存完全兼容的端点；未运行角色不算作uniform完成。

## 10. 产物

运行目录：`outputs/gradient-direction-material-gda1/run-01/`。配套计划：`plan/GDA1-gradient-direction-material-score-source-plan-20261031.md`；配置：`plan/GDA1_arm_manifest_v1.json`。完整性由本轮源快照、合同、作用域端点、权限日志、数值与独立读回、预算及报告凭据绑定。

## 11. 独立封存读回验收

独立进程只读元数据与封存字节，未加载模型张量、训练特征或query。已核验24作用域、264个候选定义、实际新拟合与精确别名、原风险及数值门、全部直接文件SHA与源码交接。完整源内实验仍待预算确认。

```json
{
  "H_reads": 0,
  "activity_seconds_including_closeout": 890.3347330093384,
  "all_numeric_reads_registered_training_or_source_model": true,
  "certified_aliases": 72,
  "full_authorized": false,
  "hard_seconds": 3600,
  "implementation_manual_metadata_log_gap_disclosed": true,
  "independent_process": true,
  "max_errors": {
    "gradient_replay": 2.0816681711721685e-17,
    "objective_replay": 5.551115123125783e-17,
    "original_gradient": 9.994669187162402e-06
  },
  "model_tensor_loads_by_verifier": 0,
  "new_LR_fits": 192,
  "numerical_decode_events": 192,
  "original_completion_sha256": "cac13e25ad4e87b5f9b9a48690682777feb5b5f48205885829c102b96e8b96e7",
  "passed": true,
  "physical_candidate_definitions": 264,
  "query_reads": 0,
  "scopes": 24,
  "source_code_sha256": "c566ae70ed6ed9d6dcd10a95cf93a8c5ca5bdf1df94de2dbf65499f5fad09f6e",
  "source_only": true
}
```

## 12. 完整作用域成本与修订后的预算建议

原始预算公式未显式计入评分／政策构造／落盘及只读重放分项，不能将其描述成全部作用域成本。本次仅修订预算报告，原估计、训练、参数、数值门及所有封存结果均保持不变。当前使用逐作用域总耗时和分项保守上界；未把旧端点复用当作新训练吞吐。

```json
{
  "activity_seconds": 1075.2768559455872,
  "allowance_includes_full_source_scheduler_scoring_report_implementation": true,
  "allowance_is_estimate_not_measured_runtime": true,
  "conservative_cumulative_seconds": 3979.5297967761753,
  "conservative_remaining_seconds": 2904.252940830588,
  "correction": "original forecast formula omitted explicit scoring/policy/output and readonly components; revised estimate includes them, no model/risk changes",
  "full_authorized": false,
  "kind": "forecast-v2-explicit-full-scope-cost",
  "median_scope_total_seconds": 5.872692000004463,
  "no_query_evaluation_performed": true,
  "nonfit_conservative_allowance_seconds": 1200,
  "observed_training_and_replay_seconds": 150.65805509942584,
  "old_forecast_preserved": true,
  "original_suggested_gate_seconds": 23040,
  "original_suggested_hard_seconds": 28800,
  "passed": true,
  "passes_recommended_gate": true,
  "pilot_accepted_new_LR": 192,
  "recommended_cumulative_hard_seconds": 7200,
  "recommended_forecast_gate_seconds": 5760,
  "remaining_max_new_LR": 768,
  "remaining_source_scopes": 96,
  "requires_user_confirmation": true,
  "slow_scope_components_seconds": {
    "fit_wall": 10.410542199853808,
    "prepare": 0.2789696999825537,
    "readonly": 0.1665808001998812,
    "scoring_policy_output_and_other": 1.8544363002292812
  },
  "typical_cumulative_seconds": 2239.0552879460156,
  "typical_remaining_seconds": 1163.7784320004284,
  "uncertainty_multiplier": 1.2,
  "waiting_for_user_is_not_activity": true
}
```

按实测建议完整source累计硬上限2小时、预计门1.6小时，包含本轮已发生全部工程活动；原8小时建议可保留为待选上限，但实际估计不需要该额度。后续实现及预测／评分／报告预留属于工程估计，实际超门仍停止，不更改模型或数值资格。

## 13. 工程结果摘要与日志覆盖

24个source任务全部完成，192个新LR、72个精确历史别名；264个候选定义均完成只读恢复与原风险核验，没有重新训练恢复端点。原坐标最大梯度9.994669187162402e-06，目标重放最大误差5.551115123125783e-17，梯度重放最大误差2.0816681711721685e-17。

GPU求解窗口均值33.829787234042556%，全进程显存峰值7447.0MiB；PyTorch分配峰值5288.24560546875MiB。已实际使用CUDA float64，显存占用和利用率不作为业务成功门。

显式数值访问事件覆盖训练材料和来源参数；自有端点只读恢复另由逐端点SHA、原风险审计及readonly标志核验，不把这些元数据证明改写成逐open系统调用跟踪。实现期人工JSON检查的日志缺口按第9节保留。

当前仅工程先导完成，META/query预测和分类评分均未执行。源内完整轮和实际H均未启动；下一步确认仅涉及完整source预算，不包含H授权。
