# MFP1：P0—P2工程、CUDA与预算先导报告

本轮只执行固定局部读出的工程先导，未执行完整120任务、source-query评价或实际H。原CC1、MUR和全部旧结果保持。

## 1. 方法与固定范围

共享167维主路＋最多36维固定门控×T11局部设计，真实X/T参考中心化及有限秩白化。四风险S/P0/PW/GW；原父政策固定；三个门控seed、三个新块正则；tau=0。

目标为加权六类CE＋0.0025||W||²＋eta||V||²，bias不惩罚。原梯度≤1e−5、目标／梯度独立重放误差<1e−10；1024次LBFGS＋最多32次Newton，max_iter4000/max_eval20000。

## 2. 当前完成状态

```json
{
  "H_reads": 0,
  "activity_seconds": 1567.175495147705,
  "completed_scopes": 4,
  "error": null,
  "full_started": false,
  "hard_seconds": 3600,
  "new_fits": 72,
  "passed": true,
  "query_pre_reads": 0,
  "real_replay_fits": 8,
  "source_query_reads": 0,
  "status": "pilot_complete_full_source_budget_confirmation_required",
  "target_U_training_numeric_reads": 0,
  "unique_endpoints": 72
}
```

## 3. 来源、权限与数值资格

```json
{
  "H_reads": 0,
  "actual_input_view_gating": true,
  "business_performance_gate": false,
  "full_source_authorized": false,
  "max_gradient_replay_error": 4.922353757236264e-14,
  "max_objective_replay_error": 5.551115123125783e-17,
  "max_original_gradient": 9.98815178297936e-06,
  "new_fits": 72,
  "new_generator_fits": 0,
  "numerical_decode_events": 116,
  "old_results_unchanged": true,
  "passed": true,
  "pilot_scopes": 4,
  "query_pre_reads": 0,
  "real_numerical_replay_fits": 8,
  "source_query_reads": 0,
  "source_reference_models": 16,
  "target_U_training_numeric_reads": 0,
  "unique_candidate_endpoints": 72
}
```

## 4. 实际计时

| source作用域 | 准备秒 | 特征秒 | 拟合窗口秒 | 新拟合 |
|---|---:|---:|---:|---:|
| source/f0/shadowsocks/G0/i1/vless | 0.694 | 0.161 | 103.846 | 36 |
| source/f0/trojan/G0/i1/vmess | 0.693 | 0.059 | 28.302 | 12 |
| source/f0/vless/G0/i1/trojan | 0.787 | 0.066 | 23.498 | 12 |
| source/f0/vmess/G0/i1/shadowsocks | 0.656 | 0.064 | 22.001 | 12 |

累计包含实现、合成检查、资产准备、训练、封存及收尾。预算起点前的人工检查计入300秒保守额度；该额度不冒充精确计时，也不补写为逐open审计。

## 5. CUDA与数值环境

```json
{
  "GPU": {
    "all": {
      "memory_peak_MiB": 5341.0,
      "power_mean_W": 23.622670157068065,
      "samples": 191,
      "utilization_max": 66.0,
      "utilization_mean": 36.19371727748691
    },
    "device_level_not_process_exclusive": true,
    "errors": 0,
    "fit": {
      "memory_peak_MiB": 5341.0,
      "power_mean_W": 24.307383720930233,
      "samples": 172,
      "utilization_max": 66.0,
      "utilization_mean": 36.26744186046512
    },
    "sample_interval_seconds": 1.0,
    "torch_peak_allocated_MiB": 3207.79345703125,
    "torch_peak_reserved_MiB": 3446.0
  },
  "environment": {
    "CUDA": "12.4",
    "GPU": "NVIDIA GeForce RTX 4060 Ti",
    "TF32": false,
    "dependencies_changed": false,
    "dtype": "cuda.float64",
    "executable": "D:\\Tools\\Anaconda\\envs\\Pytorch312\\python.exe",
    "import_order": [
      "pandas",
      "pyarrow",
      "torch"
    ],
    "numpy": "2.0.1",
    "pandas": "2.2.3",
    "pyarrow": "24.0.0",
    "python": "3.12.8 | packaged by Anaconda, Inc. | (main, Dec 11 2024, 16:48:34) [MSC v.1929 64 bit (AMD64)]",
    "source_sha256": "99be8e5365f5ccc547bce6076fd2e7af9ba7cbf84da42f0a0d68dd56cae0f8fd",
    "torch": "2.5.1"
  }
}
```

GPU样本是设备整体利用率，不是本进程的独占利用率；拟合窗口与全程分别统计。较小凸头有线搜索、驻点检查与CPU调度，不能把低占用率解释为未使用CUDA。

## 6. 合成验收

```json
{
  "basis_CPU": {
    "CUBLAS_WORKSPACE_CONFIG": ":4096:8",
    "K1": {
      "alias_LR": true,
      "centered_mean_error": 0.0,
      "contrast_error": 0.0,
      "contrast_projector_error": 0.0,
      "gate_mass_error": 0.0,
      "independent_numpy_max_error": 0.0,
      "k": 1,
      "kmeans": {
        "converged": true,
        "empty_reseeds": 0,
        "iterations": 0,
        "k": 1,
        "unique_inputs": 1
      },
      "numerical_factorization": "weighted-design-thin-SVD",
      "passed": true,
      "rank": 0,
      "rank_threshold": 1e-10,
      "raw_dimensions": 0,
      "seed": 2026110101,
      "whitened_covariance_error": 0.0
    },
    "actual_view_sentinel": true,
    "deterministic_CDF_endpoint_checks": [
      {
        "actual": 1,
        "draw": 0.0,
        "expected": 1
      },
      {
        "actual": 1,
        "draw": 0.12499999999999999,
        "expected": 1
      },
      {
        "actual": 2,
        "draw": 0.125,
        "expected": 2
      },
      {
        "actual": 2,
        "draw": 0.12500000000000003,
        "expected": 2
      },
      {
        "actual": 4,
        "draw": 0.25,
        "expected": 4
      },
      {
        "actual": 5,
        "draw": 0.5,
        "expected": 5
      },
      {
        "actual": 5,
        "draw": 0.9999999999999999,
        "expected": 5
      }
    ],
    "deterministic_CDF_numpy_relative_error": 4.466551377276784e-16,
    "deterministic_replay": true,
    "device": "cpu",
    "expert_expansion_error": 0.0,
    "finite_rank": {
      "alias_LR": false,
      "centered_mean_error": 1.1067170224766889e-15,
      "contrast_error": 2.220446049250313e-16,
      "contrast_projector_error": 1.6653345369377348e-16,
      "gate_mass_error": 2.220446049250313e-16,
      "independent_numpy_max_error": 0.0,
      "k": 3,
      "kmeans": {
        "converged": true,
        "empty_reseeds": 0,
        "iterations": 1,
        "k": 3,
        "movement": 0.0,
        "movement_tolerance": 1.6349843967452656e-10,
        "unique_inputs": 3
      },
      "numerical_factorization": "weighted-design-thin-SVD",
      "passed": true,
      "rank": 2,
      "rank_threshold": 1e-10,
      "raw_dimensions": 24,
      "seed": 2026110101,
      "whitened_covariance_error": 2.220446049250313e-15
    },
    "ill_conditioned_whitening": {
      "covariance_error": 2.675800553353369e-12,
      "fixed_threshold": true,
      "minimum_retained_eigenvalue": 1.0000000000001942e-09,
      "numerical_factorization": "weighted-design-thin-SVD",
      "original_dimensions": 36,
      "passed": true,
      "rank": 35,
      "retained_condition_number": 999999999.9998049,
      "threshold": 1e-10
    },
    "invalid_rejected": true,
    "partial_constant": {
      "alias_LR": false,
      "centered_mean_error": 1.010077320014176e-14,
      "contrast_error": 2.220446049250313e-16,
      "contrast_projector_error": 2.220446049250313e-16,
      "gate_mass_error": 2.220446049250313e-16,
      "independent_numpy_max_error": 7.704947790898586e-14,
      "k": 4,
      "kmeans": {
        "converged": true,
        "empty_reseeds": 0,
        "iterations": 5,
        "k": 4,
        "movement": 0.0,
        "movement_tolerance": 1.077104056316096e-10,
        "unique_inputs": 192
      },
      "numerical_factorization": "weighted-design-thin-SVD",
      "passed": true,
      "rank": 33,
      "rank_threshold": 1e-10,
      "raw_dimensions": 36,
      "seed": 2026110101,
      "whitened_covariance_error": 3.1596253391441564e-14
    },
    "passed": true,
    "schema": {
      "hardcode_only": false,
      "passed": true,
      "q_indices": [
        106,
        98,
        99,
        27
      ],
      "q_names": [
        "log1p_F",
        "log1p_sum_U_up",
        "log1p_sum_U_down",
        "U_down_zero_bin"
      ],
      "source": "caller-authenticated producer schema",
      "t11_slice": [
        96,
        107
      ],
      "version": "MFP1-post-q4-v1"
    },
    "seconds": 0.09658159990794957,
    "seeds": [
      {
        "alias_LR": false,
        "centered_mean_error": 3.9045345103211315e-16,
        "contrast_error": 2.220446049250313e-16,
        "contrast_projector_error": 2.220446049250313e-16,
        "gate_mass_error": 2.220446049250313e-16,
        "independent_numpy_max_error": 1.071365218763276e-14,
        "k": 4,
        "kmeans": {
          "converged": true,
          "empty_reseeds": 0,
          "iterations": 7,
          "k": 4,
          "movement": 0.0,
          "movement_tolerance": 1.1102853448074151e-10,
          "unique_inputs": 192
        },
        "numerical_factorization": "weighted-design-thin-SVD",
        "passed": true,
        "rank": 36,
        "rank_threshold": 1e-10,
        "raw_dimensions": 36,
        "seed": 2026110101,
        "whitened_covariance_error": 5.179884299266746e-15
      },
      {
        "alias_LR": false,
        "centered_mean_error": 5.52482992413151e-16,
        "contrast_error": 2.220446049250313e-16,
        "contrast_projector_error": 2.220446049250313e-16,
        "gate_mass_error": 2.220446049250313e-16,
        "independent_numpy_max_error": 1.2434497875801753e-14,
        "k": 4,
        "kmeans": {
          "converged": true,
          "empty_reseeds": 0,
          "iterations": 8,
          "k": 4,
          "movement": 0.0,
          "movement_tolerance": 1.202126410079215e-10,
          "unique_inputs": 192
        },
        "numerical_factorization": "weighted-design-thin-SVD",
        "passed": true,
        "rank": 36,
        "rank_threshold": 1e-10,
        "raw_dimensions": 36,
        "seed": 2026110102,
        "whitened_covariance_error": 2.994132719535969e-15
      },
      {
        "alias_LR": false,
        "centered_mean_error": 6.081352532379286e-16,
        "contrast_error": 2.220446049250313e-16,
        "contrast_projector_error": 2.220446049250313e-16,
        "gate_mass_error": 2.220446049250313e-16,
        "independent_numpy_max_error": 1.199040866595169e-14,
        "k": 4,
        "kmeans": {
          "converged": true,
          "empty_reseeds": 0,
          "iterations": 6,
          "k": 4,
          "movement": 0.0,
          "movement_tolerance": 1.3586868108210951e-10,
          "unique_inputs": 192
        },
        "numerical_factorization": "weighted-design-thin-SVD",
        "passed": true,
        "rank": 36,
        "rank_threshold": 1e-10,
        "raw_dimensions": 36,
        "seed": 2026110103,
        "whitened_covariance_error": 3.774758283725532e-15
      }
    ],
    "strict_deterministic": true,
    "synthetic_only": true,
    "warn_only": false
  },
  "basis_CUDA": {
    "CUBLAS_WORKSPACE_CONFIG": ":4096:8",
    "K1": {
      "alias_LR": true,
      "centered_mean_error": 0.0,
      "contrast_error": 0.0,
      "contrast_projector_error": 0.0,
      "gate_mass_error": 0.0,
      "independent_numpy_max_error": 0.0,
      "k": 1,
      "kmeans": {
        "converged": true,
        "empty_reseeds": 0,
        "iterations": 0,
        "k": 1,
        "unique_inputs": 1
      },
      "numerical_factorization": "weighted-design-thin-SVD",
      "passed": true,
      "rank": 0,
      "rank_threshold": 1e-10,
      "raw_dimensions": 0,
      "seed": 2026110101,
      "whitened_covariance_error": 0.0
    },
    "actual_view_sentinel": true,
    "deterministic_CDF_endpoint_checks": [
      {
        "actual": 1,
        "draw": 0.0,
        "expected": 1
      },
      {
        "actual": 1,
        "draw": 0.12499999999999999,
        "expected": 1
      },
      {
        "actual": 2,
        "draw": 0.125,
        "expected": 2
      },
      {
        "actual": 2,
        "draw": 0.12500000000000003,
        "expected": 2
      },
      {
        "actual": 4,
        "draw": 0.25,
        "expected": 4
      },
      {
        "actual": 5,
        "draw": 0.5,
        "expected": 5
      },
      {
        "actual": 5,
        "draw": 0.9999999999999999,
        "expected": 5
      }
    ],
    "deterministic_CDF_numpy_relative_error": 4.466551377276784e-16,
    "deterministic_replay": true,
    "device": "cuda",
    "expert_expansion_error": 0.0,
    "finite_rank": {
      "alias_LR": false,
      "centered_mean_error": 1.0755285551056204e-16,
      "contrast_error": 2.220446049250313e-16,
      "contrast_projector_error": 1.1102230246251565e-16,
      "gate_mass_error": 1.1102230246251565e-16,
      "independent_numpy_max_error": 3.3306690738754696e-16,
      "k": 3,
      "kmeans": {
        "converged": true,
        "empty_reseeds": 0,
        "iterations": 1,
        "k": 3,
        "movement": 1.3877787807814457e-17,
        "movement_tolerance": 1.6349843967452656e-10,
        "unique_inputs": 3
      },
      "numerical_factorization": "weighted-design-thin-SVD",
      "passed": true,
      "rank": 2,
      "rank_threshold": 1e-10,
      "raw_dimensions": 24,
      "seed": 2026110101,
      "whitened_covariance_error": 1.532107773982716e-14
    },
    "ill_conditioned_whitening": {
      "covariance_error": 2.048510584998391e-12,
      "fixed_threshold": true,
      "minimum_retained_eigenvalue": 1.0000000000003096e-09,
      "numerical_factorization": "weighted-design-thin-SVD",
      "original_dimensions": 36,
      "passed": true,
      "rank": 35,
      "retained_condition_number": 999999999.9997046,
      "threshold": 1.0000000000000143e-10
    },
    "invalid_rejected": true,
    "partial_constant": {
      "alias_LR": false,
      "centered_mean_error": 8.652800698172314e-15,
      "contrast_error": 2.220446049250313e-16,
      "contrast_projector_error": 2.220446049250313e-16,
      "gate_mass_error": 2.220446049250313e-16,
      "independent_numpy_max_error": 1.0969003483296547e-13,
      "k": 4,
      "kmeans": {
        "converged": true,
        "empty_reseeds": 0,
        "iterations": 5,
        "k": 4,
        "movement": 0.0,
        "movement_tolerance": 1.077104056316096e-10,
        "unique_inputs": 192
      },
      "numerical_factorization": "weighted-design-thin-SVD",
      "passed": true,
      "rank": 33,
      "rank_threshold": 1e-10,
      "raw_dimensions": 36,
      "seed": 2026110101,
      "whitened_covariance_error": 4.603301307145736e-14
    },
    "passed": true,
    "schema": {
      "hardcode_only": false,
      "passed": true,
      "q_indices": [
        106,
        98,
        99,
        27
      ],
      "q_names": [
        "log1p_F",
        "log1p_sum_U_up",
        "log1p_sum_U_down",
        "U_down_zero_bin"
      ],
      "source": "caller-authenticated producer schema",
      "t11_slice": [
        96,
        107
      ],
      "version": "MFP1-post-q4-v1"
    },
    "seconds": 0.6772912999149412,
    "seeds": [
      {
        "alias_LR": false,
        "centered_mean_error": 4.163336342344337e-16,
        "contrast_error": 2.220446049250313e-16,
        "contrast_projector_error": 2.220446049250313e-16,
        "gate_mass_error": 2.220446049250313e-16,
        "independent_numpy_max_error": 1.4210854715202004e-14,
        "k": 4,
        "kmeans": {
          "converged": true,
          "empty_reseeds": 0,
          "iterations": 7,
          "k": 4,
          "movement": 0.0,
          "movement_tolerance": 1.1102853448074151e-10,
          "unique_inputs": 192
        },
        "numerical_factorization": "weighted-design-thin-SVD",
        "passed": true,
        "rank": 36,
        "rank_threshold": 1e-10,
        "raw_dimensions": 36,
        "seed": 2026110101,
        "whitened_covariance_error": 1.7319479184152442e-14
      },
      {
        "alias_LR": false,
        "centered_mean_error": 8.326672684688674e-17,
        "contrast_error": 2.220446049250313e-16,
        "contrast_projector_error": 2.220446049250313e-16,
        "gate_mass_error": 2.220446049250313e-16,
        "independent_numpy_max_error": 2.1760371282653068e-14,
        "k": 4,
        "kmeans": {
          "converged": true,
          "empty_reseeds": 0,
          "iterations": 8,
          "k": 4,
          "movement": 0.0,
          "movement_tolerance": 1.2021264100792148e-10,
          "unique_inputs": 192
        },
        "numerical_factorization": "weighted-design-thin-SVD",
        "passed": true,
        "rank": 36,
        "rank_threshold": 1e-10,
        "raw_dimensions": 36,
        "seed": 2026110102,
        "whitened_covariance_error": 2.6423307986078726e-14
      },
      {
        "alias_LR": false,
        "centered_mean_error": 2.42861286636753e-16,
        "contrast_error": 2.220446049250313e-16,
        "contrast_projector_error": 2.220446049250313e-16,
        "gate_mass_error": 2.220446049250313e-16,
        "independent_numpy_max_error": 1.7263968032921184e-14,
        "k": 4,
        "kmeans": {
          "converged": true,
          "empty_reseeds": 0,
          "iterations": 6,
          "k": 4,
          "movement": 0.0,
          "movement_tolerance": 1.3586868108210951e-10,
          "unique_inputs": 192
        },
        "numerical_factorization": "weighted-design-thin-SVD",
        "passed": true,
        "rank": 36,
        "rank_threshold": 1e-10,
        "raw_dimensions": 36,
        "seed": 2026110103,
        "whitened_covariance_error": 1.4876988529977098e-14
      }
    ],
    "strict_deterministic": true,
    "synthetic_only": true,
    "warn_only": false
  },
  "newton": {
    "common_bias_preserved": true,
    "function_evaluations": 4,
    "newton_updates": 4,
    "original_max_gradient": 2.680836581022252e-06,
    "passed": true,
    "production_reads": 0,
    "synthetic_fits": 1
  },
  "numeric": {
    "concurrency": {
      "logits_max_error": 0.0,
      "objective_error": 0.0,
      "passed": true,
      "production_reads": 0,
      "streams": 2,
      "synthetic_fits": 2
    },
    "cuda_smoke": {
      "first": {
        "accepted": true,
        "bias_gauge_removed_only_in_Newton": true,
        "bias_regularized": false,
        "closure_calls": 16,
        "cuda_event_seconds": 2.341350830078125,
        "data_CE": 0.055833884916167545,
        "device": "cuda:0",
        "dimensions": 170,
        "dtype": "float64",
        "function_evaluations": 16,
        "gradient_replay_error": 4.9873299934333204e-18,
        "initial_audit": {
          "bias_regularized": false,
          "data_CE": 1.791759469228055,
          "dimensions": 170,
          "gradient_replay_error": 3.469446951953614e-17,
          "lambda_local": 0.025,
          "lambda_x": 0.0025,
          "linear_L2": 0.0,
          "local_L2": 0.0,
          "local_dimensions": 3,
          "max_gradient": 0.10896773597354985,
          "objective": 1.791759469228055,
          "objective_replay_error": 0.0,
          "original_gradient_shape": [
            6,
            171
          ],
          "regularization": 0.0,
          "row_count": 24
        },
        "initial_objective": 1.791759469228055,
        "initialization": "zero",
        "lambda_local": 0.025,
        "lambda_x": 0.0025,
        "lbfgs_exit": {
          "condition": "opt_cond",
          "current_evals": 16,
          "gtd": -7.156083229647254e-08,
          "line_searches": [
            {
              "armijo": true,
              "bracket_width_times_direction": null,
              "curvature": true,
              "evaluations": 2,
              "iterations": 1,
              "reason": "wolfe_satisfied",
              "step": 0.26674898659276697
            },
            {
              "armijo": true,
              "bracket_width_times_direction": null,
              "curvature": true,
              "evaluations": 1,
              "iterations": 0,
              "reason": "wolfe_satisfied",
              "step": 1.0
            },
            {
              "armijo": true,
              "bracket_width_times_direction": null,
              "curvature": true,
              "evaluations": 1,
              "iterations": 0,
              "reason": "wolfe_satisfied",
              "step": 1.0
            },
            {
              "armijo": true,
              "bracket_width_times_direction": null,
              "curvature": true,
              "evaluations": 1,
              "iterations": 0,
              "reason": "wolfe_satisfied",
              "step": 1.0
            },
            {
              "armijo": true,
              "bracket_width_times_direction": null,
              "curvature": true,
              "evaluations": 1,
              "iterations": 0,
              "reason": "wolfe_satisfied",
              "step": 1.0
            },
            {
              "armijo": true,
              "bracket_width_times_direction": null,
              "curvature": true,
              "evaluations": 1,
              "iterations": 0,
              "reason": "wolfe_satisfied",
              "step": 1.0
            },
            {
              "armijo": true,
              "bracket_width_times_direction": null,
              "curvature": true,
              "evaluations": 1,
              "iterations": 0,
              "reason": "wolfe_satisfied",
              "step": 1.0
            },
            {
              "armijo": true,
              "bracket_width_times_direction": null,
              "curvature": true,
              "evaluations": 1,
              "iterations": 0,
              "reason": "wolfe_satisfied",
              "step": 1.0
            },
            {
              "armijo": true,
              "bracket_width_times_direction": null,
              "curvature": true,
              "evaluations": 1,
              "iterations": 0,
              "reason": "wolfe_satisfied",
              "step": 1.0
            },
            {
              "armijo": true,
              "bracket_width_times_direction": null,
              "curvature": true,
              "evaluations": 1,
              "iterations": 0,
              "reason": "wolfe_satisfied",
              "step": 1.0
            },
            {
              "armijo": true,
              "bracket_width_times_direction": 0.001021224039526887,
              "curvature": true,
              "evaluations": 2,
              "iterations": 1,
              "reason": "wolfe_satisfied",
              "step": 0.38519995532797036
            },
            {
              "armijo": true,
              "bracket_width_times_direction": null,
              "curvature": true,
              "evaluations": 1,
              "iterations": 0,
              "reason": "wolfe_satisfied",
              "step": 1.0
            },
            {
              "armijo": true,
              "bracket_width_times_direction": null,
              "curvature": true,
              "evaluations": 1,
              "iterations": 0,
              "reason": "wolfe_satisfied",
              "step": 1.0
            }
          ],
          "loss": 0.1751299266279628,
          "max_eval": 20000,
          "max_iter": 4000,
          "n_iter": 13,
          "prev_loss": 0.1751299646992533,
          "reason": "original_gradient_converged",
          "small_events": {},
          "t": 1.0,
          "unchanged_updates": 0
        },
        "lbfgs_updates": 13,
        "linear_L2": 0.1182925801695981,
        "local_AST_replacements": {
          "direction": 1,
          "optimal": 2,
          "small": 2,
          "updated": 2
        },
        "local_L2": 0.0010034615421972226,
        "local_dimensions": 3,
        "max_gradient": 6.782065595383607e-06,
        "newton_updates": 0,
        "numerical_source": {
          "adaptation_provenance": {
            "adaptation": "copied pure local LBFGS AST adaptation; no runtime legacy imports",
            "functions": [
              "_line_function",
              "install_local_step"
            ],
            "source": "eval/role_asymmetric_transfer_v1/solver_v4.py",
            "source_sha256": "6fba4ad758ab15457a1792db841e5a12289dc8b8f3acc96b6eb76b50996e5c5a"
          },
          "global_optimizer_patched": false,
          "installed_line_search_sha256": "91321f272f618e1b6ef6da6c4d341c7eeb7c2132f74518e2d753b50d7d3a65d0",
          "installed_step_sha256": "644900c719f7933debf48b0e9a7cbc95b568114c5897800d00d496d0b3a1454b",
          "old_controller_imported": false,
          "source_sha256": "9b8a7660843facce7ece23a355a8487d6df72b3ad1a7900c849777de7fbe76f5",
          "synthetic": true,
          "torch_version": "2.5.1",
          "version": "MFP1-local-block-original-coordinate-NR2-v1"
        },
        "objective": 0.17512992662796284,
        "objective_replay_error": 0.0,
        "original_W_V_bias_coordinates": true,
        "original_gradient_shape": [
          6,
          171
        ],
        "phase_checkpoint": false,
        "policy": {
          "gradient_replay_tolerance": 1e-10,
          "lbfgs_phase_updates": 1024,
          "max_eval": 20000,
          "max_iter": 4000,
          "newton_max_updates": 32,
          "objective_replay_tolerance": 1e-10,
          "original_gradient_max": 1e-05
        },
        "regularization": 0.11929604171179532,
        "reversible_preconditioning": true,
        "row_count": 24,
        "seconds": 2.341658700024709,
        "shared_global_optimizer_patch": false,
        "solver": "MFP1-original-coordinate-block-NR2",
        "synthetic": true,
        "version": "MFP1-local-block-original-coordinate-NR2-v1",
        "warm_start_inverse_max_error": 0.0
      },
      "passed": true,
      "probability_replay_error": 2.220446049250313e-16,
      "production_reads": 0,
      "replay": {
        "accepted": true,
        "bias_gauge_removed_only_in_Newton": true,
        "bias_regularized": false,
        "closure_calls": 1,
        "cuda_event_seconds": 0.026547775268554688,
        "data_CE": 0.05583388491616756,
        "device": "cuda:0",
        "dimensions": 170,
        "dtype": "float64",
        "function_evaluations": 1,
        "gradient_replay_error": 1.734723475976807e-18,
        "initial_audit": {
          "bias_regularized": false,
          "data_CE": 0.055833884916167545,
          "dimensions": 170,
          "gradient_replay_error": 4.9873299934333204e-18,
          "lambda_local": 0.025,
          "lambda_x": 0.0025,
          "linear_L2": 0.1182925801695981,
          "local_L2": 0.0010034615421972226,
          "local_dimensions": 3,
          "max_gradient": 6.782065595383607e-06,
          "objective": 0.17512992662796284,
          "objective_replay_error": 0.0,
          "original_gradient_shape": [
            6,
            171
          ],
          "regularization": 0.11929604171179532,
          "row_count": 24
        },
        "initial_objective": 0.17512992662796284,
        "initialization": "caller-frozen-initial-theta0@L",
        "lambda_local": 0.025,
        "lambda_x": 0.0025,
        "lbfgs_exit": {
          "condition": "opt_cond",
          "current_evals": 1,
          "line_searches": [],
          "loss": 0.17512992662796284,
          "max_eval": 20000,
          "max_iter": 4000,
          "reason": "original_gradient_converged",
          "small_events": {}
        },
        "lbfgs_updates": 0,
        "linear_L2": 0.1182925801695981,
        "local_AST_replacements": {
          "direction": 1,
          "optimal": 2,
          "small": 2,
          "updated": 2
        },
        "local_L2": 0.0010034615421972226,
        "local_dimensions": 3,
        "max_gradient": 6.782065595383174e-06,
        "newton_updates": 0,
        "numerical_source": {
          "adaptation_provenance": {
            "adaptation": "copied pure local LBFGS AST adaptation; no runtime legacy imports",
            "functions": [
              "_line_function",
              "install_local_step"
            ],
            "source": "eval/role_asymmetric_transfer_v1/solver_v4.py",
            "source_sha256": "6fba4ad758ab15457a1792db841e5a12289dc8b8f3acc96b6eb76b50996e5c5a"
          },
          "global_optimizer_patched": false,
          "installed_line_search_sha256": "91321f272f618e1b6ef6da6c4d341c7eeb7c2132f74518e2d753b50d7d3a65d0",
          "installed_step_sha256": "644900c719f7933debf48b0e9a7cbc95b568114c5897800d00d496d0b3a1454b",
          "old_controller_imported": false,
          "source_sha256": "9b8a7660843facce7ece23a355a8487d6df72b3ad1a7900c849777de7fbe76f5",
          "synthetic": true,
          "torch_version": "2.5.1",
          "version": "MFP1-local-block-original-coordinate-NR2-v1"
        },
        "objective": 0.17512992662796287,
        "objective_replay_error": 0.0,
        "original_W_V_bias_coordinates": true,
        "original_gradient_shape": [
          6,
          171
        ],
        "phase_checkpoint": false,
        "policy": {
          "gradient_replay_tolerance": 1e-10,
          "lbfgs_phase_updates": 1024,
          "max_eval": 20000,
          "max_iter": 4000,
          "newton_max_updates": 32,
          "objective_replay_tolerance": 1e-10,
          "original_gradient_max": 1e-05
        },
        "regularization": 0.11929604171179532,
        "reversible_preconditioning": true,
        "row_count": 24,
        "seconds": 0.026717100059613585,
        "shared_global_optimizer_patch": false,
        "solver": "MFP1-original-coordinate-block-NR2",
        "synthetic": true,
        "version": "MFP1-local-block-original-coordinate-NR2-v1",
        "warm_start_inverse_max_error": 9.402201239794294e-16
      },
      "seconds": 2.387489599874243,
      "synthetic_fits": 2
    },
    "mathematical": {
      "Hessian_vector_error": 3.469446951953614e-18,
      "device": "cuda:0",
      "gauge_removed_without_bias_regularization": true,
      "gradient_replay_error": 2.7755575615628914e-17,
      "invalid_mass_rejected": true,
      "objective": 1.7963864705411927,
      "objective_replay_error": 0.0,
      "passed": true,
      "production_reads": 0,
      "zero_rank_LR_identity": true
    },
    "passed": true,
    "production_reads": 0,
    "synthetic_fits": 4
  },
  "permission_structure": {
    "H_reads": 0,
    "artificial_only": true,
    "file_opens": 0,
    "passed": true,
    "permission_canaries_rejected": 11,
    "query_reads": 0,
    "tensor_loads": 0
  },
  "runtime": {
    "H_reads": 0,
    "checks": [
      "atomic-create-seal-independent-byte-readback",
      "immutable-conflict-rejected",
      "corrupted-seal-readback-rejected",
      "reserve-stop-before-hard-limit",
      "reserved-closeout-window-allowed",
      "hard-limit-also-applies-to-closeout"
    ],
    "model_tensor_loads": 0,
    "passed": true,
    "query_reads": 0,
    "synthetic_only": true,
    "training_fits": 0
  }
}
```

## 7. 完整source轮预算建议

```json
{
  "H_reads": 0,
  "conservative_cumulative_seconds": 15716.552942927461,
  "conservative_remaining_seconds": 14149.382447894197,
  "explicit_scoring_policy_scheduler_report_allowance_seconds": 1200.0,
  "full_authorized": false,
  "narrow_pilot_coverage_disclosed": true,
  "observed_accepted_fits_per_second": 0.4052976124429226,
  "observed_fit_window_seconds": 177.647234500153,
  "passed": true,
  "per_arm_optimizer_seconds": {
    "GW": {
      "count": 18,
      "maximum": 27.975565900094807,
      "mean": 9.261709927775277,
      "median": 7.935849000001326
    },
    "P0": {
      "count": 18,
      "maximum": 24.683688999852166,
      "mean": 12.214448627757115,
      "median": 11.078926600050181
    },
    "PW": {
      "count": 18,
      "maximum": 49.78727060020901,
      "mean": 12.233616100029192,
      "median": 9.170771999983117
    },
    "S": {
      "count": 18,
      "maximum": 7.704438999993727,
      "mean": 3.134071988868527,
      "median": 2.603641499998048
    }
  },
  "pilot_new_fits": 72,
  "remaining_max_new_fits": 4248,
  "remaining_scope_prepare_seconds": 109.96520440280437,
  "replay": {
    "comparisons": [
      {
        "arm": "S",
        "logits_max_error": 0.0,
        "objective_error": 0.0,
        "probability_max_error": 0.0
      },
      {
        "arm": "P0",
        "logits_max_error": 0.0,
        "objective_error": 0.0,
        "probability_max_error": 0.0
      },
      {
        "arm": "PW",
        "logits_max_error": 0.0,
        "objective_error": 0.0,
        "probability_max_error": 0.0
      },
      {
        "arm": "GW",
        "logits_max_error": 0.0,
        "objective_error": 0.0,
        "probability_max_error": 0.0
      }
    ],
    "not_additional_scientific_endpoints": true,
    "parallel_seconds": 5.712193800136447,
    "passed": true,
    "real_replay_fits": 8,
    "serial_seconds": 5.887039399938658,
    "speedup": 1.0306091855283401
  },
  "serial_slowest_fit_remaining_seconds": 211496.3255096879,
  "slowest_single_fit_seconds": 49.78727060020901,
  "source_query_reads": 0,
  "suggested_cumulative_hard_seconds": 19800,
  "suggested_forecast_gate_seconds": 15840.0,
  "throughput_based_remaining_fit_seconds": 10481.186835509026,
  "uncertainty_multiplier": 1.2,
  "waiting_for_confirmation_not_activity": true
}
```

先导仅覆盖f0/G0/i1四角色及其中SS角色的三个seed。外推包含明确余量，不能保证其他折／遮蔽任务耗时一致。完整source累计硬上限需用户确认；本轮没有自动启动完整实验。

## 8. 结果边界

本报告没有新的F1、CE或Brier业务结果，不将训练目标和门控覆盖写成业务增益。下一轮如获授权，先封存全部候选模型，再统一source-query post前向、预测封存、标签评分及正则选择；实际H仍不读取。
